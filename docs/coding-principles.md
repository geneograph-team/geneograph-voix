# Recommended coding principles

**Status:** proposed standards for the Python/PySide6 candidate recorded in
[#4](https://github.com/geneograph-team/geneograph-voix/issues/4). Not a claim
that current code conforms; exact tools/configuration require validation.
[AGENTS.md](../AGENTS.md) governs permissions, review and protected operations.
Follow approved [architecture](architecture.md) and [data contract](data-contract.md)
when designing new modules; tools and exact interfaces remain provisional.

## Simplicity-first architecture

**KISS, YAGNI and pragmatic reuse.** Prefer the simplest complete
implementation that preserves approved behavior, correctness, data integrity,
accessibility, lifecycle and performance. Complexity must solve a
demonstrated requirement. Consider these options in order, as a heuristic:

1. Eliminate unnecessary behavior or code, without silently changing approved
   product behavior.
2. Reuse the standard library, native Qt or an already installed dependency.
3. Consolidate equivalent mechanisms at the real owner, after tracing consumers.
4. Adopt a mature, focused package when it costs less overall than custom code,
   subject to the dependency approval in [AGENTS.md](../AGENTS.md#4-architecture-and-coding-constraints).
5. Write custom logic where domain semantics or concrete constraints need it,
   such as Russian-specific name correction.

Keep one owner and source of truth per mechanism or state. Share genuinely
common mechanisms, not different domain policies that look alike. Remove
superseded code only after checking its producers and consumers. Measure before
adding caching, scheduling or indexing. File size and duplication are
investigation leads, not defects or automatic refactoring requirements.

The untouched test build is tolerated legacy: do not reformat it or spread its
patterns. New and adopted code follows this document.

## Python and maintainability

- Follow PEP 8, snake_case modules/functions, PascalCase classes, clear
  domain names, UTF-8 and repository formatting. Type new public interfaces,
  parameters and returns; use dataclasses, enums and Protocols where useful.
- Pyright (strict in new domain modules), Ruff lint/format, pytest and
  pytest-qt/QTest are recommended candidates. Isolate native/Qt typing
  exceptions rather than globally disabling checks. Exact versions and
  configurations are not installed or mandated by this document.
- Prefer cohesive capability modules, clear ownership and constructor
  dependencies; no speculative abstractions, giant UI controller, mutable
  global snapshots, import-time heavy I/O or arbitrary module-size quotas.
  Explicit coordinators, direct calls and typed events; threads first,
  processes only with evidence. Comment non-obvious constraints, units,
  lifecycle and decisions.
- Reproducible pinned dependencies via pyproject.toml/lock workflow (uv
  candidate). Separate runtime and development dependencies; audit
  redistribution, OS support and native libraries. No network on startup
  required for core work. No heavyweight framework without evidence.

## Qt and asynchronous work

- QTableView + QAbstractTableModel candidate; delegates for field editing,
  stable IDs separate from display indices and correct change notifications.
  No per-cell widgets or full rebuilds for routine changes.
- Keep Qt widget/model changes on the GUI thread. Perform native inference,
  model loading and expensive I/O away from it; communicate through safe
  queued events. Verify binding GIL behavior rather than assuming it.
- Pair every thread, timer, stream, signal connection and model with its owning
  teardown. Distinguish deliberate cancellation from failure.
- Bound buffers/caches, explicit thread/resource ownership, session/utterance
  identity, cancellation and stale result rejection. No blocking audio
  callback, no duplicate final commits or wrong-cell writes. Recognition is
  bound to the original intended cell, not current selection; conflict-check
  before insertion. Manual and voice edits use the same transactional commands.
- Keep runtime/model/device/precision separate and validate capabilities.
  Recover GPU errors explicitly, never silently downgrade quality.
- Keyboard-first focus, accessible status, scalable layouts, shared theme
  tokens and localization independent of persistent IDs. Use Qt translation
  contexts, placeholders and plural forms; no hardcoded translatable fragments
  or scattered color constants. Reuse semantic palette roles and preserve
  focus, pending edits and recognition state during live language/theme
  changes. See [#12](https://github.com/geneograph-team/geneograph-voix/issues/12).

## Data and correction

- Exact historical text is authoritative. Separate raw recognition,
  suggestions, confirmed values and derived normalization. Preserve leading
  zeros, Unicode, partial dates and unknown names; do not silently invent
  facts. Glossaries guide recognition and suggestions; never replace
  recognized text with a similar glossary entry automatically;
  distinguish error repair from explicit grammatical normalization. Preserve
  whole-record associations when sorting and stable identities during counters,
  append operations and schema-only/full-data imports.
- Stable IDs and schema contracts, transactional edit commands and bounded
  session undo; versioned future migrations, backups, explicit errors.
  Legacy test-build compatibility not required; leave old data untouched.
- Temporary read-only image preview; local last-file/position preferences
  only, no persistent source links or project export of viewer state.
  Never copy or manage source files. Keep private records/audio/glossaries out of tracked data,
  diagnostic logs and AI services absent specific authorization.

## Verification and AI-assisted development

Follow [development workflow](development-workflow.md). Inspect owning
source and relevant specs/issues before editing; work in small logical
changes, test behavior and failures, maintain source map and record actual
checks. Use deterministic synthetic fixtures, fake recognizer/audio boundaries,
Qt interaction tests and actual native desktop/microphone/install QA.
Cover stale sessions, selection edits, ambiguous terms, Unicode, bulk
operations, crash recovery and GPU initialization failure. Performance
targets belong in benchmarks, not hardware-dependent unit assertions.
Independent human review remains valuable for concurrency, persistence,
licensing and distribution. No CI/build/release automation change without
specific approval.
