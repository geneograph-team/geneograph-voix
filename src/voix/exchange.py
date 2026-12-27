"""Reading and writing CSV and Excel files. Text is kept exactly; nothing is calculated."""

import csv
import io
import os
import re
from collections.abc import Iterator, Sequence
from contextlib import suppress
from dataclasses import dataclass, replace
from datetime import date, datetime, time
from itertools import islice
from pathlib import Path
from typing import Any
from zipfile import BadZipFile

from openpyxl import Workbook, load_workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter
from openpyxl.utils.exceptions import InvalidFileException

from voix.language import tr
from voix.storage import StorageError
from voix.tables import Cell, Column, Row, Table, check_columns, new_id

LARGEST = 100_000  # Rows. More would make the table slow.
type Rows = list[list[str]]


@dataclass(frozen=True, slots=True)
class Imported:
    columns: list[Column]
    records: list[dict[str, Cell]]


# Reading


def read(path: Path) -> dict[str, Rows]:
    """The sheets of a file with their rows. A CSV file has one sheet. Empty rows are left out."""
    try:
        sheets = _read_excel(path) if path.suffix.casefold() in (".xlsx", ".xlsm") else {path.stem: _read_csv(path)}
    except (OSError, ValueError, KeyError, csv.Error, BadZipFile, InvalidFileException) as error:
        raise StorageError(tr("The file could not be read: %s") % error) from error
    sheets = {name: rows for name, rows in sheets.items() if rows}
    if not sheets:
        raise StorageError(tr("The file is empty."))
    if max(map(len, sheets.values())) > LARGEST:
        raise StorageError(tr("The file has more than %d rows.") % LARGEST)
    return sheets


def _read_csv(path: Path) -> Rows:
    data = path.read_bytes()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = data.decode("utf-16")
    else:
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = data.decode("cp1251")  # What Excel writes on a Russian Windows.
    if "\0" in text:
        raise ValueError(tr("this is not a text file"))
    return _tidy(csv.reader(io.StringIO(text, newline=""), delimiter=_delimiter(text)))


def _delimiter(text: str) -> str:
    """The one that splits the first rows into equally many parts, or else the most frequent one."""

    def judge(delimiter: str) -> tuple[bool, int]:
        rows = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter)
        widths = list(islice((len(row) for row in rows if row), 20)) or [1]
        return min(widths) == max(widths) > 1, 0 if min(widths) == max(widths) else widths[0]

    return max(";\t,", key=judge)


def _read_excel(path: Path) -> dict[str, Rows]:
    with open(path, "rb") as file:
        book = load_workbook(file, read_only=True, data_only=True)  # Results of formulas, never the formulas.
        for sheet in book.worksheets:
            sheet.reset_dimensions()  # Some programs write a wrong size, which would cut the sheet.
        return {
            sheet.title: _tidy([_text(value) for value in row] for row in sheet.iter_rows(values_only=True))
            for sheet in book.worksheets
        }


def _text(value: Any) -> str:
    match value:
        case None:
            return ""
        case bool():
            return str(value).upper()
        case float() if value.is_integer():
            return str(int(value))
        case datetime() if value.time() == time():
            return f"{value:%d.%m.}{value.year}"
        case datetime():
            return f"{value:%d.%m.}{value.year} {value:%H:%M}"
        case date():
            return f"{value:%d.%m.}{value.year}"
        case _:
            return str(value)


def _tidy(rows: Any) -> Rows:
    kept = [list(row) for row in rows if any(row)]
    width = max((max(i for i, text in enumerate(row, 1) if text) for row in kept), default=0)
    return [[*row[:width], *[""] * (width - len(row))] for row in kept]


