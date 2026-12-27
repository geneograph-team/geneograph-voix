"""The database file: tables in folders, glossary lists, templates, settings, and one copy for emergencies."""

import json
import shutil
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
    Key,
    MoveColumn,
    OrderRows,
    RemoveColumn,
    RemoveRow,
    Row,
    SetCell,
    Step,
    Table,
    check_columns,
    new_id,
)
from voix.templates import Template, ready_made

VERSION = 7
TAUGHT = """
CREATE TABLE taught (
    glossary_id TEXT NOT NULL, term TEXT NOT NULL, row_id TEXT NOT NULL, column_id TEXT NOT NULL,
    PRIMARY KEY (glossary_id, term, row_id, column_id),
    FOREIGN KEY (glossary_id, term) REFERENCES terms(glossary_id, term) ON DELETE CASCADE
) WITHOUT ROWID
"""
SCHEMA = f"""
CREATE TABLE folders (id TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE tables (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, created TEXT NOT NULL, deleted TEXT,
    folder_id TEXT REFERENCES folders(id)
);
CREATE TABLE columns (
    id TEXT PRIMARY KEY, table_id TEXT NOT NULL REFERENCES tables(id), position INTEGER NOT NULL, label TEXT NOT NULL,
    kind TEXT NOT NULL, append INTEGER NOT NULL, dictate INTEGER NOT NULL, width INTEGER NOT NULL,
    start INTEGER NOT NULL DEFAULT 1, wrap INTEGER NOT NULL DEFAULT 0, year INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE rows (id TEXT PRIMARY KEY, table_id TEXT NOT NULL REFERENCES tables(id), position INTEGER NOT NULL);
CREATE INDEX rows_by_table ON rows(table_id, position);
CREATE TABLE cells (
    row_id TEXT NOT NULL REFERENCES rows(id) ON DELETE CASCADE, column_id TEXT NOT NULL REFERENCES columns(id),
    text TEXT NOT NULL, marked INTEGER NOT NULL, alternatives TEXT NOT NULL, PRIMARY KEY (row_id, column_id)
) WITHOUT ROWID;
CREATE TABLE glossaries (id TEXT PRIMARY KEY, name TEXT NOT NULL);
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
{TAUGHT}"""
UPGRADES = {  # By the version they start from.
    1: """
ALTER TABLE tables ADD COLUMN deleted TEXT;
ALTER TABLE columns ADD COLUMN start INTEGER NOT NULL DEFAULT 1;
CREATE TABLE templates (id TEXT PRIMARY KEY, name TEXT NOT NULL, columns TEXT NOT NULL);
""",
    # Projects became folders. A single project, which every file had, is left out.
    2: """
CREATE TABLE folders (id TEXT PRIMARY KEY, name TEXT NOT NULL);
INSERT INTO folders SELECT id, name FROM projects WHERE (SELECT count(*) FROM projects) > 1 ORDER BY rowid;
ALTER TABLE tables ADD COLUMN folder_id TEXT REFERENCES folders(id);
UPDATE tables SET folder_id = (SELECT id FROM folders WHERE id = project_id);
ALTER TABLE tables DROP COLUMN project_id;
ALTER TABLE glossaries DROP COLUMN project_id;
DROP TABLE projects;
""",
    # Tables from before column types. Only new phrases are written as dates and numbers, values stay as they are.
    3: """
UPDATE columns SET kind = 'date' WHERE label = 'Дата' AND kind = 'text';
UPDATE columns SET kind = 'number' WHERE label = 'Страница' AND kind = 'text';
""",
    4: """
ALTER TABLE columns ADD COLUMN wrap INTEGER NOT NULL DEFAULT 0;
ALTER TABLE columns ADD COLUMN year INTEGER NOT NULL DEFAULT 0;
""",
    # Before this step the numbers of the men and women counters are saved as values.
    5: """
UPDATE columns SET kind = 'text' WHERE kind = 'sex';
UPDATE columns SET kind = 'number' WHERE kind IN ('male_number', 'female_number');
UPDATE templates SET columns = replace(replace(replace(columns, '"kind": "sex"', '"kind": "text"'),
    '"kind": "male_number"', '"kind": "number"'), '"kind": "female_number"', '"kind": "number"');
""",
    6: TAUGHT,  # Which cells taught the words learned from now on.
}
SEXES = {  # What the earlier men and women counters counted.
    "male_number": ("м", "муж", "мужской", "мужского", "мужчина"),
    "female_number": ("ж", "жен", "женский", "женского", "женщина"),
}


class StorageError(Exception):
    """Something could not be read or saved. The message is meant for the user."""


