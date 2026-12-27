"""Tables in memory: every edit, typed or dictated, goes through the same saved and undoable commands."""

import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Literal
from uuid import uuid4

from voix.language import tr

type Kind = Literal["text", "name", "date", "number", "sex", "row_number", "male_number", "female_number"]
type Key = tuple[str, str]  # Row ID and column ID.

COUNTERS = ("row_number", "male_number", "female_number")
MALE = {"м", "муж", "мужской", "мужского", "мужчина"}
FEMALE = {"ж", "жен", "женский", "женского", "женщина"}
UNDO_LIMIT = 1000


def new_id() -> str:
    return uuid4().hex


@dataclass(frozen=True, slots=True)
class Column:
    id: str
    label: str
    kind: Kind = "text"
    append: bool = False  # Phrases are added to the cell until the user moves on.
    dictate: bool = True  # Automatic advance stops here.
    width: int = 120
    start: int = 1  # The first number of a counter.
    wrap: bool = False  # Long text takes several lines.
    year: int = 0  # Completes dates with only a day and a month. 0 leaves them as they are.

    @property
    def counter(self) -> bool:
        return self.kind in COUNTERS

    @property
    def can_append(self) -> bool:
        return self.kind in ("text", "name", "date", "number")

    @property
    def takes_lists(self) -> bool:
        """Whether glossary lists can help here."""
        return not self.counter


@dataclass(frozen=True, slots=True)
class Cell:
    text: str
    marked: bool = False
    alternatives: tuple[str, ...] = ()


@dataclass(slots=True)
class Row:
    id: str
    cells: dict[str, Cell] = field(default_factory=dict[str, Cell])
    revisions: dict[str, int] = field(default_factory=dict[str, int])


@dataclass(frozen=True, slots=True)
class SetCell:
    row: str
    column: str
    before: Cell | None
    after: Cell | None


@dataclass(frozen=True, slots=True)
class InsertRow:
    index: int
    row: str
    cells: Mapping[str, Cell]


@dataclass(frozen=True, slots=True)
class RemoveRow:
    index: int
    row: str
    cells: Mapping[str, Cell]


@dataclass(frozen=True, slots=True)
class InsertColumn:
    index: int
    column: Column
    cells: Mapping[str, Cell]  # By row.
    glossaries: tuple[str, ...] = ()  # The lists chosen for it.


@dataclass(frozen=True, slots=True)
class RemoveColumn:
    index: int
    column: Column
    cells: Mapping[str, Cell]
    glossaries: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class MoveColumn:
    column: str
    before: int
    after: int


@dataclass(frozen=True, slots=True)
class ChangeColumn:
    before: Column
    after: Column


@dataclass(frozen=True, slots=True)
class OrderRows:
    before: tuple[str, ...]
    after: tuple[str, ...]


type ColumnStep = InsertColumn | RemoveColumn | MoveColumn | ChangeColumn
type Step = SetCell | InsertRow | RemoveRow | OrderRows | ColumnStep


@dataclass(frozen=True, slots=True)
class Change:
    steps: tuple[Step, ...]
    focus: Key | None  # The cell to show after undo or redo.


def default_columns() -> list[Column]:
    """Church birth records, following the columns of the earlier test build."""

    def column(label: str, kind: Kind = "text", append: bool = False, dictate: bool = True, width: int = 120) -> Column:
        return Column(new_id(), label, kind, append, dictate, width, wrap=append)

    return [
        column("№", "row_number", dictate=False, width=45),
        column("Пол", "sex", width=50),
        column("№ М", "male_number", dictate=False, width=50),
        column("№ Ж", "female_number", dictate=False, width=50),
        column("Дата", "date", width=100),
        column("Имя", "name"),
        column("Фамилия", "name", width=130),
        column("Имя отца", "name", width=160),
        column("Имя матери", "name", width=160),
        column("Восприемники", append=True, width=300),
        column("Страница", "number", dictate=False, width=80),
        column("Комментарий", dictate=False, width=200),
    ]


