"""The database file: tables, glossaries, settings, backups, and reading or writing other files."""

import csv
import json
import os
import sqlite3
from collections.abc import Generator, Iterable, Mapping, Sequence
from contextlib import closing, contextmanager, suppress
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, cast

from voix.language import tr
from voix.tables import (
    Cell,
    ChangeColumn,
    Column,
    InsertColumn,
    InsertRow,
    MoveColumn,
    OrderRows,
    RemoveColumn,
    RemoveRow,
    Row,
    SetCell,
    Step,
    Table,
    new_id,
)
from voix.templates import Template

VERSION = 2
BACKUPS = 10
SCHEMA = """
CREATE TABLE projects (id TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE tables (
    id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id), name TEXT NOT NULL, created TEXT NOT NULL,
    deleted TEXT
);
CREATE TABLE columns (
    id TEXT PRIMARY KEY, table_id TEXT NOT NULL REFERENCES tables(id), position INTEGER NOT NULL, label TEXT NOT NULL,
    kind TEXT NOT NULL, append INTEGER NOT NULL, dictate INTEGER NOT NULL, width INTEGER NOT NULL,
    start INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE rows (id TEXT PRIMARY KEY, table_id TEXT NOT NULL REFERENCES tables(id), position INTEGER NOT NULL);
CREATE INDEX rows_by_table ON rows(table_id, position);
CREATE TABLE cells (
    row_id TEXT NOT NULL REFERENCES rows(id) ON DELETE CASCADE, column_id TEXT NOT NULL REFERENCES columns(id),
    text TEXT NOT NULL, marked INTEGER NOT NULL, alternatives TEXT NOT NULL, PRIMARY KEY (row_id, column_id)
) WITHOUT ROWID;
CREATE TABLE glossaries (id TEXT PRIMARY KEY, project_id TEXT REFERENCES projects(id), name TEXT NOT NULL);
CREATE TABLE terms (
    glossary_id TEXT NOT NULL REFERENCES glossaries(id) ON DELETE CASCADE, term TEXT NOT NULL,
    PRIMARY KEY (glossary_id, term)
) WITHOUT ROWID;
CREATE TABLE column_glossaries (
    column_id TEXT NOT NULL REFERENCES columns(id) ON DELETE CASCADE,
    glossary_id TEXT NOT NULL REFERENCES glossaries(id) ON DELETE CASCADE, PRIMARY KEY (column_id, glossary_id)
) WITHOUT ROWID;
CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE templates (id TEXT PRIMARY KEY, name TEXT NOT NULL, columns TEXT NOT NULL);
"""
UPGRADES = {  # By the version they start from.
    1: """
ALTER TABLE tables ADD COLUMN deleted TEXT;
ALTER TABLE columns ADD COLUMN start INTEGER NOT NULL DEFAULT 1;
CREATE TABLE templates (id TEXT PRIMARY KEY, name TEXT NOT NULL, columns TEXT NOT NULL);
""",
}


class StorageError(Exception):
    """Something could not be read or saved. The message is meant for the user."""


@dataclass(frozen=True, slots=True)
class Glossary:
    id: str
    name: str
    terms: tuple[str, ...]
    project: str | None = None  # None: for all projects.


@dataclass(frozen=True, slots=True)
class TableInfo:
    id: str
    name: str
    project: str
    created: str
    deleted: str | None
    records: int


