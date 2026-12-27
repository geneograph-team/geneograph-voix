# GeneoGraph Voice Indexer

VoIx is a free, open-source desktop application for voice-driven archival
indexing. Dictate names, dates and other information from historical records
directly into customizable tables, with local speech recognition and
column-specific glossary correction.

**Status:** the first version is complete and being tested; nothing is released yet.
It runs on 64-bit Windows 10 (version 1809 or later) and 11. A version for Macs with Apple
Silicon works with a real microphone on the founder's Mac. macOS 14 is the intended minimum,
but only macOS 26 has been tried.

## Documentation

- [Product vision](docs/product-vision.md)
- [Current features](docs/current-features.md)
- [Current architecture (test build)](docs/current-architecture.md)
- [Target architecture](docs/architecture.md)
- [Logical data contract](docs/data-contract.md)
- [Known issues](docs/known-issues.md)
- [Release requirements](docs/release-requirements.md)
- [Technical research and candidate architecture](docs/technical-research.md)
- [Recommended coding principles](docs/coding-principles.md)
- [Documentation architecture](docs/documentation-architecture.md)
- [Repository structure and future direction](docs/repository-structure.md)
- [Source map](docs/source-map.md)
- [AI-assisted development workflow](docs/development-workflow.md)
- [OpenSpec workflow](openspec/README.md)
- [Testing](tests/README.md) and [benchmarks](benchmarks/README.md)
- [Contributor and agent guidelines](AGENTS.md)
- [Git branching model](docs/git-branching-model.md) and
  [commit style](docs/git-commit-style.md)

VoIx is developed with AI assistance under human maintainer oversight. See the development workflow for review, verification and attribution expectations.

## Using VoIx

The installer contains everything, including the speech model, and works without the
internet or administrator rights. It is not signed, because certificates cost money, so
Windows may warn about an unknown publisher: choose **More info**, then **Run anyway**.
Your voice and records stay on your computer.

On a Mac, open the `.dmg` file and drag GeneoGraph VoIx to **Applications**. The first start is refused,
because Apple does not know the publisher: open **System Settings**, **Privacy & Security**, and
choose **Open Anyway**. When you first listen, allow VoIx to use the microphone.

Click a cell, press F1 and read. Each phrase goes into the current cell, and the next
field is selected by itself. The button at the top left shows whether VoIx is listening. Its
wave moves with the sound, and a small one appears in the cell that receives the phrase. A
flat line while you read means that no sound arrives.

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

To read scans in the same window, choose a layout with the buttons beside **Glossary**, then
**Open folder** or **Open image** (JPEG, PNG, TIFF, BMP, WebP). Files are only read. Drag
the scan to move it, or turn the wheel with Shift to scroll. The arrows at its left and right
edge turn pages. The app remembers the last page on this computer. Scans in PDF are not supported yet.

**Settings** (the gear) has the interface language (English, Russian, Ukrainian), theme, text
size, microphone, speech recognition on a graphics card (only on Windows) and updates. **Glossary strength**
there sets how much your lists influence recognition. Changes apply at once. Try **Strong** if
names from your lists are still often wrong.

**Glossary** shows the word lists for the column of the current cell. Turn on the lists with
words you read there, and VoIx hears those words better. The arrow beside a list opens its
words, where you can find, add and remove them. **New list…** makes a list, turns it on for
this column and opens it.

Turn on **Learn names I approve** in the settings to let the app remember names you type, pick
or accept with Enter. They appear in lists called "Approved: ...", where you can remove them.

Right-click a row to insert or delete rows, and a column's name to change, move, sort or
remove it. In columns of the type Date or Number, spoken words are written in digits. Every
column's type and options can be changed at any time, also with **Column settings…** in the
glossary panel. Counters number the records by themselves. To type or dictate in one,
double-click its cell and choose another type; the numbers so far stay.

For a book of one year, open the settings of the date column and turn on **Add this year if only
day and month are given**. A year you say or type yourself always wins. Templates do not keep the
year.

To read long text in full, right-click the column's name and choose **Wrap long text**.

