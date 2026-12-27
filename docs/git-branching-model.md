---
title: git branching model
version: v0.3.0
---

<!-- markdownlint-disable MD025 -->

# Git branching model

<!-- markdownlint-enable MD025 -->

This document describes where changes are committed and how they reach GitHub. Agent Git permissions are defined in [AGENTS.md](../AGENTS.md#2-agent-workflows-and-permissions).

## One branch

- `default` is the only branch. The founder and local agents commit to it directly.
- Agents commit locally and push `default` when there is a reason, not after every commit, as set out in [AGENTS.md](../AGENTS.md#local-workspace-agents). The repository is public, so every push is publication.
- Agents use no working branches or pull requests, unless the founder explicitly asks for one.
- Several agents may share the working folder, so each commits only the files of its own change.

## Change history

- Keep one commit per logical change, as described in [Git commit style](git-commit-style.md).
- Keep the history linear, without merge commits.
- Never rewrite or force-push shared history.

## Outside contributions

The repository is public, so people outside the project may open pull requests from their own forks.

- Keep each one to a single logically complete change, with its tests, translations and documentation.
- Only the founder decides on merging, by squash or rebase.

## Tags

The founder creates release tags. When a release is published, change the version, sizes and direct
download links in both README files.
