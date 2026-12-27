# AGENTS.md

Guidelines for contributors and AI agents working on GeneoGraph Voice Indexer
(VoIx). The working rules are shared with the GeneoGraph desktop app and
adapted here. VoIx is a separate product: do not assume the desktop app's or
prototype's features, source paths, stack, visual design or browser
requirements apply.

## 1. Project and authoritative references

VoIx is an offline desktop app for voice-driven archival indexing. **The app is
in `src/voix`** (Python 3.12, PySide6, ONNX Runtime with GigaAM v4, SQLite) and its
installer in `packaging`. The Python/Tkinter/Faster Whisper test build in
`src/geneograph_voix` is kept as reference only; do not extend it. Check the source before asserting that a capability exists.

**Internal documents are not in the repository.** Everything in `docs` except `building.md`,
`user-guide.md` and the README pictures in `images`, and all of `openspec` and `benchmarks`, is ignored
by Git and exists only on the computers of the maintainers. Read and update them there. If they are missing, say so
and go on with the code, this file and [CONTRIBUTING.md](CONTRIBUTING.md). Never commit them or link to them
from public files.

Read this file first, then the related issue, any active OpenSpec change and
the relevant rows below. Retrieve targeted sections, not every document;
expand as correctness requires.

| Task | Additional reading |
| --- | --- |
| Product scope and discovery | Product vision (`docs/product-vision.md`) (not current functionality); release requirements (`docs/release-requirements.md`) |
| Current code investigation | Source map (`docs/source-map.md`); current architecture (`docs/current-architecture.md`); known issues (`docs/known-issues.md`) |
| New or adopted code | Target architecture (`docs/architecture.md`); coding principles (`docs/coding-principles.md`); repository structure (`docs/repository-structure.md`) |
| Tables, templates, glossaries, storage, import/export | Data contract (`docs/data-contract.md`) |
| Recognition, audio, compute and stack choices | Technical research (`docs/technical-research.md`); benchmark protocol (`benchmarks/README.md`) |
| Tests and QA | Test organization and protocol (`docs/testing.md`) |
| Documentation or requirements | Documentation architecture (`docs/documentation-architecture.md`); OpenSpec workflow (`openspec/README.md`) |
| Planning, attribution and review | Development workflow (`docs/development-workflow.md`) |
| Committing | Branching (`docs/git-branching-model.md`); commit style (`docs/git-commit-style.md`) |

Current code establishes implemented behavior; approved decisions establish
intent. Do not conflate them. Both take precedence over stale descriptions;
report discrepancies rather than choosing silently. Use canonical specs for
verified behavior, active changes for proposed deltas and archives only as
history.

## 2. Agent workflows and permissions

### Execution continuity

**Complete the entire authorized assignment in the current session.** A plan,
subtask, checklist item, passing check or progress report is not an approval
gate. Do not expand into unassigned stages or unrelated fixes; discovery and
review requests do not authorize edits.

Continue independent authorized work even when a dependent step or founder QA
is pending. Pause only the affected work for a concrete blocker, an explicit
approval gate or a material undecided choice (approved behavior, stored data,
architecture, dependencies or ownership). Routine decisions within approved
constraints need no confirmation.

Finish when the authorized work is complete or no further safe progress is
possible. If blocked, leave a coherent increment and report completed work,
the exact blocker, remaining work and verification.

### Local workspace agents

These rules apply to every agent working in a local checkout, whatever its
model or tool.

- Confirm you are in the VoIx checkout first and work only there. Other
  GeneoGraph repositories may be read for reference, never edited from a VoIx
  task. Preserve all pre-existing files, staged and unstaged edits.
- **Commit on `default` only.** It is the only branch; if the checkout is on a
  different one, report it instead of switching. Make **one commit per logical
  change** (code, tests, localization, docs and specs together), following
  commit style (`docs/git-commit-style.md`).
- **Other agents may be working in this folder at the same time.** Edit only
  the files your task needs and re-read a file right before editing it.
  Commit by naming your files (`git commit -- <paths>`, after `git add` for
  new files), never with `git add -A` or `git commit -a`. Leave changes you
  did not make alone, including in a file you also edited; if they cannot be
  separated safely, leave that file uncommitted and report it.
