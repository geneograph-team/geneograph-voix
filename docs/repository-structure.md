# Repository structure and direction

**Status:** current hierarchy reviewed and future organizational direction
approved for planning on 2026-11-28. No source move or architecture
implementation is authorized by this document. Exact layout depends on
technical research and the chosen stack.

## Current hierarchy

```text
geneograph-voix/
  .github/                   Issue/PR templates, build workflow
  .vscode/                   Editor configuration
  docs/                      Product and engineering guides
  src/geneograph_voix/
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
  README.md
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

## Future structure (illustrative)

```text
geneograph-voix/
  .github/
  docs/
    decisions/               Approved architecture decisions when needed
  openspec/
    specs/
    changes/
      archive/
  src/
    core/                    Application lifecycle and explicit state
    audio/                   Capture, buffering, VAD
    recognition/             Engine adapters, model/device lifecycle, decoding
    glossary/                Vocabulary, correction, candidate ranking
    language/                Name/date/field processing
    tables/                  Table schema, editing, templates, navigation
    documents/               External source references and page navigation
    storage/                 Persistence, import, export, migration
    ui/                      Desktop views, widgets, styling
    localization/            Interface strings
    assets/                  Application resources
  tests/                     Reusable correctness regressions
  benchmarks/                Reproducible quality/performance evaluation
  scripts/                   Development utilities
  packaging/                 Installers, model assets/manifests, release config
  AGENTS.md
  README.md
  LICENSE.txt
```

This is a conceptual responsibility map. The Python/PySide6 candidate
would retain the src/geneograph_voix/ package; a small domain may be a single
module. See [technical research](technical-research.md) and
[recommended coding principles](coding-principles.md). Do not create empty application modules or rearrange
source merely to match this tree.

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
- Keep stable IDs, exact archival text, portable projects and future schema
  migration explicit. No legacy test-build migration is required; leave old
  files untouched. Do not infer field identity from a display label.
- Keep benchmarks separate from deterministic regressions; use synthetic or
  authorized fixtures and document any private local-only input.
- Prefer a small number of clear modules to excessive abstraction or
  directory depth. Split code when ownership or testability warrants it.

## Adoption order

Now: document actual source and future direction, maintain agent guidance,
OpenSpec, and testing/benchmark conventions. During research: measure engine,
runtime and packaging alternatives on representative hardware and decide
what to retain. During architecture planning: agree dependency boundaries,
data contract, naming, project layout, build requirements and migration.
During implementation: introduce the approved layout incrementally or in
an approved replacement, with regression checks and updated source map.

No change to existing source paths, .gitignore, build configuration or
dependencies is part of this documentation work. Changes to build/CI
require separate approval under [AGENTS.md](../AGENTS.md).
