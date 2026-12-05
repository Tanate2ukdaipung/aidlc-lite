---
name: poc
depth: Minimal
keywords:
  - proof of concept
  - prototype
  - poc
  - spike
description: Prove feasibility fast
skeleton: on
review_cap: advisory
guard_policy: off
sensors: on
learnings: on
summary_confirmation: on
plan_approval: off
collaborators: off
---

# poc scope

Minimal depth aimed at proving feasibility fast. Almost everything except
the bare path to running code is skipped: capture the intent, reverse-
engineer any existing code, pull the requirements, then generate and test.
No design ceremony, no operations, no delivery planning.

## Ceremony defaults

Guard Policy defaults to `off`: inputs that change after an approval are recorded and announced in one line instead of reopening it. Human approval gates and the audit trail stay in force. A team memory holding `Mode: strict` still wins.

- Sensors: `on` · Learnings: `on` · Summary confirmation: `on` · Plan approval: `off` · Collaborators: `off`
- Plan approval is `off`: once the code plan is written, show one line naming it and start Code Generation. The person can ask to review a plan, or to be asked about every plan, at any time.
- Collaborators are `off`: each stage runs with its lead agent only. `/aidlc --collaborators on` brings the support agents in.

Override per intent with `/aidlc --sensors on|off`, `--learnings on|off`, `--summary-confirmation on|off`, `--plan-approval on|off` and `--collaborators on|off`. See `.agents/rules/aidlc-core.md` for what each switch does.

## Why these stages, why skip those

A proof of concept answers one question — "can this work?" — so it keeps
only the stages that get to an answer: intent-capture, reverse-engineering,
requirements-analysis, code-generation, build-and-test. The whole point is
to discard the rest (domain-design, units-generation, nfr work, the
operation phase) because a spike is throwaway. If the answer is yes,
re-scope to `feature`/`mvp` and run the full arc on the real build.

## Membership

Keyword triggers: `proof of concept`, `prototype`, `poc`, `spike`.
Initialization plus the thin feasibility path execute; everything else is
SKIP.
