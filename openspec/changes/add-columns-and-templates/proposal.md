# Add columns and templates

**Status:** approved by the founder on 2026-12-27. In progress; see [tasks](tasks.md).

## Why

Every table has the same twelve birth-record columns. Marriages, deaths, census lists and
personal habits need others, and today the only way around it is to misuse a column.

## What the founder can do with it

1. Add a column with "+" at the end of the table, or left or right of another one.
2. Rename, move and remove columns. Moving works by dragging the header or from its menu.
3. Choose for each column:
   - its type: text, name, date, number or counter (the types for sex and for counting men
     and women were removed on 2026-12-27);
   - whether it takes several phrases, as "Восприемники" does now;
   - whether dictation stops there or skips it, as with "Страница" now.
4. Undo all of this with Ctrl+Z, including a removed column with its values.
5. Save the columns of a table as a template, without its records.
6. Start a new table from a template. Later changes to either do not affect the other.

## Dates and numbers

Added after the founder decided on 2026-12-27 to convert them. It works only in columns
set to these types:

| Said | Date column | Number column |
| --- | --- | --- |
| двенадцатое марта тысяча восемьсот сорок седьмого года | 12.03.1847 | – |
| двенадцатое марта | 12.03 | – |
| март тысяча восемьсот сорок седьмого | 03.1847 | – |
| сорок пять | – | 45 |
| сорок пять лет | – | 45 лет |
| того же числа | того же числа | – |

The words as heard stay available among the three guesses, one key away. A missing year is
never filled in, and dates are never converted between calendars. What the app does not
understand is entered as heard. Typed text is never converted.

## Ready-made templates

The app offers these from the start. They are a proposal for the founder to correct, and
every table made from them can be changed. "Дата" is a date column in all of them, and
"Возраст", "Двор" and "Страница" are number columns. Existing tables stay as they are until
the founder changes a column's type.

| Template | Columns |
| --- | --- |
| Births | As today, with the types above |
| Marriages | №, Дата, Жених, Возраст жениха, Невеста, Возраст невесты, Поручители, Страница, Комментарий |
| Deaths | №, Пол, Дата, Имя, Фамилия, Возраст, Причина смерти, Страница, Комментарий |
| Census | №, Двор, Имя, Фамилия, Пол, Возраст, Родство, Страница, Комментарий |
| Empty | №, one text column |

## Not in this change

Sorting, find and replace, projects, deleting tables, import, Excel, a default
year for dates, counters that start at another number or restart, and templates from the earlier
test build. They keep their current release status.

There is no separate template editor. To change a template, make a table from it, adjust
the columns and save it under the same name. This replaces the independent editor in the
[data contract](../../../docs/data-contract.md), which otherwise still holds.

## Impact

- Changed capability: `tables`. New capabilities: `templates` and `dates-and-numbers`.
- The records file gets a new version. Existing tables and records stay as they are, and
  the start-up backup is made before the change. An older VoIx cannot open the file
  afterwards.
- No new packages. No CI, build or release change.
- Related issues: 6 and 7.
