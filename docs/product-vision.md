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
optimization focus; Ukrainian speech quality and localization requirements
need further definition and testing.

## Product principles

- Remain free and open-source, with the existing GPL-3.0 license.
- All core work, including speech recognition, correction, editing, storage
  and export, must work offline. Prefer a fully offline installer with at
  least one usable recognition model included.
- Tables must adapt to different archival record formats and user workflows.
- Domain-specific glossaries should improve names and other field values
  without silently inventing historical facts or forcing unknown names into
  familiar ones.
- Prioritize end-to-end indexing speed and accuracy over generic dictation
  capabilities or large feature counts.
- Provide a straightforward interface and installation experience, without
  requiring command-line knowledge.
- Aim for accessible CPU-only performance. Older laptops with 4 GB RAM are a
  feasibility target, not a confirmed minimum requirement. Investigate an
  additional fast model/profile if useful.
- Windows first. macOS support is desirable but optional for the first
  release. Linux release scope is not decided.

## Direction

Move from the current personally used, user-tested build to a reliable public
release. Improve the recognition performance/accuracy trade-off, VAD,
glossaries, table editor and manager, interface and distribution.

Explore autocomplete and dynamic glossaries informed by prior user input.
These are candidates, not committed first-release features. Users should retain
control over corrections and learned vocabulary.

The existing Python, Tkinter, Faster Whisper and other components are not
mandatory for the future architecture. Evaluate alternatives against actual
archival indexing workloads before adopting a new stack.

VoIx is not intended to become a universal spreadsheet editor, a genealogy
tree manager, a cloud transcription service or an automatic archival OCR
system. Reconsider scope only if explicitly approved.

## Success measures

Compare realistic indexing sessions using records per hour, exact field
accuracy (especially names and surnames), correction burden, false glossary
replacements, speech-to-cell latency and CPU/RAM usage. Include a manual typing
baseline. Targets and supported hardware tiers will be agreed after research.
