import sqlite3
import subprocess
import sys
from collections.abc import Callable
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from voix.storage import DamagedError, Storage, StorageError, copy_of
from voix.tables import Cell, Column, Table, default_columns
from voix.templates import fresh, ready_made

UNCHANGED = ("columns", "rows", "cells", "terms", "column_glossaries", "settings", "templates")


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
    table = storage.open_table(storage.tables()[0].id)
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


def test_a_damaged_file_is_replaced_by_the_copy_and_kept(tmp_path: Path) -> None:
    storage, table = open_new(tmp_path)
    path = tmp_path / "voix.db"
    key = (table.rows[0].id, by_label(table, "Имя"))
    table.set_cell(key, Cell("Анна"))
    storage.update_copy()
    written = copy_of(path).stat().st_mtime_ns
    storage.update_copy()
    assert copy_of(path).stat().st_mtime_ns == written  # Nothing changed since.
    table.set_cell(key, Cell("Марфа"))
    storage.close()

    whole = path.read_bytes()
    middle = whole[:4096] + b"x" * 4096 + whole[8192:]
    for number, damage in enumerate((b"not a database" * 1000, middle, b"", None), 1):
        if damage is None:
            path.unlink()
        else:
            path.write_bytes(damage)
        copy = copy_of(path).read_bytes()
        with pytest.raises(DamagedError):
            Storage(path)
        assert copy_of(path).read_bytes() == copy  # Never replaced by a damaged one.
        Storage.recover(path)
        storage = Storage(path)
        assert storage.open_table(table.id).text(key) == "Марфа"
        storage.close()
        kept = [file for file in tmp_path.glob("voix-damaged-*") if file.read_bytes() == damage]
        assert damage is None or kept or number > 1  # Several within a second share a name.


def test_glossaries(tmp_path: Path) -> None:
    storage, table = open_new(tmp_path)
    storage.add_glossaries([("имена", ["Марфа"]), ("Фамилии", [])])
    storage.add_glossaries([("имена", ["Анна", "Лука", "Марфа"])])
    names, surnames = storage.glossaries()
    assert names.terms == ("Анна", "Лука", "Марфа") and surnames.terms == ()
    column = by_label(table, "Имя")
    storage.use_glossary(column, names.id, True)
    second = storage.open_table(storage.create_table("Second", default_columns()))
    storage.copy_glossary_choices(table.id, second.id)
    assert storage.column_glossaries(by_label(second, "Имя")) == {names.id}
    assert storage.column_glossaries(by_label(second, "Фамилия")) == set()
    storage.rename_glossary(names.id, "Женские")
    storage.remove_terms(names.id, ["Лука", "Марфа"])
    assert storage.glossaries()[0].name == "Женские" and storage.glossaries()[0].terms == ("Анна",)
    storage.remove_glossary(names.id)
    assert storage.column_glossaries(column) == set() and storage.glossaries() == [surnames]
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
        lambda: table.insert_columns(3, Column("new", "Возраст", "number")),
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


def without_counts(db: sqlite3.Connection) -> list[tuple[Any, ...]]:
    """All cells except the numbers saved from the earlier counters of men and women."""
    return db.execute(
        """SELECT cells.* FROM cells JOIN columns ON id = column_id
        WHERE label NOT IN ('№ М', '№ Ж') ORDER BY row_id, column_id"""
    ).fetchall()


