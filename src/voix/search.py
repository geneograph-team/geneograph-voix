"""Finding text in the cells of a table and replacing it."""

import re
from dataclasses import dataclass

from voix.numbers import add_year
from voix.tables import Cell, Key, Table


@dataclass(frozen=True, slots=True)
class Search:
    text: str
    column: str = ""  # Only this one, or all of them if empty.
    case: bool = False  # Capital and small letters differ.
    words: bool = False  # Not a part of a longer word.

    def _pattern(self) -> re.Pattern[str]:
        exact = re.escape(self.text)
        return re.compile(rf"(?<!\w){exact}(?!\w)" if self.words else exact, 0 if self.case else re.IGNORECASE)

    def find(self, table: Table) -> list[Key]:
        """The cells with this text, in reading order. Counters hold no text of their own."""
        if not self.text:
            return []
        pattern = self._pattern()
        columns = [c.id for c in table.columns if not c.counter and self.column in ("", c.id)]
        return [
            (row.id, column)
            for row in table.rows
            for column in columns
            if (cell := row.cells.get(column)) and pattern.search(cell.text)
        ]

    def replace(self, table: Table, keys: list[Key], new: str) -> int:
        """One change to undo. Returns how many cells it changed."""
        pattern = self._pattern()
        changed: dict[Key, Cell | None] = {}
        for key in keys:
            if (cell := table.cell(key)) is None:
                continue
            column = table.column(key[1])
            text = pattern.sub(lambda _: new, cell.text)
            if column.kind == "date":
                text = add_year(text, column.year)
            if text != cell.text:  # A doubtful value stays marked, because its other words are still doubtful.
                guesses = tuple(dict.fromkeys((text, *cell.alternatives)))[:3] if cell.marked and text else ()
                changed[key] = Cell(text, cell.marked and bool(text), guesses)
        if changed:
            table.set_cells(changed)
        return len(changed)
