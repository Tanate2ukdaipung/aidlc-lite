---
name: workshop
depth: Standard
testStrategy: Minimal
keywords:
  - workshop
  - lab
  - training
description: Facilitated group session with mandatory gates
skeleton: on
review_cap: advisory
guard_policy: off
sensors: on
learnings: on
summary_confirmation: on
plan_approval: on
collaborators: off
---

# workshop scope

Standard depth for a facilitated group session with mandatory gates, but
with a Minimal test strategy - the `testStrategy` override that keeps the
test floor light for a teaching context. It runs the inception,
construction, and operation arc end to end (so participants see the whole
lifecycle) while skipping the ideation discovery stages that a facilitator
front-loads by hand.

## Ceremony defaults

Guard Policy defaults to `off`: inputs that change after an approval are recorded and announced in one line instead of reopening it. Human approval gates and the audit trail stay in force. A team memory holding `Mode: strict` still wins.

- Sensors: `on` · Learnings: `on` · Summary confirmation: `on` · Plan approval: `on` · Collaborators: `off`
- Collaborators are `off`: each stage runs with its lead agent only. `/aidlc --collaborators on` brings the support agents in.

Override per intent with `/aidlc --sensors on|off`, `--learnings on|off`, `--summary-confirmation on|off`, `--plan-approval on|off` and `--collaborators on|off`. See `.agents/rules/aidlc-core.md` for what each switch does.

## Why these stages, why skip those

A workshop walks a group through the methodology, so it keeps the
substantive build and operate stages visible: reverse-engineering,
practices-discovery, the full inception design pass, construction, and the
operation phase all run. It skips the early ideation ceremony
(market-research, feasibility, scope-definition, team-formation,
rough-mockups, approval-handoff) because the facilitator scopes the
exercise up front rather than running those stages live. The
`testStrategy: Minimal` override means tests are demonstrated, not held to
the production floor.

## Membership

Keyword triggers: `workshop`, `lab`, `training`. Initialization, the
inception set, all of construction, and all of operation execute; the
ideation discovery stages are SKIP.

Workshop is also the home of the previous 26-stage Classic shape (Inception, all of Construction including CI Pipeline, and all Operation stages) for teams that still want it.
