# Testing conventions

This directory is reserved for reusable correctness/regression tests.
The initial test build has no established executable test suite, and
this documentation setup introduces no test framework or CI job.
Choose the framework with the technical stack.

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

Unit checks and mocks do not substitute for actual microphone, desktop or
installer QA. Record platform, build, workload, commands, results and
pending checks. Use no private archival records, recordings or user
glossaries in tracked fixtures. See [AGENTS.md](../AGENTS.md) for risk-based
verification and [benchmarks](../benchmarks/README.md) for performance and
recognition quality measurement.

Add executable commands here when the corresponding tests actually exist.