class DamagedError(StorageError):
    """The records file is damaged or gone. Storage.recover can put the copy in its place, if there is one."""


@dataclass(frozen=True, slots=True)
class Glossary:
    id: str
    name: str
    terms: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class TableInfo:
    id: str
    name: str
    folder: str | None
    created: str
    deleted: str | None
    records: int


def copy_of(path: Path) -> Path:
    """Where the copy for emergencies is."""
    return path.with_name(f"{path.stem}-copy{path.suffix}")


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


class Storage:
    """Owns the only connection. Use it from the thread that created it."""

    def __init__(self, path: Path) -> None:
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        existing = path.exists() and path.stat().st_size > 0
        if not existing and copy_of(path).exists():
            raise DamagedError(tr("The records file is missing."))
        self._db = sqlite3.connect(path, isolation_level=None)
        self._copied = -1  # How many changes the copy contains.
        try:
            version = cast(int, self._db.execute("PRAGMA user_version").fetchone()[0])
            if version > VERSION:
                raise StorageError(tr("These records were saved by a newer version of VoIx. Update VoIx to open them."))
            if existing:
                if self._db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                    raise DamagedError(tr("The records file is damaged."))
                self.update_copy()  # Also before an upgrade.
            self._db.execute("PRAGMA journal_mode = WAL")
            self._db.execute("PRAGMA synchronous = FULL")
            self._db.execute("PRAGMA foreign_keys = ON")
            self._upgrade()
        except sqlite3.OperationalError as error:  # Such as a full disk. The records themselves may be fine.
            self._db.close()
            raise StorageError(tr("The records file could not be opened: %s") % error) from error
        except sqlite3.DatabaseError as error:
            self._db.close()
            raise DamagedError(tr("The records file is damaged.")) from error
        except BaseException:
            self._db.close()
            raise

    def _upgrade(self) -> None:
        version = cast(int, self._db.execute("PRAGMA user_version").fetchone()[0])
        if version == VERSION:
            return
        with self._transaction():
            for old in [0] if version == 0 else range(version, VERSION):
                if old == 5:
                    self._keep_counts()
                for statement in (UPGRADES[old] if old else SCHEMA).split(";"):
                    self._db.execute(statement)
            self._db.execute(f"PRAGMA user_version = {VERSION}")

    def _keep_counts(self) -> None:
        """Save the numbers that the men and women counters showed."""
        for kind, words in SEXES.items():
            for id, table, start in self._db.execute(
                "SELECT id, table_id, start FROM columns WHERE kind = ?", (kind,)
            ).fetchall():
                found = self._db.execute(
                    """SELECT row_id, text FROM cells JOIN rows ON rows.id = row_id
                    JOIN columns ON columns.id = column_id
                    WHERE rows.table_id = ? AND kind = 'sex' ORDER BY rows.position""",
                    (table,),
                )
                counted = [row for row, text in found.fetchall() if text.strip(" .").casefold() in words]
                for number, row in enumerate(counted, start):
                    self._put(row, {id: Cell(str(number))})

    def close(self) -> None:
        with suppress(StorageError, sqlite3.ProgrammingError):  # The records are saved. Or it was closed before.
            self.update_copy()
        self._db.close()

    def update_copy(self) -> None:
        """Copy all records if they changed. The old copy is replaced only by a complete and readable one."""
        if self._copied == self._db.total_changes:
            return
        target = copy_of(self.path)
        unfinished = target.with_name(target.name + ".part")
        try:
            unfinished.unlink(missing_ok=True)
            with closing(sqlite3.connect(unfinished)) as copy:
                self._db.backup(copy)
                if copy.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                    raise sqlite3.DatabaseError("quick_check")
            unfinished.replace(target)
        except (OSError, sqlite3.Error) as error:
            raise StorageError(tr("The safety copy could not be written: %s") % error) from error
        finally:
            with suppress(OSError):
                unfinished.unlink(missing_ok=True)
        self._copied = self._db.total_changes

    @staticmethod
    def recover(path: Path) -> None:
        """Put the copy in the place of a damaged file, which is kept under another name."""
        try:
            stamp = f"{datetime.now():%Y%m%d-%H%M%S}"
            for ending in ("", "-wal", "-shm"):  # The other two hold changes that belong to the damaged file.
                damaged = path.with_name(path.name + ending)
                if damaged.exists():
                    damaged.replace(path.with_name(f"{path.stem}-damaged-{stamp}{path.suffix}{ending}"))
            unfinished = path.with_name(path.name + ".part")
            shutil.copyfile(copy_of(path), unfinished)
            unfinished.replace(path)
        except OSError as error:
            raise StorageError(tr("The copy could not be restored: %s") % error) from error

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

    # Folders and tables

    def folders(self) -> list[tuple[str, str]]:
        """IDs and names."""
        found = self._db.execute("SELECT id, name FROM folders").fetchall()
        return sorted(found, key=lambda folder: folder[1].casefold())

    def create_folder(self, name: str) -> str:
        id = new_id()
        with self._transaction():
            self._db.execute("INSERT INTO folders VALUES (?, ?)", (id, name))
        return id

    def rename_folder(self, id: str, name: str) -> None:
        with self._transaction():
            self._db.execute("UPDATE folders SET name = ? WHERE id = ?", (name, id))

    def remove_folder(self, id: str) -> None:
        """Its tables go to the trash."""
        with self._transaction():
            self._db.execute(
                "UPDATE tables SET deleted = coalesce(deleted, ?), folder_id = NULL WHERE folder_id = ?", (_now(), id)
            )
            self._db.execute("DELETE FROM folders WHERE id = ?", (id,))

    def tables(self) -> list[TableInfo]:
        """Newest first, also those in the trash."""
        found = self._db.execute(
            """SELECT id, name, folder_id, created, deleted, (
                SELECT count(DISTINCT row_id) FROM cells JOIN rows ON rows.id = row_id WHERE table_id = tables.id
            ) FROM tables ORDER BY created DESC, rowid DESC"""
        )
        return [TableInfo(*row) for row in found]

    def move_table(self, id: str, folder: str | None) -> None:
        """Without a folder it stands beside the folders."""
        with self._transaction():
            self._db.execute("UPDATE tables SET folder_id = ? WHERE id = ?", (folder, id))

    def trash_table(self, id: str) -> None:
        with self._transaction():
            self._db.execute("UPDATE tables SET deleted = ? WHERE id = ?", (_now(), id))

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
        folder: str | None = None,
        records: Sequence[Mapping[str, Cell]] = (),
        lists: Sequence[Sequence[str]] = (),
    ) -> str:
        """Records are given by column ID, the glossary lists in the order of the columns."""
        table = new_id()
        with self._transaction():
            self._db.execute(
                "INSERT INTO tables (id, name, created, folder_id) VALUES (?, ?, ?, ?)", (table, name, _now(), folder)
            )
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
            Column(id, label, kind, bool(append), bool(dictate), width, start, bool(wrap), year)
            for id, label, kind, append, dictate, width, start, wrap, year in self._db.execute(
                """SELECT id, label, kind, append, dictate, width, start, wrap, year FROM columns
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
                            """UPDATE columns SET label = ?, kind = ?, append = ?, dictate = ?, start = ?, wrap = ?,
                            year = ? WHERE id = ?""",
                            (
                                after.label,
                                after.kind,
                                after.append,
                                after.dictate,
                                after.start,
                                after.wrap,
                                after.year,
                                after.id,
                            ),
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
            "INSERT INTO columns VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (c.id, table, index, c.label, c.kind, c.append, c.dictate, c.width, c.start, c.wrap, c.year),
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
        for id, name, columns in self._db.execute("SELECT id, name, columns FROM templates"):
            entries: list[dict[str, Any]] = json.loads(columns)
            lists = tuple(tuple(entry.pop("lists")) for entry in entries)
            found.append(Template(id, name, tuple(Column(new_id(), **entry) for entry in entries), lists))
        return sorted(found, key=lambda template: template.name.casefold())

    def add_ready_made(self) -> None:
        """Those whose names are not taken. The user can change or delete them afterwards."""
        taken = {template.name.casefold() for template in self.templates()}
        for ready in ready_made():
            if ready.name.casefold() not in taken:
                self.put_template(ready)

    def put_template(self, template: Template) -> str:
        """Save a new template or a changed one."""
        check_columns(template.columns)
        if any(t.name.casefold() == template.name.casefold() and t.id != template.id for t in self.templates()):
            raise ValueError(tr("Another template has this name."))
        entries: list[dict[str, Any]] = []
        for index, column in enumerate(template.columns):
            entry = asdict(column)
            del entry["id"], entry["year"]  # The next book has another year.
            entries.append({**entry, "lists": sorted(template.lists[index]) if index < len(template.lists) else []})
        id = template.id or new_id()
        with self._transaction():
            self._db.execute(
                "INSERT OR REPLACE INTO templates VALUES (?, ?, ?)",
                (id, template.name, json.dumps(entries, ensure_ascii=False)),
            )
        return id

    def save_template(self, name: str, columns: Sequence[Column]) -> None:
        """The columns of a table with their lists. Replaces a template with the same name."""
        same = next((t.id for t in self.templates() if t.name.casefold() == name.casefold()), "")
        lists = tuple(tuple(self.column_glossaries(column.id)) for column in columns)
        self.put_template(Template(same, name, tuple(columns), lists))

    def remove_template(self, id: str) -> None:
        with self._transaction():
            self._db.execute("DELETE FROM templates WHERE id = ?", (id,))

    # Glossaries

    def glossaries(self) -> list[Glossary]:
        terms: dict[str, list[str]] = {}
        for id, term in self._db.execute("SELECT glossary_id, term FROM terms ORDER BY term"):
            terms.setdefault(id, []).append(term)
        found = self._db.execute("SELECT id, name FROM glossaries").fetchall()
        lists = [Glossary(id, name, tuple(terms.get(id, ()))) for id, name in found]
        return sorted(lists, key=lambda glossary: glossary.name.casefold())

    def remove_glossary(self, id: str) -> None:
        with self._transaction():
            self._db.execute("DELETE FROM glossaries WHERE id = ?", (id,))

    def rename_glossary(self, id: str, name: str) -> None:
        with self._transaction():
            self._db.execute("UPDATE glossaries SET name = ? WHERE id = ?", (name, id))

    def add_terms(self, glossary: str, terms: Iterable[str]) -> None:
        with self._transaction():
            self._db.executemany("INSERT OR IGNORE INTO terms VALUES (?, ?)", [(glossary, term) for term in terms])

    def add_glossaries(self, lists: Iterable[tuple[str, Iterable[str]]]) -> None:
        """Add new lists, or add words to lists with the same name."""
        with self._transaction():
            for name, terms in lists:
                self._add_glossary(name, terms)

    def _add_glossary(self, name: str, terms: Iterable[str]) -> str:
        found = self._db.execute("SELECT id FROM glossaries WHERE name = ?", (name,)).fetchone()
        id = found[0] if found else new_id()
        if not found:
            self._db.execute("INSERT INTO glossaries VALUES (?, ?)", (id, name))
        self._db.executemany("INSERT OR IGNORE INTO terms VALUES (?, ?)", [(id, term) for term in terms])
        return id

    def remove_terms(self, glossary: str, terms: Iterable[str]) -> None:
        with self._transaction():
            self._db.executemany(
                "DELETE FROM terms WHERE glossary_id = ? AND term = ?", [(glossary, term) for term in terms]
            )

    def learn(self, name: str, new: Sequence[str], known: Sequence[str], key: Key) -> list[tuple[str, str]]:
        """Add new words to a list and use it for the column of the cell that taught them.

        The cell also counts for the known words that were learned into this list before.
        Returns the lists and words it now stands for.
        """
        with self._transaction():
            if new:
                id = self._add_glossary(name, new)
                self._use_lists(key[1], [id])
                self._db.executemany("INSERT OR IGNORE INTO taught VALUES (?, ?, ?, ?)", [(id, w, *key) for w in new])
            for word in known:
                self._db.execute(
                    """INSERT OR IGNORE INTO taught SELECT DISTINCT glossary_id, term, ?, ? FROM taught
                    JOIN glossaries ON id = glossary_id WHERE name = ? AND term = ?""",
                    (*key, name, word),
                )
        found = self._db.execute(
            """SELECT glossary_id, term FROM taught JOIN glossaries ON id = glossary_id
            WHERE name = ? AND row_id = ? AND column_id = ?""",
            (name, *key),
        )
        return found.fetchall()

    def taught(self, table: str) -> set[tuple[str, str, Key]]:
        """The lists and words that cells of this table taught."""
        found = self._db.execute(
            """SELECT glossary_id, term, row_id, column_id FROM taught
            JOIN columns ON columns.id = column_id WHERE table_id = ?""",
            (table,),
        )
        return {(glossary, term, (row, column)) for glossary, term, row, column in found}

    def withdraw(self, glossary: str, term: str, key: Key) -> bool:
        """The cell no longer stands for the word. Returns whether that removed the word, as no other cell does."""
        with self._transaction():
            withdrawn = self._db.execute(
                "DELETE FROM taught WHERE glossary_id = ? AND term = ? AND row_id = ? AND column_id = ?",
                (glossary, term, *key),
            )
            if not withdrawn.rowcount:  # The user removed the word, and may have added it again.
                return False
            removed = self._db.execute(
                """DELETE FROM terms WHERE glossary_id = ?1 AND term = ?2
                AND NOT EXISTS (SELECT 1 FROM taught WHERE glossary_id = ?1 AND term = ?2)""",
                (glossary, term),
            )
            return removed.rowcount > 0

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
