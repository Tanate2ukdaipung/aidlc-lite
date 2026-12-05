---
name: bugfix
depth: Minimal
keywords:
  - fix
  - bug
  - broken
  - bugfix
description: Fix a specific bug
skeleton: off
runner: true
review_cap: advisory
existing_code: true
guard_policy: off
sensors: on
learnings: off
summary_confirmation: off
plan_approval: on
collaborators: off
---

# bugfix scope

Minimal depth for fixing one specific bug in an existing codebase. It
skips ideation entirely (there is no new product to discover), runs
reverse-engineering to understand the current code, pulls requirements for
the fix, then generates, tests, and deploys it.

## Ceremony defaults

Guard Policy defaults to `off`: inputs that change after an approval are recorded and announced in one line instead of reopening it. Human approval gates and the audit trail stay in force. A team memory holding `Mode: strict` still wins.

- Sensors: `on` · Learnings: `off` · Summary confirmation: `off` · Plan approval: `on` · Collaborators: `off`
- Collaborators are `off`: each stage runs with its lead agent only. `/aidlc --collaborators on` brings the support agents in.

Override per intent with `/aidlc --sensors on|off`, `--learnings on|off`, `--summary-confirmation on|off`, `--plan-approval on|off` and `--collaborators on|off`. See `.agents/rules/aidlc-core.md` for what each switch does.

## Why these stages, why skip those

A bug fix is incremental work on a known system. It needs to understand
what exists (reverse-engineering), state what "fixed" means
(requirements-analysis), and change-plus-verify (code-generation,
build-and-test). It does not need market-research, user-stories,
domain-design, environment provisioning, or broader operational readiness,
but it retains deployment-pipeline and deployment-execution so the verified
fix can ship. This scope is one of the three incremental scopes that skip the
walking-skeleton ceremony (alongside `refactor` and `security-patch`), since
there is nothing to bootstrap.

## Membership

Keyword triggers: `fix`, `bug`, `broken` (word-boundary matched, so
"debug" and "fixture" do not trigger it). Initialization,
reverse-engineering, requirements-analysis, code-generation, build-and-test,
deployment-pipeline, and deployment-execution execute; the rest is SKIP.