def _inverse(step: Step) -> Step:
    match step:
        case SetCell(row, column, before, after):
            return SetCell(row, column, after, before)
        case InsertRow(index, row, cells):
            return RemoveRow(index, row, cells)
        case RemoveRow(index, row, cells):
            return InsertRow(index, row, cells)
        case InsertColumn(index, column, cells, glossaries):
            return RemoveColumn(index, column, cells, glossaries)
        case RemoveColumn(index, column, cells, glossaries):
            return InsertColumn(index, column, cells, glossaries)
        case MoveColumn(column, before, after):
            return MoveColumn(column, after, before)
        case ChangeColumn(before, after):
            return ChangeColumn(after, before)
        case OrderRows(before, after):
            return OrderRows(after, before)


def check_columns(columns: Sequence[Column]) -> None:
    """Raises with the reason if a table could not work with these columns."""
    labels = [column.label.strip().casefold() for column in columns]
    if not all(labels):
        raise ValueError(tr("A column needs a name."))
    if len(set(labels)) < len(labels):
        raise ValueError(tr("Another column already has this name."))
    single = [column.kind for column in columns if column.kind == "sex" or column.counter]
    if len(set(single)) < len(single):
        raise ValueError(tr("A table can have only one sex column and one counter of each kind."))
    if not any(column.dictate and not column.counter for column in columns):
        raise ValueError(tr("At least one column must be filled by dictation."))


type SortKey = tuple[int, tuple[int, ...], str]


def _sort_key(text: str, kind: Kind) -> SortKey:
    """Dates by year, month and day; numbers by value; everything else by letters."""
    plain = text.strip().casefold().replace("ё", "е")
    if kind == "date" and (parts := re.fullmatch(r"(?:(?:(\d{1,2})\.)?(\d{1,2})\.)?(\d{4})", plain)):
        day, month, year = (int(part or 0) for part in parts.groups())
        return 0, (year, month, day), plain
    if kind == "number" and (digits := re.match(r"\d+", plain)):
        return 0, (int(digits[0]),), plain
    return 1, (), plain


