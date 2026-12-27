# User guide

How to use VoIx. For what it is and where to get it, see the [README](../README.md).

## Install

The installer contains everything, including the speech model, and works without the
internet or administrator rights. It is not signed, because certificates cost money, so
Windows may warn about an unknown publisher: choose **More info**, then **Run anyway**.
Your voice and records stay on your computer.

On a Mac, open the `.dmg` file and drag GeneoGraph VoIx to **Applications**. The first start is refused,
because Apple does not know the publisher: open **System Settings**, **Privacy & Security**, and
choose **Open Anyway**. When you first listen, allow VoIx to use the microphone.

## Dictate

Click a cell, press F1 and read. Each phrase goes into the current cell, and the next
field is selected by itself. The button at the top left shows whether VoIx is listening. Its
wave moves with the sound, and a small one appears in the cell that receives the phrase. A
flat line while you read means that no sound arrives.

## Keys

| Key | Action |
| --- | --- |
| F1 | Start or pause listening |
| Alt+1, 2, 3 | Choose one of the guesses for the last value |
| F8 | Go through the values marked "?" |
| Enter | Accept a marked value, or go to the next field |
| Tab, Shift+Tab | Next or previous field |
| F2 or typing | Edit the cell |
| Delete | Empty the selected cells |
| Esc | Forget phrases not entered yet, or stop checking |
| Ctrl+Z, Ctrl+Y | Undo, redo |
| Ctrl+N, Ctrl+O, Ctrl+E | New table, open a table, export |
| Ctrl+Comma | Settings |
| F6 | Move between the table, the toolbar and the scan |
| Ctrl+Page Down, Ctrl+Page Up | Next or previous page of the scan |
| Ctrl+Plus, Ctrl+Minus | Zoom the scan; the mouse wheel zooms at the pointer |
| Ctrl+0 | Fit the scan to the width, again for the whole page |
| Ctrl+R, Ctrl+Shift+R | Turn the scan right or left |

On a Mac, press Cmd instead of Ctrl and Option instead of Alt. Hold Fn for the F keys, for
example Fn+F1, or turn on **Use F1, F2, etc. keys as standard function keys** in the keyboard
settings of macOS. Both delete keys empty cells. Page Up and Page Down are Fn with the up
and down arrows.

## Read scans beside the table

To read scans in the same window, choose a layout with the buttons beside **Glossary**, then
**Open folder** or **Open image** (JPEG, PNG, TIFF, BMP, WebP). Files are only read. Drag
the scan to move it, or turn the wheel with Shift to scroll. The arrows at its left and right
edge turn pages. The app remembers the last page on this computer. Scans in PDF are not supported yet.

## Settings

**Settings** (the gear) has the interface language (English, Russian, Ukrainian), theme, text
size, microphone, speech recognition on a graphics card (only on Windows) and updates. **Glossary strength**
there sets how much your lists influence recognition. Changes apply at once. Try **Strong** if
names from your lists are still often wrong.

## Teach it the words of your records

**Glossary** shows the word lists for the column of the current cell. Turn on the lists with
words you read there, and VoIx hears those words better. The arrow beside a list opens its
words, where you can find, add and remove them. **New list…** makes a list, turns it on for
this column and opens it.

Turn on **Learn names I approve** in the settings to let the app remember names you type, pick
or accept with Enter. They appear in lists called "Approved: ...", where you can remove them.

## Set up columns

Right-click a row to insert or delete rows, and a column's name to change, move, sort or
remove it. In columns of the type Date or Number, spoken words are written in digits. Every
column's type and options can be changed at any time, also with **Column settings…** in the
glossary panel. Counters number the records by themselves. To type or dictate in one,
double-click its cell and choose another type; the numbers so far stay.

For a book of one year, open the settings of the date column and turn on **Add this year if only
day and month are given**. A year you say or type yourself always wins. Templates do not keep the
year.

To read long text in full, right-click the column's name and choose **Wrap long text**.

Text columns write numbers in digits inside a sentence too, but keep words like "первый" and "один". They also
write spoken punctuation, such as "запятая" or "точка", as marks. Both can be turned off in the
settings, and the words as spoken stay among the guesses.

New phrases replace the text of a filled cell. To add them instead, right-click the column's name
and choose **Add phrases instead of replacing**. Such a column stays in its cell until you press
Enter.

## Rows, tables and folders

To add several rows or columns, enter the number before **+ Row** or **+ Column** at the
bottom. **Open** shows your tables. Make folders for them and drag tables where they belong;
the "…" button and the right mouse button rename, move and delete. Deleted tables stay in the
trash. **New table…** there makes one in the selected folder. **•••** has import.

## Templates

**Templates** in the toolbar shows all sets of columns for new tables. Change, copy, rename or
delete any of them, also the ready-made ones, or start one from the columns of the open table.
Changes to a template never touch existing tables.

## Your data

VoIx uses the internet only if you ask it to check for updates.

Records are saved after every change in `%LOCALAPPDATA%\GeneoGraph\VoIx\voix.db`, on a Mac in
`~/Library/Application Support/GeneoGraph/VoIx/voix.db`. One copy
beside it, never much older than five minutes, is there for emergencies: if the file is ever
damaged, VoIx offers to restore the copy when it starts. To keep records elsewhere, export
them. Uninstalling keeps everything. If something fails, details are in `errors.log` in the
same folder.
