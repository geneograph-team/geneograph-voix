"""The glossary panel. One page has the lists that help in the current column, the other the words of one list."""

import re
from collections.abc import Callable

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QMouseEvent, QShowEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QMenu,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from voix.language import tr
from voix.storage import Glossary, Storage
from voix.tables import Column, Table
from voix.ui.dialogs import ask_name, confirm
from voix.ui.icons import draw_icons
from voix.ui.palette import LIGHT, Palette
from voix.ui.parts import Switch, card, icon_button, label


class ListLine(QWidget):
    """One list: its name opens the words, the switch lets it help in the column."""

    def __init__(self, glossary: Glossary, used: bool, use: Callable[[bool], None], open: Callable[[], None]) -> None:
        super().__init__()
        self._open = open
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.switch = Switch(tr("Use “%s” in this column") % glossary.name)
        self.switch.setChecked(used)
        self.switch.toggled.connect(use)
        self.words = icon_button("forward", tr("Words in “%s”") % glossary.name, open)
        name = QVBoxLayout()
        name.setSpacing(1)
        name.addWidget(label(glossary.name, "title"))
        name.addWidget(label(tr("Words: %d") % len(glossary.terms), "small"))
        row = QHBoxLayout(self)
        row.setContentsMargins(12, 8, 8, 8)
        row.setSpacing(8)
        row.addLayout(name, 1)
        row.addWidget(self.switch)
        row.addWidget(self.words)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self.rect().contains(event.position().toPoint()):
            self._open()