Text columns do the same inside a sentence, but keep words like "первый" and "один". They also
write spoken punctuation, such as "запятая" or "точка", as marks. Both can be turned off in the
settings, and the words as spoken stay among the guesses.

New phrases replace the text of a filled cell. To add them instead, right-click the column's name
and choose **Add phrases instead of replacing**. Such a column stays in its cell until you press
Enter.

To add several rows or columns, enter the number before **+ Row** or **+ Column** at the
bottom. **Open** shows your tables. Make folders for them and drag tables where they belong;
the "…" button and the right mouse button rename, move and delete. Deleted tables stay in the
trash. **New table…** there makes one in the selected folder. **•••** has import.

**Templates** in the toolbar shows all sets of columns for new tables. Change, copy, rename or
delete any of them, also the ready-made ones, or start one from the columns of the open table.
Changes to a template never touch existing tables.

VoIx uses the internet only if you ask it to check for updates.

Records are saved after every change in `%LOCALAPPDATA%\GeneoGraph\VoIx\voix.db`, on a Mac in
`~/Library/Application Support/GeneoGraph/VoIx/voix.db`. One copy
beside it, never much older than five minutes, is there for emergencies: if the file is ever
damaged, VoIx offers to restore the copy when it starts. To keep records elsewhere, export
them. Uninstalling keeps everything. If something fails, details are in `errors.log` in the
same folder.

## Development

The app lives in `src/voix` and needs [uv](https://docs.astral.sh/uv/):

```powershell
uv sync --locked
uv run voix
```

Without the installer, choose the folder with the speech models on the first F1. It must
contain `gigaam-v4` and `silero-vad`. This downloads about 730 MB, on a Mac 260 MB, and checks
every file:

```powershell
uv run --locked packaging/models.py <models folder>
```

Set `VOIX_DATA` to another folder to keep test records apart from real ones.

Build the installer into `dist` with [Inno Setup 7](https://jrsoftware.org/isinfo.php) and
those models:

```powershell
uv run --locked packaging/build.py --models <models folder> --inno <Inno Setup folder>
```

On a Mac with Apple Silicon, build the disk image into `dist`. It needs no paid certificate and
leaves out the model for graphics cards:

```sh
uv run --locked packaging/build_mac.py --models <models folder>
```

On GitHub, **Actions**, **Test and build** does all of this for both systems, by hand or for a tag such
as `voix-v0.2.0`. It also checks that the packed apps start and recognize speech made by the
computer. The installers stay on the page of the run for 3 days; nothing is published.

Checks:

```powershell
uv run ruff format --check
uv run ruff check
uv run pyright
uv run pytest
```

They cover the new code only; the test build in `src/geneograph_voix` is kept as
reference and is not checked.

## Test build

The build instructions below describe the existing test build. They are
retained for reference; clean installations and packaged startup on each
platform have not been verified as part of this documentation review.

## Requirements

- Python 3.10

## Build

### Windows

Configure virtual environment:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\activate
```

Install dependencies:

```powershell
pip install -r requirements.txt --cache-dir .pip
pip install -r src\geneograph_voix\requirements.txt --cache-dir .pip
pip install -r src\geneograph_voix\requirements_cuda.txt --cache-dir .pip
```

Pack modules:

```powershell
pyinstaller --clean --noconfirm --distpath dist --workpath build src\geneograph_voix\geneograph_voix.spec
```

Deactivate virtual environment:

```powershell
deactivate
```

### macOS

Configure virtual environment:

```sh
python3 -m venv .venv
chmod +x .venv/bin/activate
./.venv/bin/activate
```

Install dependencies:

```sh
python3 -m pip install -r requirements.txt --cache-dir .pip
python3 -m pip install -r src/geneograph_voix/requirements.txt --cache-dir .pip
```

Pack modules:

```sh
pyinstaller src/geneograph_voix/geneograph_voix.spec
```

Deactivate virtual environment:

```sh
deactivate
```

## License

Contents of this repository licensed under terms of the __GNU GPL 3 license__ unless otherwise specified. See [LICENSE.txt](./LICENSE.txt) file for details
