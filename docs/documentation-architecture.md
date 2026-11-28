# Documentation architecture

Adapted from the GeneoGraph prototype documentation policy for VoIx.
Maintain one authoritative home per topic, distinguish intent from current
implementation, and update documentation alongside the change.

| Document | Owns |
| --- | --- |
| README.md | Public overview, setup and navigation |
| AGENTS.md | Shared coding, agent permissions, verification and protected operations |
| docs/product-vision.md | Product purpose, approved direction, boundaries and open product decisions |
| docs/current-features.md | Current behavior inventory, with verification limitations |
| docs/current-architecture.md | Current stack, high-level data flow and persistence baseline |
| docs/source-map.md | Current source owners, symbols, dependency edges and execution paths |
| docs/repository-structure.md | Current hierarchy, structural findings and provisional future organization |
| docs/development-workflow.md | AI-assisted development lifecycle, oversight and attribution |
| docs/known-issues.md | User-reported and source-review baseline problems; link issues as they are created |
| docs/release-requirements.md | Release gates, open requirements and benchmark approach |
| docs/technical-research.md | Consolidated candidate stack, research findings, boundaries, evidence limits and issue traceability |
| docs/coding-principles.md | Recommended Python/Qt coding and verification standards for the candidate architecture |
| docs/roadmap.md (planned) | Approved release scope, stages, dependencies and milestone gates |
| docs/git-branching-model.md / docs/git-commit-style.md | ChatGPT connected GitHub PR workflow |
| docs/architecture.md | Approved target architecture, decisions and rationale, module boundaries, lifecycle and open interface questions |
| docs/data-contract.md | Approved logical entities, data invariants, portability and recovery; physical schema pending validation |
| docs/decisions/ (when needed) | Focused significant decisions that warrant separate records; do not duplicate the architecture or data contract |
| tests/README.md | Test layout, execution and privacy conventions |
| benchmarks/README.md | Comparative evaluation protocol and evidence conventions |
| openspec/README.md and openspec/config.yaml | OpenSpec lifecycle and compact project context |
| openspec/specs/ | Verified current behavior requirements |
| openspec/changes/ | Active scoped proposals, designs, tasks and deltas |
| openspec/changes/archive/ | Completed historical work; not current requirements |
| .github/ | Issue intake and PR review templates |
| GitHub issues / PRs | Scoped work, acceptance criteria, implementation evidence and review |

Current code establishes observable implementation; approved product decisions
establish intent. Neither an old description nor a passing syntax check
establishes verified behavior. Investigate and surface discrepancies instead
of silently reconciling them. Keep proposed features clearly marked.

Before updating docs, locate the existing owner, inspect relevant code and
approved issues, make the smallest complete change and review paths/links
and formatting. Keep detailed requirements in their owner, not duplicated
in README or AGENTS. Avoid one-off debugging logs, private data and duplicate
issue backlogs. Record verification limits and maintain traceability.

The initial baseline is based on founder direction, testing feedback and
static inspection of the pushed source. Preliminary research is consolidated
in [technical research](technical-research.md); approved architecture and logical data decisions are in [target architecture](architecture.md)
and [data contract](data-contract.md). Detailed interfaces, physical schema,
validation and the implementation roadmap remain separate future work. OpenSpec is adopted as the lightweight specification workflow; follow its
[guide](../openspec/README.md). No CLI installation or CI integration is assumed.

When a change moves source or changes an ownership boundary, update the source
map and affected links in the same change. When observable behavior changes,
maintain the associated OpenSpec requirements at closeout. Keep decisions,
current specifications and historical research evidence distinct.
