PRAGMA user_version = 4;
BEGIN TRANSACTION;
CREATE TABLE cells (
    row_id TEXT NOT NULL REFERENCES rows(id) ON DELETE CASCADE, column_id TEXT NOT NULL REFERENCES columns(id),
    text TEXT NOT NULL, marked INTEGER NOT NULL, alternatives TEXT NOT NULL, PRIMARY KEY (row_id, column_id)
) WITHOUT ROWID;
INSERT INTO "cells" VALUES('r1','c0','12.03',0,'[]');
CREATE TABLE column_glossaries (
    column_id TEXT NOT NULL REFERENCES columns(id) ON DELETE CASCADE,
    glossary_id TEXT NOT NULL REFERENCES glossaries(id) ON DELETE CASCADE, PRIMARY KEY (column_id, glossary_id)
) WITHOUT ROWID;
CREATE TABLE columns (
    id TEXT PRIMARY KEY, table_id TEXT NOT NULL REFERENCES tables(id), position INTEGER NOT NULL, label TEXT NOT NULL,
    kind TEXT NOT NULL, append INTEGER NOT NULL, dictate INTEGER NOT NULL, width INTEGER NOT NULL,
    start INTEGER NOT NULL DEFAULT 1
);
INSERT INTO "columns" VALUES('c0','t1',0,'Дата','date',0,1,120,1);
INSERT INTO "columns" VALUES('c1','t1',1,'Комментарий','text',0,1,120,1);
CREATE TABLE folders (id TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE glossaries (id TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE rows (id TEXT PRIMARY KEY, table_id TEXT NOT NULL REFERENCES tables(id), position INTEGER NOT NULL);
INSERT INTO "rows" VALUES('r1','t1',0);
CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE tables (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, created TEXT NOT NULL, deleted TEXT,
    folder_id TEXT REFERENCES folders(id)
);
INSERT INTO "tables" VALUES('t1','Крещения','2026-12-27T10:00:00',NULL,NULL);
CREATE TABLE templates (id TEXT PRIMARY KEY, name TEXT NOT NULL, columns TEXT NOT NULL);
INSERT INTO "templates" VALUES('m1','Имена','[{"label": "Имя", "kind": "name", "append": false, "dictate": true, "width": 120, "start": 1, "lists": []}]');
CREATE TABLE terms (
    glossary_id TEXT NOT NULL REFERENCES glossaries(id) ON DELETE CASCADE, term TEXT NOT NULL,
    PRIMARY KEY (glossary_id, term)
) WITHOUT ROWID;
CREATE INDEX rows_by_table ON rows(table_id, position);
COMMIT;
