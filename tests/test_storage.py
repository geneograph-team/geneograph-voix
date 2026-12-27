import csv
import json
import sqlite3
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import pytest

from voix.storage import Storage, StorageError, export_csv, formula_like_cells, read_test_build_glossaries
from voix.tables import Cell, Column, Table, default_columns


def open_new(folder: Path) -> tuple[Storage, Table]:
    storage = Storage(folder / "voix.db")
    return storage, storage.open_table(storage.create_table("Births", default_columns(), rows=5))


def by_label(table: Table, label: str) -> str:
    return next(column.id for column in table.columns if column.label == label)


def test_exact_text_and_row_order_survive_a_restart(tmp_path: Path) -> None:
    storage, table = open_new(tmp_path)
    name = by_label(table, "Имя")
    texts = ["007", "  Ѳеодоръ ", "Семён\u0301", "a\nb", "'=1"]
    for row, text in zip(list(table.rows), texts, strict=True):
        table.set_cell((row.id, name), Cell(text, True, (text, "другое")))
    table.insert_rows(1, 2)
    table.remove_rows([table.rows[3].id])
    table.undo()
    table.remove_rows([table.rows[0].id])
    expected = [(row.id, row.cells) for row in table.rows]
    storage.close()

    storage = Storage(tmp_path / "voix.db")
    again = storage.open_table(table.id)
    assert [(row.id, row.cells) for row in again.rows] == expected
    assert again.columns == table.columns and not again.can_undo
    storage.close()


def test_a_saved_change_survives_a_killed_process(tmp_path: Path) -> None:
    code = """
import os, sys
from pathlib import Path
from voix.storage import Storage
from voix.tables import Cell, default_columns
storage = Storage(Path(sys.argv[1]))
table = storage.open_table(storage.create_table("Births", default_columns(), rows=2))
table.set_cell((table.rows[0].id, table.columns[5].id), Cell("Анна"))
os._exit(1)
"""
    subprocess.run([sys.executable, "-c", code, str(tmp_path / "voix.db")], check=False)
    storage = Storage(tmp_path / "voix.db")
    table = storage.open_table(storage.tables()[0][0])
    assert table.text((table.rows[0].id, table.columns[5].id)) == "Анна"
    storage.close()


def test_a_full_disk_is_reported_and_changes_nothing(tmp_path: Path) -> None:
    storage, table = open_new(tmp_path)
    key = (table.rows[0].id, by_label(table, "Имя"))
    db = storage._db  # pyright: ignore[reportPrivateUsage]
    db.execute(f"PRAGMA max_page_count = {db.execute('PRAGMA page_count').fetchone()[0]}")
    with pytest.raises(StorageError, match="could not be saved"):
        table.set_cell(key, Cell("x" * 100_000))
    assert table.cell(key) is None and not table.can_undo
    db.execute("PRAGMA max_page_count = 1000000")
    table.set_cell(key, Cell("Анна"))
    storage.close()


def test_backups_are_made_at_start_and_limited(tmp_path: Path) -> None:
    storage, table = open_new(tmp_path)
    table.set_cell((table.rows[0].id, by_label(table, "Имя")), Cell("Анна"))
    storage.close()
    for _ in range(12):
        time.sleep(0.03)  # Copies are named by time, and the Windows clock moves in steps.
        Storage(tmp_path / "voix.db").close()
    copies = list((tmp_path / "backups").iterdir())
    assert len(copies) == 10
    copy = sqlite3.connect(copies[0])
    assert copy.execute("SELECT text FROM cells").fetchall() == [("Анна",)]
    copy.close()


@pytest.mark.parametrize("newer", [True, False])
def test_unreadable_files_are_refused_and_left_alone(tmp_path: Path, newer: bool) -> None:
    path = tmp_path / "voix.db"
    if newer:
        Storage(path).close()
        db = sqlite3.connect(path)
        db.execute("PRAGMA user_version = 99")
        db.close()
    else:
        path.write_bytes(b"not a database" * 100)
    before = path.read_bytes()
    with pytest.raises(StorageError):
        Storage(path)
    assert path.read_bytes() == before