- Read-only Git inspection is allowed: `git --no-optional-locks status`,
  `git diff`, `git log`, `git show`, `git branch --list`, `git rev-parse`.
  Fetch only from the existing remote into remote-tracking refs:
  `git fetch --no-prune --no-tags --no-recurse-submodules --no-auto-maintenance <remote>`.
  Never add or reconfigure remotes.
- **No other Git mutations:** amend, branch/tag creation or deletion,
  checkout/switch, reset/restore, stash, clean, cherry-pick, merge, rebase,
  pull, force-push, worktree or configuration changes, or PRs. Do not bypass
  this via APIs, scripts or connected tools. The exceptions are staging for
  the logical commit, the fetch above and the push below. Obey narrower
  assignment limits.
- **Push `default` when there is a reason, without asking.** Reasons are a
  finished piece of work, a check on GitHub or a founder request. Do not push
  after every commit. Before a push, the relevant checks pass; fetch, and look
  at every commit that would go out, because other agents commit in the same
  folder. Push only `default`, without force: `git push origin default`. If
  GitHub has commits that are missing here, stop and report it. Tags stay
  with the founder.
- **A push here is publication.** This repository is public, and older commits
  go out with the newest one. If any outgoing commit contains something
  [section 6](#6-protected-operations) forbids, even if a later commit removes
  it, do not push; report it.
- For explicitly assigned issues, update the description, checklist or
  progress only. Read the issue first, preserve scope and decisions, and mark
  only checked or explicitly accepted tasks complete. Creating, closing or
  reopening issues and changing labels, assignees or milestones needs
  specific authorization. If access fails, provide an issue-ready summary.

### Cloud agents

Agents do not use pull requests in this repository. An agent without the local
workspace (e.g. ChatGPT with connected GitHub) may review and report on pushed
`default`, where unpushed local work is invisible. It does not create branches,
commits or pull requests unless the founder explicitly assigns that.

Outside contributors may open pull requests. Only the founder decides on
merging them.

### Issue scoping and token efficiency

Keep issues compact, current implementation briefs, not transcripts: goal and
owner, approved requirements, unresolved decisions, scope, dependencies,
non-goals, testable acceptance criteria and concrete entry points (file paths
and symbols), without a prescriptive exhaustive implementation plan. Use one
owner per shared mechanism. Link measurements and rationale rather than
repeating them. Before compressing an issue, preserve its prior scope and
evidence in a linked comment or authoritative document.

Before agents work in parallel, agree the interfaces, data model and files
each one owns. Update progress at meaningful status changes, not every
subtask. Economy never waives investigation or verification.

## 3. Investigate before implementing

**Investigate comprehensively; implement proportionately.** Assess risk by
affected behavior and records, not patch size.

1. Establish the intended end-to-end outcome, actual behavior and root cause.
   Screenshots and reports are evidence, not exhaustive acceptance criteria.
2. Trace producers, consumers, shared helpers, state owners, async boundaries
   and storage/export paths. In the test build, distinguish module-owned
   values from imported snapshots.
3. Check adjacent paths and relevant states: cancellation, repetition, invalid
   input, selection changes, model reload, shutdown and recovery.
4. Define outcome-based acceptance criteria and proportionate checks before
   editing. Explain significant trade-offs; seek direction only for material
   undecided choices or explicit gates.
5. Fix the owner, not symptoms. Reuse components and reconcile superseded
   logic; avoid duplicate rules, unnecessary guards and override layers.

Search targeted symbols and bounded ranges first, expanding for dependencies
and uncertainty. Do not infer full behavior from one snippet. Report unrelated
cleanup separately.

## 4. Architecture and coding constraints

- Apply the simplicity-first principles (`docs/coding-principles.md`)
  (KISS, YAGNI and pragmatic reuse) to every investigation, design and
  implementation. Do not weaken approved contracts to simplify code.
- The approved rewrite is a lightweight modular monolith with explicit
  coordinators, direct calls and typed events, threads first. Approval of
  direction is not permission for an unscoped rewrite. Follow the
  target architecture (`docs/architecture.md`) for new code.
- **One path for every change.** Manual and voice edits use the same
  transactional commands. Bind dictation to its intended cell; reject
  cancelled and stale results; never overwrite a newer edit.
- **Exact text is authoritative.** Treat historical names and dates as
  evidence, not prose to normalize silently. Preserve unknown values, make
  ambiguity visible and never derive durable identifiers from display labels.
- **Preserve user data.** Compatibility with the pre-release test build is not
  required, but never overwrite or delete its files. From the first public
  release, every change to stored data needs a versioned migration that backs
  up first, and a test that opens data from the previous version. Supported
  exchange formats keep their own contracts.
- **Offline by default.** Only optional update notifications and explicitly
  requested model downloads may use the network. No telemetry or accounts, and
  no other network use without founder approval.
- Keep audio capture, recognition, correction, UI state and storage boundaries
  understandable. Avoid stale shared mutable state, unbounded work and
  UI-blocking operations. Never silently downgrade recognition quality;
  validate GPU acceleration rather than assuming it.
- New dependencies, runtimes, model weights, permanent tooling and test
  frameworks need demonstrated need and founder authorization. Tools approved
  in an assigned issue are authorized within that issue's scope. Evaluate
  measured outcomes, package size, compatibility, maintenance and
  redistribution terms.
- Follow .editorconfig and .gitattributes and the existing style of code you
  touch. Keep unrelated refactoring separate.
- Keep the UI keyboard-operable with visible focus, clear status and errors,
  and no meaning carried by color alone. Follow the localization and theme
  direction in the product vision (`docs/product-vision.md`).

## 5. Verification and completion

Verification follows regression impact, **not lines changed**. Follow the
test selection (`docs/testing.md`) and
agent verification protocol (`docs/testing.md`).

- **Low** (documentation, copy): review exact edits, links and formatting.
- **Medium** (interactions, settings, processing): targeted tests for affected
  states and related paths; founder-led desktop QA where useful.
- **High** (audio lifecycle, recognition routing, persistence, migration,
  backup/restore, correction, import/export, offline installation): targeted
  automated regressions, including invalid, cancel, repeat and failure cases,
  plus real desktop or end-to-end checks wherever technically possible, even
  for a small patch.

Implement the authorized scope, then batch the relevant checks; run
intermediate ones when needed for a baseline, reproduction or safety. Fix
relevant failures and rerun affected checks. Tests protect stable behavior,
not incidental implementation: no permanent test per issue or coverage quota.
Founder approval is required to remove unique material coverage.

Founder-led QA in the running app is the default for microphone, visual and
interactive behavior. Provide a compact checklist with the exact build and
environment, setup, steps and expected outcomes. Agents may run minimal
targeted desktop checks when deterministic tests or founder QA cannot
reasonably supply the evidence; explain why and limit the scope.

Measure latency, resource use, exact field accuracy and overcorrection on
matched workloads before setting budgets. Syntax checks, mocks and successful
builds do not prove that a desktop workflow works.

Distinguish implementation, agent checks, founder results and unperformed
checks; **never claim unperformed checks passed**. Before handoff, review
edited files, temporary artifacts and whitespace. Report exact commands,
results, untested behavior, blockers and residual risks.

### OpenSpec completion

Follow the OpenSpec workflow (`openspec/README.md`). For substantive changes,
inspect existing specs and prepare a proportionate proposal, design, tasks and
requirement deltas before implementation. An active proposal is neither
approval nor current functionality. Small unambiguous fixes and isolated
documentation updates do not need a change folder.

On completing approved work, integrate verified behavior into canonical specs
and archive the finished change in the same logical change. Keep materially
unresolved acceptance criteria active unless the founder explicitly accepts
the deferral; deferred QA stays recorded as not run. Do not archive another
agent's work.

## 6. Protected operations

- **Every CI, build/publish pipeline, signing or release automation change
  requires separate, specific founder approval**, even with implementation
  authorization. Never alter CI just to run checks. The workflow
  "Test and build" runs only by hand or for a `voix-v` tag, never on an ordinary
  push. Start a run only when the founder asked for it.
- Do not merge, publish a release, change licenses or repository settings,
  rewrite history or change agreed product scope without authorization.
- **This repository is public.** Never commit private recordings, archival
  records or names quoted from them, user glossaries, credentials,
  databases, generated artifacts, private local paths, planning documents,
  mockups, research or results of internal tests. Do not copy code or content from private GeneoGraph
  repositories without founder approval.
- Preserve GPL-3.0 compatibility. Verify license and redistribution terms for
  bundled models, libraries and assets; open-source inference code does not
  make model weights redistributable.
- Never test on a user's only copy of their data. Keep disposable scripts,
  logs and datasets outside tracked files.

Update affected documentation and tests in the same logical change, following
documentation ownership (`docs/documentation-architecture.md`).
Do not present a test build or research candidate as a shipped feature.
