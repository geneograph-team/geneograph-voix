# Target application architecture

**Status (2026-11-28):** founder-approved architectural direction. Not
implemented or benchmark-validated. Technology candidates and evidence
remain in [technical research](technical-research.md); current test-build
behavior in [current architecture](current-architecture.md). Logical domain
and persistence rules are in [data contract](data-contract.md).

## Approved decisions and rationale

| Decision | Rationale |
| --- | --- |
| Clean rewrite with selective reuse in existing repository | UI, storage, state, ASR and audio all change; preserve useful algorithms, assets, workflows and history without legacy format compatibility |
| Lightweight modular monolith | Single offline desktop application, independent testable capabilities; avoid microservices, heavy DI or speculative plugin architecture |
| Explicit coordinators, direct calls and typed events | Traceable workflows and narrow asynchronous boundaries for maintainers and coding agents |
| Threads first, processes if justified | Lower initial memory/deployment complexity; native runtime/GIL or failure isolation may justify processes after measurement |
| Global configuration-only templates, project tables, global/project glossaries | Reuse configuration without coupling records or duplicating project templates |
| Temporary image preview | Convenience for indexing without a document-management subsystem |
| One managed SQLite DB, transactional edits, independent-copy portable imports | Consistent data ownership, recovery and portable exchange without per-project DB management |
| Targeted setting overrides | Avoid generic configuration inheritance; keep preferences easy to understand |

These replace earlier proposals for persistent source/page relationships,
project-specific templates and broad setting inheritance. Preserve old
user files; no migration from the test build is required. This direction
does not authorize a bulk rewrite, dependency installation or CI/build change.

## Component responsibilities and dependency direction

~~~text
Presentation (Qt views/models/delegates, temporary image preview)
  -> application coordinators and commands
       -> pure domain rules / explicit service contracts
       -> injected concrete adapters (recognition, audio, SQLite, file I/O)
  <- typed progress, partial/final results, committed-change/error notifications

Bootstrap/composition owns construction, dependency wiring and shutdown.
Optional network boundary handles model downloads and update notifications only.
~~~

Dependencies in source code should point toward the owning contract/domain
rather than from domain to concrete UI, DB or ASR implementations. Direct calls
for synchronous work; typed events for asynchronous results. Do not add a
global event bus, generic service locator or elaborate inheritance hierarchy.
Use constructor dependencies and small interfaces only where useful.

| Capability | Owns |
| --- | --- |
| Workspace controller / Qt adapters | Current project/table/cell selection, display state, focus and rendering |
| Indexing coordinator | Dictation session, original target, field completion, uncertainty and navigation coordination |
| Audio service | Device, capture, bounded transport and speech segmentation policy |
| Recognition service | Model/version/provider/device/precision, native runtime lifetime, partial/final hypotheses |
| Vocabulary service | Scoped lists, mapping and revision; supplies the column's glossary words as recognition hints |
| Field processing | Deterministic validation, formatting and explicitly configured normalization |
| Table service / command manager | Authoritative session table state, editing, counters, templates, bounded session undo/redo |
| Storage service | Durable database transactions, snapshots, portable exchange, backups/trash |
| Preview controller | Temporary local image/folder, zoom/position/navigation; local preference only |
| Preferences | Global UI/settings plus specific approved project/column policies |
| Theme/localization | Translated presentation, semantic palette and live changes |
| Model distribution | Local pack import, explicitly requested downloads, optional notifications |

Domain values and edit commands must be testable without Qt/native inference.
Qt model state is a presentation adapter; do not let it become a second
independent writable record store. Storage is the durable authority; table
state is updated/reconciled through acknowledged command results, with
pending-save and failure visible. Exact cache/read strategy and types are
pending proofs of concept.

## Execution and resource ownership

| Execution responsibility | Rule |
| --- | --- |
| GUI thread | Widgets, Qt model updates, selection and coordination; no blocking inference or long I/O |
| Capture callback | Minimal safe buffer transfer, bounded transport, explicit overflow/discontinuity |
| Recognition worker | Owned model and device, VAD/endpoint state where appropriate, native inference, ordered outputs and cancellation |
| Storage execution | Serialized transaction ownership, connection affinity, backups; no cross-thread connection sharing by accident |
| Other background work | Bounded image decoding, import/export and optional network tasks |

These are logical responsibilities, not mandatory permanently allocated
threads. Use queued Qt dispatch at the presentation boundary and small
typed values elsewhere. Verify GIL behavior, CPU/RAM/VRAM and latency on
representative CPU and CUDA hardware. Prefer one active heavyweight model;
clear resources on failure/switch/shutdown. Do not silently downgrade model
quality. Exact worker APIs and process isolation policy remain open.

## Dictation lifecycle

1. Start listening; bind a session identity. Listening then stays on, without
   a held key, until the user stops it. Before an utterance can outlive
   selection, capture immutable target project/table/row/column IDs,
   utterance identity and applicable field/vocabulary/model context.
2. Capture and segment with one authoritative endpoint policy (native
   streaming or external VAD). Partial hypotheses are previews, not edits.
3. Recognition uses the target column's glossary words as hints and returns
   the best text with its top alternatives. Apply field rules, but no automatic
   glossary replacement. Preserve raw and confirmed values distinctly; apply configured uncertainty
   policy before committing.
4. Resolve the original intended cell, not current selection. If target
   remains valid and unchanged, accept it despite navigation/sorting.
   If edited or deleted, report conflict rather than overwrite or retarget.
   Reject cancelled/stale sessions and duplicate results.
5. Voice and manual edits share the same transactional table-command path.
   Save each committed edit automatically; bulk commands atomic. Undo/redo
   uses the same path and remains session-only. A failed commit cannot
   trigger auto-advance or a saved indicator.
6. Advance only after successful insertion/confirmation and field completion,
   without stealing focus after independent user navigation. Navigation in the
   document preview never changes the dictation target. Append-mode
   utterances stay in the field until explicit Next/Finish; preserve ordering.
7. Stop finishes the current utterance without accepting new speech. Separate
   Cancel discards pending recognition, not already committed values.
   Device/model changes and shutdown must invalidate stale work and dispose
   resources explicitly.

Exact binding instant, revision granularity, rapid next-field speech,
stop drain deadline, conflict review, key bindings and append separators are
open interface/behavior details. Validate against #3, #5, #6, #9 and #10.
No global mutable recording flags or callbacks that resolve current selection
when they finish.

## Development and verification

Use [repository structure](repository-structure.md) as an illustrative package
map, not a scaffold mandate. Keep [coding principles](coding-principles.md)
and [agent instructions](../AGENTS.md) authoritative for development and
verification. Retain old source as reference until a scoped cutover is
approved; do not commit to model exports, dependency versions or a physical
schema before evidence.

Next: define small service contracts and development foundations, validate
isolated CPU/CUDA/audio/vocabulary and Qt/SQLite vertical slices, then agree
thresholds and roadmap. Test deterministic routing/conflicts/transactions
with fake services and real microphone/desktop/installer behavior separately.
Use [OpenSpec](../openspec/README.md) for scoped approved substantive changes;
do not populate verified specs with unimplemented requirements. No runtime
tests or benchmarks are claimed by this architecture record.
