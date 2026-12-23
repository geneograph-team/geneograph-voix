# Testing conventions

This directory holds pytest tests of the new app in `src/voix`. Run them with
`uv run pytest`. They use an invented model, sound and records, need no microphone or
speech models, and open no window. The test build has no automated tests, and no CI job
runs these yet.

Organize tests by affected capability (e.g. audio, recognition, glossary,
language, tables, storage, packaging) when actual tests are added. Prefer
small deterministic synthetic fixtures, meaningful failure assertions and
tests of production logic. Use disposable local scripts/logs outside tracked
files; the current blanket JSON/CSV ignore rules will need a targeted
revision before introducing tracked fixtures in those formats.

Priority coverage: settings propagation; glossary ranking and strictness;
date/text preservation; silence and segmentation; recording cancellation,
session and cell ownership; schema changes, save/load/export, failure
recovery and migration; clean offline installer startup.

## Test selection and maintenance

Follow the risk levels in [AGENTS.md](../AGENTS.md#5-verification-and-completion).

| Regression risk | Preferred evidence |
| --- | --- |
| Stored records, exact text, transactions, migration, backup/restore, import/export | Deterministic regressions, including invalid, cancel, repeat, rollback and failure cases |
| Dictation routing, sessions, cancellation, shared caches and worker lifecycle | Deterministic tests with fake audio and recognizer; live microphone evidence for native behavior |
| Glossary ranking and correction | Labeled synthetic cases, including unknown, ambiguous and already correct names |
| Ordinary UI interaction | Focused checks where significant risk warrants them; founder desktop QA |
| Styling and copy | Review and founder visual QA; automate only meaningful stable contracts |
| Research and performance | [Benchmarks](../benchmarks/README.md) or disposable local scripts |

Extend a suitable suite before creating another. Assert outcomes and stable
invariants, not incidental implementation details. Do not weaken a test just
to make a run pass. Explain how protected behavior stays covered when
rationalizing checks; the founder approves removal of unique material coverage.

Run targeted suites for focused changes and the full suite for broad
cross-module changes and integrated closeout. Report exact commands, tested
revision and working changes, environment, pass/fail counts and checks not run.

## Agent verification protocol

Founder-led QA in the running app is the default for microphone, visual and
interactive behavior. After agent-side checks, provide a compact checklist:
exact build and environment, setup or sample workload, essential steps,
expected outcomes and any requested logs or screenshots. Relevant checks
include keyboard and focus, Cyrillic and Latin layouts, light/dark themes, UI
languages, hands-free dictation while navigating cells and pages, Stop/Cancel and restart.

Agents may run a minimal targeted desktop check when deterministic tests or
founder QA cannot reasonably supply the evidence. Explain the reason and limit
the run; seek direction before broad campaigns or repeated profiling. Do not
launch the app for documentation-only changes. After a check edits data, reopen
it and compare it with what the window showed. Never test on a user's only copy
of their data.

Keep implementation status, agent checks, founder results and unperformed
checks distinct. Pending founder QA can prevent closeout, not independent work.

Unit checks and mocks do not substitute for actual microphone, desktop or
installer QA. Record platform, build, workload, commands, results and
pending checks. Use no private archival records, recordings or user
glossaries in tracked fixtures. See [AGENTS.md](../AGENTS.md) for risk-based
verification and [benchmarks](../benchmarks/README.md) for performance and
recognition quality measurement.

Add executable commands here when the corresponding tests actually exist.
