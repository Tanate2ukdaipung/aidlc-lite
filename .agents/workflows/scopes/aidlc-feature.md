---
name: feature
depth: Standard
keywords: []
description: Full lifecycle for new features, practical depth
skeleton: on
runner: true
guard_policy: off
sensors: on
learnings: on
summary_confirmation: on
plan_approval: on
collaborators: off
---

# feature scope

The full-lifecycle scope for new feature work at practical depth. Like
`enterprise`, it runs every stage in the graph, but the stage bodies apply
Standard rather than Comprehensive depth — lighter ceremony, the same
end-to-end coverage from ideation through operation.

## Why every stage

A new feature still needs the full arc: understand the problem
(ideation), design it (inception), build and test it (construction), and
operate it (operation). `feature` keeps all of those so nothing silently
drops. The difference from `enterprise` is depth, expressed in the stage
bodies and the org/team rule layers, not in which stages run.

## Membership

`feature` marks all 33 stages EXECUTE. It remains the implicit freeform fallback
and is also available through `--scope feature` and the `/aidlc-feature` runner.
There are no keyword triggers of its own.

## Ceremony defaults

Guard Policy defaults to `off`: inputs that change after an approval are recorded and announced in one line instead of reopening it. Human approval gates and the audit trail stay in force. A team memory holding `Mode: strict` still wins.

- Sensors: `on` · Learnings: `on` · Summary confirmation: `on` · Plan approval: `on` · Collaborators: `off`
- Collaborators are `off`: each stage runs with its lead agent only. `/aidlc --collaborators on` brings the support agents in.

Override per intent with `/aidlc --sensors on|off`, `--learnings on|off`, `--summary-confirmation on|off`, `--plan-approval on|off` and `--collaborators on|off`. See `.agents/rules/aidlc-core.md` for what each switch does.