class Storage:
    """Owns the only connection. Use it from the thread that created it."""

    def __init__(self, path: Path) -> None:
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        existing = path.exists() and path.stat().st_size > 0
        self._db = sqlite3.connect(path, isolation_level=None)
        try:
            version = cast(int, self._db.execute("PRAGMA user_version").fetchone()[0])
            if version > VERSION:
                raise StorageError(tr("These records were saved by a newer version of VoIx. Update VoIx to open them."))
            if existing:
                if self._db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                    raise StorageError(tr("The records file is damaged. Backups are in %s.") % self.backups)
                self._back_up()
            self._db.execute("PRAGMA journal_mode = WAL")
            self._db.execute("PRAGMA synchronous = FULL")
            self._db.execute("PRAGMA foreign_keys = ON")
            self._upgrade()
        except sqlite3.DatabaseError as error:
            self._db.close()
            raise StorageError(
                tr("The records file could not be opened (%s). Backups are in %s.") % (error, self.backups)
            ) from error
        except BaseException:
            self._db.close()
            raise

    def _upgrade(self) -> None:
        version = cast(int, self._db.execute("PRAGMA user_version").fetchone()[0])
        if version == VERSION:
            return
        with self._transaction():
            for step in [SCHEMA] if version == 0 else [UPGRADES[old] for old in range(version, VERSION)]:
                for statement in step.split(";"):
                    self._db.execute(statement)
            if version == 0:
                self._db.execute("INSERT INTO projects VALUES (?, ?)", (new_id(), tr("My records")))
            self._db.execute(f"PRAGMA user_version = {VERSION}")

    def close(self) -> None:
        self._db.close()

    @property
    def backups(self) -> Path:
        return self.path.parent / "backups"

    def back_up(self, target: Path) -> None:
        """Write everything to one file. An existing file is replaced only by a complete one."""
        unfinished = target.with_name(target.name + ".part")
        try:
            with closing(sqlite3.connect(unfinished)) as copy:
                self._db.backup(copy)
            unfinished.replace(target)
        except (OSError, sqlite3.Error) as error:
            raise StorageError(tr("The backup could not be written: %s") % error) from error
        finally:
            with suppress(OSError):
                unfinished.unlink(missing_ok=True)

    def automatic_backups(self) -> list[Path]:
        """Newest first."""
        return sorted(self.backups.glob(f"{self.path.stem}-*.db"), reverse=True)

    def restore(self, source: Path) -> None:
        """Replace all records with those of a backup, after backing up the current ones."""
        try:
            with closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)) as backup:
                version = backup.execute("PRAGMA user_version").fetchone()[0]
                sound = backup.execute("PRAGMA quick_check").fetchone()[0] == "ok"
                if not sound or not backup.execute("SELECT 1 FROM sqlite_master WHERE name = 'cells'").fetchone():
                    raise StorageError(tr("This file is not a readable VoIx backup."))
                if version > VERSION:
                    raise StorageError(tr("This backup was made by a newer version of VoIx. Update VoIx to open it."))
                self._back_up(keep=source)
                backup.backup(self._db)
        except sqlite3.Error as error:
            raise StorageError(tr("This file is not a readable VoIx backup.")) from error
        self._upgrade()

    def _back_up(self, keep: Path | None = None) -> None:
        self.backups.mkdir(exist_ok=True)
        self.back_up(self.backups / f"{self.path.stem}-{datetime.now():%Y%m%d-%H%M%S-%f}.db")
        for old in sorted(self.backups.glob(f"{self.path.stem}-*.db"))[:-BACKUPS]:
            if old != keep:
                old.unlink()

    @contextmanager
    def _transaction(self) -> Generator[None]:
        try:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                yield
                self._db.execute("COMMIT")
            except BaseException:
                if self._db.in_transaction:
                    self._db.execute("ROLLBACK")
                raise
        except sqlite3.Error as error:
            raise StorageError(tr("The change could not be saved: %s") % error) from error

    # Tables

    def projects(self) -> list[tuple[str, str]]:
        """IDs and names, oldest first."""
        return self._db.execute("SELECT id, name FROM projects ORDER BY rowid").fetchall()

    def create_project(self, name: str) -> str:
        id = new_id()
        with self._transaction():
            self._db.execute("INSERT INTO projects VALUES (?, ?)", (id, name))
        return id

    def rename_project(self, id: str, name: str) -> None:
        with self._transaction():
            self._db.execute("UPDATE projects SET name = ? WHERE id = ?", (name, id))

    def remove_project(self, id: str) -> None:
        """Only an empty one. Its own glossary lists become available to all projects."""
        if self._db.execute("SELECT 1 FROM tables WHERE project_id = ?", (id,)).fetchone():
            raise StorageError(tr("This project still has tables, perhaps in the trash. Move or delete them first."))
        if len(self.projects()) == 1:
            raise StorageError(tr("The last project cannot be removed."))
        with self._transaction():
            self._db.execute("UPDATE glossaries SET project_id = NULL WHERE project_id = ?", (id,))
            self._db.execute("DELETE FROM projects WHERE id = ?", (id,))

    def tables(self) -> list[TableInfo]:
        """Newest first, also those in the trash."""
        found = self._db.execute(
            """SELECT id, name, project_id, created, deleted, (
                SELECT count(DISTINCT row_id) FROM cells JOIN rows ON rows.id = row_id WHERE table_id = tables.id
            ) FROM tables ORDER BY created DESC, rowid DESC"""
        )
        return [TableInfo(*row) for row in found]

    def move_table(self, id: str, project: str) -> None:
        with self._transaction():
            self._db.execute("UPDATE tables SET project_id = ? WHERE id = ?", (project, id))

    def trash_table(self, id: str) -> None:
        with self._transaction():
            now = datetime.now().isoformat(timespec="seconds")
            self._db.execute("UPDATE tables SET deleted = ? WHERE id = ?", (now, id))

    def restore_table(self, id: str) -> None:
        with self._transaction():
            self._db.execute("UPDATE tables SET deleted = NULL WHERE id = ?", (id,))

    def destroy_table(self, id: str) -> None:
        """For good. Only from the trash."""
        with self._transaction():
            if not self._db.execute("SELECT 1 FROM tables WHERE id = ? AND deleted IS NOT NULL", (id,)).fetchone():
                raise StorageError(tr("Only a table in the trash can be deleted for good."))
            self._db.execute("DELETE FROM rows WHERE table_id = ?", (id,))
            self._db.execute("DELETE FROM columns WHERE table_id = ?", (id,))
            self._db.execute("DELETE FROM tables WHERE id = ?", (id,))

    def create_table(
        self,
        name: str,
        columns: Sequence[Column],
        rows: int = 30,
        project: str | None = None,
        records: Sequence[Mapping[str, Cell]] = (),
        lists: Sequence[Sequence[str]] = (),
    ) -> str:
        """Records are given by column ID, the glossary lists in the order of the columns."""
        table = new_id()
        with self._transaction():
            project = project or self.projects()[0][0]
            created = datetime.now().isoformat(timespec="seconds")
            self._db.execute("INSERT INTO tables VALUES (?, ?, ?, ?, NULL)", (table, project, name, created))
            for index, column in enumerate(columns):
                self._put_column(table, index, column)
            for column, ids in zip(columns, lists, strict=False):
                self._use_lists(column.id, ids)
            new = [(new_id(), table, i) for i in range(max(rows, len(records)))]
            self._db.executemany("INSERT INTO rows VALUES (?, ?, ?)", new)
            for (row, _, _), cells in zip(new, records, strict=False):
                self._put(row, cells)
        return table

    def open_table(self, id: str) -> Table:
        found = self._db.execute("SELECT name FROM tables WHERE id = ?", (id,)).fetchone()
        if found is None:
            raise StorageError(tr("This table no longer exists."))
        columns = [
            Column(id, label, kind, bool(append), bool(dictate), width, start)
            for id, label, kind, append, dictate, width, start in self._db.execute(
                """SELECT id, label, kind, append, dictate, width, start FROM columns
                WHERE table_id = ? ORDER BY position""",
                (id,),
            )
        ]
        rows = {
            row: Row(row)
            for (row,) in self._db.execute("SELECT id FROM rows WHERE table_id = ? ORDER BY position", (id,))
        }
        for row, column, text, marked, alternatives in self._db.execute(
            """SELECT row_id, column_id, text, marked, alternatives FROM cells
            JOIN rows ON id = row_id WHERE table_id = ?""",
            (id,),
        ):
            rows[row].cells[column] = Cell(text, bool(marked), tuple(json.loads(alternatives)))
        return Table(id, found[0], columns, rows.values(), self._save)

    def rename_table(self, id: str, name: str) -> None:
        with self._transaction():
            self._db.execute("UPDATE tables SET name = ? WHERE id = ?", (name, id))

    def set_width(self, column: str, width: int) -> None:
        with self._transaction():
            self._db.execute("UPDATE columns SET width = ? WHERE id = ?", (width, column))

    def _save(self, table: str, steps: Sequence[Step]) -> None:
        with self._transaction():
            for step in steps:
                match step:
                    case SetCell(row, column, _, None):
                        self._db.execute("DELETE FROM cells WHERE row_id = ? AND column_id = ?", (row, column))
                    case SetCell(row, column, _, after):
                        self._put(row, {column: cast(Cell, after)})
                    case InsertRow(index, row, cells):
                        self._db.execute(
                            "UPDATE rows SET position = position + 1 WHERE table_id = ? AND position >= ?",
                            (table, index),
                        )
                        self._db.execute("INSERT INTO rows VALUES (?, ?, ?)", (row, table, index))
                        self._put(row, cells)
                    case RemoveRow(index, row, _):
                        self._db.execute("DELETE FROM rows WHERE id = ?", (row,))
                        self._db.execute(
                            "UPDATE rows SET position = position - 1 WHERE table_id = ? AND position > ?",
                            (table, index),
                        )
                    case InsertColumn(index, column, cells, glossaries):
                        self._shift_columns(table, index, 1)
                        self._put_column(table, index, column)
                        for row, cell in cells.items():
                            self._put(row, {column.id: cell})
                        self._use_lists(column.id, glossaries)
                    case RemoveColumn(index, column):
                        self._db.execute("DELETE FROM cells WHERE column_id = ?", (column.id,))
                        self._db.execute("DELETE FROM columns WHERE id = ?", (column.id,))
                        self._shift_columns(table, index + 1, -1)
                    case MoveColumn(column, before, after):
                        self._shift_columns(table, before + 1, -1)
                        self._shift_columns(table, after, 1, but=column)
                        self._db.execute("UPDATE columns SET position = ? WHERE id = ?", (after, column))
                    case ChangeColumn(_, after):
                        self._db.execute(
                            "UPDATE columns SET label = ?, kind = ?, append = ?, dictate = ?, start = ? WHERE id = ?",
                            (after.label, after.kind, after.append, after.dictate, after.start, after.id),
                        )
                    case OrderRows(_, after):
                        self._db.executemany(
                            "UPDATE rows SET position = ? WHERE id = ?", [(i, row) for i, row in enumerate(after)]
                        )

    def _use_lists(self, column: str, glossaries: Iterable[str]) -> None:
        """Lists that no longer exist are left out."""
        self._db.executemany(
            "INSERT OR IGNORE INTO column_glossaries SELECT ?, id FROM glossaries WHERE id = ?",
            [(column, glossary) for glossary in glossaries],
        )

    def _put_column(self, table: str, index: int, c: Column) -> None:
        self._db.execute(
            "INSERT INTO columns VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (c.id, table, index, c.label, c.kind, c.append, c.dictate, c.width, c.start),
        )

    def _shift_columns(self, table: str, start: int, by: int, but: str = "") -> None:
        self._db.execute(
            "UPDATE columns SET position = position + ? WHERE table_id = ? AND position >= ? AND id != ?",
            (by, table, start, but),
        )

    def _put(self, row: str, cells: Mapping[str, Cell]) -> None:
        self._db.executemany(
            "INSERT OR REPLACE INTO cells VALUES (?, ?, ?, ?, ?)",
            [
                (row, column, cell.text, cell.marked, json.dumps(cell.alternatives, ensure_ascii=False))
                for column, cell in cells.items()
            ],
        )

    # Templates

    def templates(self) -> list[Template]:
        found: list[Template] = []
        for id, name, columns in self._db.execute("SELECT id, name, columns FROM templates ORDER BY name"):
            entries: list[dict[str, Any]] = json.loads(columns)
            lists = tuple(tuple(entry.pop("lists")) for entry in entries)
            found.append(Template(id, name, tuple(Column(new_id(), **entry) for entry in entries), lists))
        return found

    def save_template(self, name: str, columns: Iterable[Column]) -> None:
        """Replaces a template with the same name. Lists of a single project are left out."""
        everywhere = {glossary.id for glossary in self.glossaries() if glossary.project is None}
        entries: list[dict[str, Any]] = []
        for column in columns:
            entry = asdict(column)
            del entry["id"]
            entries.append({**entry, "lists": sorted(self.column_glossaries(column.id) & everywhere)})
        same = [template.id for template in self.templates() if template.name.casefold() == name.casefold()]
        with self._transaction():
            self._db.execute(
                "INSERT OR REPLACE INTO templates VALUES (?, ?, ?)",
                (same[0] if same else new_id(), name, json.dumps(entries, ensure_ascii=False)),
            )

    def rename_template(self, id: str, name: str) -> None:
        with self._transaction():
            self._db.execute("UPDATE templates SET name = ? WHERE id = ?", (name, id))

    def remove_template(self, id: str) -> None:
        with self._transaction():
            self._db.execute("DELETE FROM templates WHERE id = ?", (id,))

    # Glossaries

    def glossaries(self) -> list[Glossary]:
        terms: dict[str, list[str]] = {}
        for id, term in self._db.execute("SELECT glossary_id, term FROM terms ORDER BY term"):
            terms.setdefault(id, []).append(term)
        found = self._db.execute("SELECT id, name, project_id FROM glossaries ORDER BY name").fetchall()
        return [Glossary(id, name, tuple(terms.get(id, ())), project) for id, name, project in found]

    def remove_glossary(self, id: str) -> None:
        with self._transaction():
            self._db.execute("DELETE FROM glossaries WHERE id = ?", (id,))

    def limit_glossary(self, id: str, project: str | None) -> None:
        """Offer a list only in one project, or in all of them."""
        with self._transaction():
            self._db.execute("UPDATE glossaries SET project_id = ? WHERE id = ?", (project, id))

    def add_glossaries(self, lists: Iterable[tuple[str, Iterable[str]]]) -> None:
        """Add new lists, or add words to lists that already have the same name."""
        with self._transaction():
            for name, terms in lists:
                found = self._db.execute("SELECT id FROM glossaries WHERE name = ?", (name,)).fetchone()
                id = found[0] if found else new_id()
                if not found:
                    self._db.execute("INSERT INTO glossaries VALUES (?, NULL, ?)", (id, name))
                self._db.executemany("INSERT OR IGNORE INTO terms VALUES (?, ?)", [(id, term) for term in terms])

    def remove_term(self, glossary: str, term: str) -> None:
        with self._transaction():
            self._db.execute("DELETE FROM terms WHERE glossary_id = ? AND term = ?", (glossary, term))

    def column_glossaries(self, column: str) -> set[str]:
        found = self._db.execute("SELECT glossary_id FROM column_glossaries WHERE column_id = ?", (column,))
        return {id for (id,) in found}

    def use_glossary(self, column: str, glossary: str, use: bool) -> None:
        with self._transaction():
            if use:
                self._db.execute("INSERT OR IGNORE INTO column_glossaries VALUES (?, ?)", (column, glossary))
            else:
                self._db.execute(
                    "DELETE FROM column_glossaries WHERE column_id = ? AND glossary_id = ?", (column, glossary)
                )

    def copy_glossary_choices(self, source: str, target: str) -> None:
        """Give a new table the same lists for columns with the same label."""
        with self._transaction():
            self._db.execute(
                """INSERT OR IGNORE INTO column_glossaries
                SELECT new.id, glossary_id FROM columns new JOIN columns old ON old.label = new.label
                JOIN column_glossaries ON column_id = old.id WHERE new.table_id = ? AND old.table_id = ?""",
                (target, source),
            )

    # Settings of this computer

    def setting(self, key: str) -> str | None:
        found = self._db.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return found[0] if found else None

    def set_setting(self, key: str, value: str) -> None:
        with self._transaction():
            self._db.execute("INSERT OR REPLACE INTO settings VALUES (?, ?)", (key, value))


