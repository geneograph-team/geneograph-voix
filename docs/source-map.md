# Source map

Current test-build navigation for contributors and coding agents. Source
baseline: `3b5fba19e7400a7bd4a6e8fbe4e658cbd96dbc59` (application code unchanged from the original
release-planning baseline). Paths below are relative to
`src/geneograph_voix/` unless stated. This is an ownership map of actual
code, including mixed responsibilities, not a claim that behavior is correct.
Verify the relevant source before editing. See [current architecture](current-architecture.md)
for stack and data formats and [repository structure](repository-structure.md)
for proposed future boundaries.

The new app in `src/voix/` is mapped in
[its design](../openspec/changes/build-first-working-version/design.md#modules); the scan
viewer (`scans.py`, `ui/viewer.py`) in
[its own](../openspec/changes/add-scan-viewer/design.md). Added since:

| Module | Owns |
| --- | --- |
| `numbers.py` | Spoken dates and numbers in digits |
| `punctuation.py` | Spoken punctuation as marks; joining the phrases of a cell |
| `templates.py` | Ready-made templates |
| `exchange.py` | Reading and writing CSV and Excel |
| `learning.py` | Glossary lists of approved names |
| `language.py`, `languages/` | Interface texts in Russian and Ukrainian; the English text is the key |
| `runtime.py` | ONNX Runtime with its telemetry off |
| `system.py` | What differs between Windows and macOS: font, key names, folder of the installed app |
| `updates.py` | The optional look at the latest GitHub release |
| `ui/columns.py`, `ui/dialogs.py` | Column settings; new table, folders with tables, import |
| `ui/templates.py` | The templates window: all templates and the columns of each |
| `ui/check.py` | The button that leads through the doubtful values |
| `ui/glossary.py` | The glossary panel: lists for the current column, and the words of one list |
| `ui/icons.py` | Line icons, drawn in the colors of the theme |
| `ui/listen.py` | The listening button and the sound wave, also drawn in the receiving cell |
| `ui/permission.py` | The microphone permission of macOS |
| `ui/parts.py` | Controls that several windows share: switch, setting line, card |
| `ui/settings.py` | The settings window; `Window.apply_settings` applies each change at once |

## Source owners and entry points

| Concern | Existing source and starting symbols |
| --- | --- |
| Startup and initialization | `main.py`: cache setup, settings read/apply, model load/warmup, Tk startup |
| Main shell and table state | `SpeechSheetApp.py`: `SpeechSheetApp.__init__`, sheet event bindings, header and selection state |
| Table schema and template switching | `SpeechSheetApp.py`: `_set_active_template`, `_persist_column_order_to_template`, `_rebuild_sheet`, `_column_uid_for_index` |
| Template manager | `Views/TemplateManagerDialog.py`: create/open/duplicate/delete; `Models/GlossaryLists.py`: template file and IDs |
| Spreadsheet interactions | `Models/SheetConfig.py`: bindings; `SpeechSheetApp.py`: row/column edits and keyboard dispatch |
| Audio capture | `Helpers/Audio.py`: AUDIO_QUEUE, audio_callback, rms_db, is_silence; `SpeechSheetApp.py`: audio_capture_thread |
| Recording lifecycle and segmentation | `SpeechSheetApp.py`: start_listening, stop_listening, transcribe_thread, reset_audio_state, tail/commit buffers |
| VAD and thresholds | `Models/SileroVad.py`: _load_silero_vad, _silero_vad_trim; `Models/ModelCoefficients.py`: _silero_params_for, _energy_gate_db, _no_speech_thresholds |
| Engine and device | `Models/WhisperModel.py`: _load_whisper_model, fw_transcribe, _warmup_model; `Models/Devices.py`: DEVICE, compute types, threads |
| Recognition policy | `Models/Transcription.py`: transcribe_buffer, transcribe_buffer_commit; `Helpers/Language.py`: _effective_language, looks_like_outro |
| Glossary lists and mapping | `Models/GlossaryLists.py`: load/save lists and template records; `Views/GlossaryListsAndMappingDialog.py`: term edits, _commit_mapping_to_disk, _save_all; `SpeechSheetApp.py`: _lists_terms_for_column_uid |
| Glossary matching and caches | `Models/GlossaryCorrection.py`: correct_text_for_column, _best_two_candidates, _best_two_cached, _should_correct_from_norm, _clear_best_caches |
| Field processing and insertion | `SpeechSheetApp.py`: add_text_to_cell, _is_date_column, _is_append_column; `Models/GlossaryCorrection.py`: normalize_date; `Helpers/Audio.py`: clean_person_field; `Helpers/Language.py`: punctuation cleanup |
| Automatic numbering | `SpeechSheetApp.py`: auto_numerate, _gender_of_name; `Models/Config.py`: MALE_EXCEPTIONS |
| Settings | `Views/SettingsDialog.py`, DateColumnsDialog.py, AppendColumnsDialog.py; `SpeechSheetApp.py`: _current_settings, apply_settings; `Models/Settings.py`: _read_settings_from_file, _apply_settings_to_globals, _save_settings_file |
| Save/load/export | `SpeechSheetApp.py`: save_data, load_data, export_data, _autosave_tick, on_close; `Models/GlossaryLists.py`: _data_path_for_template, JSON writers |
| UI appearance and geometry | `Views/Palette.py`, `Views/Styles.py`, `Helpers/Screen.py`, `Helpers/Resources.py`, `assets/` and main app geometry/zoom methods |
| Model cache paths | `Models/Cache.py`: _prepare_frozen_caches; `rthooks/rt_env.py` is a runtime-environment helper (verify actual packaging registration) |
| Distribution | `geneograph_voix.spec`, `requirements.txt`, `requirements_cuda.txt`, `rthooks/`; root requirements.txt, prep_assets.py and .github/workflows/build-application.yml |

## Critical execution paths

- **Startup:** main.py imports modules, prepares cache and data paths, reads
  settings, loads Silero and Whisper, warms up, then constructs Tk and
  SpeechSheetApp. Import-time state can precede settings application.
- **Dictation:** sounddevice callback -> AUDIO_QUEUE -> transcribe_thread
  -> preview/final decode in Transcription -> WhisperModel -> Tk after callback
  -> add_text_to_cell -> date normalization OR glossary and name/punctuation
  cleanup -> append/replace. Current selection is resolved at callback time.
  For changes, trace thread/session lifetime, stale callbacks and selection
  or template switches; do not assume destination is captured at speech start.
- **Glossaries:** JSON lists + active template column-UID mappings ->
  _lists_terms_for_column_uid -> GLOSSARIES synthetic column key ->
  correct_text_for_column and candidate caches. Editor save reloads mappings
  and clears best-candidate caches. Reload/rebinding and invalidation need
  explicit verification.
- **Settings:** dialog -> apply_settings -> _apply_settings_to_globals ->
  preference persistence, possible engine reload and per-template updates.
  Several consumers use direct imported bindings, so a saved preference does
  not prove the running engine uses it.
- **Persistence:** active template ID selects a CSV; column definitions and
  mappings live in templates.json, glossary terms in glossaries.json and
  preferences in settings.json. Save/load, reorder, duplicate, delete and
  export have coupled paths. Check exact text preservation and failure cases.
- **Packaging:** root build dependency list and app requirements -> PyInstaller
  spec -> one-folder bundle -> startup/model cache. CI currently builds
  Windows/Linux artifacts; neither packaging nor first-launch offline behavior
  is established by a successful build.

## Cross-cutting state and hazards

Config, Settings, ModelCoefficients, GlossaryLists, GlossaryCorrection,
WhisperModel, SileroVad and Audio carry shared mutable state. Distinguish
module-owned values from imported snapshots. Trace all readers and writers
before changing a binding or cache. See [known issues](known-issues.md)
for known defects; do not duplicate that backlog here.

Runtime files and model caches are not source assets. Do not commit user
records, local glossaries, recordings or downloaded model artifacts.

Update this map in the same logical change when source ownership, entry
points or important lifecycle/dependency edges change. Prefer stable symbols
and paths over line numbers or exhaustive function listings.
