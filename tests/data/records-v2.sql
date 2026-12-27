PRAGMA user_version = 2;
BEGIN TRANSACTION;
CREATE TABLE cells (
    row_id TEXT NOT NULL REFERENCES rows(id) ON DELETE CASCADE, column_id TEXT NOT NULL REFERENCES columns(id),
    text TEXT NOT NULL, marked INTEGER NOT NULL, alternatives TEXT NOT NULL, PRIMARY KEY (row_id, column_id)
) WITHOUT ROWID;
INSERT INTO "cells" VALUES('4d103e716a714264ae6700ea76eff2ae','f0720f7009c149e78f439084c8663317','Авдотья',1,'["Авдотья", "Авдотия"]');
CREATE TABLE column_glossaries (
    column_id TEXT NOT NULL REFERENCES columns(id) ON DELETE CASCADE,
    glossary_id TEXT NOT NULL REFERENCES glossaries(id) ON DELETE CASCADE, PRIMARY KEY (column_id, glossary_id)
) WITHOUT ROWID;
INSERT INTO "column_glossaries" VALUES('f0720f7009c149e78f439084c8663317','188c1a3ea975477e85e515310067700a');
INSERT INTO "column_glossaries" VALUES('f0720f7009c149e78f439084c8663317','f095e43492b9406b9e4dac596d9f7fb5');
CREATE TABLE columns (
    id TEXT PRIMARY KEY, table_id TEXT NOT NULL REFERENCES tables(id), position INTEGER NOT NULL, label TEXT NOT NULL,
    kind TEXT NOT NULL, append INTEGER NOT NULL, dictate INTEGER NOT NULL, width INTEGER NOT NULL,
    start INTEGER NOT NULL DEFAULT 1
);
INSERT INTO "columns" VALUES('7799fa0c689e4ffcba05bbcf618c76b9','aa59f83334344d3186d53f102fb47737',0,'№','row_number',0,0,45,1);
INSERT INTO "columns" VALUES('d9eac0695ba640d8a2803098be5d79a8','aa59f83334344d3186d53f102fb47737',1,'Пол','sex',0,1,50,1);
INSERT INTO "columns" VALUES('459747b122e9450b9027ecb49b2b88db','aa59f83334344d3186d53f102fb47737',2,'№ М','male_number',0,0,50,1);
INSERT INTO "columns" VALUES('815ce465a590449e87cdb896b00e0d4c','aa59f83334344d3186d53f102fb47737',3,'№ Ж','female_number',0,0,50,1);
INSERT INTO "columns" VALUES('13b28c95b9cc460fa8b22a24357ead81','aa59f83334344d3186d53f102fb47737',4,'Дата','date',0,1,100,1);
INSERT INTO "columns" VALUES('f0720f7009c149e78f439084c8663317','aa59f83334344d3186d53f102fb47737',5,'Имя','name',0,1,120,1);
INSERT INTO "columns" VALUES('47bee6e4d96e4630a2d569d35c19867f','aa59f83334344d3186d53f102fb47737',6,'Фамилия','name',0,1,130,1);
INSERT INTO "columns" VALUES('aa27e12fdbe14edbb663b82fb316ce53','aa59f83334344d3186d53f102fb47737',7,'Имя отца','name',0,1,160,1);
INSERT INTO "columns" VALUES('fab8249e2c29425494a99d65dc8c5c08','aa59f83334344d3186d53f102fb47737',8,'Имя матери','name',0,1,160,1);
INSERT INTO "columns" VALUES('712fb8e6a4724958a03b887f6a14be5d','aa59f83334344d3186d53f102fb47737',9,'Восприемники','text',1,1,300,1);
INSERT INTO "columns" VALUES('666950d3b53f428595fb3b6b6670c894','aa59f83334344d3186d53f102fb47737',10,'Страница','number',0,0,80,1);
INSERT INTO "columns" VALUES('125b7fa4c7114471b4b19478da31c418','aa59f83334344d3186d53f102fb47737',11,'Комментарий','text',0,0,200,1);
INSERT INTO "columns" VALUES('1b7f067c01464638a2510ad8d1e54f3d','1e4d8db70c5c4abb89bf3f238a48c17d',0,'Имя','name',0,1,120,1);
CREATE TABLE glossaries (id TEXT PRIMARY KEY, project_id TEXT REFERENCES projects(id), name TEXT NOT NULL);
INSERT INTO "glossaries" VALUES('188c1a3ea975477e85e515310067700a',NULL,'Имена');
INSERT INTO "glossaries" VALUES('f095e43492b9406b9e4dac596d9f7fb5','72c71eaee91f49ad9d75d9f20a684122','Только здесь');
CREATE TABLE projects (id TEXT PRIMARY KEY, name TEXT NOT NULL);
INSERT INTO "projects" VALUES('72c71eaee91f49ad9d75d9f20a684122','My records');
INSERT INTO "projects" VALUES('042e591412854bb9817397f7a6b0915c','Приход');
CREATE TABLE rows (id TEXT PRIMARY KEY, table_id TEXT NOT NULL REFERENCES tables(id), position INTEGER NOT NULL);
INSERT INTO "rows" VALUES('4d103e716a714264ae6700ea76eff2ae','aa59f83334344d3186d53f102fb47737',0);
INSERT INTO "rows" VALUES('b712b40bb20d4ec2ae413a7e4474d0fb','aa59f83334344d3186d53f102fb47737',1);
INSERT INTO "rows" VALUES('db552989e8564f508be8689202d10e15','1e4d8db70c5c4abb89bf3f238a48c17d',0);
CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL) WITHOUT ROWID;
INSERT INTO "settings" VALUES('theme','dark');
CREATE TABLE tables (
    id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id), name TEXT NOT NULL, created TEXT NOT NULL,
    deleted TEXT
);
INSERT INTO "tables" VALUES('aa59f83334344d3186d53f102fb47737','72c71eaee91f49ad9d75d9f20a684122','Крещения','2026-12-27T13:49:44',NULL);
INSERT INTO "tables" VALUES('1e4d8db70c5c4abb89bf3f238a48c17d','042e591412854bb9817397f7a6b0915c','Браки','2026-12-27T13:49:44','2026-12-27T13:49:44');
CREATE TABLE templates (id TEXT PRIMARY KEY, name TEXT NOT NULL, columns TEXT NOT NULL);
INSERT INTO "templates" VALUES('6ccea28cbfdc443f9d88260b5045c6a6','Мои','[{"label": "№", "kind": "row_number", "append": false, "dictate": false, "width": 45, "start": 1, "lists": []}, {"label": "Пол", "kind": "sex", "append": false, "dictate": true, "width": 50, "start": 1, "lists": []}, {"label": "№ М", "kind": "male_number", "append": false, "dictate": false, "width": 50, "start": 1, "lists": []}, {"label": "№ Ж", "kind": "female_number", "append": false, "dictate": false, "width": 50, "start": 1, "lists": []}, {"label": "Дата", "kind": "date", "append": false, "dictate": true, "width": 100, "start": 1, "lists": []}, {"label": "Имя", "kind": "name", "append": false, "dictate": true, "width": 120, "start": 1, "lists": ["188c1a3ea975477e85e515310067700a"]}, {"label": "Фамилия", "kind": "name", "append": false, "dictate": true, "width": 130, "start": 1, "lists": []}, {"label": "Имя отца", "kind": "name", "append": false, "dictate": true, "width": 160, "start": 1, "lists": []}, {"label": "Имя матери", "kind": "name", "append": false, "dictate": true, "width": 160, "start": 1, "lists": []}, {"label": "Восприемники", "kind": "text", "append": true, "dictate": true, "width": 300, "start": 1, "lists": []}, {"label": "Страница", "kind": "number", "append": false, "dictate": false, "width": 80, "start": 1, "lists": []}, {"label": "Комментарий", "kind": "text", "append": false, "dictate": false, "width": 200, "start": 1, "lists": []}]');
CREATE TABLE terms (
    glossary_id TEXT NOT NULL REFERENCES glossaries(id) ON DELETE CASCADE, term TEXT NOT NULL,
    PRIMARY KEY (glossary_id, term)
) WITHOUT ROWID;
INSERT INTO "terms" VALUES('188c1a3ea975477e85e515310067700a','Анна');
INSERT INTO "terms" VALUES('f095e43492b9406b9e4dac596d9f7fb5','Лука');
CREATE INDEX rows_by_table ON rows(table_id, position);
COMMIT;