def test_csv_export(tmp_path: Path) -> None:
    storage, table = open_new(tmp_path)
    name, sex = by_label(table, "Имя"), by_label(table, "Пол")
    table.set_cell((table.rows[0].id, name), Cell('Анна; "Нюра"'))
    table.set_cell((table.rows[2].id, name), Cell("=1+1"))
    table.set_cell((table.rows[2].id, sex), Cell("Ж"))
    assert formula_like_cells(table) == 1
    for protect, expected in ((False, "=1+1"), (True, "'=1+1")):
        export_csv(table, tmp_path / "out.csv", protect)
        with open(tmp_path / "out.csv", encoding="utf-8-sig", newline="") as file:
            header, *rows = csv.DictReader(file, delimiter=";").fieldnames or [], *csv.reader(file, delimiter=";")
        assert header[0] == "№" and [row[header.index("Имя")] for row in rows] == ['Анна; "Нюра"', expected]
        assert rows[1][header.index("№")] == "3" and rows[1][header.index("№ Ж")] == "1"
    storage.close()


def test_glossaries(tmp_path: Path) -> None:
    file = tmp_path / "glossaries.json"
    file.write_text(json.dumps({"lists": {"a": {"name": "Имена", "terms": ["Анна", " Марфа ", ""]}}}), "utf-8")
    before = file.read_bytes()
    storage, table = open_new(tmp_path)
    storage.add_glossaries(read_test_build_glossaries(file))
    storage.add_glossaries([("Имена", ["Анна", "Лука"])])
    (glossary,) = storage.glossaries()
    assert glossary.terms == ("Анна", "Лука", "Марфа") and file.read_bytes() == before

    column = by_label(table, "Имя")
    storage.use_glossary(column, glossary.id, True)
    second = storage.open_table(storage.create_table("Second", default_columns()))
    storage.copy_glossary_choices(table.id, second.id)
    assert storage.column_glossaries(by_label(second, "Имя")) == {glossary.id}
    assert storage.column_glossaries(by_label(second, "Фамилия")) == set()

    file.write_text('{"lists": {"a": {"name": "x"}}}', "utf-8")
    with pytest.raises(StorageError):
        read_test_build_glossaries(file)
    assert storage.glossaries() == [glossary]
    storage.close()


def test_every_column_change_and_its_undo_is_saved(tmp_path: Path) -> None:
    storage, table = open_new(tmp_path)
    storage.add_glossaries([("Имена", ["Анна"])])
    (names,) = storage.glossaries()
    name, note = by_label(table, "Имя"), by_label(table, "Комментарий")
    storage.use_glossary(name, names.id, True)
    for row, text in zip(table.rows, ("Анна", "007"), strict=False):
        table.set_cell((row.id, name), Cell(text, True, (text, "другое")))
    table.set_cell((table.rows[0].id, note), Cell("лист порван"))

    def state(table: Table) -> object:
        lists = [storage.column_glossaries(column.id) for column in table.columns]
        return table.columns, [(row.id, row.cells) for row in table.rows], lists

    def same_after_reopening() -> None:
        assert state(storage.open_table(table.id)) == state(table)

    changes: list[Callable[[], None]] = [
        lambda: table.insert_column(3, Column("new", "Возраст", "number")),
        lambda: table.set_cell((table.rows[1].id, "new"), Cell("45")),
        lambda: table.move_column(name, 0),
        lambda: table.move_column(name, len(table.columns) - 1),
        lambda: table.move_column(note, 4),
        lambda: table.change_column(replace(table.column(name), label="Имя младенца", kind="text", append=True)),
        lambda: table.remove_column(name, storage.column_glossaries(name)),
        lambda: table.remove_column("new"),
        lambda: table.remove_column(by_label(table, "№")),
    ]
    seen = [state(table)]
    for change in changes:
        change()
        same_after_reopening()
        seen.append(state(table))
    for expected in reversed(seen[:-1]):
        table.undo()
        assert state(table) == expected
        same_after_reopening()
    for expected in seen[1:]:
        table.redo()
        assert state(table) == expected
        same_after_reopening()

    db = storage._db  # pyright: ignore[reportPrivateUsage]
    before = state(table)
    db.execute("CREATE TEMP TRIGGER stop BEFORE UPDATE ON columns BEGIN SELECT RAISE(ABORT, 'broken'); END")
    with pytest.raises(StorageError):
        table.move_column(note, 0)
    with pytest.raises(StorageError):
        table.remove_column(note)
    assert state(table) == before
    db.execute("DROP TRIGGER stop")
    same_after_reopening()
    storage.close()
