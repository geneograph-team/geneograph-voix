# AGENTS.md

Guidelines for contributors and AI agents working on GeneoGraph Voice Indexer.
Adapted from the GeneoGraph prototype's engineering workflow, not its web
architecture. VoIx is a separate product; do not assume prototype-specific
features, source paths, stack, visual design or browser requirements apply.

## 1. Sources and permissions

Read [README](README.md), [documentation ownership](docs/documentation-architecture.md),
[product vision](docs/product-vision.md), [current architecture](docs/current-architecture.md)
and [source map](docs/source-map.md). For approved future boundaries read
[target architecture](docs/architecture.md) and [data contract](docs/data-contract.md).
Consult [release requirements](docs/release-requirements.md),
[technical research](docs/technical-research.md) and [recommended coding principles](docs/coding-principles.md)
for the future stack; candidates are not verified implementation. Read the relevant issue, PR, OpenSpec
specification/change and affected source before implementation.
Use [repository structure](docs/repository-structure.md) for ownership
direction and [development workflow](docs/development-workflow.md) for
AI-assisted work and attribution.
Current code establishes implemented behavior; approved target decisions establish
future intent. Do not conflate them. Both take precedence over stale descriptions;
report contradictions. Review requests alone do not authorize edits.

- **Local Codex:** verify the intended checkout and preserve pre-existing
  changes. Do not run Git commands or manage branches, commits or PRs;
  leave version control to the user. When assigned an issue, update its
  scoped progress only, not unrelated issues or repository settings.
  Risk-appropriate local tests and desktop QA are allowed.
- **ChatGPT connected GitHub:** inspect pushed default and related issues/PRs;
  create focused feature/ or fix/ branches; never commit to default, force-push
  or merge without explicit authorization. Follow the
  [branching](docs/git-branching-model.md) and [commit](docs/git-commit-style.md)
  guides. Use one batched tree, commit and ref update per logical change, not
  one commit per edited file. Inspect the final diff and open a PR targeting
  default. Report limitations and leave unmerged.
- When creating/refining an issue, include concrete implementation entry
  points (file paths and relevant symbols), not a prescriptive exhaustive
  implementation plan.

## 2. Investigation and implementation

Investigate comprehensively; implement proportionately. Establish actual and
intended user behavior and root cause. Trace producers, consumers, state owners,
async boundaries and storage/export paths. Consider cancellation, repetition,
invalid input, selection changes, model reload, shutdown and recovery where
relevant. Define outcome-based acceptance criteria and regression checks.
Seek direction for major undecided product/architecture choices. The approved
rewrite is a lightweight modular monolith with selective reuse, explicit
coordinators and typed events, threads first. Approval of direction is not
permission for an unscoped rewrite.

Fix the owning implementation rather than masking symptoms. Reuse components,
avoid duplicate logic and needless abstraction or dependencies. Inspect
targeted symbols and expand as needed; do not skip necessary analysis for
token savings. Keep unrelated refactoring separate. Follow repository
.editorconfig and .gitattributes; use existing style unless an approved
migration defines another.

Preserve user data. Backward compatibility with the pre-release test build
is not required; never overwrite or delete its files. Define tested migrations
between future public schema versions and preserve supported exchange formats. Keep audio capture, recognition, correction, UI state and storage
boundaries understandable. Avoid stale shared mutable state, unbounded work,
UI-blocking operations and implicit loss of text. Bind asynchronous dictation
to its intended destination; test cancellation and stale results. Treat
historical names and dates as evidence, not ordinary prose to normalize
silently. Preserve unknown values and make ambiguity visible.

Offline operation, accessible CPU-only performance and NVIDIA CUDA support
guide decisions; GPU acceleration must be validated rather than assumed.
Evaluate new dependencies, model weights, runtime frameworks and languages
against measured outcomes, package size, compatibility, maintenance cost
and redistribution terms. Current Python/Whisper/Tkinter is provisional.
Keep UI accessible via keyboard with visible focus, clear status and errors.
Avoid deriving durable identifiers from display labels.

## 3. Verification

Verification depth follows risk, not patch size.

- Low (documentation/copy): review changed files, links and formatting.
- Medium (interactions/settings/processing): targeted tests for affected
  states and related paths; manual desktop QA where useful.
- High (audio lifecycle, recognition routing, persistence, migration,
  correction, offline installation): targeted automated regressions plus
  real desktop/end-to-end checks wherever technically possible.

Use representative synthetic fixtures and compare against the current
baseline. Measure latency, resource usage, exact field accuracy and
overcorrection on matched workloads before setting performance budgets.
Syntax checks do not prove that a desktop workflow works. Record exact
checks, results, pending platform/manual QA, blockers and residual risks.
Never claim unperformed checks passed.

Place reusable tests in a tracked tests/ domain directory when introduced;
keep disposable scripts, logs and datasets outside tracked files. Do not
commit private recordings, archival records, user glossaries, credentials
or generated temporary artifacts. No test framework is mandated yet. Follow [test organization](tests/README.md)
and [benchmark protocol](benchmarks/README.md).

### OpenSpec

Follow [OpenSpec workflow](openspec/README.md). For substantive changes,
inspect existing specs and prepare a proportionate proposal, design, tasks
and requirement deltas before implementation. Do not treat an active proposal
as approval or current functionality. Small unambiguous fixes and isolated
documentation updates do not require a change folder.

On completing approved work, integrate verified behavior into canonical
specs and archive the finished change in the same work item/PR. Keep
materially unresolved acceptance criteria active; never mark unperformed
QA as passed. Local Codex performs file edits without Git commands.
Update the source map when ownership, dependencies or execution paths change.

## 4. Protected operations

Every CI, build/publish pipeline or release automation change requires
separate specific founder approval. Never alter CI just to run checks.
Do not merge, publish a release, change licenses or repository settings,
rewrite history or alter unrelated work without authorization. Preserve
GPL-3.0 compatibility; verify license and redistribution terms for bundled
models, libraries and assets. Do not assume weights can be redistributed
because inference code is open-source.

Update affected documentation and tests in the same logical change.
See [release requirements](docs/release-requirements.md) for proposed gates;
do not portray a test build or research candidate as a shipped feature.
