---
name: refactor
depth: Minimal
keywords:
  - refactor
  - clean up
  - simplify
description: Clean up existing code
skeleton: off
existing_code: true
guard_policy: off
sensors: on
learnings: on
summary_confirmation: on
plan_approval: on
collaborators: off
---

# refactor scope

Minimal depth for cleaning up existing code without changing behaviour.
Like `bugfix` it skips ideation and most operations, but it adds back
functional-design — a refactor reshapes structure, so the design of the
behaviour being preserved matters — and retains the deployment stages needed
to ship the verified change.

## Ceremony defaults

Guard Policy defaults to `off`: inputs that change after an approval are recorded and announced in one line instead of reopening it. Human approval gates and the audit trail stay in force. A team memory holding `Mode: strict` still wins.

- Sensors: `on` · Learnings: `on` · Summary confirmation: `on` · Plan approval: `on` · Collaborators: `off`
- Collaborators are `off`: each stage runs with its lead agent only. `/aidlc --collaborators on` brings the support agents in.

Override per intent with `/aidlc --sensors on|off`, `--learnings on|off`, `--summary-confirmation on|off`, `--plan-approval on|off` and `--collaborators on|off`. See `.agents/rules/aidlc-core.md` for what each switch does.

## Why these stages, why skip those

Refactoring is structure-preserving change on a known codebase. It runs
reverse-engineering (understand what exists), requirements-analysis
(pin down the behaviour to preserve), functional-design (the target
shape), then code-generation and build-and-test (apply and verify the
existing suite stays green). It skips discovery, environment provisioning,
and broader operational readiness because there is no new product or
infrastructure surface, while deployment-pipeline and deployment-execution
carry the verified refactor through the existing delivery path. One of the
three incremental scopes that skip the walking-skeleton ceremony.

## Membership

Keyword triggers: `refactor`, `clean up`, `simplify`. Initialization,
reverse-engineering, requirements-analysis, functional-design,
code-generation, build-and-test, deployment-pipeline, and
deployment-execution execute; the rest is SKIP.
