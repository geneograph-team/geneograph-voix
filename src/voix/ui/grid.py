"""The table on screen."""

from collections.abc import Callable, Sequence
from math import ceil
from typing import Any

from PySide6.QtCore import (
    QAbstractItemModel,
    QAbstractTableModel,
    QEvent,
    QModelIndex,
    QObject,
    QPersistentModelIndex,
    QPointF,
    QRect,
    QRectF,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import QColor, QFont, QKeyEvent, QPainter, QPen, QResizeEvent, QTextLayout, QTextOption
from PySide6.QtWidgets import (
    QAbstractItemDelegate,
    QAbstractItemView,
    QHeaderView,
    QLineEdit,
    QPlainTextEdit,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTableView,
    QWidget,
)

from voix.dictation import Dictation
from voix.language import tr
from voix.numbers import add_year
from voix.system import MAC
from voix.tables import Cell, InsertRow, Key, RemoveRow, SetCell, Step, Table
from voix.ui.listen import draw_wave
from voix.ui.palette import LIGHT, Palette

SIDE, MARK, WAVE = 7, 14, 34  # Pixels beside the text, for the question mark and for the sound.
type Index = QModelIndex | QPersistentModelIndex
NONE = QModelIndex()
Role = Qt.ItemDataRole


def in_lines(text: str, font: QFont, width: int) -> QTextLayout:
    """Lay the text out in lines. Words stay whole unless one is longer than the line."""
    layout = QTextLayout(text.replace("\n", "\u2028"), font)
    option = QTextOption()
    option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
    layout.setTextOption(option)
    height = 0.0
    layout.beginLayout()
    while (line := layout.createLine()).isValid():
        line.setLineWidth(max(20, width))
        line.setPosition(QPointF(0, height))
        height += line.height()
    layout.endLayout()
    return layout


class GridModel(QAbstractTableModel):
    """Shows a table and passes edits to it. Holds no values of its own, only the order of rows on screen."""

    failed = Signal(str)
    approved = Signal(object)  # The key of a cell the user typed.

    def __init__(self, table: Table, parent: QObject) -> None:
        super().__init__(parent)
        self.table = table
        self._rows = [row.id for row in table.rows]
        table.changed = self._changed

    def rowCount(self, parent: Index = NONE) -> int:
        return 0 if parent.isValid() else len(self._rows)

    def columnCount(self, parent: Index = NONE) -> int:
        return 0 if parent.isValid() else len(self.table.columns)

    def key(self, index: Index) -> Key:
        return self._rows[index.row()], self.table.columns[index.column()].id

    def place(self, key: Key) -> QModelIndex:
        row = self.table.row_index(key[0])
        column = next((i for i, column in enumerate(self.table.columns) if column.id == key[1]), None)
        return NONE if row is None or column is None else self.index(row, column)

    def data(self, index: Index, role: int = Role.DisplayRole) -> Any:
        if not index.isValid():
            return None
        if role in (Role.DisplayRole, Role.EditRole):
            return self.table.text(self.key(index))
        if role == Role.TextAlignmentRole and self.table.columns[index.column()].counter:
            return Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        if role == Role.AccessibleTextRole:
            cell = self.table.cell(self.key(index))
            return self.table.text(self.key(index)) + (tr(", not sure") if cell and cell.marked else "")
        return None

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Role.DisplayRole) -> Any:
        if role != Role.DisplayRole:
            return None
        return self.table.columns[section].label if orientation == Qt.Orientation.Horizontal else section + 1

    def flags(self, index: Index) -> Qt.ItemFlag:
        flags = Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
        counter = index.isValid() and self.table.columns[index.column()].counter
        return flags if counter else flags | Qt.ItemFlag.ItemIsEditable

    def setData(self, index: Index, value: Any, role: int = Role.EditRole) -> bool:
        key = self.key(index)
        if value == self.table.text(key):
            return True
        try:
            column = self.table.column(key[1])
            self.table.set_cell(key, Cell(add_year(value, column.year) if column.kind == "date" else value))
        except Exception as error:
            self.failed.emit(str(error))
            return False
        self.approved.emit(key)
        return True

    def _changed(self, steps: Sequence[Step]) -> None:
        for step in steps:
            match step:
                case InsertRow(index, row, _):
                    self.beginInsertRows(NONE, index, index)
                    self._rows.insert(index, row)
                    self.endInsertRows()
                case RemoveRow(index, _, _):
                    self.beginRemoveRows(NONE, index, index)
                    del self._rows[index]
                    self.endRemoveRows()
                case SetCell():
                    pass
                case _:  # The columns or the order of rows changed.
                    self.beginResetModel()
                    self._rows = [row.id for row in self.table.rows]
                    self.endResetModel()
        # Counters of any row may have changed too. The view repaints only what is visible.
        if self._rows:
            self.dataChanged.emit(self.index(0, 0), self.index(len(self._rows) - 1, self.columnCount() - 1))


