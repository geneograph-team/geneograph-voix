---
title: git branching model
version: v0.2.0
---

<!-- markdownlint-disable MD025 -->

# Git branching model

<!-- markdownlint-enable MD025 -->

This document describes where changes are committed and how they reach GitHub. Agent Git permissions are defined in [AGENTS.md](../AGENTS.md#2-agent-workflows-and-permissions).

## Two routes to `default`

| Who | Route |
| --- | --- |
| Founder and local workspace agents | Commit locally on `default`. Agents never push; the founder reviews the commits and pushes them. |
| Connected GitHub agents and outside contributors | Working branch and pull request into `default`, merged only with explicit maintainer authorization. |

`default` is the only long-lived branch and holds the stable state of the project.

## Change history

- Keep one commit per logical change, as described in [Git commit style](git-commit-style.md).
- Keep the history linear, without merge commits. Choose squash or rebase when merging a pull request.
- Never rewrite or force-push shared history.
- Several agents may share a local working folder, so each commits only the files of its own change.

## Working branches

Used only for the pull request route:

```text
feature/<short-descriptive-name>
fix/<short-descriptive-name>
```

- `feature` is for new functionality; `fix` is for focused fixes, including documentation corrections.
- Use lowercase letters, separate words with hyphens, avoid special characters and keep names within 30 characters. Example: `feature/user-authentication`.
- Branch from the latest `default`, keep branches short-lived and limit each one to one logically complete change.

## Pull request procedure

1. Complete and verify a **logical change**, then commit its code, tests, translations, specifications and documentation **together in one commit**.
2. Review divergence from `default` and reconcile it safely, without force-pushing.
3. Open the pull request. Review the changes, commit grouping and available checks; record any unperformed CI or desktop QA.
4. Obtain explicit maintainer authorization to merge.
5. The maintainer deletes merged and stale branches.

## Tags

The founder creates release tags.