class Table:
    """One open table. A change is saved first, so memory never holds something the file does not."""

    def __init__(
        self,
        id: str,
        name: str,
        columns: Sequence[Column],
        rows: Iterable[Row],
        save: Callable[[str, Sequence[Step]], None],
    ) -> None:
        self.id = id
        self.name = name
        self.columns = tuple(columns)
        self.rows = list(rows)
        self.changed: Callable[[Sequence[Step]], None] = lambda steps: None
        self._save = save
        self._undo: list[Change] = []
        self._redo: list[Change] = []
        self._columns = {column.id: column for column in self.columns}
        self._removed: dict[str, int] = {}  # Where removed columns were.
        self._indexes: dict[str, int] = {}
        self._counters: dict[Key, int] = {}
        self.clock = 0  # Grows with every change; a cell keeps the time of its last edit.
        self._refresh()

    # Reading

    def column(self, id: str) -> Column:
        return self._columns[id]

    def row_index(self, id: str) -> int | None:
        return self._indexes.get(id)

    def has_column(self, id: str) -> bool:
        return id in self._columns

    def beside(self, column: str) -> str:
        """The next column to dictate into after a removed one."""
        fields = [c.id for c in self.columns[self._removed.get(column, 0) :] if c.dictate and not c.counter]
        return fields[0] if fields else next(c.id for c in self.columns if c.dictate and not c.counter)

    def filled(self, column: str) -> int:
        return sum(column in row.cells for row in self.rows)

    def cell(self, key: Key) -> Cell | None:
        index = self._indexes.get(key[0])
        return None if index is None else self.rows[index].cells.get(key[1])

    def revision(self, key: Key) -> int | None:
        """The clock at the last edit of the cell, 0 if never edited. None if its row or column is gone."""
        index = self._indexes.get(key[0])
        return None if index is None or key[1] not in self._columns else self.rows[index].revisions.get(key[1], 0)

    def text(self, key: Key) -> str:
        if self._columns[key[1]].counter:
            number = self._counters.get(key)
            return "" if number is None else str(number)
        cell = self.cell(key)
        return cell.text if cell else ""

    def marked(self) -> list[Key]:
        """Uncertain cells in reading order."""
        return [
            (row.id, column.id)
            for row in self.rows
            for column in self.columns
            if (cell := row.cells.get(column.id)) and cell.marked
        ]

    def used_rows(self) -> int:
        return sum(bool(row.cells) for row in self.rows)

    def next_field(self, key: Key, backwards: bool = False) -> Key | None:
        """The next cell for dictation, or None past the end of the table."""
        index = self._indexes[key[0]]
        fields = [column.id for column in self.columns if column.dictate]
        order = [column.id for column in self.columns]
        here = order.index(key[1])
        if backwards:
            before = [id for id in fields if order.index(id) < here]
            if before:
                return key[0], before[-1]
            return (self.rows[index - 1].id, fields[-1]) if index and fields else None
        after = [id for id in fields if order.index(id) > here]
        if after:
            return key[0], after[0]
        return (self.rows[index + 1].id, fields[0]) if index + 1 < len(self.rows) and fields else None

    # Changing

    def set_cell(self, key: Key, cell: Cell | None) -> None:
        self.set_cells({key: cell})

    def set_cells(self, cells: Mapping[Key, Cell | None], add_row: bool = False) -> None:
        steps: list[Step] = []
        for key, after in cells.items():
            if self._columns[key[1]].counter or key[0] not in self._indexes:
                raise ValueError(tr("This cell cannot be edited"))
            if after is not None and not after.text:
                after = None
            before = self.cell(key)
            if before != after:
                steps.append(SetCell(*key, before, after))
        if add_row:
            steps.append(InsertRow(len(self.rows), new_id(), {}))
        self._do(steps, next(iter(cells), None))

    def choose(self, key: Key, number: int) -> bool:
        """Use one of the engine's alternatives and remove the mark."""
        cell = self.cell(key)
        if cell is None or not 0 <= number < len(cell.alternatives):
            return False
        self.set_cell(key, replace(cell, text=cell.alternatives[number], marked=False))
        return True

    def confirm(self, key: Key) -> None:
        if cell := self.cell(key):
            self.set_cell(key, replace(cell, marked=False))

    def insert_rows(self, index: int, count: int = 1) -> None:
        if not 0 <= index <= len(self.rows):
            raise IndexError(index)
        self._do([InsertRow(index + i, new_id(), {}) for i in range(count)], None)

    def remove_rows(self, ids: Iterable[str]) -> None:
        indexes = sorted((self._indexes[id] for id in set(ids)), reverse=True)
        steps: list[Step] = [RemoveRow(index, self.rows[index].id, dict(self.rows[index].cells)) for index in indexes]
        if len(indexes) == len(self.rows):  # A table always keeps a row to dictate into.
            steps.append(InsertRow(0, new_id(), {}))
        self._do(steps, None)

    def insert_columns(self, index: int, *new: Column) -> None:
        check_columns([*self.columns[:index], *new, *self.columns[index:]])
        self._do([InsertColumn(index + i, column, {}) for i, column in enumerate(new)], None)

    def remove_column(self, id: str, glossaries: Iterable[str] = ()) -> None:
        """The glossary lists are kept only so that undo can restore them."""
        check_columns([column for column in self.columns if column.id != id])
        cells = {row.id: row.cells[id] for row in self.rows if id in row.cells}
        self._do([RemoveColumn(self._position(id), self._columns[id], cells, tuple(glossaries))], None)

    def move_column(self, id: str, index: int) -> None:
        before = self._position(id)
        if before != index and 0 <= index < len(self.columns):
            self._do([MoveColumn(id, before, index)], None)

    def change_column(self, column: Column) -> None:
        before = self._columns[column.id]
        check_columns([column if other.id == column.id else other for other in self.columns])
        if column.counter and not before.counter and self.filled(column.id):
            raise ValueError(tr("This column has values, which a counter would hide."))
        if before == column:
            return
        steps: list[Step] = [ChangeColumn(before, column)]
        if before.counter and not column.counter:  # Its numbers stay, as values that can be edited.
            numbers = ((row.id, self.text((row.id, column.id))) for row in self.rows)
            steps += [SetCell(row, column.id, None, Cell(text)) for row, text in numbers if text]
        self._do(steps, None)

    def sort(self, column: str, descending: bool = False) -> None:
        """Whole records move. Rows without a value in this column stay last, in their order."""
        kind = self._columns[column].kind
        groups: dict[SortKey, list[Row]] = {}
        for row in self.rows:
            if column in row.cells:
                groups.setdefault(_sort_key(row.cells[column].text, kind), []).append(row)
        filled = [row for value in sorted(groups, reverse=descending) for row in groups[value]]
        rest = [row for row in self.rows if column not in row.cells]
        before, after = tuple(row.id for row in self.rows), tuple(row.id for row in (*filled, *rest))
        if before != after:
            self._do([OrderRows(before, after)], None)

    def set_width(self, id: str, width: int) -> None:
        """Not a change to undo. The owner saves it."""
        self._replace(replace(self._columns[id], width=width))

    def _position(self, id: str) -> int:
        return next(index for index, column in enumerate(self.columns) if column.id == id)

    def _replace(self, column: Column) -> None:
        self.columns = tuple(column if other.id == column.id else other for other in self.columns)
        self._columns[column.id] = column

    def undo(self) -> Change | None:
        return self._move(self._undo, self._redo, backwards=True)

    def redo(self) -> Change | None:
        return self._move(self._redo, self._undo, backwards=False)

    @property
    def can_undo(self) -> bool:
        return bool(self._undo)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo)

    def _do(self, steps: Sequence[Step], focus: Key | None) -> None:
        if not steps:
            return
        self._apply(steps)
        self._undo.append(Change(tuple(steps), focus))
        del self._undo[:-UNDO_LIMIT]
        self._redo.clear()

    def _move(self, source: list[Change], target: list[Change], backwards: bool) -> Change | None:
        if not source:
            return None
        change = source[-1]
        steps = [_inverse(step) for step in reversed(change.steps)] if backwards else change.steps
        self._apply(steps)  # May fail to save. The change then stays where it was.
        target.append(source.pop())
        return change

    def _apply(self, steps: Sequence[Step]) -> None:
        self._save(self.id, steps)
        self.clock += 1
        for step in steps:
            match step:
                case SetCell(row, column, _, after):
                    target = self.rows[self._indexes[row]]
                    if after is None:
                        target.cells.pop(column, None)
                    else:
                        target.cells[column] = after
                    target.revisions[column] = self.clock
                case InsertRow(index, row, cells):
                    self.rows.insert(index, Row(row, dict(cells)))
                case RemoveRow(index, _, _):
                    del self.rows[index]
                case InsertColumn(index, column, cells):
                    self.columns = (*self.columns[:index], column, *self.columns[index:])
                    for row, cell in cells.items():
                        self.rows[self._indexes[row]].cells[column.id] = cell
                case RemoveColumn(index, column, cells):
                    self.columns = (*self.columns[:index], *self.columns[index + 1 :])
                    self._removed[column.id] = index
                    for row in cells:
                        del self.rows[self._indexes[row]].cells[column.id]
                case MoveColumn(id, before, after):
                    columns = [*self.columns[:before], *self.columns[before + 1 :]]
                    columns.insert(after, self._columns[id])
                    self.columns = tuple(columns)
                case ChangeColumn(_, after):
                    self._replace(replace(after, width=self._columns[after.id].width))
                case OrderRows(_, after):
                    rows = {row.id: row for row in self.rows}
                    self.rows = [rows[id] for id in after]
        self._columns = {column.id: column for column in self.columns}
        self._refresh()
        self.changed(steps)

    def _refresh(self) -> None:
        """Counters use only the row order and the sex column, never names."""
        self._indexes = {row.id: index for index, row in enumerate(self.rows)}
        columns = {column.kind: column.id for column in self.columns}
        before = {column.kind: column.start - 1 for column in self.columns}
        sex, men, women = columns.get("sex"), before.get("male_number", 0), before.get("female_number", 0)
        self._counters = {}
        for index, row in enumerate(self.rows, 1):
            if not row.cells:
                continue
            if id := columns.get("row_number"):
                self._counters[row.id, id] = before["row_number"] + index
            cell = row.cells.get(sex) if sex else None
            value = cell.text.strip(" .").casefold() if cell else ""
            if value in MALE:
                men += 1
                if id := columns.get("male_number"):
                    self._counters[row.id, id] = men
            elif value in FEMALE:
                women += 1
                if id := columns.get("female_number"):
                    self._counters[row.id, id] = women