class CellDelegate(QStyledItemDelegate):
    """Draws marks and the current cell, and turns Enter and Tab in the editor into moves."""

    leave = Signal(int)  # 1 forward, -1 back, 0 stay.

    def __init__(self, grid: "Grid") -> None:
        super().__init__(grid)
        self._grid = grid

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: Index) -> None:
        colors, model = self._grid.colors, self._grid.grid_model
        key = model.key(index)
        cell = model.table.cell(key)
        marked = cell is not None and cell.marked
        current, receiving = index == self._grid.currentIndex(), key == self._grid.receiving
        selected = self._grid.selectionModel().isSelected(index)
        back = colors.selected if current or selected else colors.warning_soft if marked else colors.panel
        front = colors.on_selected if current or selected else colors.text
        if model.table.columns[index.column()].counter:
            front = colors.muted
        rect: QRect = option.rect  # pyright: ignore[reportAttributeAccessIssue, reportUnknownMemberType, reportUnknownVariableType]
        painter.save()
        painter.fillRect(rect, QColor(back))
        inside = rect.adjusted(SIDE, 0, -SIDE, 0)
        wrap = model.table.columns[index.column()].wrap
        if marked:
            painter.setPen(QColor(colors.warning))
            painter.drawText(inside, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, "?")
            inside = inside.adjusted(0, 0, -MARK, 0)
        painter.setPen(QColor(front))
        if wrap:
            inside.setRight(rect.right() - SIDE - MARK)  # As the height of the row was measured.
            lines = in_lines(str(index.data()), self._grid.font(), inside.width())
            above = max(0.0, (inside.height() - lines.boundingRect().height()) / 2)
            lines.draw(painter, QPointF(inside.left(), inside.top() + above))
        if receiving:
            if wrap:  # In the corner, over the end of the text.
                line = self._grid.verticalHeader().defaultSectionSize()
                corner = QRect(rect.right() - WAVE - SIDE, rect.bottom() - line, WAVE + SIDE, line)
                painter.fillRect(corner, QColor(back))
                inside = corner.adjusted(0, 0, -SIDE, 0)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            if self._grid.wave:
                place = QRectF(inside.right() - 28, inside.top() + 7, 28, inside.height() - 14)
                draw_wave(painter, place, self._grid.wave, QColor(colors.primary))
                inside = inside.adjusted(0, 0, -WAVE, 0)
            else:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(colors.primary))
                painter.drawEllipse(QPointF(inside.right() - 5, inside.center().y() + 1), 4, 4)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                inside = inside.adjusted(0, 0, -16, 0)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        if not wrap:
            painter.setPen(QColor(front))
            align = index.data(Role.TextAlignmentRole) or Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
            text = painter.fontMetrics().elidedText(str(index.data()), Qt.TextElideMode.ElideRight, inside.width())
            painter.drawText(inside, align, text.replace("\n", " "))
        if current:
            painter.setPen(QPen(QColor(colors.selected_border), 2))
            painter.drawRect(rect.adjusted(1, 1, -1, -1))
        painter.restore()

    def createEditor(self, parent: QWidget, option: QStyleOptionViewItem, index: Index) -> QWidget:
        self._grid.editing.emit(self._grid.grid_model.key(index))
        if self._grid.grid_model.table.columns[index.column()].wrap:
            editor = QPlainTextEdit(parent)
            editor.setTabChangesFocus(True)
            return editor
        return QLineEdit(parent)

    def updateEditorGeometry(self, editor: QWidget, option: QStyleOptionViewItem, index: Index) -> None:
        super().updateEditorGeometry(editor, option, index)
        if isinstance(editor, QPlainTextEdit):  # Room for some lines, also in a row that is still low.
            place = self._grid.visualRect(self._grid.grid_model.index(index.row(), index.column()))
            place.setHeight(max(place.height(), 3 * self._grid.verticalHeader().defaultSectionSize()))
            place.moveBottom(min(place.bottom(), max(place.height(), self._grid.viewport().height()) - 1))
            editor.setGeometry(place)

    def destroyEditor(self, editor: QWidget, index: Index) -> None:
        self._grid.editing.emit(None)
        super().destroyEditor(editor, index)

    def setEditorData(self, editor: QWidget, index: Index) -> None:
        if isinstance(editor, QPlainTextEdit):
            if not editor.document().isModified():
                editor.setPlainText(str(index.data(Role.EditRole)))
                editor.selectAll()
        elif not (isinstance(editor, QLineEdit) and editor.isModified()):  # Keep what the user is typing.
            super().setEditorData(editor, index)

    def finish(self, editor: QWidget) -> None:
        self.commitData.emit(editor)
        self.closeEditor.emit(editor, QAbstractItemDelegate.EndEditHint.NoHint)

    def setModelData(self, editor: QWidget, model: QAbstractItemModel, index: Index) -> None:
        if isinstance(editor, QLineEdit) and editor.isModified():
            model.setData(index, editor.text())
        elif isinstance(editor, QPlainTextEdit) and editor.document().isModified():
            model.setData(index, editor.toPlainText())

    def eventFilter(self, editor: QObject, event: QEvent) -> bool:
        if isinstance(event, QKeyEvent) and event.type() == QEvent.Type.ShortcutOverride:
            if event.key() == Qt.Key.Key_Escape:  # Closes the editor, not what the window does with Esc.
                event.accept()
                return True
            return super().eventFilter(editor, event)
        if isinstance(event, QKeyEvent) and event.type() == QEvent.Type.KeyPress and isinstance(editor, QWidget):
            key = event.key()
            if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Tab, Qt.Key.Key_Backtab):
                self.finish(editor)
                back = key == Qt.Key.Key_Backtab or bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
                self.leave.emit(-1 if back else 1)
                return True
        return super().eventFilter(editor, event)


