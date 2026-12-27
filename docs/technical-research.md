# Technical research and candidate architecture

**Status (2026-11-28, recognition evidence updated 2026-12-23):** preliminary
desk research and founder-approved directions consolidated. This register owns technology candidates and evidence;
[architecture](architecture.md) and [data contract](data-contract.md) own approved
target decisions. This is not verified implementation, an approved roadmap or
permission to start an unscoped rewrite.
See [product vision](product-vision.md) for scope and
[release requirements](release-requirements.md) for gates. The current
implementation is documented separately in [current architecture](current-architecture.md).
Issue tasks remain open; this document does not close research.

## Decision and evidence register

| Area | Leading candidate or direction | Alternatives / evidence needed | Issue |
| --- | --- | --- | --- |
| Recognition | Russian only. **Decided 2026-12-23: GigaAM v4 RNN-T on complete phrases** ([results](#founder-dictation-test-2026-12-23)) | Proposed runtime: ONNX Runtime with onnx-asr and our own search ([why](#glossary-test-2026-12-23)). Open: plain or punctuated output, The runtime must support glossary hints and return alternatives. Whisper and GigaAM Multilingual v2 dropped | [#3](https://github.com/geneograph-team/geneograph-voix/issues/3) |
| Stack | Python + PySide6 Qt Widgets; Python 3.12/3.13 candidates; PySide6 6.12.x proposed | C# + WPF fallback; validate Windows 10/11, Qt table, threading and packaging | [#4](https://github.com/geneograph-team/geneograph-voix/issues/4) |
| Vocabulary | **Decided 2026-12-23: give the engine the column's glossary words while it searches, and offer its top three alternatives for a quick fix** ([results](#glossary-test-2026-12-23)). No automatic replacement afterwards | Strength is a user setting: normal 0.5, strong 1.0. Open: column-specific lists, larger glossaries, when to mark a field uncertain, adaptive vocabulary | [#5](https://github.com/geneograph-team/geneograph-voix/issues/5) |
| Workspace | Project tables/global configuration-only templates, keyboard-first navigation, configurable uncertainty, temporary image preview | QTableView/model/delegates, QSplitter, native image rendering, theme palette mapping; exact layout/format scope pending | [#6](https://github.com/geneograph-team/geneograph-voix/issues/6) |
| Storage | One managed SQLite database via sqlite3; portable projects after the first release | Flexible cell schema vs row payload, transaction/backup/import policy; no legacy compatibility required | [#7](https://github.com/geneograph-team/geneograph-voix/issues/7) |
| Distribution | **Decided 2026-12-27: one offline installer with one model.** No portable edition or model packs; optional update notifications | Built with PyInstaller one-folder and Inno Setup (`packaging/`); no paid signing; clean Windows 10 and 11 computers untested. A macOS disk image exists ([change](../openspec/changes/add-macos-version/proposal.md)) | [#8](https://github.com/geneograph-team/geneograph-voix/issues/8) |
| Audio | SoundDevice/PortAudio, minimal NumPy preparation, Silero ONNX splitting continuous speech into phrases; proposed without native streaming | Qt Multimedia, WebRTC/TEN VAD as comparators; benchmark boundaries, lifecycle and resource use | [#9](https://github.com/geneograph-team/geneograph-voix/issues/9) |
| Compute | **Decided 2026-12-27: the processor by default, any graphics card through DirectML as a choice** ([results](#graphics-card-test-2026-12-27)) | One runtime package for both. CUDA was faster but needs more than 1 GB of extra files. Untested on AMD and Intel cards | [#10](https://github.com/geneograph-team/geneograph-voix/issues/10) |
| Localization and themes | English/Russian/Ukrainian P0; Polish P1; Light/Dark/System, live themes, independent UI language | One JSON file per language with the English text as key; the window is rebuilt on a change of language or text size | [#12](https://github.com/geneograph-team/geneograph-voix/issues/12) |

The founder reports successful Whisper Large recognition on RTX 4070 Ti and
slower inference on i7-12700KF. That report is qualitative; the
[dictation test](#founder-dictation-test-2026-12-23) below is the controlled comparison. Published ASR benchmarks discussed in #3 use
different corpora and hardware, not our short archival field workflow.
No comparative GUI prototypes, database workloads, GPU builds or clean
installers have been tested in this research.
Do not treat ratings, proposed parameter sweeps or third-party WER as release
thresholds. Individual model and runtime redistribution rights remain open.

## Founder dictation test (2026-12-23)

Measured with the [speech engine test](../benchmarks/recognition/README.md) on
the founder's own hands-free dictation. The founder marked right texts without
seeing engine names. Three sessions, about four minutes, 106 phrases; 104 scored
fields, of which 103 were names.

| Engine | Fully right | 95% range | Typical time per phrase |
| --- | --- | --- | --- |
| GigaAM v4, GPU fp16 | 91 (88%) | 80–93% | 14–20 ms |
| GigaAM Multilingual v2, GPU fp16 | 90 (87%) | 79–92% | 24–27 ms |
| GigaAM v4 punctuated, GPU fp16 | 89 (86%) | 78–91% | 16–20 ms |
| GigaAM v4, CPU int8 | 88 (85%) | 76–90% | 42–62 ms |
| GigaAM v4 punctuated, CPU int8 | 88 (85%) | 76–90% | 49–64 ms |
| Whisper Large v3, GPU float16 | 77 (74%) | 65–82% | 261–277 ms |

Times are medians of the two longer sessions on i7-12700KF and RTX 4070 Ti
(driver 560.94, ONNX Runtime 1.26, onnx-asr 0.13, faster-whisper 1.2.1). They
exclude the 0.6 s pause that ends a phrase. Peak process memory was about 0.4 GB
for v4 on CPU, 1.1 GB for v4 on GPU and 3.2 GB for Whisper. Letter errors in the
longest session were 2.0–3.3% for GigaAM and 6.1% for Whisper.

**Decision:** GigaAM v4 is the recognition engine, on CPU and GPU. Whisper is
dropped as less accurate and slower; Multilingual v2 because it was no better
than v4 at about three times the size. Differences between the GigaAM variants
are too small to rank them.

Two of 106 phrases were cut or joined wrongly by Silero with a 0.6 s pause. No
phrase was marked as stray speech or noise, and no quieter sounds were flagged.

**Limits:** one speaker and microphone, almost only names, short sessions. Dates,
long descriptions, stray speech, long sessions, low-end CPUs and live
segmentation remain untested. No glossary or correction was applied, and Whisper
ran without the test build's extra filters.

## Glossary test (2026-12-23)

The [glossary test](../benchmarks/recognition/README.md#glossary-test) replayed
the same 104 fields with the founder's private glossary (about 220 entries, all
lists used for every field). The glossary covers 54 fields completely; the other
50 show whether it damages names it does not contain. `ё` and `е` count as the
same.

| GigaAM v4 variant | Right, CPU int8 | Fixed / broken | Right, GPU fp16 | Fixed / broken |
| --- | --- | --- | --- | --- |
| Plain | 88 | – | 91 | – |
| Test build's text rules, strictness 3 | 87 | 4 / 5 | 90 | 4 / 5 |
| Test build's text rules, strictness 4 (founder's setting) | 89 | 9 / 8 | 90 | 7 / 8 |
| Strictness 4, only changes the engine also heard | 93 | 8 / 3 | 94 | 6 / 3 |
| Wider search, no glossary | 91 | 3 / 0 | 95 | 4 / 0 |
| **Wider search with glossary hints, 0.5 per letter** | **94** | **6 / 0** | **96** | **5 / 0** |
| Same, 1.0 per letter | 96 | 9 / 1 | 98 | 8 / 1 |
| Same, 1.5 per letter | 94 | 10 / 4 | 96 | 9 / 4 |

- Text-only correction gains almost nothing: every name it broke was outside the
  glossary and had been recognized correctly.
- Hints of 0.5 were chosen as the main setting before the run. 1.0 did best, but
  that was seen on the same data and needs new recordings to confirm.
- With hints of 0.5, the right text was among the first three alternatives in 103
  of 104 fields on both models. This supports one-key correction from a short list.
- **Decision:** glossary hints during recognition plus a top-three list replace the
  test build's correction rules. Its text matcher will not be carried over.
- The search took about 75 ms per phrase on the CPU and 50 ms on the GPU, in
  unoptimized Python and in addition to the encoder.

**Learning glossary (exploratory).** The same fields were replayed in order, and
each finished field taught its words to the fields after it (hints 0.5):

| Hints from | Right, CPU | Right, GPU |
| --- | --- | --- |
| Nothing (wider search only) | 91 | 95 |
| Private glossary | 94 | 96 |
| Learned words only | 91 | 95 |
| Both | 94 | 96 |

Learning broke nothing, even when wrong engine output was learned unchecked, but
it also fixed nothing: only 4 of 104 fields repeated words entered earlier, and
those were already right. The sessions are too short to show a benefit. They
taught 117 words, 61 of them missing from the private glossary. Next, measure how
often names repeat in real tables and test a longer session. Learned errors that
reinforce themselves remain a risk at larger scale.

**Marking uncertain fields.** The same fields with hints of 0.5; 10 were wrong on the
CPU and 8 on the GPU:

| Mark a field when | CPU: marked, errors caught | GPU: marked, errors caught |
| --- | --- | --- |
| It has a word outside the glossary | 54, 10 of 10 | 54, 8 of 8 |
| The best guess leads by less than 3 | 22, 8 of 10 | 21, 6 of 8 |
| **Both** | **21, 8 of 10** | **20, 6 of 8** |
| Both, with a lead below 4 | 26, 9 of 10 | 24, 7 of 8 |

The lead is the score difference to the second guess, including hints. No field made
only of glossary words was wrong, so a more complete glossary also means fewer marks.
The limits were compared on the same data and need new recordings. With limits taken
only from the other sessions, the lead rule marked 16 and 19 fields and caught 7 of 10
and 4 of 8.

**Strength as a setting.** Replayed through the app on the CPU with its current marking
limit and Russian letters only (2026-12-27):

| Strength | Right | Right text in top three | Marked | Needless | Errors caught |
| --- | --- | --- | --- | --- | --- |
| 0.25 | 94 | 102 | 11 | 5 | 6 of 10 |
| **0.5, normal** | **94** | **103** | **13** | **6** | **7 of 10** |
| 1.0, strong | 96 | 104 | 11 | 6 | 5 of 8 |

Strong leaves the same number of wrong fields unmarked (3) as normal. 0.25 has no
advantage, so it is not offered.

**Marking limit lowered to 2.** The founder's first session with the app showed needless
marks, so the same 104 fields were replayed through the app on the CPU:

| Limit | All lists: needless marks, mistakes caught | No lists: needless marks, mistakes caught |
| --- | --- | --- |
| 3 | 13, 8 of 10 | 34, 9 of 13 |
| 2.5 | 10, 8 of 10 | 21, 9 of 13 |
| 2 (chosen) | 6, 7 of 10 | 16, 9 of 13 |

These are the recordings the first limit came from, so new sessions must confirm it.

**Runtime.** Released Sherpa-ONNX (2.0.4, checked 2026-12-23) returns one text per phrase
and no alternatives; a [proposed change](https://github.com/k2-fsa/sherpa-onnx/pull/3953)
is not merged. Its hints were therefore not run. The first working version uses ONNX
Runtime with onnx-asr and our own search; see the
[proposed plan](../openspec/changes/build-first-working-version/proposal.md).

**Limits:** the limits of the dictation test apply. In addition, the CPU and GPU
runs use the same recordings, and column-specific lists and larger glossaries are
untested. onnx-asr has no such search, so the test uses its own; Sherpa-ONNX's
hotwords work on a similar principle but were not measured.

## Graphics card test (2026-12-27)

The 104 reviewed fields again, with the founder's glossary, through the app's own
engine on an i7-12700KF and an RTX 4070 Ti. "Phrase" is the median time from sound to
three guesses, including the search on the processor.

| Encoder | Right | Among three | Phrase |
| --- | --- | --- | --- |
| Processor, int8 (default) | 94 | 103 | 192 ms |
| DirectML, fp16, filled up to 10 s | 95 | 103 | 99 ms |
| DirectML, fp16, filled up to whole seconds | 95 | - | 291 ms |
| DirectML, int8, filled up to 10 s | 92 | - | 135 ms |

- DirectML prepares again whenever the length changes, so every phrase is filled up to
  10 seconds (longer ones to 20 or 30).
- It rejects the `allowzero` flag on the model's Reshape steps. The app clears the flag
  while loading; the model never has empty data, and the output equals the processor's.
- The fp16 encoder adds 474 MB. The founder chose to include it in the installer.
- `DirectML.dll` is covered by Microsoft's license terms, which allow distribution inside
  applications for Windows but are not open source. `packaging/THIRD-PARTY.txt` says so.

**Limits:** one computer and one card. The times vary between runs, and the accuracy
differences are one or two fields.

## Published recognition evidence (2026-12-23)

Published results, not VoIx measurements. None covers archival names or short
dictated fields.

| Model | WER, Russian LibriSpeech | Speed on CPU / GPU (times real time) |
| --- | --- | --- |
| GigaAM v4 RNN-T, raw output | 4.17% | 39 / 164 |
| GigaAM v4 RNN-T, punctuated output | 4.67% | 39 / 158 |
| GigaAM v3 RNN-T | 4.37% | 38 / 119 |
| GigaAM Multilingual v2 RNN-T | 3.58% | 23 / 131 |
| Whisper Large v3 Turbo | 10.10% | not listed / 35 (FP32) |
| Whisper Base | 38.31% | 27 / 80 |

Source: [onnx-asr comparison](https://github.com/istupakov/onnx-asr/blob/main/docs/comparison.md),
onnx-asr rows, Ryzen 7 9800X3D and RTX 5070 Ti.

- In the [GigaAM team's evaluation](https://github.com/salute-developers/GigaAM/blob/main/evaluation.md),
  v4 RNN-T averages 5.99% WER on complete phrases and 7.85% streaming with
  640 ms chunks.
- Sherpa-ONNX [merged offline v4 RNN-T](https://github.com/k2-fsa/sherpa-onnx/pull/4344)
  with punctuated output on 2026-11-29 (about 160 MB). Its
  [streaming support](https://github.com/k2-fsa/sherpa-onnx/pull/4329) is open.
- Sherpa's NeMo transducer decoder accepts hotwords with
  `modified_beam_search`; the effect on names is unmeasured.
- GigaAM v4 is MIT-licensed and covers Russian and English.
- Qt 6.12 is the [last release supporting Windows 10](https://www.qt.io/blog/windows-10-eol-plans-in-qt),
  with [standard support listed to 2031-09-30](https://doc.qt.io/qt-6.12/qt-releases.html).

Continuous listening does not require a streaming model: voice detection can
split live speech into phrases. The runtime choice remains open.

## Functional continuity evidence

A founder-provided current-build user guide (20 pages, reviewed 2026-11-28)
illustrates continuous listening with mouse/keyboard navigation (p. 3),
row/column editing (pp. 4–6), a split-word recognition failure and glossary
mapping (pp. 7–10), separate male/female counters (p. 12), UI scale (p. 13),
long-field append mode (pp. 14–16), column-width reset (pp. 16–17), and
header-based spreadsheet import (pp. 19–20). These are qualitative workflow
observations, not independent runtime tests. The guide and screenshots remain
private. Updated issues #3, #5, #6, #7 and #9 contain the scoped acceptance
work. Preserve the useful workflows, not legacy storage or fixed five-second
recognition behavior.

## Candidate implementation details

See [target architecture](architecture.md) for approved component boundaries and
execution model. The implementation details below remain subject to experiments.

### Recognition and hardware

Separate runtime, model identifier/version, compute provider/device and
precision. Runtime adapters expose actual capabilities (streaming,
endpointing, hotwords, supported devices/precision). An arbitrary ONNX
model/provider is not automatically supported. CPU default is validated
independently of CUDA. Prefer automatic recommendation with manual override,
real initialization/warmup verification, visible active configuration and
recoverable errors. Do not silently change quality or precision. Load one
heavy model by default; release it before switching when appropriate.
GigaAM v4 runs on the CPU and through DirectML; no separate Whisper runtime is planned.
Do not require PyTorch solely for GPU detection.

Profiles: quantized GigaAM v4 on CPU by default and v4 fp16 on DirectML. The runtime
and output variant depend on hotword support, field accuracy, packaging and license.
GPU acceleration is not presumed faster for every small streaming model.
Test the same model/precision across devices separately from model changes.

### Audio and field processing

Minimal callback, bounded transport, one final boundary owner; native
streaming endpoint or external VAD. Experimental ranges in #9 are not
production defaults. Validate original-cell targeting, Stop/Cancel,
multi-utterance append and transactional edit routing against the
[approved lifecycle](architecture.md#dictation-lifecycle).
Benchmark split/merged words, natural ё and stress, inflected names and long
descriptions. Keep grammatical normalization separate from error repair,
preserve dictated form by default, and test controlled quick additions to
mapped global/project glossaries. Adaptive learning remains a candidate.

### Table, viewer and storage

Validate QTableView/model/delegates, split layouts, keyboard operations,
configurable counters and read-only image preview on representative hardware.
Viewer is independent of projects; common images and folder navigation only
for P0, local last-file/position preference, no persistent source entities
or page links. Ordinary table columns hold archival citations. PDF/DjVu are
deferred. Benchmark relational cells versus row payload, SQLite transaction
latency, exact text, independent snapshots, scoped glossary visibility,
backups, trash and independent-copy import. See [data contract](data-contract.md)
for approved logical constraints; do not reintroduce source references or
project-specific templates.

### Localization and shared themes

#12 owns the approved language and theme direction. P0 English, Russian and
Ukrainian UI; P1 Polish, community contributions thereafter. UI and recognition
language are independent. Qt Linguist catalogs and QTranslator are candidates;
use localized presentation, stable untranslated IDs, preserve user data and
recognition state, and switch at runtime where practical. Light/Dark/System
(default System) with live theme switching; inspect actual prototype semantic
tokens, map to Qt roles/styles and test accessibility, high DPI and focus.
All resources bundled offline. Do not recolor source images or reload models
on theme change. Exact palette, fallback chain and translation review remain
pending.

### Distribution and dependency policy

The one installer must work offline without prior caches or developer
tools, with and without a graphics card. Optional network
features must be configurable and nonblocking; no archival data transmission or
telemetry. Keep user data separate from installed assets, protect it during
upgrade/uninstall, and never touch external images. The OS support
matrix is not settled. Unsigned installers bring up a Windows warning, and Apple
requires a paid account to avoid a similar one on macOS.
No CI/build/release automation changes without specific founder approval.

## Proposed validation sequence (not an approved roadmap)

1. Establish reproducible workloads, baseline, target hardware and actual
   Python/Qt/Sherpa/CUDA version and license matrix (#3, #4, #9, #10).
2. Isolated microphone/recognition experiment: CPU + CUDA, hands-free phrases,
   hotwords and VAD; test failures and compare exact archival field accuracy.
3. Vocabulary experiment with labeled raw/corrected/unknown/ambiguous inputs
   and held-out examples (#5).
4. Qt + storage vertical slice: dynamic table, fake then real recognition,
   stable routing, navigation, append and counter workflows, undo, transactional
   persistence, read-only image viewer, localization and themes (#4, #6, #7, #12).
5. Prove complete offline CPU and CUDA distribution paths on clean Windows
   10/11 (#8, #10); obtain separate approval
   for any actual build/CI changes.
6. Review measured results and unresolved product decisions with founder;
   refine interfaces and physical schema, agree release thresholds and implementation
   milestones. Create scoped OpenSpec proposals for approved changes.

These experiments can overlap where dependencies allow. Do not start a full
rewrite merely because the candidate list is coherent. Use
[benchmark conventions](../benchmarks/README.md) and
[OpenSpec workflow](../openspec/README.md); verified behavior enters
canonical specs only after implementation and validation.
