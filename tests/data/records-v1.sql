BEGIN TRANSACTION;
CREATE TABLE cells (
    row_id TEXT NOT NULL REFERENCES rows(id) ON DELETE CASCADE, column_id TEXT NOT NULL REFERENCES columns(id),
    text TEXT NOT NULL, marked INTEGER NOT NULL, alternatives TEXT NOT NULL, PRIMARY KEY (row_id, column_id)
) WITHOUT ROWID;
INSERT INTO "cells" VALUES('27f4dc6d8231438da8a9162c81157e85','34feae99fc2f45f9ab8a07c1fc2a320c','Ж',0,'[]');
INSERT INTO "cells" VALUES('27f4dc6d8231438da8a9162c81157e85','4c4b34fc621246c3af0e68248aa1e843','Авдотья',1,'["Авдотья", "Авдотия"]');
INSERT INTO "cells" VALUES('b224b1c9d7ca43cbbae658387b27802c','4e1dfa2ef2734b49961038d8fb519a23','пятое марта',0,'[]');
INSERT INTO "cells" VALUES('cec652fb10944f3fa49162c15fb73d3d','fec54f3da8e94b15a75da58a801f82e2','  Ѳ ''x''
ещё',0,'[]');
CREATE TABLE column_glossaries (
    column_id TEXT NOT NULL REFERENCES columns(id) ON DELETE CASCADE,
    glossary_id TEXT NOT NULL REFERENCES glossaries(id) ON DELETE CASCADE, PRIMARY KEY (column_id, glossary_id)
) WITHOUT ROWID;
INSERT INTO "column_glossaries" VALUES('4c4b34fc621246c3af0e68248aa1e843','5419f365f5544471b28d62d47cfc1106');
CREATE TABLE columns (
    id TEXT PRIMARY KEY, table_id TEXT NOT NULL REFERENCES tables(id), position INTEGER NOT NULL, label TEXT NOT NULL,
    kind TEXT NOT NULL, append INTEGER NOT NULL, dictate INTEGER NOT NULL, width INTEGER NOT NULL
);
INSERT INTO "columns" VALUES('da544684d7be44d595d8938288bf2968','452d0a8de1a2446f945e85e5836d12df',0,'№','row_number',0,0,45);
INSERT INTO "columns" VALUES('34feae99fc2f45f9ab8a07c1fc2a320c','452d0a8de1a2446f945e85e5836d12df',1,'Пол','sex',0,1,50);
INSERT INTO "columns" VALUES('6249b50ca5d84d3dbcfbabac502e3e8f','452d0a8de1a2446f945e85e5836d12df',2,'№ М','male_number',0,0,50);
INSERT INTO "columns" VALUES('d2668634c0c049e785b4ab98188530ae','452d0a8de1a2446f945e85e5836d12df',3,'№ Ж','female_number',0,0,50);
INSERT INTO "columns" VALUES('4e1dfa2ef2734b49961038d8fb519a23','452d0a8de1a2446f945e85e5836d12df',4,'Дата','text',0,1,100);
INSERT INTO "columns" VALUES('4c4b34fc621246c3af0e68248aa1e843','452d0a8de1a2446f945e85e5836d12df',5,'Имя','name',0,1,120);
INSERT INTO "columns" VALUES('d653fe8576a3428e8567418ae36323ea','452d0a8de1a2446f945e85e5836d12df',6,'Фамилия','name',0,1,130);
INSERT INTO "columns" VALUES('214055ff434b4d81884289c01ee48910','452d0a8de1a2446f945e85e5836d12df',7,'Имя отца','name',0,1,160);
INSERT INTO "columns" VALUES('3e04f2a29e3841e0946e7485b586a96a','452d0a8de1a2446f945e85e5836d12df',8,'Имя матери','name',0,1,160);
INSERT INTO "columns" VALUES('7ba310ca301a4b57b7d493bc2c634a15','452d0a8de1a2446f945e85e5836d12df',9,'Восприемники','text',1,1,300);
INSERT INTO "columns" VALUES('8cea2944c2414cdba02434d43a49ee05','452d0a8de1a2446f945e85e5836d12df',10,'Страница','text',0,0,80);
INSERT INTO "columns" VALUES('fec54f3da8e94b15a75da58a801f82e2','452d0a8de1a2446f945e85e5836d12df',11,'Комментарий','text',0,0,200);
CREATE TABLE glossaries (id TEXT PRIMARY KEY, project_id TEXT REFERENCES projects(id), name TEXT NOT NULL);
INSERT INTO "glossaries" VALUES('5419f365f5544471b28d62d47cfc1106',NULL,'Имена');
CREATE TABLE projects (id TEXT PRIMARY KEY, name TEXT NOT NULL);
INSERT INTO "projects" VALUES('5fd6697543164c5cb578d3e1b8893c1a','My records');
CREATE TABLE rows (id TEXT PRIMARY KEY, table_id TEXT NOT NULL REFERENCES tables(id), position INTEGER NOT NULL);
INSERT INTO "rows" VALUES('27f4dc6d8231438da8a9162c81157e85','452d0a8de1a2446f945e85e5836d12df',0);
INSERT INTO "rows" VALUES('b224b1c9d7ca43cbbae658387b27802c','452d0a8de1a2446f945e85e5836d12df',1);
INSERT INTO "rows" VALUES('cec652fb10944f3fa49162c15fb73d3d','452d0a8de1a2446f945e85e5836d12df',2);
CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL) WITHOUT ROWID;
INSERT INTO "settings" VALUES('theme','dark');
CREATE TABLE tables (
    id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id), name TEXT NOT NULL, created TEXT NOT NULL
);
INSERT INTO "tables" VALUES('452d0a8de1a2446f945e85e5836d12df','5fd6697543164c5cb578d3e1b8893c1a','Метрическая книга','2026-12-27T12:19:25');
CREATE TABLE terms (
    glossary_id TEXT NOT NULL REFERENCES glossaries(id) ON DELETE CASCADE, term TEXT NOT NULL,
    PRIMARY KEY (glossary_id, term)
) WITHOUT ROWID;
INSERT INTO "terms" VALUES('5419f365f5544471b28d62d47cfc1106','Авдотья');
CREATE INDEX rows_by_table ON rows(table_id, position);
COMMIT;
PRAGMA user_version = 1;
