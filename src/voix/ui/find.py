"""The bar that finds and replaces text in the table."""

from collections.abc import Callable

from PySide6.QtCore import QEvent, QObject, Qt, Signal
from PySide6.QtGui import QKeyEvent, QKeySequence
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QWidget

from voix.language import tr
from voix.search import Search
from voix.system import keys as shown
from voix.tables import Key
from voix.ui.grid import Grid
from voix.ui.parts import drop_down, icon_button


class FindBar(QWidget):
    replaced = Signal(object)  # The key of a cell the user looked at while replacing.

    def __init__(self, grid: Grid, attempt: Callable[[Callable[[], object]], bool]) -> None:
        super().__init__()
        self._grid, self._attempt = grid, attempt
        self._found: list[Key] = []
        self._state: object = None  # What the found cells were counted for.
        self.setObjectName("find")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.text = self._field(tr("Find"))
        self.new = self._field(tr("Replace with"))
        self.column = drop_down()
        self.column.setAccessibleName(tr("Where to look"))
        self.column.setToolTip(tr("Where to look"))
        self.column.setMaximumWidth(190)
        self.case = QCheckBox(tr("Match case"))
        self.words = QCheckBox(tr("Whole words"))
        self.words.setToolTip(tr("Finds “Иван”, but not “Иванов”"))
        self.count = QLabel()
        self.count.setObjectName("small")
        self.back = icon_button("up", f"{tr('Previous')} ({shown('Shift+Enter')})", lambda: self.go(-1))
        self.forward = icon_button("down", f"{tr('Next')} (Enter)", lambda: self.go(1))
        self.one = QPushButton(tr("Replace"))
        self.one.clicked.connect(self.replace_one)
        self.all = QPushButton(tr("Replace all"))
        self.all.clicked.connect(self.replace_all)
        self.shut = icon_button("close", f"{tr('Close')} (Esc)", self.close_bar)
        for button in (self.back, self.forward, self.one, self.all, self.shut):
            button.setFocusPolicy(Qt.FocusPolicy.TabFocus)  # A click leaves the keyboard in the field.
        bar = QHBoxLayout(self)
        bar.setContentsMargins(12, 6, 12, 6)
        bar.setSpacing(8)
        for widget, stretch in (
            (self.text, 3),
            (self.back, 0),
            (self.forward, 0),
            (self.count, 0),
            (self.new, 3),
            (self.one, 0),
            (self.all, 0),
            (self.column, 1),
            (self.case, 0),
            (self.words, 0),
            (self.shut, 0),
        ):
            bar.addWidget(widget, stretch)
        self.text.textChanged.connect(lambda: self.refresh())
        self.column.currentIndexChanged.connect(lambda: self.refresh())
        self.case.toggled.connect(lambda: self.refresh())
        self.words.toggled.connect(lambda: self.refresh())
        self.hide()

    def _field(self, name: str) -> QLineEdit:
        field = QLineEdit()
        field.setPlaceholderText(name)
        field.setAccessibleName(name)
        field.setMinimumWidth(110)
        field.installEventFilter(self)
        return field

    @property
    def search(self) -> Search:
        return Search(self.text.text(), self.column.currentData() or "", self.case.isChecked(), self.words.isChecked())

    def open_bar(self) -> None:
        self._grid.finish_editing()
        self.show()
        self.show_columns()
        self.text.setFocus()
        self.text.selectAll()

    def close_bar(self) -> None:
        self.hide()
        self._grid.setFocus()

    def show_columns(self) -> None:
        """The columns of the open table may have changed."""
        chosen = self.column.currentData()
        self.column.blockSignals(True)
        self.column.clear()
        self.column.addItem(tr("All columns"), "")
        for column in self._grid.dictation.table.columns:
            if not column.counter:
                self.column.addItem(column.label, column.id)
        self.column.setCurrentIndex(max(0, self.column.findData(chosen)))
        self.column.blockSignals(False)
        self.refresh()

    def refresh(self) -> None:
        """Count again if the table or the search changed."""
        if self.isHidden():
            return
        dictation, search = self._grid.dictation, self.search
        state = (dictation.table.id, dictation.table.clock, dictation.table.columns, search)
        if state != self._state:
            self._state, self._found = state, search.find(dictation.table)
        if not search.text:
            self.count.setText("")
        elif not self._found:
            self.count.setText(tr("Not found"))
        elif dictation.current in self._found:
            number = self._found.index(dictation.current) + 1
            self.count.setText(tr("Cell %d of %d") % (number, len(self._found)))
        else:
            self.count.setText(tr("Cells: %d") % len(self._found))
        for button in (self.back, self.forward, self.one, self.all):
            button.setEnabled(bool(self._found))

    def go(self, direction: int) -> None:
        """To the next or previous cell with the text, and around the end of the table."""
        self._grid.finish_editing()
        self.refresh()
        if not self._found:
            return
        table, here = self._grid.dictation.table, self._grid.dictation.current
        columns = {column.id: index for index, column in enumerate(table.columns)}

        def place(key: Key) -> tuple[int, int]:
            return table.row_index(key[0]) or 0, columns[key[1]]

        if direction > 0:
            target = next((key for key in self._found if place(key) > place(here)), self._found[0])
        else:
            target = next((key for key in reversed(self._found) if place(key) < place(here)), self._found[-1])
        self._grid.dictation.select(target)
        self._grid.scrollTo(self._grid.grid_model.place(target))
        self.refresh()

    def replace_one(self) -> None:
        """Replace in the current cell and go on. Nothing changes before the user has seen the cell."""
        self._grid.finish_editing()
        self.refresh()
        key = self._grid.dictation.current
        if key in self._found:
            changed: list[int] = []
            table = self._grid.dictation.table
            if not self._attempt(lambda: changed.append(self.search.replace(table, [key], self.new.text()))):
                return
            if changed[0]:
                self.replaced.emit(key)
        self.go(1)

    def replace_all(self) -> None:
        self._grid.finish_editing()
        self.refresh()
        changed: list[int] = []
        table = self._grid.dictation.table
        if self._attempt(lambda: changed.append(self.search.replace(table, self._found, self.new.text()))):
            self.refresh()
            self.count.setText(tr("Cells changed: %d") % changed[0])

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if not isinstance(event, QKeyEvent):
            return super().eventFilter(watched, event)
        if event.type() == QEvent.Type.ShortcutOverride:
            undo = event.matches(QKeySequence.StandardKey.Undo) or event.matches(QKeySequence.StandardKey.Redo)
            if undo:  # They act on the table, so that a replacement can be taken back at once.
                event.ignore()
                return True
            if event.key() == Qt.Key.Key_Escape:  # Closes the bar, not what the window does with Esc.
                event.accept()
                return True
        elif event.type() == QEvent.Type.KeyPress:
            if event.key() == Qt.Key.Key_Escape:
                self.close_bar()
                return True
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                if watched is self.new:
                    self.replace_one()
                else:
                    self.go(-1 if event.modifiers() & Qt.KeyboardModifier.ShiftModifier else 1)
                return True
        return super().eventFilter(watched, event)