class GlossaryPanel(QWidget):
    changed = Signal()
    problem = Signal(str)
    edit_column = Signal(object)

    def __init__(self, storage: Storage) -> None:
        super().__init__()
        self.setObjectName("glossary")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.colors: Palette = LIGHT
        self._storage = storage
        self._table: Table | None = None
        self._column = ""
        self._open_list = ""
        self.lines: dict[str, ListLine] = {}  # By list name.
        self._pages = QStackedWidget()
        self._pages.addWidget(self._build_lists())
        self._pages.addWidget(self._build_words())
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._pages)

    def _page(self) -> tuple[QWidget, QVBoxLayout]:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(14, 10, 14, 14)
        layout.setSpacing(8)
        return page, layout

    def _build_lists(self) -> QWidget:
        page, layout = self._page()
        self.heading = label("", "heading")
        self._about = label("", "small")
        self._lists = QScrollArea()
        self._lists.setWidgetResizable(True)
        self._lists.setFrameShape(QFrame.Shape.NoFrame)
        self.new_list = QPushButton(tr("New list…"))
        self.new_list.clicked.connect(self._add_list)
        top = QHBoxLayout()
        top.addWidget(label(tr("Glossary for the column"), "small"), 1)
        top.addWidget(icon_button("close", tr("Close"), self.hide))
        layout.addLayout(top)
        layout.addWidget(self.heading)
        layout.addWidget(self._about)
        layout.addSpacing(4)
        layout.addWidget(self._lists, 1)
        layout.addWidget(self.new_list)
        self.settings = QPushButton(tr("Column settings…"))
        self.settings.clicked.connect(self._edit_column)
        layout.addWidget(self.settings)
        return page

    def _build_words(self) -> QWidget:
        page, layout = self._page()
        self.back = icon_button("back", tr("Back to the lists"), self._show_lists_page)
        self._name = label("", "heading")
        more = QMenu(self)
        more.addAction(tr("Rename list…"), self._rename_list)
        more.addAction(tr("Delete list…"), self._remove_list)
        menu = icon_button("more", tr("Rename or delete the list"), lambda: None)
        menu.setMenu(more)
        self._used = label("", "small")
        self.word = QLineEdit()
        self.word.setPlaceholderText(tr("Find or add words"))
        self.word.setToolTip(tr("Separate several words with commas."))
        self.word.textChanged.connect(self._find)
        self.word.returnPressed.connect(self._add_words)
        self.add = QPushButton(tr("Add"))
        self.add.clicked.connect(self._add_words)
        self.words = QListWidget()
        self.words.setAccessibleName(tr("Words"))
        self.words.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.words.itemSelectionChanged.connect(self._show_remove)
        self.remove = QPushButton(tr("Remove selected words"))
        self.remove.setObjectName("danger")
        self.remove.clicked.connect(self._remove_words)
        top = QHBoxLayout()
        top.addWidget(self.back)
        top.addWidget(self._name, 1)
        top.addWidget(menu)
        adding = QHBoxLayout()
        adding.addWidget(self.word, 1)
        adding.addWidget(self.add)
        layout.addLayout(top)
        layout.addWidget(self._used)
        layout.addLayout(adding)
        layout.addWidget(self.words, 1)
        layout.addWidget(self.remove)
        return page

    # Showing

    def show_table(self, table: Table) -> None:
        self._table = table
        if not table.has_column(self._column):
            self._column = table.columns[0].id
        self.refresh()

    def show_column(self, id: str) -> None:
        """Follow the current cell, but never change the lists under the mouse."""
        if id != self._column and not self.underMouse():
            self._column = id
            if not self.isHidden():
                self._fill_lists()

    def showEvent(self, event: QShowEvent) -> None:
        self.refresh()
        super().showEvent(event)

    def refresh(self) -> None:
        self._fill_lists()
        self._fill_words()

    def _current(self) -> Column | None:
        return self._table.column(self._column) if self._table and self._table.has_column(self._column) else None

    def _edit_column(self) -> None:
        if column := self._current():
            self.edit_column.emit(column)

    def _fill_lists(self) -> None:
        column = self._current()
        if column is None:
            return
        self.heading.setText(column.label)
        lists = self._storage.glossaries() if column.takes_lists else []
        if not column.takes_lists:
            about = tr("This column counts by itself. To dictate or type here, change its type.")
        elif lists:
            about = tr("Turn on the lists with words you read in this column. VoIx then hears those words better.")
        else:
            about = tr("There are no lists yet. Make one, such as “Surnames”, and add the words you expect.")
        self._about.setText(about)
        used = self._storage.column_glossaries(column.id)
        self.lines = {}
        for glossary in lists:
            self.lines[glossary.name] = ListLine(
                glossary,
                glossary.id in used,
                lambda on, id=glossary.id: self._use(id, on),
                lambda id=glossary.id: self.open_list(id),
            )
        content = QWidget()
        content.setObjectName("page")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)
        if self.lines:
            layout.addWidget(card(*self.lines.values()))
        layout.addStretch()
        draw_icons(content, self.colors)
        left = self._lists.verticalScrollBar().value()
        self._lists.setWidget(content)
        self._lists.verticalScrollBar().setValue(left)
        self.new_list.setVisible(column.takes_lists)

    def _show_lists_page(self) -> None:
        self._open_list = ""
        self._pages.setCurrentIndex(0)

    def open_list(self, id: str) -> None:
        self._open_list = id
        self.word.clear()
        self._fill_words()
        self._pages.setCurrentIndex(1)
        self.word.setFocus()

    def _list(self) -> Glossary | None:
        return next((list for list in self._storage.glossaries() if list.id == self._open_list), None)

    def _fill_words(self) -> None:
        glossary = self._list()
        if glossary is None or self._table is None:
            self._show_lists_page()
            return
        self._name.setText(glossary.name)
        columns = [
            column.label
            for column in self._table.columns
            if column.takes_lists and glossary.id in self._storage.column_glossaries(column.id)
        ]
        self._used.setText(tr("Helps in: %s") % ", ".join(columns) if columns else tr("Not used in this table yet."))
        self.words.clear()
        self.words.addItems(glossary.terms)
        self._find()

    def _find(self) -> None:
        """Show the words that contain what is typed. Several words can only be added."""
        typed = _split(self.word.text())
        part = typed[0].casefold() if len(typed) == 1 else ""
        for row in range(self.words.count()):
            item = self.words.item(row)
            item.setHidden(part not in item.text().casefold())
            if item.isHidden():
                item.setSelected(False)
        self.add.setEnabled(bool(typed))
        self._show_remove()

    def _show_remove(self) -> None:
        self.remove.setEnabled(bool(self.words.selectedItems()))

    # Changing

    def _attempt(self, action: Callable[[], object]) -> None:
        try:
            action()
        except Exception as error:
            self.problem.emit(str(error))
        self.changed.emit()

    def _use(self, glossary: str, on: bool) -> None:
        self._attempt(lambda: self._storage.use_glossary(self._column, glossary, on))

    def _free_name(self, name: str) -> bool:
        if any(list.name.casefold() == name.casefold() for list in self._storage.glossaries()):
            self.problem.emit(tr("Another list has this name."))
            return False
        return True

    def _add_list(self) -> None:
        """A new list helps in the current column at once and opens for adding words."""
        column = self._column  # The current cell may move on while the name is typed.
        name = ask_name(self, tr("New list"))
        if name and self._free_name(name):

            def add() -> None:
                self._storage.add_glossaries([(name, [])])
                id = next(list.id for list in self._storage.glossaries() if list.name == name)
                self._storage.use_glossary(column, id, True)
                self.open_list(id)

            self._attempt(add)
            self._fill_lists()

    def _rename_list(self) -> None:
        glossary = self._list()
        name = ask_name(self, tr("Rename list"), glossary.name) if glossary else ""
        if glossary and name and (name.casefold() == glossary.name.casefold() or self._free_name(name)):
            self._attempt(lambda: self._storage.rename_glossary(glossary.id, name))
            self.refresh()

    def _remove_list(self) -> None:
        glossary = self._list()
        details = tr("Its words no longer help in any table. Your records stay as they are.")
        if glossary and confirm(self, tr('Delete the list "%s"?') % glossary.name, details, tr("Delete list")):
            self._attempt(lambda: self._storage.remove_glossary(glossary.id))
            self.refresh()

    def _add_words(self) -> None:
        if words := _split(self.word.text()):
            self._attempt(lambda: self._storage.add_terms(self._open_list, words))
            self.word.clear()
            self.refresh()

    def _remove_words(self) -> None:
        words = [item.text() for item in self.words.selectedItems()]
        self._attempt(lambda: self._storage.remove_terms(self._open_list, words))
        self.refresh()


def _split(text: str) -> list[str]:
    """Words pasted from a list or a spreadsheet are separated by line ends."""
    return [word.strip() for word in re.split(r"[,;\t\n\r\u2028\u2029]+", text) if word.strip()]
