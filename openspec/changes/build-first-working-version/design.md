# Design

Follows the [target architecture](../../../docs/architecture.md). Only choices that
are new or were open are listed. Evidence is in
[technical research](../../../docs/technical-research.md).

## Decisions

**Runtime: ONNX Runtime with onnx-asr and our own search.** onnx-asr loads GigaAM v4
and prepares the audio; the search from `benchmarks/recognition/glossary.py` adds
glossary hints and alternatives. Released Sherpa-ONNX (2.0.4) returns one text only,
so it cannot offer the top three. The search uses private parts of onnx-asr, so the
version is pinned exactly and all access stays in one module. Reconsider Sherpa-ONNX
if it releases alternatives.

**ONNX Runtime 1.26.** This is the tested version, and its GPU build works with the
CUDA 12 drivers that newer versions no longer support. GPU support can follow without
changing the engine.

**Marking rule.** Mark a value when both are true:
- it has a word that is not in the column's glossary lists;
- the best guess leads the second by less than 2 (score difference with hints). It was 3 until the founder's
  first session showed too many needless marks.

A column without lists uses only the second condition. Fields made only of known words
were never wrong in the test. The limit is one constant, exposed later as "mark more /
mark less" if needed. Never show the score as a confidence percentage.

**Russian letters only.** The model also knows English and offered "Anna" beside "Анна",
which also caused needless marks. Its Latin pieces are removed before guesses are
compared. Latin text can still be typed.

**Learning.** On by default (decided by the founder on 2026-12-27); the settings turn it off. Only names the user typed, picked or accepted with Enter are
learned, so an unnoticed mistake cannot reinforce itself. The words go into an ordinary
list per name column, "Approved: ...", that the user can edit; the stored format does not
change. A word is dropped again if its only cell is undone or corrected in the same
session.

**Hint strength 0.5**, as tested. The menu also offers 1.0 ("Strong"), which fixed more
names in the test but broke one correct name.

**Threads.** The microphone callback only copies samples into a bounded queue. One thread
splits speech with Silero (0.6 s pause); a second recognizes phrases in order, so a slow
computer never delays noticing where a phrase began. Qt signals carry results to the main
thread. SQLite is written from the main thread in short
transactions; move it only if measurements show delays.

**Target cell.** When speech starts, the phrase joins the current run of fields. Each move
by the user starts a new run. Phrases are recognized one at a time, and each takes the run's
next field when the one before it is settled. So fast reading fills consecutive fields, noise
skips none, and moving away never redirects a phrase. An append column keeps the same field.

**Conflicts.** If the cell was edited or its row deleted after the phrase started, the
app writes nothing, keeps the text in "Last heard" and says why.

**Storage.** One SQLite file in the user's local app data folder: `tables`, `columns`,
`rows`, `cells` (text, marked, alternatives, revision), `glossaries`, `terms`,
`column_glossaries`, with a schema version. Since 2026-12-27 tables can be in folders and one
copy for emergencies replaces the dated backups. Before, a backup copy was made at start, keeping the
last ten.

**Counter.** № is calculated from the row order. It is not stored as a value. Separate counters
for men and women were removed on 2026-12-27.

**Letter case.** The engine writes lower case. Glossary words take the glossary's spelling
(case and ё only), and other words in name columns start with a capital.

**Models.** The app asks for the folder with the GigaAM v4 and Silero files and remembers
it. It never downloads anything.

**Interface.** Qt Widgets with `QTableView` over one table model. Colors come from one
module with the GeneoGraph v3.3.0 light and dark roles. All text goes through Qt
translation from the first screen; English comes first, Russian once the wording settles.

## Modules

| Module in `src/voix/` | Owns |
| --- | --- |
| `recognition` | Model loading, search, hints, alternatives, marking rule |
| `audio` | Microphone, bounded queue, phrase splitting |
| `tables` | Values, edit commands, undo and redo, counters, next field |
| `storage` | SQLite, folders, the copy for emergencies |
| `dictation` | Session, target binding, accepting or refusing results |
| `learning` | Which approved words enter the lists |
| `ui` | Window, table model, toolbar, glossary panel, palette |

`recognition`, `audio`, `tables`, `storage` and `dictation` do not import Qt widgets.

## Risks

- **Marking is tested on 104 fields and one voice**, with limits seen on the same data.
  Real use will show whether it marks too much or misses too much.
- **Fast reading** is the least proven part: recordings had 0.6 s pauses between fields.
- **Dates and long descriptions** are untested. They are entered as heard.
- **Slower computers** are untested; the search takes about 75 ms per phrase here.
