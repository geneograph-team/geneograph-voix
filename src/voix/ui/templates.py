"""The window for templates: which there are, and the columns of each."""

from collections.abc import Callable
from dataclasses import replace

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
    QListWidget,
    QMenu,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from voix.language import tr
from voix.storage import Storage
from voix.tables import Column, Table, new_id
from voix.templates import Template, ready_made
from voix.ui.columns import ColumnDialog, kind_names
from voix.ui.dialogs import Attempts, ask_name, confirm
from voix.ui.icons import draw_icons
from voix.ui.palette import Palette
from voix.ui.parts import Problem, icon_button, label, roomy


def _button(text: str, action: Callable[[], object]) -> QPushButton:
    button = QPushButton(text)
    button.setAutoDefault(False)
    button.clicked.connect(lambda: action())
    return button


class TemplatesDialog(Attempts):
    """Every change is saved at once. Tables made from a template stay as they are."""

    def __init__(self, parent: QWidget, storage: Storage, colors: Palette, table: Table, select: str = "") -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Templates"))
        self.resize(840, 600)
        self._storage, self._table = storage, table
        self._templates: list[Template] = []
        self.chosen = ""  # The template to make a table from afterwards.
        self.names = QListWidget()
        self.names.setAccessibleName(tr("Templates"))
        self.names.setFixedWidth(230)
        self.names.currentRowChanged.connect(lambda: self._show())
        adding = QMenu(self)
        adding.addAction(tr("Empty template…"), self._add_empty)
        adding.addAction(tr("With the columns of the open table…"), self._add_from_table)
        adding.addSeparator()
        self.ready = adding.addAction(tr("Bring back the ready-made templates"), self._add_ready_made)
        adding.aboutToShow.connect(self._look_for_missing)
        self.add = _button(tr("New template") + "…", lambda: None)
        self.add.setMenu(adding)

        self.heading = label("", "heading")
        self.rename = _button(tr("Rename…"), self._rename)
        self.copy = _button(tr("Duplicate"), self._copy)
        self.remove = _button(tr("Delete"), self._remove)
        self.remove.setObjectName("danger")
        self.columns = QTreeWidget()
        self.columns.setAccessibleName(tr("Columns"))
        self.columns.setColumnCount(2)
        self.columns.setHeaderLabels([tr("Column"), tr("Type and options")])
        self.columns.setRootIsDecorated(False)
        self.columns.setIconSize(QSize(18, 18))
        self.columns.header().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.columns.header().setStretchLastSection(True)
        self.columns.currentItemChanged.connect(lambda: self._show_buttons())
        self.columns.itemDoubleClicked.connect(lambda: self._change_column())
        self.add_column = _button(tr("Add column…"), self._add_column)
        self.change = _button(tr("Change…"), self._change_column)
        self.up = icon_button("up", tr("Move up"), lambda: self._move(-1))
        self.down = icon_button("down", tr("Move down"), lambda: self._move(1))
        self.drop = icon_button("delete", tr("Remove column"), self._remove_column)
        self.problem = Problem()
        self.use = _button(tr("New table from it"), self._use)
        self.use.setObjectName("primary")
        close = _button(tr("Close"), self.reject)

        left = QVBoxLayout()
        left.setSpacing(10)
        left.addWidget(self.names, 1)
        left.addWidget(self.add)
        top = QHBoxLayout()
        top.setSpacing(6)
        top.addWidget(self.heading, 1)
        for button in (self.rename, self.copy, self.remove):
            top.addWidget(button)
        tools = QHBoxLayout()
        tools.setSpacing(6)
        for button in (self.add_column, self.change, self.up, self.down, self.drop):
            tools.addWidget(button)
        tools.addStretch()
        right = QVBoxLayout()
        right.setSpacing(10)
        right.addLayout(top)
        right.addWidget(self.columns, 1)
        right.addLayout(tools)
        middle = QHBoxLayout()
        middle.setSpacing(18)
        middle.addLayout(left)
        middle.addLayout(right, 1)
        ending = QHBoxLayout()
        ending.addWidget(label(tr("Changes are saved at once. Existing tables stay as they are."), "small"), 1)
        ending.addWidget(self.use)
        ending.addWidget(close)
        layout = QVBoxLayout(self)
        roomy(layout)
        layout.addLayout(middle, 1)
        layout.addWidget(self.problem)
        layout.addLayout(ending)
        draw_icons(self, colors)
        self._fill(select)

    # Showing

    def _fill(self, select: str) -> None:
        """Select a template by its name, or the first one."""
        self._templates = self._storage.templates()
        self.names.blockSignals(True)
        self.names.clear()
        self.names.addItems([template.name for template in self._templates])
        rows = (row for row, t in enumerate(self._templates) if t.name.casefold() == select.casefold())
        self.names.setCurrentRow(next(rows, 0 if self._templates else -1))
        self.names.blockSignals(False)
        self._show()

    def _current(self) -> Template | None:
        row = self.names.currentRow()
        return self._templates[row] if 0 <= row < len(self._templates) else None

    def _show(self, column: int = 0) -> None:
        template = self._current()
        self.heading.setText(template.name if template else tr("There are no templates yet"))
        self.columns.clear()
        for index, shown in enumerate(template.columns if template else ()):
            lists = len(template.lists[index]) if template and index < len(template.lists) else 0
            item = QTreeWidgetItem(self.columns, [shown.label, _describe(shown, lists)])
            item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
        self.columns.setCurrentItem(self.columns.topLevelItem(column))  # pyright: ignore[reportArgumentType]
        for control in (self.rename, self.copy, self.remove, self.add_column, self.use):
            control.setEnabled(template is not None)
        self._show_buttons()

    def _place(self) -> int:
        item: QTreeWidgetItem | None = self.columns.currentItem()
        return self.columns.indexOfTopLevelItem(item) if item else -1

    def _show_buttons(self) -> None:
        place, last = self._place(), self.columns.topLevelItemCount() - 1
        self.change.setEnabled(place >= 0)
        self.drop.setEnabled(place >= 0)
        self.up.setEnabled(place > 0)
        self.down.setEnabled(0 <= place < last)

    # Templates

    def _save_new(self, title: str, name: str, columns: tuple[Column, ...], lists: tuple[tuple[str, ...], ...]) -> None:
        if name := ask_name(self, title, name):
            self.attempt(lambda: self._storage.put_template(Template("", name, columns, lists)))
            self._fill(name)

    def _add_empty(self) -> None:
        columns = (
            Column(new_id(), "№", "row_number", dictate=False, width=45),
            Column(new_id(), tr("Text"), width=300),
        )
        self._save_new(tr("New template"), "", columns, ())

    def _add_from_table(self) -> None:
        lists = tuple(tuple(self._storage.column_glossaries(column.id)) for column in self._table.columns)
        self._save_new(tr("New template"), self._table.name, tuple(self._table.columns), lists)

    def _look_for_missing(self) -> None:
        names = {template.name.casefold() for template in self._templates}
        self.ready.setEnabled(any(ready.name.casefold() not in names for ready in ready_made()))

    def _add_ready_made(self) -> None:
        template = self._current()
        self.attempt(self._storage.add_ready_made)
        self._fill(template.name if template else "")

    def _copy(self) -> None:
        if template := self._current():
            self._save_new(tr("Duplicate"), tr("%s (copy)") % template.name, template.columns, template.lists)

    def _rename(self) -> None:
        if (template := self._current()) and (name := ask_name(self, tr("Rename template"), template.name)):
            self._save(replace(template, name=name), self._place())

    def _remove(self) -> None:
        template = self._current()
        details = tr("Tables made from it stay as they are.")
        if template and confirm(self, tr('Delete the template "%s"?') % template.name, details, tr("Delete template")):
            self.attempt(lambda: self._storage.remove_template(template.id))
            self._fill("")

    def _use(self) -> None:
        if template := self._current():
            self.chosen = template.name
            self.accept()

    # Columns

    def _save(self, template: Template, column: int) -> None:
        saved = self.attempt(lambda: self._storage.put_template(template))
        problem = self.problem.text()
        current = self._current()
        self._fill(template.name if saved or not current else current.name)
        self._show(column)
        self.problem.setText(problem)

    def _parts(self) -> tuple[Template, list[tuple[Column, tuple[str, ...]]]] | None:
        """The columns with their glossary lists, so that both always move together."""
        if (template := self._current()) is None:
            return None
        lists = [*template.lists, *(() for _ in template.columns[len(template.lists) :])]
        return template, list(zip(template.columns, lists, strict=True))

    def _with(self, template: Template, parts: list[tuple[Column, tuple[str, ...]]]) -> Template:
        return replace(template, columns=tuple(c for c, _ in parts), lists=tuple(lists for _, lists in parts))

    def _edit(self, place: int, title: str, new: Column | None = None) -> None:
        if (found := self._parts()) is None:
            return
        template, parts = found

        def save(column: Column) -> None:
            changed = [*parts]
            changed[place : place + (new is None)] = [(column, () if new else parts[place][1])]
            self._storage.put_template(self._with(template, changed))  # The dialog shows why if it is refused.
            self._fill(template.name)
            self._show(place)

        ColumnDialog(self, title, new or parts[place][0], save, template=True).exec()

    def _add_column(self) -> None:
        self._edit(self._place() + 1, tr("New column"), Column(new_id(), ""))

    def _change_column(self) -> None:
        if (place := self._place()) >= 0:
            self._edit(place, tr("Change column"))

    def _move(self, by: int) -> None:
        if found := self._parts():
            template, parts = found
            place = self._place()
            parts.insert(place + by, parts.pop(place))
            self._save(self._with(template, parts), place + by)

    def _remove_column(self) -> None:
        if found := self._parts():
            template, parts = found
            place = self._place()
            del parts[place]
            if self.attempt(lambda: self._storage.put_template(self._with(template, parts))):
                self._fill(template.name)
                self._show(min(place, len(parts) - 1))


def _describe(column: Column, lists: int) -> str:
    words = [kind_names()[column.kind]]
    if not column.counter and not column.dictate:
        words.append(tr("skipped by dictation"))
    if column.append:
        words.append(tr("adds phrases"))
    if column.wrap:
        words.append(tr("wraps"))
    if lists:
        words.append(tr("lists: %d") % lists)
    return " · ".join(words)
