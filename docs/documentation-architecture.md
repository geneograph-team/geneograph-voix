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
| docs/current-architecture.md | Current technical baseline, ownership and data flow |
| docs/known-issues.md | User-reported and source-review baseline problems; link issues as they are created |
| docs/release-requirements.md | Release gates, open requirements and benchmark approach |
| docs/technical-research.md (planned) | Alternatives, benchmark evidence, trade-offs and recommended choices |
| docs/roadmap.md (planned) | Approved release scope, stages, dependencies and milestone gates |
| docs/git-branching-model.md / docs/git-commit-style.md | ChatGPT connected GitHub PR workflow |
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

The initial baseline is based on the founder's stated direction, feedback
from testing and static inspection of the pushed source. Architecture and
roadmap research are separate future work. No OpenSpec or additional
documentation tooling is introduced by this baseline.
