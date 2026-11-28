# Release requirements

The first full release must turn the functional test build into a reliable,
free, open-source archival indexing desktop application. Product scope is
defined in [product vision](product-vision.md). The gates below are proposed
verification criteria for the approved direction; no gate has been passed by
the preliminary research. Exact thresholds, supported versions and final
implementation choices remain open. See [technical research](technical-research.md)
for candidates and issue traceability.

| Area | Acceptance gate to validate |
| --- | --- |
| Platforms | Install and launch on clean Windows 10 and 11 without developer tools or unnecessary console. Confirm supported builds, architecture, CPU instruction sets and security/maintenance policy. |
| Offline distribution | Standard installer with validated Russian model, VAD and all required dependencies; optional portable edition. Core use with networking disabled and no prior cache. Local model-pack import and optional explicit downloads; configurable update notifications, manual installation, no telemetry. |
| CPU performance | Usable CPU-only profile; benchmark representative low-end hardware including 4 GB RAM feasibility, not a guarantee. |
| GPU acceleration | Working NVIDIA CUDA path and high-quality profile; measure against CPU on matched short-field workloads. Runtime-specific detection, compatible model/device/precision selection and recoverable errors; no silent quality downgrade. Other GPU vendors exploratory. |
| Recognition and audio | Direct microphone only. Reliable segmentation of short and multi-word fields, pauses, silence/noise, device errors and stop/restart; bounded resources, no retained audio by default, no stale or duplicate commits. |
| Glossary | Column-specific lists, deterministic ranking, exact-match and ambiguity safeguards, independently controlled bias/correction, preserve unknown values and reversible corrections. |
| Table workflow | Independent tables and reusable templates, configurable column behavior, keyboard-first editing, manual/automatic navigation, configurable uncertainty handling, session-only unified undo/redo and safe destination routing. |
| Viewer and UI | Embedded local archival image viewer and split workspace, external files referenced read-only, clear recognition states and accessible keyboard operation; dark/light palette reuse. Exact formats and visual layout pending. |
| Data integrity | Preserve exact text and stable identities, transactional saves, recoverable errors, backups/restore and portable projects without source image copies; CSV/XLSX exchange and future schema upgrades. No legacy test-build migration required; preserve old files untouched. |
| Distribution trust | Verify dependencies and model redistribution rights, native CPU/CUDA compatibility, versioned artifacts, integrity, licensing/corresponding source, upgrade/uninstall preservation and troubleshooting. Signing approach pending. |
| Validation | Deterministic regressions plus live microphone, native desktop and clean-machine offline tests on supported Windows targets; representative user testing before release. |

macOS is desirable but not a first-release blocker; Linux scope is undecided.
Russian recognition is the first quality target; UI localization and Ukrainian
recognition targets need explicit decisions.

## Benchmark protocol

Use matched short archival field reference texts and synthetic or authorized
audio fixtures for reproducibility, plus live microphone sessions. Include
rare names, near-identical valid surnames, unknown terms, historical spelling,
dates, silence/noise and different microphones. Keep private recordings,
glossaries and archival records local. Compare manual typing, existing test
build where feasible, CPU profiles and GPU profiles. Record exact field
accuracy (raw/corrected), harmful/missed corrections, manual effort,
records/hour, first partial and speech-to-cell latency, dropped/split/merged
fields, false activations, CPU/RAM/VRAM, startup/load, package size and
configuration. See [benchmarks](../benchmarks/README.md).

## Open decisions before implementation roadmap

- Exact platform/support matrix, measurable release targets and default model.
- Runtime/model/provider compatibility, CPU/CUDA packaging, licensing, fallback.
- Pinned language/UI versions, audio backend, VAD defaults and endpoint ownership.
- Table/voice navigation conflicts, viewer formats, field semantics, localization.
- Data contract, portable format, backup policy, schema, import/export safety.
- First-release scope of autocomplete, adaptive vocabulary and aliases.
- Signing, notification defaults and optional network/model-pack security.
- Proof-of-concept sequencing, production migration strategy and milestones.

No release date is set. Proposed priorities and implementation sequence are
not permission to modify CI, build or release automation.