def read_test_build_glossaries(path: Path) -> list[tuple[str, list[str]]]:
    """Read the lists of the test build's glossaries.json. The file is never changed."""
    try:
        data: Any = json.loads(path.read_text(encoding="utf-8-sig"))
        lists = [(str(entry["name"]).strip(), entry["terms"]) for entry in data["lists"].values()]
        if not all(name and isinstance(terms, list) for name, terms in lists):
            raise ValueError("unexpected content")
        return [(name, [term.strip() for term in map(str, terms) if term.strip()]) for name, terms in lists]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise StorageError(tr("This file is not a readable VoIx glossary: %s") % error) from error


def looks_like_formula(text: str) -> bool:
    return text.startswith(("=", "+", "-", "@", "\t", "\r"))


def formula_like_cells(table: Table) -> int:
    return sum(looks_like_formula(cell.text) for row in table.rows for cell in row.cells.values())


def export_csv(table: Table, path: Path, protect_formulas: bool) -> None:
    """Write used rows for Excel with Russian settings: semicolons and a UTF-8 mark."""

    def value(text: str) -> str:
        return "'" + text if protect_formulas and looks_like_formula(text) else text

    unfinished = path.with_name(path.name + ".part")
    try:
        with open(unfinished, "w", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file, delimiter=";")
            writer.writerow([value(column.label) for column in table.columns])
            for row in table.rows:
                if row.cells:
                    writer.writerow([value(table.text((row.id, column.id))) for column in table.columns])
        os.replace(unfinished, path)
    except OSError as error:
        unfinished.unlink(missing_ok=True)
        raise StorageError(tr("The file could not be written: %s") % error) from error
