# Logical data contract

**Status (2026-11-28):** founder-approved domain and persistence decisions;
logical invariants, not SQL DDL or a verified implementation. See
[architecture](architecture.md), [release requirements](release-requirements.md)
and [storage research #7](https://github.com/geneograph-team/geneograph-voix/issues/7).
Physical schema, database settings, portable format and API types await
experiments. No backward compatibility with the pre-release test build is
required; never overwrite or remove its files.

## Domain organization

~~~text
VoIx
  Global templates (configuration only)
  Global glossaries
  Projects
    Project
      Tables (independent schema + rows/cells)
      Project glossaries
      Only applicable project-level preferences
  Local application preferences (including temporary viewer)
~~~

| Entity | Scope and invariant |
| --- | --- |
| Project | Lightweight grouping of tables and project glossaries; no archive manager |
| Template | Global, reusable column configuration; never owns rows or cell values |
| Table | Belongs to one project; owns independent schema and records |
| Column | Stable identity, label/order, field behavior, applicable mappings and settings |
| Row | Stable identity and table association; whole-record order separate from identity |
| Cell | Identified by row/column belonging to the same table; authoritative exact text |
| Glossary | Global or belongs to one project; named terms and mappings |
| Preferences | Global application preferences; only explicitly useful project/column overrides |
| Viewer | Temporary preview state; last file/folder and position are local preferences, not domain entities |

No dedicated source, page, image, row-to-source or cell-to-source entities.
Archival citations/page numbers use ordinary table columns. Original images
are never copied, imported as assets, moved, modified or deleted. Preview
paths/position do not travel with projects. Common image formats and folder
navigation are P0; PDF/DjVu deferred.

## Templates and glossary scope

- Create a global template independently, create an empty table by applying
  one, or create a global template from table configuration only. No data
  entry in template editor. Copy configuration (columns, order, field types,
  append/replace, navigation, counters, widths and permitted glossary mappings),
  not data. Table and template IDs/column IDs remain distinct. Existing table
  schemas do not synchronize automatically with later template edits.
- Global templates may reference global glossaries only. Project-table
  columns can map multiple global and same-project glossaries; one glossary
  may serve multiple columns. Do not allow cross-project leakage. Creating a
  global template from a table must handle project-only mappings explicitly;
  exact UI/remapping policy pending. Do not silently export private terms to
  global scope. Dynamic learning/aliases remain research candidates.
- Global defaults and only useful explicit overrides (for example, append
  mode or column correction) rather than a generic inheritance framework.
  Theme/UI language/device preferences remain machine/application-level;
  recognition language independent of interface language. Exact list and
  precedence of portable project overrides to be specified.

## Record invariants

Stable identities survive rename, reorder, sort, filtering and translation.
Never derive identities from labels or visual positions. Keep row/column
association intact during sorting, numbering and bulk editing; independent
cell sorting is not required. Exact text is authoritative, including leading
zeros, Unicode, historical spellings, inflections, partial dates, uncertainty
and whitespace. Optional derived structured values never replace text
silently; compute when practical, persist only where justified. Blank vs
missing semantics and derived-value invalidation are open.

Store and edit values through one command path for manual and recognized
input. Enforce target ownership, detect edit/delete conflicts and prevent
duplicates. Keep raw recognition and suggestions distinct from confirmed
stored text; exact retention of review metadata remains open. No persistent
recording or edit-history requirement; bounded session undo/redo. Configurable
archival counters, including separate male/female sequences, are explicit
rules, not hardcoded headers or unverified sex inference.

## Persistence and recovery

One managed SQLite database. Evaluate flexible relational cells versus row
payloads using actual workloads; no separate SQL table for each user-defined
table by default. Use explicit transactions, foreign keys/constraints,
parameterized SQL, schema versions, connection ownership and safe migrations
between public versions. Save automatically on committed edit; bulk changes
atomic. Show pending/saved/failure states honestly; test restart/crash,
disk-full, interrupted bulk operations and failure recovery.

Automatic rotating backups plus manual backups and restore; consistent DB
snapshots (SQLite backup API candidate). Back up before schema upgrades.
Recoverable project/table trash with explicit permanent deletion; soft
deletion is a candidate implementation, not final schema. Define restore
conflicts, retention, purge and dependent resource behavior without touching
external archival images. Session undo is separate from trash/backup.
Retention periods and crash-durability settings require validation.

## Portable projects and exchange

**Portable projects come after the first release (decided 2026-12-27).** The rules for
them below are kept for later. CSV/XLSX exchange stays in the first release.

Export one project with its tables/independent schemas, relevant global
template configurations where applicable, referenced global/project
glossaries and relevant project settings. Exclude viewer state and paths,
dedicated source links, original image files, machine preferences, recordings
and unrelated projects/glossaries. Ordinary user-entered archival reference
text remains part of table data. Exact dependency-selection and export
review policy remain open; do not treat global library export as automatic.

Import as independent copy by default, with consistent IDs/remapping and
validation before activation. Existing global templates/glossaries must not
be silently overwritten or merged; define policy for identical/different
resources, scope and private vocabulary, and handle all conflicts explicitly.
Versioned SQLite-based portable container is a candidate, not finalized.
Validate untrusted input, schema/version compatibility, transactional failure,
privacy and independent import on another machine.

CSV/XLSX exchange supports schema-only and full-record import with explicit
preview; preserve textual values, handle duplicate/blank headers, encoding,
quoted newlines, worksheets and formula/link safety. Export policy must
address spreadsheet formula injection and disclose external type inference.
Do not use exchange files as authoritative database storage.

## Pending validation

Physical SQL schema/keys and indexes, stable ID format, blank semantics,
revision/conflict model, cache strategy, settings catalog, transaction
durability, migration tests, backup/trash retention, portable format and
shared-resource conflicts. Benchmark sparse/dense arbitrary tables at
representative and stress sizes; verify exact text round trips and recovery.
No database implementation, migrations or benchmarks are asserted here.
