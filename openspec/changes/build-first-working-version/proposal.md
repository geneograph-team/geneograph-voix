# Build the first working version

**Status:** approved by the founder on 2026-12-23. In progress; see [tasks](tasks.md).

## Why

The engine, the glossary approach and the main screen are chosen, but only in a
test tool and a mockup. The test build has confirmed defects in glossaries,
settings and listening. A small new app lets the founder dictate real records
early, so the remaining decisions rest on real use.

## What the founder can do with it

1. Create a table with the default church-record columns, or open an existing one.
2. Press F1 and read fields aloud, hands-free, on the CPU. Each phrase lands in
   the cell that was current when it began, and the app moves to the next field.
3. See uncertain names marked with "?" and fix them with Alt+1, 2 or 3, now or
   later with F8.
4. Type, edit, clear, add rows, undo and redo like in the mockup.
5. Close the app or lose power without losing entered records.
6. Load the lists from the test build's `glossaries.json`, choose lists per column
   and add words.
7. Export a table to CSV.

CSV export was planned for later. It is included in a simple form because records
would otherwise be locked inside an early version.

## Not in this version

Scan viewer, template editor, adding or changing columns, XLSX and import,
learning glossary, GPU, installer, trash, portable projects, voice commands, spoken
date and number conversion, global hotkeys, complete translations. They keep their
current release status.

## Impact

- New capabilities: `dictation`, `uncertain-values`, `tables`, `glossaries`.
- New code in `src/voix/`. The test build in `src/geneograph_voix/` and its files
  stay untouched.
- New tooling from [issue 15](https://github.com/geneograph-team/geneograph-voix/issues/15),
  kept small.
- No CI, build or release change.
- Related issues: 3, 4, 5, 6, 7, 9 and 15.

## Approval covers

- The scope above.
- These packages, pinned in a lock file: PySide6-Essentials 6.12, onnxruntime 1.26,
  onnx-asr 0.13, numpy and sounddevice; for development ruff, pyright, pytest and
  pytest-qt. All allow use in a GPL-3.0 app. Exact download sizes are confirmed
  before installing.