def test_records_of_version_1_are_upgraded_after_a_copy(tmp_path: Path) -> None:
    old = (Path(__file__).parent / "data" / "records-v1.sql").read_text("utf-8")
    db = sqlite3.connect(tmp_path / "voix.db")
    db.executescript(old)
    before = {name: db.execute(f"SELECT * FROM {name}").fetchall() for name in ("rows", "cells", "terms", "settings")}
    db.close()

    storage = Storage(tmp_path / "voix.db")
    first_copy = copy_of(tmp_path / "voix.db").read_bytes()
    with closing(sqlite3.connect(copy_of(tmp_path / "voix.db"))) as copy:
        assert copy.execute("PRAGMA user_version").fetchone() == (1,)
    db = storage._db  # pyright: ignore[reportPrivateUsage]
    counted = without_counts(db)
    assert {name: db.execute(f"SELECT * FROM {name}").fetchall() for name in before if name != "cells"} == {
        name: rows for name, rows in before.items() if name != "cells"
    }
    assert sorted(counted) == sorted(before["cells"])
    assert storage.folders() == []  # The only project is not worth a folder.
    table = storage.open_table(storage.tables()[0].id)
    first, second, third = table.rows
    assert table.cell((first.id, by_label(table, "Имя"))) == Cell("Авдотья", True, ("Авдотья", "Авдотия"))
    assert table.text((second.id, by_label(table, "Дата"))) == "пятое марта"
    assert table.text((third.id, by_label(table, "Комментарий"))) == "  Ѳ 'x'\nещё"
    assert table.column(by_label(table, "Дата")).kind == "date"  # New phrases only, the value stays in words.
    assert len(storage.column_glossaries(by_label(table, "Имя"))) == 1
    assert storage.templates() == [] and storage.tables()[0].records == 3
    storage.close()

    copy_of(tmp_path / "voix.db").write_bytes(first_copy)
    Storage.recover(tmp_path / "voix.db")  # A copy from an older version is upgraded too.
    storage = Storage(tmp_path / "voix.db")
    assert storage.open_table(table.id).rows == table.rows
    storage.save_template("x", table.columns)
    storage.close()


