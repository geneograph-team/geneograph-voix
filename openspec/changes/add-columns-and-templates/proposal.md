# Add columns and templates

**Status:** proposed on 2026-12-27. Waiting for founder approval; nothing is built.

## Why

Every table has the same twelve birth-record columns. Marriages, deaths, census lists and
personal habits need others, and today the only way around it is to misuse a column.

## What the founder can do with it

1. Add a column with "+" at the end of the table, or left or right of another one.
2. Rename, move and remove columns. Moving works by dragging the header or from its menu.
3. Choose for each column:
   - its type: text, name, sex, or one of the three counters (all, male, female);
   - whether it takes several phrases, as "Восприемники" does now;
   - whether dictation stops there or skips it, as with "Страница" now.
4. Undo all of this with Ctrl+Z, including a removed column with its values.
5. Save the columns of a table as a template, without its records.
6. Start a new table from a template. Later changes to either do not affect the other.

## Ready-made templates

The app offers these from the start. They are a proposal for the founder to correct, and
every table made from them can be changed.

| Template | Columns |
| --- | --- |
| Births | As today |
| Marriages | №, Дата, Жених, Возраст жениха, Невеста, Возраст невесты, Поручители, Страница, Комментарий |
| Deaths | №, Пол, № М, № Ж, Дата, Имя, Фамилия, Возраст, Причина смерти, Страница, Комментарий |
| Census | №, Двор, Имя, Фамилия, Пол, Возраст, Родство, Страница, Комментарий |
| Empty | №, one text column |

## Not in this change

Sorting, find and replace, projects, deleting tables, import, Excel, date or number
fields, counters that start at another number or restart, and templates from the earlier
test build. They keep their current release status.

There is no separate template editor. To change a template, make a table from it, adjust
the columns and save it under the same name. This replaces the independent editor in the
[data contract](../../../docs/data-contract.md), which otherwise still holds.

## Impact

- Changed capability: `tables`. New capability: `templates`.
- The records file gets a new version. Existing tables and records stay as they are, and
  the start-up backup is made before the change. An older VoIx cannot open the file
  afterwards.
- No new packages. No CI, build or release change.
- Related issues: 6 and 7.
