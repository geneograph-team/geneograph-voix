# Current architecture

**Baseline:** default commit `ac8e9de0258a0cc418530b3dfd06cf3c47351c17`. This is a descriptive map of the
test build, not a decision to retain its technology stack. See the [source map](source-map.md)
for current code owners and dependency edges and [repository structure](repository-structure.md)
for future organizational direction.

## Stack and ownership

| Component | Current implementation / source |
| --- | --- |
| Runtime and UI | Python 3.10, Tkinter, tksheet; [SpeechSheetApp.py](../src/geneograph_voix/SpeechSheetApp.py), [Views](../src/geneograph_voix/Views/) |
| Bootstrap | [main.py](../src/geneograph_voix/main.py), model loading and warmup before opening UI |
| Audio | SoundDevice, NumPy, 16 kHz mono, audio callback and shared queue; [Audio.py](../src/geneograph_voix/Helpers/Audio.py) |
| Recognition | Faster Whisper 1.2.0 / CTranslate2; [WhisperModel.py](../src/geneograph_voix/Models/WhisperModel.py), [Devices.py](../src/geneograph_voix/Models/Devices.py) |
| Speech boundaries | RMS thresholds, short preview tail, silence and five-second commit threshold; intended Silero trimming; [Transcription.py](../src/geneograph_voix/Models/Transcription.py), [SileroVad.py](../src/geneograph_voix/Models/SileroVad.py) |
| Correction | Russian-weighted edit distance, phonetic keys, Dice similarity, candidate ranking and token merges; [GlossaryCorrection.py](../src/geneograph_voix/Models/GlossaryCorrection.py) |
| Settings and glossary state | [Config.py](../src/geneograph_voix/Models/Config.py), [Settings.py](../src/geneograph_voix/Models/Settings.py), [ModelCoefficients.py](../src/geneograph_voix/Models/ModelCoefficients.py), [GlossaryLists.py](../src/geneograph_voix/Models/GlossaryLists.py) |
| Data | pandas, local CSV and JSON |
| Packaging | [PyInstaller spec](../src/geneograph_voix/geneograph_voix.spec), [build workflow](../.github/workflows/build-application.yml), [requirements](../src/geneograph_voix/requirements.txt), [CUDA requirements](../src/geneograph_voix/requirements_cuda.txt) |

## Data flow

Microphone callback -> audio queue -> transcription worker -> preview or final
decode -> UI callback -> currently selected cell -> date parsing OR glossary
correction and optional cleanup -> append/replace -> CSV autosave/export.

The preview and final decode currently share the recognition engine. CPU
defaults to Base and CUDA to Large v3 Turbo. WebRTC VAD is listed as a dependency
but is not used in the inspected recognition path and is excluded by the
PyInstaller spec. Silero is loaded through torch.hub; activation and cached
state are suspect. Model IDs can cause initial remote downloads. No guaranteed
bundled model setup exists in the reviewed packaging.

## Persistence

- `settings.json`: app preferences and runtime/window settings.
- `templates.json`: template IDs, selected template, columns with stable
  UIDs, mapping from column UID to glossary list IDs, widths and optional
  date/append columns.
- `glossaries.json`: named lists identified by IDs, with terms.
- `data/<template-id>.csv`: one dataset per template; legacy default.csv path.

Paths are relative to the working directory. JSON writers use temporary
files and replace; CSV writes are direct. CSV loading uses pandas inference
and therefore needs round-trip testing for exact textual values. Data is
not a database; do not assume crash-safe transactions or backups.

## Maintenance and verification

The main UI class is over 1,700 lines and combines GUI, persistence, audio
lifecycle and settings. Global state crosses modules, with stale imports and
rebindings identified in [known issues](known-issues.md).

The GitHub workflow compiles Python and produces Windows/Linux artifacts.
The latest observed run on 2026-07-13 reported success; this is not evidence
of working installers, offline launch, audio or accuracy. No automated
regression test suite or published GitHub releases were found in the reviewed
baseline. macOS build instructions are not verified and its base dependency
list omits torch, imported by runtime code.

Future architecture choices will be evaluated separately, with compatibility,
performance, reliability, packaging, development cost and licensing in mind.