def test_projects_of_version_2_become_folders(tmp_path: Path) -> None:
    old = (Path(__file__).parent / "data" / "records-v2.sql").read_text("utf-8")
    db = sqlite3.connect(tmp_path / "voix.db")
    db.executescript(old)
    before = {name: db.execute(f"SELECT * FROM {name}").fetchall() for name in UNCHANGED}
    new_kinds = {"sex": "text", "male_number": "number", "female_number": "number"}
    before["columns"] = [  # Neither wrapped nor with a year.
        (*column[:4], new_kinds.get(column[4], column[4]), *column[5:], 0, 0) for column in before["columns"]
    ]
    for old_kind, kind in new_kinds.items():
        before["templates"] = [
            (id, name, columns.replace(f'"kind": "{old_kind}"', f'"kind": "{kind}"'))
            for id, name, columns in before["templates"]
        ]
    db.close()

    storage = Storage(tmp_path / "voix.db")
    db = storage._db  # pyright: ignore[reportPrivateUsage]
    found = {name: db.execute(f"SELECT * FROM {name}").fetchall() for name in UNCHANGED}
    found["cells"] = without_counts(db)
    assert {name: sorted(rows) for name, rows in found.items()} == {name: sorted(rows) for name, rows in before.items()}
    folders = {name: id for id, name in storage.folders()}
    tables = {info.name: info for info in storage.tables()}
    assert len(folders) == 2 and tables["Браки"].folder == folders["Приход"] and tables["Браки"].deleted
    assert tables["Крещения"].folder in folders.values() and tables["Крещения"].records == 1
    assert [(list.name, list.terms) for list in storage.glossaries()] == [
        ("Имена", ("Анна",)),
        ("Только здесь", ("Лука",)),
    ]
    assert db.execute("PRAGMA foreign_key_check").fetchall() == []
    storage.close()
    new = sqlite3.connect(tmp_path / "new.db")  # An upgraded file and a new one work alike.
    new.close()
    Storage(tmp_path / "new.db").close()

    def shape(path: Path) -> dict[str, set[str]]:
        with closing(sqlite3.connect(path)) as db:
            names = [name for (name,) in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
            return {name: {row[1] for row in db.execute(f"PRAGMA table_info({name})")} for name in names}

    assert shape(tmp_path / "voix.db") == shape(tmp_path / "new.db")


def test_templates_keep_columns_and_lists_but_no_records(tmp_path: Path) -> None:
    storage, table = open_new(tmp_path)
    storage.add_glossaries([("Имена", ["Анна"])])
    (names,) = storage.glossaries()
    storage.use_glossary(by_label(table, "Имя"), names.id, True)
    table.change_column(replace(table.column(by_label(table, "№")), start=101))
    table.set_cell((table.rows[0].id, by_label(table, "Имя")), Cell("Анна"))
    storage.save_template("Мои", table.columns)
    storage.save_template("мои", table.columns)
    (template,) = storage.templates()

    second = storage.open_table(storage.create_table("Second", fresh(template.columns), lists=template.lists))
    assert [replace(c, id="") for c in second.columns] == [replace(c, id="") for c in table.columns]
    assert not {c.id for c in second.columns} & {c.id for c in table.columns} and second.used_rows() == 0
    assert storage.column_glossaries(by_label(second, "Имя")) == {names.id}
    second.remove_column(by_label(second, "Имя"))
    assert storage.templates()[0].name == "мои" and len(storage.templates()[0].columns) == len(table.columns)
    storage.put_template(replace(storage.templates()[0], name="Другие"))
    assert storage.templates()[0].name == "Другие"
    storage.remove_template(template.id)
    assert storage.templates() == []
    storage.add_ready_made()
    storage.add_ready_made()
    assert len(storage.templates()) == len(ready_made())
    for ready in storage.templates():
        storage.open_table(storage.create_table(ready.name, fresh(ready.columns)))
    storage.close()


def test_folders_and_the_trash(tmp_path: Path) -> None:
    storage, table = open_new(tmp_path)
    key = (table.rows[0].id, by_label(table, "Имя"))
    table.set_cell(key, Cell("Анна"))
    assert storage.folders() == [] and storage.tables()[0].folder is None
    folder = storage.create_folder("Приход")
    storage.move_table(table.id, folder)
    storage.rename_folder(folder, "Село")
    assert storage.folders() == [(folder, "Село")]
    assert [(info.folder, info.records) for info in storage.tables()] == [(folder, 1)]
    with pytest.raises(StorageError):
        storage.destroy_table(table.id)
    storage.remove_folder(folder)
    (info,) = storage.tables()
    assert storage.folders() == [] and info.deleted and info.folder is None
    storage.restore_table(table.id)
    assert storage.open_table(table.id).text(key) == "Анна" and storage.tables()[0].deleted is None
    storage.trash_table(table.id)
    storage.destroy_table(table.id)
    db = storage._db  # pyright: ignore[reportPrivateUsage]
    left = [db.execute(f"SELECT count(*) FROM {name}").fetchone()[0] for name in ("tables", "columns", "rows", "cells")]
    assert left == [0, 0, 0, 0]
    storage.close()


def test_sorting_is_saved_and_undone(tmp_path: Path) -> None:
    storage, table = open_new(tmp_path)
    date, age, name = (by_label(table, label) for label in ("Дата", "Страница", "Имя"))
    values = [("05.03.1847", "10 об.", "Ёлкин"), ("12.1846", "9", "Елагин"), ("1846", "", "анна"), ("", "9", "Яков")]
    for row, texts in zip(table.rows, values, strict=False):
        for column, text in zip((date, age, name), texts, strict=True):
            if text:
                table.set_cell((row.id, column), Cell(text))
    start = [row.id for row in table.rows]

    def order(column: str, descending: bool = False) -> str:
        table.sort(column, descending)
        found = [row.id for row in table.rows]
        assert [row.id for row in storage.open_table(table.id).rows] == found
        table.undo()
        assert [row.id for row in table.rows] == [row.id for row in storage.open_table(table.id).rows] == start
        return "".join(str(start.index(id)) for id in found)

    assert order(date) == "21034" and order(date, True) == "01234"
    assert order(age) == "13024" and order(age, True) == "01324"
    assert order(name) == "21034"
    storage.close()


def test_columns_of_version_3_get_their_types(tmp_path: Path) -> None:
    old = (Path(__file__).parent / "data" / "records-v3.sql").read_text("utf-8")
    db = sqlite3.connect(tmp_path / "voix.db")
    db.executescript(old)
    before = {name: db.execute(f"SELECT * FROM {name}").fetchall() for name in UNCHANGED if name != "columns"}
    db.close()
    storage = Storage(tmp_path / "voix.db")
    db = storage._db  # pyright: ignore[reportPrivateUsage]
    assert {name: db.execute(f"SELECT * FROM {name}").fetchall() for name in before} == before
    table = storage.open_table(storage.tables()[0].id)
    assert {column.label: column.kind for column in table.columns} == {
        "Дата": "date",
        "Имя": "name",
        "Страница": "number",
        "Комментарий": "text",
    }
    assert table.text((table.rows[0].id, by_label(table, "Дата"))) == "пятое марта"
    storage.close()


def test_version_4_gets_wrapping_and_years(tmp_path: Path) -> None:
    old = (Path(__file__).parent / "data" / "records-v4.sql").read_text("utf-8")
    with closing(sqlite3.connect(tmp_path / "voix.db")) as db:
        db.executescript(old)
    storage = Storage(tmp_path / "voix.db")
    table = storage.open_table(storage.tables()[0].id)
    date, note = by_label(table, "Дата"), by_label(table, "Комментарий")
    assert table.text((table.rows[0].id, date)) == "12.03" and not table.column(note).wrap
    template = storage.templates()[0].columns[0]
    assert (template.label, template.wrap, template.year) == ("Имя", False, 0)
    table.change_column(replace(table.column(note), wrap=True))
    table.change_column(replace(table.column(date), year=1847))
    storage.save_template("Книга", table.columns)
    again = storage.open_table(table.id)
    assert again.columns == table.columns and again.column(date).year == 1847 and again.column(note).wrap
    saved = next(template for template in storage.templates() if template.name == "Книга")
    assert [(column.wrap, column.year) for column in saved.columns] == [(False, 0), (True, 0)]
    storage.close()


def test_version_5_keeps_the_numbers_of_men_and_women(tmp_path: Path) -> None:
    with closing(sqlite3.connect(tmp_path / "voix.db")) as db:
        db.executescript((Path(__file__).parent / "data" / "records-v5.sql").read_text("utf-8"))
    storage = Storage(tmp_path / "voix.db")
    tables = {info.name: storage.open_table(info.id) for info in storage.tables()}
    table = tables["Крещения"]

    def shown(label: str) -> list[str]:
        return [table.text((row.id, by_label(table, label))) for row in table.rows]

    assert shown("№") == ["1", "2", "3", "4", "5", ""]
    assert shown("Пол") == ["Ж", "м.", "Мужской", "?", "ж", ""]
    assert shown("№ М") == ["", "1", "2", "", "", ""] and shown("№ Ж") == ["7", "", "", "", "8", ""]
    kinds = ["row_number", "text", "number", "number", "name"]
    assert [column.kind for column in table.columns] == kinds
    assert [column.kind for column in storage.templates()[0].columns] == kinds
    other = tables["Без пола"]
    assert other.text((other.rows[0].id, by_label(other, "№ М"))) == ""
    table.set_cell((table.rows[0].id, by_label(table, "№ Ж")), Cell("9"))
    storage.close()


def test_version_6_keeps_learned_names_and_starts_to_note_what_taught_them(tmp_path: Path) -> None:
    with closing(sqlite3.connect(tmp_path / "voix.db")) as db:
        db.executescript((Path(__file__).parent / "data" / "records-v6.sql").read_text("utf-8"))
    storage = Storage(tmp_path / "voix.db")
    with closing(sqlite3.connect(copy_of(tmp_path / "voix.db"))) as copy:
        assert copy.execute("PRAGMA user_version").fetchone()[0] == 6  # Copied before the upgrade.
    table = storage.open_table(storage.tables()[0].id)
    key = (table.rows[0].id, "c1")
    assert table.cell(key) == Cell("Анна", False, ("Анна", "Ганна")) and table.columns[1].year == 1847
    (learned,) = storage.glossaries()
    assert learned.terms == ("Анна",) and storage.column_glossaries("c1") == {learned.id}
    assert storage.taught(table.id) == set() and storage.setting("learn") == "yes"
    assert storage.learn(learned.name, ["Дарья"], ["Анна"], key) == [(learned.id, "Дарья")]
    assert storage.withdraw(learned.id, "Дарья", key) and storage.glossaries()[0].terms == ("Анна",)
    storage.learn(learned.name, ["Дарья"], [], key)
    storage.remove_terms(learned.id, ["Дарья"])
    storage.add_terms(learned.id, ["Дарья"])
    assert not storage.withdraw(learned.id, "Дарья", key)  # Added by the user, so it stays.
    assert storage.glossaries()[0].terms == ("Анна", "Дарья")
    storage.close()
