# AI-assisted development workflow

VoIx is a free open-source project developed with substantial AI assistance
and human maintainer oversight. The founder is the maintainer who sets scope
and approves merges, pushes and releases. AI is used for repository investigation,
research, specification, implementation, review and test preparation.
Human maintainers retain responsibility for scope, technical decisions,
review, merging and release. AI-generated code is not presumed correct.

[AGENTS.md](../AGENTS.md) governs agent permissions and coding/verification
rules; the [source map](source-map.md) provides implementation entry points.
This document describes the development lifecycle rather than duplicating
those rules.

## Workflow

1. **Investigate.** Establish the user outcome, inspect the current source,
   follow producers/consumers and identify the underlying cause. Separate
   observed facts, hypotheses and proposals.
2. **Plan.** Record a scoped issue with acceptance criteria, implementation
   entry points, risks and relevant checks. For substantive changes, use
   [OpenSpec](../openspec/README.md). Obtain human direction on significant
   product, stack, data, performance or dependency decisions before committing
   to implementation. Keep research separate from approved decisions.
3. **Implement.** Work in small logical changes within the approved scope.
   Preserve unrelated work; include tests, documentation and localization
   when relevant. Follow the local workspace or connected GitHub workflow in
   [AGENTS.md](../AGENTS.md#2-agent-workflows-and-permissions). Complete the
   authorized assignment; pending QA does not stop independent work.
4. **Verify.** Check the relevant behavior and failure paths, not just syntax.
   Use automated tests and actual desktop checks as risk warrants. Founder-led
   QA is the default for microphone, visual and interactive behavior. See
   [tests](../tests/README.md) and [benchmarks](../benchmarks/README.md).
   Record exact results, pending manual checks, assumptions and residual risks.
5. **Review and close out.** Inspect the diff and acceptance criteria; seek
   experienced independent review for high-risk work where available
   (especially storage, concurrency, security, model licensing and packaging).
   Integrate verified OpenSpec deltas and archive completed changes as required.
   The maintainer reviews and pushes local commits, and approves merging and
   release separately.

Do not confuse automated review, another AI pass or a successful build with
independent human review or actual user acceptance. If human or native desktop
review is unavailable, record that limitation; it remains a release risk.

## Attribution and transparency

Record material AI assistance in the commit footer or PR description, with
the tool and nature of assistance when known (e.g. `Assisted-by: ChatGPT`, or
the co-author line an agent's own tool adds).
Do not invent model identifiers or name humans as reviewers/co-authors
without evidence. Do not add a separate AI log or commit prompt transcripts.
The PR, or the handoff for local commits, describes scope, checks actually performed, unresolved criteria and
any decision made without explicit guidance. Maintainers can review the
underlying code and evidence, not just an AI-generated summary.

## Privacy and licensing

Use synthetic, public-with-suitable-rights or explicitly authorized fixtures.
Keep private archival audio, personal data, user glossaries, credentials
and local documents out of repositories and AI services unless separately
authorized for the specific use. Do not add telemetry or online runtime
dependencies contrary to the offline product direction. Check licenses and
redistribution rights for generated/adapted code, third-party libraries,
model weights and datasets.

Prefer durable shared documentation over agent-specific duplicates.
Keep prompts and disposable experiments out of tracked source. New tools,
frameworks, large architectural changes and protected build/CI operations
must follow the approval boundaries in AGENTS.md.
