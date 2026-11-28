# Release requirements

The first full release must turn the functional test build into a reliable,
free, open-source archival indexing desktop application. These are proposed
acceptance gates grounded in the agreed product direction and reported
problems; exact quantitative targets and implementation choices remain open.

| Area | Proposed acceptance gate |
| --- | --- |
| Windows | Install and launch on clean supported Windows hardware without developer tools, console window or mandatory first-launch network access. Exact Windows versions and architectures are to be agreed. |
| Offline | Distribute a complete installer with at least one working local recognition model and necessary dependencies; verify install, recognition, glossary, editing, save and export with network disconnected and no preexisting model cache. Optional model packs must have an offline installation path. |
| Performance | Benchmark representative CPU-only hardware and optional GPU acceleration. Select a usable default with acceptable latency, memory use and name accuracy. Investigate a fast extra model/profile for older hardware, including 4 GB RAM if feasible. |
| Recognition / VAD | Reliable short-field segmentation and dictation, including pauses, background noise, silence, stop/restart and device errors; measure false activations, dropped speech and latency. |
| Glossary | Reliable column-specific lists and strictness controls, conservative treatment of ambiguous or unknown names, predictable corrections and a usable way to review/correct results. |
| Table workflow | Convenient editing and navigation, reusable customizable table structures, understandable table management, and correct routing of speech to the intended field. |
| Data integrity | Preserve exact entered values, prevent wrong-cell or silent historical data changes, provide safe saves and recoverable errors, and verify restart and CSV/export round trips. Define compatibility/migration for existing user data before replacement. |
| UI | Clear recording state, model/load/error feedback, accessible keyboard operation, efficient correction and no unnecessary console window. |
| Distribution | Document install, offline setup, supported devices, limitations and troubleshooting; publish reproducible versioned artifacts and license notices for code, models and dependencies. |
| Validation | Automated regressions for critical logic and manual end-to-end indexing on clean Windows installations; representative user testing before release. |

macOS is desirable but not a first-release blocker. Linux release scope is
undecided. The focus is Russian-speaking and Ukrainian-speaking communities;
Russian recognition is the first quality target. UI language coverage and
Ukrainian recognition acceptance criteria require explicit decisions.

## Benchmark protocol to define in technical research

Use comparable short recordings of archival given names, surnames, patronymics,
dates, places and comments, with known reference text. Include uncommon and
historical forms, ambiguity, silence/noise and varied microphones/speakers.
Record exact field match, raw and corrected accuracy, harmful corrections,
manual edits, end-to-end records/hour, latency, RAM/CPU, installer size and
hardware/model configuration. Compare with manual typing and the current
test build. Use synthetic or appropriately authorized data; do not commit
private archival recordings or personal datasets.

## Open decisions before roadmap

- Measurable release thresholds, supported hardware and Windows versions.
- Recognition engine, model choices, VAD and runtime language/framework.
- Table editor/manager design, data format, migration and export scope.
- Historical date/spelling policy, correction and glossary import behavior.
- UI localization, Ukrainian recognition targets, optional macOS delivery.
- Whether autocomplete and dynamic glossaries belong in the first release.

Do not infer a feature commitment from an exploration topic. No release date
is set; acceptance gates and roadmap will be refined with the founder after
research.
