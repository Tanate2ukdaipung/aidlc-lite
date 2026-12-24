---
name: express
depth: Minimal
keywords:
  - express
  - lightweight
description: "Lightest run: requirements to deploy, no design pass, no reviewers"
skeleton: off
runner: true
review_cap: none
guard_policy: off
sensors: off
learnings: off
summary_confirmation: off
plan_approval: off
collaborators: off
---

# express scope

`express` answers the community request for a lightweight run. It follows a
straight line from requirements to code, test, and deploy without a design
pass or reviewer dispatch.

## Ceremony defaults

Guard Policy defaults to `off`: inputs that change after an approval are recorded and announced in one line instead of reopening it. Human approval gates and the audit trail stay in force. A team memory holding `Mode: strict` still wins.

- Sensors: `off` · Learnings: `off` · Summary confirmation: `off` · Plan approval: `off` · Collaborators: `off`
- Plan approval is `off`: once the code plan is written, show one line naming it and start Code Generation. The person can ask to review a plan, or to be asked about every plan, at any time.
- Collaborators are `off`: each stage runs with its lead agent only. `/aidlc --collaborators on` brings the support agents in.

Override per intent with `/aidlc --sensors on|off`, `--learnings on|off`, `--summary-confirmation on|off`, `--plan-approval on|off` and `--collaborators on|off`. See `.agents/rules/aidlc-core.md` for what each switch does.

## Why these stages, why skip those

Requirements Analysis establishes the contract, Code Generation implements
it, Build and Test verifies it, and the Operation tail can deploy and observe
the result. Reviewers are disabled by `review_cap: none`. Minimal testing still
requires requirement-driven unit tests with a happy-path floor per component.

**UI changes in `express`**: When an `express` task introduces or redesigns UI screens, components, or visual states, suggest `/aidlc --add refined-mockups` (or lock an approved mockup artifact before `code-generation`), record durable styling/motion rules in `aidlc/spaces/<space>/memory/project.md` under `## UI & Design System`, and verify built UI against the approved mockup via the `## Mockup Parity` table in `build-and-test-summary.md`.

The swarm path is structurally unreachable because `express` skips Units
Generation, so no Unit DAG can exist. Reverse Engineering remains CONDITIONAL
to provide brownfield understanding when existing code is present. The deploy
tail is also CONDITIONAL and self-skips when there is nothing to deploy. Its
stages use the approved requirements, workspace deployment configuration, build
results, and prior tail artifacts when full design producers are intentionally
absent.

## Membership

The grid contains the three Initialization stages, Reverse Engineering,
Requirements Analysis, Code Generation, Build and Test, Deployment Pipeline,
Deployment Execution, and Observability Setup. Every other stage is SKIP.
