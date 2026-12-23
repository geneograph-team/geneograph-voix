# Tasks

Each numbered step is one commit that leaves the app working. The founder can try the
app from step 4.

## 1. Foundations

- [x] 1.1 Add `pyproject.toml` and `uv.lock` for Python 3.12 with ruff, pyright strict and
  pytest covering `src/voix` and `tests`; leave the test build out of the checks.
- [x] 1.2 Document setup, run and check commands.

## 2. Tables and storage

- [x] 2.1 Edit commands with undo and redo, next field, append columns and counters.
- [x] 2.2 SQLite schema, saving each command in one transaction, start-up backup.
- [x] 2.3 CSV export with exact text and protection against spreadsheet formulas.
- [x] 2.4 Tests: exact text round trip, undo after reopening is empty, failed save,
  killed process, full disk where it can be simulated.

## 3. Window

- [x] 3.1 Toolbar, table, status line and themes from the mockup, with typed entry.
- [x] 3.2 Create, open and rename tables; all mockup keys, including Russian layout.
- [x] 3.3 Interaction tests with pytest-qt; check speed with 10,000 rows.

## 4. Dictation

- [x] 4.1 Move the search into `recognition` with alternatives and scores; test it with
  a fake model.
- [x] 4.2 Microphone, phrase splitting, start, pause and device loss.
- [x] 4.3 Bind phrases to cells; tests for moving, editing, deleting, fast reading,
  cancelling, pausing and closing during recognition.
- [x] 4.4 Replay the founder's reviewed sessions through the app's recognition and compare
  totals with the test tool (94 of 104 on the CPU).

## 5. Glossaries and checking

- [x] 5.1 Load `glossaries.json` without changing it; lists per column; add words.
- [x] 5.2 Marking rule, three alternatives, Alt+number and F8.
- [x] 5.3 Optional learning of approved names, added after the founder's first session.

## 6. Acceptance

- [x] 6.1 Run for one hour with simulated audio: no stop, no growing memory. Done on the
  CPU with looped recorded speech, fed faster than real time: listening never stopped and
  memory stayed at 1.07 GB from minute 10 on. No real microphone was used.
- [ ] 6.2 Founder session with real records: at least 100 fields, a scan viewer in front
  part of the time, some fast reading. Founder notes wrong cells, missed marks and
  needless marks.
- [ ] 6.3 Update docs, integrate the specs and archive this change.