def arrange(rows: Rows, header: bool, known: Sequence[Column]) -> Imported:
    """Columns and records for a new table. Known columns lend their type to columns with the same name."""
    kinds = {column.label.casefold(): column for column in reversed(known)}
    columns: list[Column] = []
    taken: set[str] = set()
    for index in range(len(rows[0])):
        wanted = (rows[0][index].strip() if header else "") or tr("Column %d") % (index + 1)
        label, number = wanted, 2
        while label.casefold() in taken:
            label, number = f"{wanted} {number}", number + 1
        taken.add(label.casefold())
        same = kinds.get(label.casefold())
        columns.append(replace(same, id=new_id(), label=label) if same else Column(new_id(), label))
    data = rows[1:] if header else rows
    columns = _fitting(columns, data)
    records = [
        {column.id: Cell(text) for column, text in zip(columns, row, strict=True) if text and not column.counter}
        for row in data
    ]
    return Imported(columns, records)


def _fitting(columns: list[Column], data: Rows) -> list[Column]:
    """A counter stays one only if it would show exactly the numbers in the file. Otherwise it becomes text."""
    try:
        check_columns(columns)
    except ValueError:
        return [Column(column.id, column.label, width=column.width) for column in columns]
    rows = [
        Row(str(i), {c.id: Cell(text) for c, text in zip(columns, row, strict=True) if text and not c.counter})
        for i, row in enumerate(data)
    ]
    table = Table("", "", columns, rows, lambda table, steps: None)
    return [
        Column(column.id, column.label, width=column.width)
        if column.counter and any(table.text((str(i), column.id)) != row[at] for i, row in enumerate(data))
        else column
        for at, column in enumerate(columns)
    ]


# Writing


def looks_like_formula(text: str) -> bool:
    return text.startswith(("=", "+", "-", "@", "\t", "\r"))


def formula_like_cells(table: Table) -> int:
    return sum(looks_like_formula(cell.text) for row in table.rows for cell in row.cells.values())


def _used(table: Table) -> Iterator[list[str]]:
    yield [column.label for column in table.columns]
    for row in table.rows:
        if row.cells:
            yield [table.text((row.id, column.id)) for column in table.columns]


def write_csv(table: Table, path: Path, protect_formulas: bool = False) -> None:
    """For Excel with Russian settings: semicolons and a UTF-8 mark."""

    def value(text: str) -> str:
        return "'" + text if protect_formulas and looks_like_formula(text) else text

    def save(target: Path) -> None:
        with open(target, "w", encoding="utf-8-sig", newline="") as file:
            csv.writer(file, delimiter=";").writerows([value(text) for text in row] for row in _used(table))

    _replace(path, save)


def write_excel(table: Table, path: Path) -> None:
    """Counters and plain numbers in number columns are numbers. All else is text, so Excel changes nothing."""

    def save(target: Path) -> None:
        book: Any = Workbook(write_only=True)
        sheet = book.create_sheet(re.sub(r"[\[\]:*?/\\']", " ", table.name).strip()[:31] or "VoIx")
        sheet.freeze_panes = "A2"
        for index, column in enumerate(table.columns, 1):
            sheet.column_dimensions[get_column_letter(index)].width = max(5, column.width / 7)
        for number, row in enumerate(_used(table)):
            cells: list[Any] = []
            for column, text in zip(table.columns, row, strict=True):
                plain = column.counter or (column.kind == "number" and re.fullmatch(r"0|[1-9][0-9]{0,14}", text))
                if number and plain and text:
                    cells.append(int(text))
                    continue
                cell: Any = WriteOnlyCell(sheet, text or None)
                if text:
                    cell.data_type = "s"  # Also text that begins like a formula.
                cell.number_format = "@"
                cell.alignment = Alignment(vertical="top", wrap_text=column.append or column.wrap)
                cell.font = Font(bold=number == 0)
                cells.append(cell)
            sheet.append(cells)
        with open(target, "wb") as file:
            book.save(file)

    if any(ILLEGAL_CHARACTERS_RE.search(text) for row in _used(table) for text in row):
        raise StorageError(tr("A value has a character that Excel files cannot hold. Use CSV instead."))
    _replace(path, save)


def _replace(path: Path, save: Any) -> None:
    """A failed export leaves an existing file as it was."""
    unfinished = path.with_name(path.name + ".part")
    try:
        save(unfinished)
        os.replace(unfinished, path)
    except OSError as error:
        raise StorageError(tr("The file could not be written: %s") % error) from error
    finally:
        with suppress(OSError):
            unfinished.unlink(missing_ok=True)
