# Documentation architecture

Adapted from the GeneoGraph documentation policy for VoIx.

## Principles

1. **One authoritative home per topic.** Link to the owner instead of restating
   it. Keep README navigational and AGENTS.md focused on agent behavior.
2. **Distinguish intent from implementation.** Ambitions, approved changes,
   current features and past decisions are different kinds of evidence.
3. **Update alongside the change,** in the same commit. Do not rewrite unrelated
   docs, fabricate results or create a second issue backlog.
4. **Keep documents durable and concise.** Prefer stable principles and
   contracts over debugging narratives and transient results.

Load documents through the reading map in [AGENTS.md](../AGENTS.md#1-project-and-authoritative-references),
not all at once.

## Ownership map

| Document | Owns |
| --- | --- |
| README.md, README.ru.md | Public front page in English and Russian: what VoIx is, requirements, first steps. Change both together |
| docs/user-guide.md | How to install and use the app |
| docs/building.md | Running from source, building the installers, checks |
| docs/images/ | Screenshots with invented records only |
| AGENTS.md | Agent permissions, task reading map, binding constraints, verification gates and protected operations; not detailed procedures or examples |
| docs/product-vision.md | Product purpose, approved direction, boundaries and open product decisions |
| docs/current-features.md | Current behavior inventory, with verification limitations |
| docs/current-architecture.md | Current stack, high-level data flow and persistence baseline |
| docs/source-map.md | Current source owners, symbols, dependency edges and execution paths |
| docs/repository-structure.md | Current hierarchy, structural findings and provisional future organization |
| docs/development-workflow.md | AI-assisted development lifecycle, oversight and attribution |
| docs/known-issues.md | User-reported and source-review baseline problems; link issues as they are created |
| docs/release-requirements.md | Release gates, open requirements and benchmark approach |
| docs/technical-research.md | Consolidated candidate stack, research findings, boundaries, evidence limits and issue traceability |
| docs/coding-principles.md | Simplicity-first principles and recommended Python/Qt coding standards for the candidate architecture |
| docs/roadmap.md (planned) | Approved release scope, stages, dependencies and milestone gates |
| docs/git-branching-model.md / docs/git-commit-style.md | Routes to `default`, branch naming and commit conventions; agent Git permissions belong to AGENTS.md |
| docs/architecture.md | Approved target architecture, decisions and rationale, module boundaries, lifecycle and open interface questions |
| docs/data-contract.md | Approved logical entities, data invariants, portability and recovery; physical schema pending validation |
| docs/decisions/ (when needed) | Focused significant decisions that warrant separate records; do not duplicate the architecture or data contract |
| tests/README.md | Test layout, selection, execution, agent verification protocol and privacy conventions |
| benchmarks/README.md | Comparative evaluation protocol and evidence conventions |
| openspec/README.md and openspec/config.yaml | OpenSpec lifecycle and compact project context |
| openspec/specs/ | Verified current behavior requirements |
| openspec/changes/ | Active scoped proposals, designs, tasks and deltas |
| openspec/changes/archive/ | Completed historical work; not current requirements |
| .github/ | Issue intake and PR review templates |
| GitHub issues / PRs | Scoped work, acceptance criteria, implementation evidence and review |

## Status and maintenance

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

If two current documents conflict, find the owner in the table, check the code
and approved issue, then reconcile or flag the conflict. Do not copy
contradictory text into a third place.

## When documentation must change

| Change | Update |
| --- | --- |
| Observable behavior or acceptance criteria | Issue or active OpenSpec change; canonical specs at closeout; docs/user-guide.md, and both README files if they mention it |
| Stored records, identities, import/export or portability | docs/data-contract.md and affected specs |
| Module boundaries, coordination or execution model | docs/architecture.md |
| Build, packaging or checks | docs/building.md |
| Source locations, owners or execution paths | docs/source-map.md and affected links |
| Agent permissions, QA policy or protected workflow | AGENTS.md; repair conflicting references elsewhere |
| Coding conventions | docs/coding-principles.md |
| Test execution or QA procedure | tests/README.md |
| Durable product decision | docs/product-vision.md; release gates in docs/release-requirements.md |
| Research result, or a dependency or model added or changed | docs/technical-research.md, including license and redistribution evidence |
| Defect confirmed, fixed or disproved | docs/known-issues.md |

## Documentation verification

Check changed relative links and heading anchors against the current tree, and
paths, tables and line endings against .editorconfig. Run the applicable
[OpenSpec checks](../openspec/README.md#validation) when specs change. Report
unrun checks as unrun. Desktop QA is normally unnecessary for documentation.
Keep decisions, current specifications and historical research evidence
distinct, and leave historical archives intact.
