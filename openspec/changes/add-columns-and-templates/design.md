# Design

Follows the [target architecture](../../../docs/architecture.md) and the
[data contract](../../../docs/data-contract.md).

## Decisions

**Column changes are commands.** `tables.py` gets four new steps beside those for rows and
cells: insert, remove, move and change a column. They use the same path as every other
edit: saved in one transaction, then shown, then undoable. A removed column keeps its
values and glossary choices in the undo step. Undo still ends with the session; after
that, the start-up backups remain.

**Columns are known by ID.** Values, glossary choices and phrases being recognized
already use the column ID, never the label or position. So renaming and moving cannot
mix up values.

**Rules that protect records.**

| Case | Behavior |
| --- | --- |
| Removing a column with values | Says how many values go and asks first |
| Type changed on a column with values | The text stays exactly as it is; only later phrases are treated differently |
| Column with values to counter | Not possible, because the values would be hidden |
| Second sex column or second counter of a kind | Not possible, because the counts would be ambiguous |
| Male or female counter without a sex column | Allowed, stays empty, and the settings say why |
| Empty or repeated label | Not possible |
| Last column that can be dictated into | Cannot be removed, skipped or made a counter |

**During dictation.** Listening goes on. A phrase whose column is removed is not entered;
its text stays in "Last heard" with the reason, as for deleted rows. If the current
column is removed, the current cell moves to the next one. "Next field" uses the order at
the moment the phrase is entered.

**Window.** The table itself is the editor. "+" and the header menu open one small dialog
for a column: label, type and the two options. Double-clicking a header opens it too.
The header menu also has "Move left" and "Move right", so everything works from the
keyboard. After a header is dragged, the app moves the column in the table and puts Qt's
own header order back, so there is only one order.

**Templates.** One new SQLite table: ID, name and the columns as JSON, because a template
is always read and saved whole. It holds labels, types, options, widths and the IDs of
the ticked glossary lists, never records. All lists are global today; when project lists
arrive, they must be left out. A table made from a template gets new column IDs.
Ready-made templates live in the code and cannot be overwritten; saving asks for another
name. If a template has no ticked lists, the new table copies them from the open table by
label, as today.

**New table.** The dialog asks for a name and a template, starting with the one used last.

**Learned names.** The list "Approved: ..." is named after the column. After a rename it
stays ticked, and new words go into a list with the new name.

**Records file, version 2.** Opening a version 1 file adds the template table in one
transaction, after the backup. The founder already has real records in version 1, so this
gets a migration and a test now, although the rules require it only from the first public
release.

**Dates and numbers.** One module without dependencies turns number and month words into
digits by fixed rules, so the same words always give the same result. It converts every
guess of the engine. Guesses that give the same value count as one, and the first guess in
words takes the last of the three places. A day that the month does not have, or words
that do not form one number, are left as heard. "Сорок седьмого" alone is not taken for
1847.

Number and month words are given to the engine as hints in these columns. They must not
switch off the "?" though: "двенадцатое" and "тринадцатое" are both known words. Here a
field is marked when guesses with different values are close, whatever the glossary says.

## Risks

- Almost no dates or numbers were in the recorded sessions, so their accuracy is unknown.
  The founder's session in step 5 must include them.

- A wrong step could lose a column's values. Tests compare the reopened file with the
  table on screen after every kind of change, undo and redo, and after a failed save.
- The founder may want other ready-made columns. They are data, easy to change.
