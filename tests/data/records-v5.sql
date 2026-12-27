PRAGMA user_version = 5;
BEGIN TRANSACTION;
CREATE TABLE cells (
    row_id TEXT NOT NULL REFERENCES rows(id) ON DELETE CASCADE, column_id TEXT NOT NULL REFERENCES columns(id),
    text TEXT NOT NULL, marked INTEGER NOT NULL, alternatives TEXT NOT NULL, PRIMARY KEY (row_id, column_id)
) WITHOUT ROWID;
INSERT INTO "cells" VALUES('r1','c1','ж',0,'[]');
INSERT INTO "cells" VALUES('r1','c4','Дарья',0,'[]');
INSERT INTO "cells" VALUES('r2','c1','?',0,'[]');
INSERT INTO "cells" VALUES('r2','c4','Марфа',0,'[]');
INSERT INTO "cells" VALUES('r3','c1','Мужской',0,'[]');
INSERT INTO "cells" VALUES('r3','c4','Фома',0,'[]');
INSERT INTO "cells" VALUES('r4','c1','м.',0,'[]');
INSERT INTO "cells" VALUES('r4','c4','Лука',0,'[]');
INSERT INTO "cells" VALUES('r5','c1','Ж',0,'[]');
INSERT INTO "cells" VALUES('r5','c4','Анна',0,'[]');
INSERT INTO "cells" VALUES('s0','d1','Анна',0,'[]');
CREATE TABLE column_glossaries (
    column_id TEXT NOT NULL REFERENCES columns(id) ON DELETE CASCADE,
    glossary_id TEXT NOT NULL REFERENCES glossaries(id) ON DELETE CASCADE, PRIMARY KEY (column_id, glossary_id)
) WITHOUT ROWID;
CREATE TABLE columns (
    id TEXT PRIMARY KEY, table_id TEXT NOT NULL REFERENCES tables(id), position INTEGER NOT NULL, label TEXT NOT NULL,
    kind TEXT NOT NULL, append INTEGER NOT NULL, dictate INTEGER NOT NULL, width INTEGER NOT NULL,
    start INTEGER NOT NULL DEFAULT 1, wrap INTEGER NOT NULL DEFAULT 0, year INTEGER NOT NULL DEFAULT 0
);
INSERT INTO "columns" VALUES('c0','t1',0,'№','row_number',0,0,60,1,0,0);
INSERT INTO "columns" VALUES('c1','t1',1,'Пол','sex',0,1,60,1,0,0);
INSERT INTO "columns" VALUES('c2','t1',2,'№ М','male_number',0,0,60,1,0,0);
INSERT INTO "columns" VALUES('c3','t1',3,'№ Ж','female_number',0,0,60,7,0,0);
INSERT INTO "columns" VALUES('c4','t1',4,'Имя','name',0,1,60,1,0,0);
INSERT INTO "columns" VALUES('d0','t2',0,'№ М','male_number',0,0,60,1,0,0);
INSERT INTO "columns" VALUES('d1','t2',1,'Имя','name',0,1,60,1,0,0);
CREATE TABLE folders (id TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE glossaries (id TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE rows (id TEXT PRIMARY KEY, table_id TEXT NOT NULL REFERENCES tables(id), position INTEGER NOT NULL);
INSERT INTO "rows" VALUES('r5','t1',0);
INSERT INTO "rows" VALUES('r4','t1',1);
INSERT INTO "rows" VALUES('r3','t1',2);
INSERT INTO "rows" VALUES('r2','t1',3);
INSERT INTO "rows" VALUES('r1','t1',4);
INSERT INTO "rows" VALUES('r0','t1',5);
INSERT INTO "rows" VALUES('s0','t2',0);
CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE tables (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, created TEXT NOT NULL, deleted TEXT,
    folder_id TEXT REFERENCES folders(id)
);
INSERT INTO "tables" VALUES('t1','Крещения','2026-12-27T10:00:00',NULL,NULL);
INSERT INTO "tables" VALUES('t2','Без пола','2026-12-27T10:00:00',NULL,NULL);
CREATE TABLE templates (id TEXT PRIMARY KEY, name TEXT NOT NULL, columns TEXT NOT NULL);
INSERT INTO "templates" VALUES('m1','Мои','[{"label": "№", "kind": "row_number", "append": false, "dictate": false, "width": 60, "start": 1, "wrap": false, "lists": []}, {"label": "Пол", "kind": "sex", "append": false, "dictate": true, "width": 60, "start": 1, "wrap": false, "lists": []}, {"label": "№ М", "kind": "male_number", "append": false, "dictate": false, "width": 60, "start": 1, "wrap": false, "lists": []}, {"label": "№ Ж", "kind": "female_number", "append": false, "dictate": false, "width": 60, "start": 7, "wrap": false, "lists": []}, {"label": "Имя", "kind": "name", "append": false, "dictate": true, "width": 60, "start": 1, "wrap": false, "lists": []}]');
CREATE TABLE terms (
    glossary_id TEXT NOT NULL REFERENCES glossaries(id) ON DELETE CASCADE, term TEXT NOT NULL,
    PRIMARY KEY (glossary_id, term)
) WITHOUT ROWID;
CREATE INDEX rows_by_table ON rows(table_id, position);
COMMIT;
