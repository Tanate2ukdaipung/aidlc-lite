---
name: classic
depth: Standard
keywords: []
description: "V1-style ceremony through Inception and Construction — the implicit default"
skeleton: off
review_cap: advisory
guard_policy: off
sensors: on
learnings: on
summary_confirmation: off
plan_approval: on
collaborators: off
---

# classic scope

`classic` is the implicit default scope — used when neither the user nor
`AWS_AIDLC_DEFAULT_SCOPE` names one — and restores v1-style ceremony through
Inception and Construction: one human approval per Inception stage. In
Construction the person approves each Unit's code plan and, under "Review each
checkpoint", its checkpoint. Ideation is skipped and Operation is not part of
this scope. Reviews are advisory: one pass per stage whose findings reach the
person at the approval gate. The walking skeleton and summary confirmation are
off; sensors and learnings are on.

## Ceremony defaults

Guard Policy defaults to `off`: inputs that change after an approval are recorded and announced in one line instead of reopening it. Human approval gates and the audit trail stay in force. A team memory holding `Mode: strict` still wins.

- Sensors: `on` · Learnings: `on` · Summary confirmation: `off` · Plan approval: `on` · Collaborators: `off`
- Collaborators are `off`: each stage runs with its lead agent only. `/aidlc --collaborators on` brings the support agents in.

Override per intent with `/aidlc --sensors on|off`, `--learnings on|off`, `--summary-confirmation on|off`, `--plan-approval on|off` and `--collaborators on|off`. See `.agents/rules/aidlc-core.md` for what each switch does.

## Why these stages, why skip those

AI-DLC v1 had no Ideation phase, so `classic` skips all seven Ideation stages.
It keeps all Inception stages and the Construction stages through Build and
Test. CI Pipeline and all seven Operation stages are skipped: teams bring
their own CI and downstream, and Build and Test is the one integrated build
across every unit. Only eight stages are unconditional: the three Initialization
stages, Requirements Analysis, Units Generation, Delivery Planning, Code
Generation, and Build and Test. The remaining Inception and Construction work
is CONDITIONAL and self-selects from project context, preserving v1's adaptive
behavior.

Its test strategy inherits Standard from its depth, so production testing
expectations remain in force. The separate `workshop` scope keeps the previous
26-stage Classic shape (including CI Pipeline and Operation) with the
teaching-oriented Minimal test override. Existing Classic intents keep the stage
list recorded in their `aidlc-state.md`; only new intents get the 18-stage plan.

## Membership

Initialization, every Inception stage, and the Construction stages through
Build and Test are in the grid: 18 of 33 stages. All seven Ideation stages,
CI Pipeline, and all seven Operation stages are SKIP. The scope intentionally
has no keywords; name it explicitly or use the implicit default.
