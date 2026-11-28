# Known issues

Baseline for release planning. User reports and source-review findings are
separated; this document is not a duplicate GitHub issue backlog. Convert
agreed work into issues after technical research and release scoping.

## Reported by the founder / user testing

| ID | Finding |
| --- | --- |
| U1 | Large Whisper is too heavy for most testers; smaller models reduce recognition quality, and even Small was too heavy for some users. |
| U2 | Packaging is incomplete and some users could not download models. |
| U3 | Glossary correction needs improvement, including strictness settings. |
| U4 | VAD was not working. |
| U5 | Console and app both open; current UI is cumbersome. |
| U6 | Table editor and table manager need improvement. |

Testing confirmed interest, not measured production readiness. Autocomplete
and dynamic glossaries based on prior input are proposed exploration topics,
not current defects or promised features.

## Static code review findings (runtime verification pending)

| ID | Finding and implementation anchors |
| --- | --- |
| S1 | Reassigning GLOSSARY_LISTS in GlossaryLists.py can leave SpeechSheetApp.py and GlossaryListsAndMappingDialog.py with stale imported references. |
| S2 | Settings.py updates its own imported/global bindings; consumers in Language.py, ModelCoefficients.py, GlossaryCorrection.py, Config.py and SpeechSheetApp.py may keep old values. Startup/model-change selection can also use stale MODEL_KEY. |
| S3 | SileroVad.py assigns HAS_SILERO without declaring it global; Transcription.py imports the flag by value. Intended trimming may never activate. |
| S4 | SpeechSheetApp.py resolves cell selection when the final UI callback runs, not when dictation begins. Changing cells/templates during decoding risks wrong-cell insertion. Start/stop worker lifetime and pending callbacks need investigation. |
| S5 | GlossaryCorrection.py defaults missing years to the current year and two-digit years to the 2000s. Historical, partial and ambiguous dates require a deliberate policy. |
| S6 | CSV writes in SpeechSheetApp.py are non-atomic; load uses inferred pandas types (possible loss of leading zeros). Template/data schema synchronization and save-failure recovery need tests. |
| S7 | GlossaryCorrection.py can accept a candidate at the main similarity gate without checking its runner-up margin. Normalization/merging and broad correction may change legitimate rare or historical spellings. |
| S8 | Models may download during startup; torch.hub trusts an external repo and loads before UI opens. Packaging excludes some dependencies and XLSX export relies on an unlisted optional writer. Verify runtime bundles and offline model assets. |
| S9 | Main UI class is highly coupled, with shared mutable module state and broad exception handling. No tracked regression test suite found. |
| S10 | main.py loads models before GUI feedback; PyInstaller spec enables console. Build instructions and OS-specific dependencies need clean-machine validation. |

These are plausible defects/risks supported by static inspection, not a record
of reproductions or verified fixes. See [current architecture](current-architecture.md)
for source paths. Data corruption, wrong-cell writes and silent historical
normalization are high-risk regardless of patch size.

## Research questions

What recognition engine/model combination is usable on CPU-only systems?
Which VAD and segmentation strategy works for short Russian archival fields?
How can field-aware correction improve accuracy without overcorrection?
What interface and storage design best support sustained indexing? Which
components merit replacement rather than repair?
