# Repository structure and direction

**Status:** current hierarchy reviewed; approved target is a clean modular
rewrite with selective reuse. The package map below is a proposed responsibility
layout for [target architecture](architecture.md), not an instruction to move
source or create empty packages. Exact layout remains subject to validation.

## Current hierarchy

```text
geneograph-voix/
  .github/                   Issue/PR templates, build workflow
  .vscode/                   Editor configuration
  docs/                      Product and engineering guides
  src/voix/                  New app
  packaging/                 PyInstaller; Inno Setup installer, macOS disk image, third-party notices; `logo.svg`, the source of `logo.png` and `app.ico`
  src/geneograph_voix/       Test build, kept as reference
    Helpers/                 Audio, language, screen, resource helpers
    Models/                  Recognition, VAD, settings, glossary, templates
    Views/                   Dialogs, palette and styles
    assets/                  Application icons
    rthooks/                 Packaging-related hooks
    main.py                  Startup
    SpeechSheetApp.py        Main window and most application behavior
    geneograph_voix.spec     PyInstaller configuration
    geneograph_voix.pyproj   Visual Studio project
    requirements*.txt        Runtime and CUDA dependencies
  AGENTS.md
  README.md, README.ru.md    Public front page
  LICENSE.txt
  requirements.txt           Build dependency
  prep_assets.py
  GeneoGraphVoix.sln
  GeneoGraphVoix.code-workspace
```

The initial hierarchy is a reasonable experimental Python layout but mixes
functional domains, UI orchestration and infrastructure. The review rated it
5.5/10 overall (qualitative, not a measured score; before the documentation
improvements in this change).

| Area | Review finding |
| --- | --- |
| Main application | SpeechSheetApp.py combines UI, recording lifecycle, table operations, persistence and settings in over 1,700 lines |
| Models | Mixed responsibilities: engine, VAD, configuration, glossary and template storage |
| Helpers | Audio.py also owns name cleanup; language logic is spread across modules |
| Glossary | GlossaryCorrection.py includes dates; GlossaryLists.py also manages templates |
| Distribution | Root and nested dependency lists, IDE projects and PyInstaller config are intermingled; Visual Studio interpreter metadata specifies 3.13 while README/CI specify 3.10 |
| Local data | .gitignore excludes all JSON and CSV files, which can hide future synthetic fixtures and checked-in configuration |
| Verification | No established executable regression suite or benchmark harness in the reviewed code |

## Target responsibility map (illustrative)

~~~text
geneograph-voix/
  docs/
  openspec/
    specs/
    changes/
      archive/
  src/geneograph_voix/
    app/                    Bootstrap, composition, lifetime
    audio/                  Capture, buffering, segmentation
    recognition/            Runtime adapters, model/device lifecycle
    glossary/               Scoped vocabulary, ranking, correction
    language/               Field processing and normalization
    indexing/               Dictation coordinator, navigation
    tables/                 Projects, tables, global template configurations, commands
    storage/                SQLite, transactions, backups, import/export, trash
    ui/                     Qt views/models/delegates and temporary image preview
    themes/                 Semantic palette and styling
    localization/           Translation infrastructure
    settings/               Global preferences and targeted field/project policy
    distribution/           Optional update notifications
    assets/                 Application resources
  tests/
  benchmarks/
  scripts/
  packaging/
  AGENTS.md
  README.md
  LICENSE.txt
~~~

The package names are illustrative, not prescribed file counts. Keep the
temporary preview under UI unless a separate module is justified; no
persistent document/source subsystem. Maintain dependency direction and state
ownership described in [architecture](architecture.md). Create packages
only when a real capability needs them; no speculative plugin framework.

## Organization principles

- Keep audio, recognition, glossary/field processing and storage testable
  independently of the desktop UI. Keep table state and rendering distinct.
- Give each mutable state owner a clear lifecycle and interfaces; avoid
  shared global snapshots, ambiguous ownership and circular dependencies.
- Keep engine-specific dependencies behind an appropriate boundary so
  different recognition technologies can be compared and replaced without
  unrelated UI rewrites. Do not build speculative plugin infrastructure.
- Organize by capability, with shared helpers only where genuinely shared.
  Prefer descriptive consistent names and language-native file conventions;
  if Python is retained, consider snake_case for modules and packages,
  PascalCase for classes, and consistent imports. No mass renaming now.
- Keep build/installer configuration separate from runtime logic where the
  chosen toolchain supports it; keep user data, caches and generated outputs
  outside tracked source. Use targeted ignore rules when implementing this.
- Keep stable IDs, exact archival text and future schema
  migration explicit. No legacy test-build migration is required; leave old
  files untouched. Do not infer field identity from a display label.
- Keep benchmarks separate from deterministic regressions; use synthetic or
  authorized fixtures and document any private local-only input.
- Prefer a small number of clear modules to excessive abstraction or
  directory depth. Split code when ownership or testability warrants it.

## Adoption order

Preserve the current implementation and repository history as reference
until a scoped cutover plan is approved. Establish measured proof-of-concept
results and development foundations before replacing production paths.
Introduce the new architecture in small reviewed vertical slices; selectively
reuse validated algorithms/assets rather than moving old globals into new
directories. Update the source map as actual ownership changes.

No change to existing source paths, .gitignore, build configuration or
dependencies is part of this documentation work. Changes to build/CI
require separate approval under [AGENTS.md](../AGENTS.md).
