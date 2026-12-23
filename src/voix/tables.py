"""Tables in memory: every edit, typed or dictated, goes through the same saved and undoable commands."""

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Literal
from uuid import uuid4

type Kind = Literal["text", "name", "sex", "row_number", "male_number", "female_number"]
type Key = tuple[str, str]  # Row ID and column ID.

COUNTERS = ("row_number", "male_number", "female_number")
MALE = {"м", "муж", "мужской", "мужского", "мужчина"}
FEMALE = {"ж", "жен", "женский", "женского", "женщина"}
UNDO_LIMIT = 1000
APPEND_SEPARATOR = " "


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

    @property
    def counter(self) -> bool:
        return self.kind in COUNTERS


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


type Step = SetCell | InsertRow | RemoveRow


@dataclass(frozen=True, slots=True)
class Change:
    steps: tuple[Step, ...]
    focus: Key | None  # The cell to show after undo or redo.


def default_columns() -> list[Column]:
    """Church birth records, following the columns of the earlier test build."""

    def column(label: str, kind: Kind = "text", append: bool = False, dictate: bool = True, width: int = 120) -> Column:
        return Column(new_id(), label, kind, append, dictate, width)

    return [
        column("№", "row_number", dictate=False, width=45),
        column("Пол", "sex", width=50),
        column("№ М", "male_number", dictate=False, width=50),
        column("№ Ж", "female_number", dictate=False, width=50),
        column("Дата", width=100),
        column("Имя", "name"),
        column("Фамилия", "name", width=130),
        column("Имя отца", "name", width=160),
        column("Имя матери", "name", width=160),
        column("Восприемники", append=True, width=300),
        column("Страница", dictate=False, width=80),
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
        self._indexes: dict[str, int] = {}
        self._counters: dict[Key, int] = {}
        self.clock = 0  # Grows with every change; a cell keeps the time of its last edit.
        self._refresh()

    # Reading

    def column(self, id: str) -> Column:
        return self._columns[id]

    def row_index(self, id: str) -> int | None:
        return self._indexes.get(id)

    def cell(self, key: Key) -> Cell | None:
        index = self._indexes.get(key[0])
        return None if index is None else self.rows[index].cells.get(key[1])

    def revision(self, key: Key) -> int | None:
        """The clock at the last edit of the cell, 0 if never edited. None if its row is gone."""
        index = self._indexes.get(key[0])
        return None if index is None else self.rows[index].revisions.get(key[1], 0)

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
                raise ValueError("This cell cannot be edited")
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
        self._refresh()
        self.changed(steps)

    def _refresh(self) -> None:
        """Counters use only the row order and the sex column, never names."""
        self._indexes = {row.id: index for index, row in enumerate(self.rows)}
        columns = {column.kind: column.id for column in self.columns}
        sex, men, women = columns.get("sex"), 0, 0
        self._counters = {}
        for index, row in enumerate(self.rows, 1):
            if not row.cells:
                continue
            if id := columns.get("row_number"):
                self._counters[row.id, id] = index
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
