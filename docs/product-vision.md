# Product vision

## Purpose

GeneoGraph Voice Indexer (VoIx) is an independent desktop application, not a
module of the GeneoGraph genealogy workspace prototype. Its purpose is to
increase the speed of manually indexing archival documents through direct
voice input into structured tables, while maintaining transcription accuracy.

The main use case is historical church records: given names, surnames,
patronymics, dates, family roles, places, page numbers and other record details.
The primary audience is Russian- and Ukrainian-speaking archival researchers,
genealogists and volunteer indexers. Russian speech recognition is the initial
optimization focus and the only recognition target. Ukrainian speech
recognition is out of scope (decided 2026-12-23); UI language coverage is
independent of recognition.

## Primary workflow

**Dictation is hands-free.** VoIx keeps listening while the user reads names
and text aloud from a document, moves between cells and turns pages. The
user's eyes and hands are often on the scan, possibly in another application,
so dictation must not require holding a key. Hold-to-dictate may be explored
as an optional mode, not as the main input method. Interaction details remain
open in [#6](https://github.com/geneograph-team/geneograph-voix/issues/6) and
[#9](https://github.com/geneograph-team/geneograph-voix/issues/9).

## Product principles

- Remain free and open-source, with the existing GPL-3.0 license.
- All core work, including speech recognition, correction, editing, storage
  and export, must work offline. The first release is one installer that
  includes one recognition model (decided 2026-12-27). There is no portable
  edition, no extra model packs and no model downloads in it. Optional update
  notifications must never be required for core use; no telemetry.
- Tables must adapt to different archival record formats and user workflows.
- Domain-specific glossaries should improve names and other field values
  without silently inventing historical facts or forcing unknown names into
  familiar ones.
- Prioritize end-to-end indexing speed and accuracy over generic dictation
  capabilities or large feature counts.
- Provide a straightforward interface and installation experience, without
  requiring command-line knowledge.
- Everything works without a graphics card. There is no promised minimum
  computer and no extra work for old ones (decided 2026-12-27); say what was
  measured, about 1.1 GB of memory.
- VoIx costs its users nothing and pays for nothing: no paid services or
  signing certificates (decided 2026-12-27).
- The processor is the default. Any graphics card can be chosen through
  DirectML, which is part of the same installer (decided 2026-12-27). Never silently downgrade recognition quality.
- Windows 10 and 11 first. Cross-platform design is preferred; macOS is
  desirable but optional for the first release. Linux scope is undecided.

## Direction

Move from the current personally used, user-tested build to a reliable public
release. Improve the recognition performance/accuracy trade-off, VAD,
glossaries, table editor and manager, interface and distribution.

Support keyboard-first manual and automatic cell navigation, configurable
uncertainty handling, tables in simple folders and global, record-free reusable
templates. Include a temporary embedded preview of common local image formats
with split workspace and folder navigation. Remember last file/folder and view
position locally; no persistent source entities, links or viewer state in
portable projects. Archival references are ordinary user-defined table columns.
Never manage, modify or copy original images. Reuse the GeneoGraph prototype's dark/light palette without
assuming its web architecture or a finalized layout. Light, Dark and System
modes are required, with System as default and live theme switching.
English, Russian and Ukrainian interfaces are first-release requirements;
Polish is P1 and additional languages are contribution-driven. Interface
language is independent of recognition language; live switching is preferred
where practical. All core translations and themes work offline.

Preserve useful current indexing workflows without preserving the old
implementation: hands-free continuous listening while navigating, column-specific
append/replace (including multi-utterance long fields), one counter that
numbers the records, safe whole-record sorting,
layout scaling and column-width reset. Keep many-to-many glossary mapping,
make quick vocabulary additions practical, and distinguish recognition repair
from explicitly configured grammatical normalization. In columns set to dates or
numbers, spoken words become written dates and numbers, and the words stay
available as an alternative (decided 2026-12-27). Text columns do this inside a
sentence too and write spoken punctuation as marks; both are optional. Never force an uncertain
name, grammatical form or sex category. Separate counters for men and women and a
column type for sex were removed (decided 2026-12-27). Ready-made templates are only
a start: users can change or delete all of them. See [technical research](technical-research.md).

Use one managed SQLite database,
glossary lists chosen per column, global preferences with targeted overrides,
automatic transactional saves, session-only undo/redo, one automatic copy for
emergencies instead of backup files, recoverable table trash,
and standard CSV/XLSX exchange. Folders replaced projects (decided 2026-12-27). Legacy test-build compatibility is not
required; leave old files untouched and support schema migration for future
public versions. Portable projects come after the first release (decided
2026-12-27); records leave the app through CSV/XLSX. Direct microphone input is the release scope; audio-file
transcription is deferred.

Explore autocomplete and dynamic glossaries informed by prior user input. The
glossary can learn names, together with the user's own lists or without them. It
learns only names the user approved by typing, picking or accepting them, never
every dictated value. Learning is on by default and can be turned off.

The [workspace mockup](mockups/workspace.html) is the founder-accepted working
base for the main screen: one toolbar, the table with quick picking from the top
alternatives, and the GeneoGraph v3.3.0 palette. Details may still change.
The table stays visible while dictating, so there is no compact bar-only view.
These are candidates, not committed first-release features. Users should retain
control over corrections and learned vocabulary.

The founder also accepted the [settings design](mockups/settings.html), whose changes
apply at once, and asked for a visible sign of dictation: the listening button shows the
sound as a moving wave, and so does the cell that receives the phrase.

The glossary must be clear without explanation (founder feedback, 2026-12-27). The panel
follows the current column and asks one question: which lists help here. The words of a list
are on a page of their own.

GigaAM v4 is the chosen recognition engine on CPU and GPU, based on a
[test with real dictation](technical-research.md#founder-dictation-test-2026-12-23).
Glossaries guide the engine while it listens, and its best alternatives are
offered for a quick fix; recognized text is not replaced afterwards.
Python + PySide6, Sherpa-ONNX, SQLite and the audio candidates in
[technical research](technical-research.md) are preferred directions, not
final validated implementations. The approved development direction is a clean
rewrite with selective reuse in this repository, following the lightweight
modular [target architecture](architecture.md). Evaluate against actual archival
indexing workloads before adopting the final stack.

VoIx is not intended to become a universal spreadsheet editor, a genealogy
tree manager, a cloud transcription service or an automatic archival OCR
system. Reconsider scope only if explicitly approved.

## Success measures

Compare realistic indexing sessions using records per hour, exact field
accuracy (especially names and surnames), correction burden, false glossary
replacements, speech-to-cell latency and CPU/RAM/VRAM usage. Include a manual typing
baseline. Targets and supported hardware tiers will be agreed after research.