class Grid(QTableView):
    """Keeps its current cell and the dictation's current cell the same."""

    editing = Signal(object)  # The key being edited, or None.
    problem = Signal(str)
    approved = Signal(object)  # The key of a cell the user typed or accepted.
    columns_changed = Signal()
    counter_edited = Signal(object)  # The column that counts by itself, though the user wants to type there.

    def __init__(self) -> None:
        super().__init__()
        self.colors: Palette = LIGHT
        self.receiving: Key | None = None
        self.wave: list[float] = []  # The latest sound while a phrase is being said.
        self.grid_model: GridModel
        self.dictation: Dictation
        self._moving = False
        self._heights: dict[tuple[str, int], int] = {}  # Measured before, by text and width.
        self._delegate = CellDelegate(self)
        self._delegate.leave.connect(self._leave)
        self.setItemDelegate(self._delegate)
        self.setTabKeyNavigation(False)
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)  # Rows can be tall.
        self.horizontalHeader().sectionResized.connect(self.fit_rows)
        self.doubleClicked.connect(self._double_clicked)
        self.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked
            | QAbstractItemView.EditTrigger.EditKeyPressed
            | QAbstractItemView.EditTrigger.AnyKeyPressed
        )
        self.verticalHeader().setDefaultSectionSize(33)
        self.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        self.horizontalHeader().setHighlightSections(True)
        self.horizontalHeader().setSectionsMovable(True)
        self.horizontalHeader().sectionMoved.connect(self._dragged)
        self.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.setAccessibleName(tr("Table"))

    def show_table(self, dictation: Dictation) -> None:
        old = self.model()
        self.dictation = dictation
        self.grid_model = GridModel(dictation.table, self)
        self.grid_model.failed.connect(self.problem)
        self.grid_model.approved.connect(self.approved)
        self.setModel(self.grid_model)
        if old:  # pyright: ignore[reportUnnecessaryComparison]
            old.deleteLater()
        self.grid_model.modelReset.connect(self._show_columns)
        self.grid_model.dataChanged.connect(self.fit_rows)
        self._show_widths()
        self.fit_rows()
        self.selectionModel().currentChanged.connect(self._current_changed)
        self.follow()

    def finish_editing(self) -> None:
        """Save the text of an open editor. Call it before anything that shows the table anew."""
        for editor in (*self.viewport().findChildren(QLineEdit), *self.viewport().findChildren(QPlainTextEdit)):
            if self.dictation.editing:
                self._delegate.finish(editor)

    def fit_rows(self, *_: object) -> None:
        """Make every row as high as its wrapped texts need."""
        usual, header = self.verticalHeader().defaultSectionSize(), self.verticalHeader()
        wrapped = [
            (column.id, self.columnWidth(index) - 2 * SIDE - MARK)
            for index, column in enumerate(self.dictation.table.columns)
            if column.wrap
        ]
        for number, row in enumerate(self.dictation.table.rows):
            texts = [(row.cells[id].text, width) for id, width in wrapped if id in row.cells]
            height = max((self._height(text, width) for text, width in texts), default=0) + 12
            if header.sectionSize(number) != max(usual, height):
                header.resizeSection(number, max(usual, height))

    def _height(self, text: str, width: int) -> int:
        if (text, width) not in self._heights:
            if len(self._heights) > 20_000:
                self._heights.clear()
            self._heights[text, width] = ceil(in_lines(text, self.font(), width).boundingRect().height())
        return self._heights[text, width]

    def _double_clicked(self, index: QModelIndex) -> None:
        column = self.dictation.table.columns[index.column()]
        if column.counter:
            self.counter_edited.emit(column)

    def _show_widths(self) -> None:
        header = self.horizontalHeader()
        header.blockSignals(True)
        for index, column in enumerate(self.dictation.table.columns):
            self.setColumnWidth(index, column.width)
        header.blockSignals(False)

    def _show_columns(self) -> None:
        self._show_widths()
        self.fit_rows()
        self.columns_changed.emit()

    def _dragged(self, _: int, before: int, after: int) -> None:
        """The table owns the order. Put the header back and move the column there."""
        self.finish_editing()
        header = self.horizontalHeader()
        header.blockSignals(True)
        header.moveSection(after, before)
        header.blockSignals(False)
        id = self.dictation.table.columns[before].id
        # Not while the header still handles the mouse.
        QTimer.singleShot(0, self, lambda: self.attempt(lambda: self.dictation.table.move_column(id, after)))

    def show_wave(self, wave: list[float]) -> None:
        self.wave = wave
        if self.receiving:
            self.viewport().update(self.visualRect(self.grid_model.place(self.receiving)))

    def follow(self) -> None:
        """Show where the dictation is now."""
        self.receiving = self.dictation.receiving
        index = self.grid_model.place(self.dictation.current)
        if index.isValid() and index != self.currentIndex() and self.dictation.editing is None:
            self._moving = True
            self.setCurrentIndex(index)
            self._moving = False
        self.viewport().update()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self.scrollTo(self.currentIndex())  # The scan or glossary beside it may have covered the current cell.

    def _current_changed(self, current: QModelIndex, previous: QModelIndex) -> None:
        if current.isValid() and not self._moving:
            self.dictation.select(self.grid_model.key(current))
        self.viewport().update()

    def _leave(self, direction: int) -> None:
        self.setFocus()
        if self.dictation.checking:
            self.dictation.after_fix()
        elif direction:
            self.attempt(lambda: self.dictation.step(backwards=direction < 0))

    def attempt(self, action: Callable[[], object]) -> None:
        try:
            action()
        except Exception as error:
            self.problem.emit(str(error))

    def selected_keys(self) -> list[Key]:
        indexes = [
            index for index in self.selectedIndexes() if not self.dictation.table.columns[index.column()].counter
        ]
        return [self.grid_model.key(index) for index in indexes]

    def selected_rows(self) -> list[str]:
        return list(dict.fromkeys(self.grid_model.key(index)[0] for index in self.selectedIndexes()))

    def focusNextPrevChild(self, next: bool) -> bool:
        return False  # Tab moves between cells; F6 leaves the table.

    def keyPressEvent(self, event: QKeyEvent) -> None:
        dictation, table = self.dictation, self.dictation.table
        match event.key():
            case Qt.Key.Key_Tab:
                self.attempt(dictation.step)
            case Qt.Key.Key_Backtab:
                self.attempt(lambda: dictation.step(backwards=True))
            case Qt.Key.Key_Return | Qt.Key.Key_Enter:
                cell = table.cell(dictation.current)
                if cell and cell.marked:

                    def confirm() -> None:
                        table.confirm(dictation.current)
                        self.approved.emit(dictation.current)
                        dictation.after_fix()

                    self.attempt(confirm)
                else:
                    back = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
                    self.attempt(lambda: dictation.step(backwards=back))
            case Qt.Key.Key_Delete:
                self.attempt(lambda: table.set_cells(dict.fromkeys(self.selected_keys())))
            case Qt.Key.Key_Backspace if MAC:  # What the delete key of a Mac sends.
                self.attempt(lambda: table.set_cells(dict.fromkeys(self.selected_keys())))
            case _:
                column = table.column(dictation.current[1])
                typed = event.text().isprintable() and event.text().strip()
                if column.counter and (typed or event.key() == Qt.Key.Key_F2):
                    self.counter_edited.emit(column)
                elif event.key() == Qt.Key.Key_F2:
                    self.edit(self.currentIndex())  # Qt itself would do it only on Windows.
                else:
                    super().keyPressEvent(event)
