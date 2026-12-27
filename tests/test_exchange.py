import csv
from dataclasses import replace
from datetime import date, datetime
from pathlib import Path
from typing import Any
from zipfile import ZipFile

import pytest
from openpyxl import Workbook, load_workbook

from voix.exchange import Rows, arrange, formula_like_cells, read, write_csv, write_excel
from voix.storage import StorageError
from voix.tables import Cell, Column, Row, Table, default_columns

COLUMNS = default_columns()
VALUES = [
    {"Пол": "Ж", "Дата": "05.03.1847", "Имя": 'Анна; "Нюра"', "Страница": "007", "Комментарий": "a\nb"},
    {},
    {"Пол": "М", "Имя": "=1+1", "Фамилия": "Ѳедоровъ ", "Восприемники": "-", "Дата": "12.03"},
]


def table(columns: list[Column] = COLUMNS) -> Table:
    ids = {column.label: column.id for column in columns}
    rows = [Row(str(i), {ids[label]: Cell(text) for label, text in row.items()}) for i, row in enumerate(VALUES)]
    return Table("t", "Приход: 1847/1", columns, rows, lambda table, steps: None)


def texts(table: Table) -> Rows:
    return [[table.text((row.id, column.id)) for column in table.columns] for row in table.rows if row.cells]


@pytest.mark.parametrize("name", ["out.csv", "out.xlsx"])
def test_a_table_comes_back_exactly(tmp_path: Path, name: str) -> None:
    path = tmp_path / name
    original = table()
    (write_csv if name.endswith("csv") else write_excel)(original, path)
    (rows,) = read(path).values()
    assert rows == [[column.label for column in COLUMNS], *texts(original)]

    imported = arrange(rows, True, COLUMNS)
    kinds = {column.label: column.kind for column in imported.columns}
    assert kinds["Имя"] == "name" and kinds["№ М"] == "male_number"
    assert kinds["№"] == "text"  # The file says 1 and 3, a counter would say 1 and 2.
    again = Table("", "", imported.columns, [Row(str(i), c) for i, c in enumerate(imported.records)], lambda t, s: None)
    assert texts(again) == texts(original)

    (write_csv if name.endswith("csv") else write_excel)(original, path, records=False)
    assert list(read(path).values()) == [rows[:1]]


def test_formulas_stay_text(tmp_path: Path) -> None:
    assert formula_like_cells(table()) == 2
    write_excel(table(), tmp_path / "out.xlsx")
    sheet = load_workbook(tmp_path / "out.xlsx").worksheets[0]
    assert (sheet["F3"].value, sheet["F3"].data_type, sheet["A3"].value) == ("=1+1", "s", 3)
    write_csv(table(), tmp_path / "out.csv", protect_formulas=True)
    with open(tmp_path / "out.csv", encoding="utf-8-sig", newline="") as file:
        assert list(csv.reader(file, delimiter=";"))[2][5] == "'=1+1"


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "utf-16", "cp1251"])
@pytest.mark.parametrize("delimiter", [";", ",", "\t"])
def test_csv_files_of_other_programs(tmp_path: Path, encoding: str, delimiter: str) -> None:
    lines = [["Имя", "Год"], ["Анна", "1847"], ["", ""], ['Лу"ка', "x; y, z"]]
    with open(tmp_path / "in.csv", "w", encoding=encoding, newline="") as file:
        csv.writer(file, delimiter=delimiter).writerows(lines)
    assert read(tmp_path / "in.csv") == {"in": [lines[0], lines[1], lines[3]]}


def test_excel_values_of_other_programs(tmp_path: Path) -> None:
    book = Workbook()
    sheet = book.worksheets[0]
    sheet.title = "Лист"
    for row in (
        ["a", None, "a", None],
        [1847, 1.5, 12.0, True],
        [None] * 4,
        [date(1901, 3, 5), datetime(1950, 1, 2, 3, 4)],
    ):
        sheet.append(row)
    book.create_sheet("Пусто")
    book.save(tmp_path / "in.xlsx")
    sheets = read(tmp_path / "in.xlsx")
    assert sheets == {
        "Лист": [["a", "", "a", ""], ["1847", "1.5", "12", "TRUE"], ["05.03.1901", "02.01.1950 03:04", "", ""]]
    }
    imported = arrange(sheets["Лист"], True, [])
    assert [column.label for column in imported.columns] == ["a", "Column 2", "a 2", "Column 4"]
    assert len(arrange(sheets["Лист"], False, []).records) == 3


def test_unreadable_and_unwritable_files_are_reported(tmp_path: Path) -> None:
    (tmp_path / "bad.xlsx").write_bytes(b"not a workbook")
    (tmp_path / "empty.csv").write_text("")
    (tmp_path / "binary.csv").write_bytes(b"\0\1\2")
    for name in ("bad.xlsx", "empty.csv", "binary.csv", "missing.csv"):
        with pytest.raises(StorageError):
            read(tmp_path / name)
    odd = table([replace(column) for column in COLUMNS])
    odd.set_cell(("0", COLUMNS[5].id), Cell("a\x01b"))
    (tmp_path / "out.xlsx").write_text("mine")
    with pytest.raises(StorageError):
        write_excel(odd, tmp_path / "out.xlsx")
    assert (tmp_path / "out.xlsx").read_text() == "mine" and not list(tmp_path.glob("*.part"))
    with pytest.raises(StorageError):
        write_csv(odd, tmp_path / "missing" / "out.csv")


def test_csv_with_commas_in_the_column_names(tmp_path: Path) -> None:
    file = tmp_path / "a.csv"
    file.write_text("Имя, отчество, фамилия;Дата\nИван;1847\n", "utf-8")
    assert list(read(file).values()) == [[["Имя, отчество, фамилия", "Дата"], ["Иван", "1847"]]]


def test_excel_with_a_wrong_sheet_size(tmp_path: Path) -> None:
    book = Workbook()
    sheet: Any = book.active
    for row in (["Имя", "Дата"], ["Иван", "1847"]):
        sheet.append(row)
    book.save(tmp_path / "good.xlsx")
    with ZipFile(tmp_path / "good.xlsx") as good, ZipFile(tmp_path / "bad.xlsx", "w") as bad:
        for name in good.namelist():
            bad.writestr(name, good.read(name).replace(b'ref="A1:B2"', b'ref="A1"'))
    assert list(read(tmp_path / "bad.xlsx").values()) == [[["Имя", "Дата"], ["Иван", "1847"]]]
