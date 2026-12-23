# OpenSpec workflow

VoIx adopts the GeneoGraph prototype's compact OpenSpec convention for
verified current behavior and focused work in progress. OpenSpec complements
GitHub issues; it is not a duplicate tracker or a product roadmap.

- [specs/](specs/README.md): canonical current capability requirements in
  specs/<capability>/spec.md, grounded in source and verification.
- [changes/](changes/README.md): active focused proposals, designs, task
  checklists and delta specs. Proposed behavior is not current functionality
  or implementation authorization.
- [changes/archive/](changes/archive/README.md): completed historical changes,
  which may be superseded; not current requirements.

## Starting a change

Read the relevant issue, [source map](../docs/source-map.md), existing specs
and approved product constraints. For substantive feature, behavioral,
architecture or data-contract changes, create one lower-kebab-case change
folder. Use proposal.md (why, scope and affected capabilities), design.md
(technical decisions/trade-offs, when needed), tasks.md (checkable work and
verification), and specs/<capability>/spec.md for requirement deltas. Keep
the artifacts proportional; tiny fixes or isolated documentation changes
do not require a change folder. Obtain approval for unresolved major
decisions before implementing; a proposal alone does not grant permission.

Write behavior as testable requirements and scenarios, independent of
incidental implementation detail. Use ADDED, MODIFIED and REMOVED
Requirements in deltas where appropriate (RENAMED if necessary), with
Requirement headings and Scenario headings, SHALL/MUST and WHEN/THEN
conditions. MODIFIED entries include the complete revised requirement and
its scenarios. Maintain stable capability names and avoid duplicating
requirements across specs.

Keep each requirement concise and put operational details in scenarios.
Group specs by durable capability, not by issue. A scenario describes expected
behavior; it is not proof that a test ran.

## Validation

When changing specs or changes, run from the repository root if the OpenSpec
CLI is installed, and record its version and actual results:

```sh
openspec --version
openspec validate --strict --specs
openspec validate --strict --changes
```

Nothing to validate is not a pass. These are local checks, not a CI gate. Do
not reword requirements just to silence warnings.

## Completion and automatic archive

For each approved substantive change, complete this closeout in the same
work item/PR without requiring a separate user request. A pending check does
not interrupt independent authorized work:

1. Verify acceptance criteria and record the exact checks actually run.
   Keep materially unresolved work active unless the founder explicitly
   accepts the deferral. Explicitly delegated or accepted
   manual QA must still be recorded as not run, not silently passed.
2. Integrate verified final deltas into canonical specs, reconciling
   superseded behavior and removing obsolete requirements. Do not publish
   aspirational features as verified current behavior.
3. Complete checklist items only for work done or explicitly accepted,
   with any limitations recorded in the change and PR.
4. Archive using OpenSpec's archive operation if available and appropriate,
   or move the change intact to changes/archive/YYYY-MM-DD-<change-name>/.
   Remove the original active paths. Preserve historical evidence.
5. Include updated specs, archived change, code, tests and affected docs
   in the same logical commit or PR. Do not merge or change CI/release automation
   without separate authorization. Local commits and pull requests follow
   [AGENTS.md](../AGENTS.md#2-agent-workflows-and-permissions).

## Initial adoption

This setup creates conventions and directory guides, not fabricated
historical changes or verified specs for the current test build. Establish
capability specs through source inspection and appropriate validation as
work proceeds. CLI installation, version selection and validation commands
are not part of this documentation change; use the existing installed
tool if available, otherwise maintain compatible Markdown manually and
report unperformed CLI checks. No new dependency or CI integration is
implied.

See [documentation ownership](../docs/documentation-architecture.md)
and [agent instructions](../AGENTS.md).
