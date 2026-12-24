---
name: mvp
depth: Standard
keywords:
  - mvp
  - minimum viable
description: Skip operations, ship the core
skeleton: on
runner: true
guard_policy: off
sensors: on
learnings: on
summary_confirmation: off
plan_approval: on
collaborators: off
---

# mvp scope

Standard depth, but trims the front and back of the workflow to ship the
core fast. Ideation runs a reduced ceremony (no market-research, no
team-formation, no approval-handoff) and the entire operation phase is
skipped — an MVP proves the product, it does not yet carry production
operations weight.

## Ceremony defaults

Guard Policy defaults to `off`: inputs that change after an approval are recorded and announced in one line instead of reopening it. Human approval gates and the audit trail stay in force. A team memory holding `Mode: strict` still wins.

- Sensors: `on` · Learnings: `on` · Summary confirmation: `off` · Plan approval: `on` · Collaborators: `off`
- Collaborators are `off`: each stage runs with its lead agent only. `/aidlc --collaborators on` brings the support agents in.

Override per intent with `/aidlc --sensors on|off`, `--learnings on|off`, `--summary-confirmation on|off`, `--plan-approval on|off` and `--collaborators on|off`. See `.agents/rules/aidlc-core.md` for what each switch does.

## Why these stages, why skip those

The full inception and construction passes stay EXECUTE: an MVP is still
real software that needs design, code, and tests. What it skips is the
discovery overhead that only pays off at scale (market-research,
team-formation) and the operation stages (deployment-pipeline,
environment-provisioning, deployment-execution, observability-setup,
incident-response, performance-validation, feedback-optimization), which
belong to a product past its first proof. Promote to `feature` or
`enterprise` when the MVP graduates.

## Membership

Keyword triggers: `mvp`, `minimum viable`. Initialization, the reduced
ideation set, all of inception, and the build path of construction run;
operation is skipped wholesale.
