# Release requirements

The first full release must turn the functional test build into a reliable,
free, open-source archival indexing desktop application. Product scope is
defined in [product vision](product-vision.md). The gates below are proposed
verification criteria for the approved direction. Most features below are built and have
automated tests. Not built: grammatical forms in glossaries and settings for how
uncertain values are marked. Still open: founder sessions with a real microphone and
clean Windows 10 and 11 computers. See [technical research](technical-research.md)
for candidates and issue traceability.

| Area | Acceptance gate to validate |
| --- | --- |
| Platforms | Install and launch on clean Windows 10 and 11 without developer tools or unnecessary console. Confirm supported builds, architecture, CPU instruction sets and security/maintenance policy. |
| Offline distribution | One installer with one validated Russian model, VAD and all required dependencies. Core use with networking disabled and no prior cache. No portable edition, model packs or model downloads; configurable update notifications, manual installation, no telemetry. |
| CPU performance | Every function usable without a graphics card. No promised minimum computer; publish the measured memory use and speed. |
| GPU acceleration | The same model on graphics cards through DirectML, chosen by the user and measured against the CPU on matched short-field workloads. A failing card is reported and costs no phrase; no silent quality downgrade. AMD and Intel cards need a test before they are promised. |
| Recognition and audio | Direct microphone only. Reliable segmentation of short and multi-word fields and long descriptions, hands-free continuous listening during cell and document navigation without holding a key, long sessions without unwanted stops, pauses, silence/noise, device errors and stop/restart; bounded resources, no retained audio by default, no stale or duplicate commits. Stop finishes the current utterance; Cancel discards pending recognition. |
| Glossary | Lists chosen per column guide recognition for that column, with strength adjustable in the settings. Offer the top three alternatives for a one-key fix; never replace recognized text automatically afterwards. Names outside the glossary must stay usable and unharmed; many-to-many mappings, word-boundary errors, explicit grammatical normalization and quick vocabulary addition workflow. |
| Table workflow | Tables in simple folders and global record-free templates, independent schema snapshots, configurable column behavior, keyboard-first editing, manual/automatic navigation, configurable uncertainty handling, append/replace with explicit long-field completion, configurable archival counters, spoken dates and numbers written as digits in columns set to them with the spoken words as an alternative, whole-record sorting, session-only unified undo/redo and original-cell routing, conflict detection and explicit Next/Finish for append fields. |
| Viewer and UI | Temporary read-only local image preview and split workspace, common images/folder navigation, local last-file/position preference only; no source entities or record links, clear recognition states and accessible keyboard operation; dark/light palette reuse, UI scaling/density and column-width reset. Formats: JPEG, PNG, TIFF (also with several pages), BMP and WebP; PDF/DjVu not P0. |
| Localization and themes | Offline English, Russian and Ukrainian UI; independent recognition language; Polish P1. Light/Dark/System with System default, live theme switching and live language switching where practical. No loss of indexing state or changes to stored text; verify translation coverage, contrast, focus and bundled resources. |
| Data integrity | Preserve exact text and stable identities, one managed SQLite DB, automatic per-edit transactional saves, atomic bulk operations, one automatic copy offered when the records file is damaged, recoverable trash; no viewer paths/state in exports; CSV/XLSX import and full-data export and future schema upgrades. No legacy test-build migration required; preserve old files untouched. |
| Distribution trust | Verify dependencies and model redistribution rights, native library compatibility, versioned artifacts, integrity, licensing/corresponding source, upgrade/uninstall preservation and troubleshooting. No paid signing; explain the Windows warning for unsigned installers to users. |
| Validation | Deterministic regressions plus live microphone, native desktop and clean-machine offline tests on supported Windows targets; representative user testing before release. |

macOS is desirable but not a first-release blocker; Linux scope is undecided.
Portable projects, a portable edition, extra model packs and a 4 GB RAM target were
dropped from the first release, and so were projects, backup files and exporting only
columns (decided 2026-12-27).
Russian is the only recognition target. Ukrainian speech recognition is out of
scope (decided 2026-12-23); the approved UI languages are unaffected.

## Benchmark protocol

Use matched short archival field reference texts and synthetic or authorized
audio fixtures for reproducibility, plus live microphone sessions. Include
rare names, near-identical valid surnames, unknown terms, historical spelling,
dates, natural ё pronunciation and stress variation, split/merged words,
inflected names, long relationship descriptions, silence/noise and different microphones. Keep private recordings,
glossaries and archival records local. Compare manual typing, existing test
build where feasible, CPU profiles and GPU profiles. Record exact field
accuracy (raw/corrected), harmful/missed corrections, manual effort,
records/hour, first partial and speech-to-cell latency, dropped/split/merged
fields, false activations, CPU/RAM/VRAM, startup/load, package size and
configuration. See [benchmarks](../benchmarks/README.md).

## Open decisions before implementation roadmap

- Exact platform/support matrix, measurable release targets and default model.
- Pinned language/UI versions, audio backend, VAD defaults and endpoint ownership.
- Conflict resolution UI, rapid-input policy, field semantics, counter rules, translation coverage and locale fallback.
- Physical schema, backup/trash retention, import/export safety; see [data contract](data-contract.md).
- First-release scope of autocomplete, adaptive vocabulary and aliases.
- Notification defaults; whether a free signing service for open-source projects is worth using.
- Proof-of-concept sequencing, cutover plan and milestones; see [target architecture](architecture.md).

No release date is set. Proposed priorities and implementation sequence are
not permission to modify CI, build or release automation.
