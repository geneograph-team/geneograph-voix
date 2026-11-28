# Technical research and candidate architecture

**Status (2026-11-28):** preliminary desk research and founder-approved
directions consolidated. This register owns technology candidates and evidence;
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
| Recognition | Sherpa-ONNX, Russian-first, compatible streaming and utterance modes | GigaAM v3/v4, Russian Zipformer, Whisper, Vosk/T-One where suitable; verify exact exports, hotwords, licenses and performance | [#3](https://github.com/geneograph-team/geneograph-voix/issues/3) |
| Stack | Python + PySide6 Qt Widgets; Python 3.12/3.13 candidates | C# + WPF fallback; validate Windows 10/11, Qt table, threading and packaging | [#4](https://github.com/geneograph-team/geneograph-voix/issues/4) |
| Vocabulary | Deterministic field-aware engine, global/project vocabularies, independent bias and correction | Weighted phonetic ranking + RapidFuzz retrieval candidate; calibrated abstention and adaptive vocabulary experiments | [#5](https://github.com/geneograph-team/geneograph-voix/issues/5) |
| Workspace | Project tables/global configuration-only templates, keyboard-first navigation, configurable uncertainty, temporary image preview | QTableView/model/delegates, QSplitter, native image rendering, theme palette mapping; exact layout/format scope pending | [#6](https://github.com/geneograph-team/geneograph-voix/issues/6) |
| Storage | One managed SQLite database via sqlite3; portable projects | Flexible cell schema vs row payload, transaction/backup/import policy; no legacy compatibility required | [#7](https://github.com/geneograph-team/geneograph-voix/issues/7) |
| Distribution | Complete offline standard CPU installer + optional portable edition; optional update notifications and both local/online model packs | PyInstaller one-folder + Inno Setup; Nuitka alternative; signing, license and CUDA artifact design pending | [#8](https://github.com/geneograph-team/geneograph-voix/issues/8) |
| Audio | SoundDevice/PortAudio, minimal NumPy preparation, Silero ONNX and native streaming endpointing | Qt Multimedia, WebRTC/TEN VAD as comparators; benchmark boundaries, lifecycle and resource use | [#9](https://github.com/geneograph-team/geneograph-voix/issues/9) |
| Compute | CPU and NVIDIA CUDA first-release requirements | Sherpa CUDA, Faster Whisper/CTranslate2, Whisper.cpp; Vulkan/Metal and other providers research only | [#10](https://github.com/geneograph-team/geneograph-voix/issues/10) |
| Localization and themes | English/Russian/Ukrainian P0; Polish P1; Light/Dark/System, live themes, independent UI language | Qt Linguist .ts/.qm, QTranslator, prototype semantic palette mapping and runtime retranslation; validate offline resources and accessibility | [#12](https://github.com/geneograph-team/geneograph-voix/issues/12) |

The founder reports successful Whisper Large recognition on RTX 4070 Ti and
slower inference on i7-12700KF. This is qualitative user experience, not
a controlled comparison. Published ASR benchmarks discussed in #3 use
different corpora and hardware, not our short archival field workflow.
No candidate models, comparative GUI prototypes, database workloads, VAD
recordings, GPU builds or clean installers have been tested in this research.
Do not treat ratings, proposed parameter sweeps or third-party WER as release
thresholds. Individual model and runtime redistribution rights remain open.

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
Faster Whisper/CTranslate2 remains a secondary candidate for high-accuracy
CUDA; Whisper.cpp for Vulkan/Metal or other cross-platform acceleration.
Do not require PyTorch solely for GPU detection.

Proposed profiles: lightweight Russian Zipformer/Vosk-class CPU candidate,
balanced quantized GigaAM candidate, high-accuracy Whisper Large v3 GPU
baseline, fast Whisper Turbo GPU candidate. Actual winning combinations
depend on field accuracy, latency, RAM/VRAM, hotword support and license.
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

CPU standard bundle must work offline without prior caches or developer
tools. Provide a CUDA path without forcing CUDA dependencies on CPU users:
compare separately installable acceleration pack vs complete GPU offline
installer. Both require driver/runtime compatibility and license validation;
do not assume native libraries are redistributable. Versioned model packs
need provenance, trusted manifest/integrity and safe staging/activation.
Optional network features must be configurable and nonblocking, downloads
explicit, cancellable and recoverable; no archival data transmission or
telemetry. Keep user data separate from installed assets, protect it during
upgrade/uninstall, and never touch external images. Portable storage
semantics, signing, model-pack format and OS support matrix are not settled.
No CI/build/release automation changes without specific founder approval.

## Proposed validation sequence (not an approved roadmap)

1. Establish reproducible workloads, baseline, target hardware and actual
   Python/Qt/Sherpa/CUDA version and license matrix (#3, #4, #9, #10).
2. Isolated microphone/recognition experiment: CPU + CUDA, streaming/utterance,
   hotwords and VAD; test failures and compare exact archival field accuracy.
3. Vocabulary experiment with labeled raw/corrected/unknown/ambiguous inputs
   and held-out examples (#5).
4. Qt + storage vertical slice: dynamic table, fake then real recognition,
   stable routing, navigation, append and counter workflows, undo, transactional
   persistence, read-only image viewer, localization and themes (#4, #6, #7, #12).
5. Prove complete offline CPU and CUDA distribution paths on clean Windows
   10/11, plus optional portable mode (#8, #10); obtain separate approval
   for any actual build/CI changes.
6. Review measured results and unresolved product decisions with founder;
   refine interfaces and physical schema, agree release thresholds and implementation
   milestones. Create scoped OpenSpec proposals for approved changes.

These experiments can overlap where dependencies allow. Do not start a full
rewrite merely because the candidate list is coherent. Use
[benchmark conventions](../benchmarks/README.md) and
[OpenSpec workflow](../openspec/README.md); verified behavior enters
canonical specs only after implementation and validation.
