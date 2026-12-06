---
name: poc
depth: Minimal
keywords:
  - proof of concept
  - prototype
  - poc
  - spike
description: "Prove feasibility fast: hypothesis to runnable spike with promote-or-archive exit"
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

# poc scope

Minimal depth aimed at proving feasibility fast with zero unnecessary ceremony. Almost everything except the bare path from hypothesis to running code and smoke verification is skipped: capture the intent & PoC hypothesis, reverse-engineer any existing code, write minimal requirements, build directly, test, and decide whether to promote or archive the spike.

## Ceremony defaults

Guard Policy defaults to `off`: inputs that change after an approval are recorded and announced in one line instead of reopening it. Human approval gates and the audit trail stay in force. A team memory holding `Mode: strict` still wins.

- Sensors: `off` · Learnings: `off` · Summary confirmation: `off` · Plan approval: `off` · Collaborators: `off` · Review cap: `none`
- Plan approval is `off`: once the concise code plan is written, show one line naming it and start Code Generation. The person can ask to review a plan, or to be asked about every plan, at any time.
- Collaborators are `off`: each stage runs with its lead agent only. `/aidlc --collaborators on` brings the support agents in.
- Reviewers are disabled by `review_cap: none` for maximum spike velocity. Override with `/aidlc --review advisory` if you want a reviewer pass.

Override any switch per intent with `/aidlc --sensors on|off`, `--learnings on|off`, `--summary-confirmation on|off`, `--plan-approval on|off`, `--collaborators on|off`, and `--guard-policy off|relaxed|strict`. See `.agents/rules/aidlc-core.md` for what each switch does.

## PoC Mode Contract

1. **PoC Brief (in `intent-capture`)**: Keep `intent.md` ultra-concise and capture four concrete items:
   - **Core Hypothesis / Question**: The single technical or product question this spike answers ("Can X work with Y?").
   - **Success / Kill Criteria**: Observable pass/fail signal that proves or disproves the hypothesis.
   - **Throwaway Boundaries / Non-Goals**: What is intentionally mocked, hardcoded, or deferred (auth, scaling, polish, CI/deploy).
   - **Time-Box** (optional): Target budget (e.g., 2 hours, 1 day) before deciding.
2. **Fast Spike Build (`requirements-analysis` → `code-generation` → `build-and-test`)**:
   - Keep requirements minimal (happy path + success criteria only).
   - Write a short `code-generation-plan.md`, announce it in one line (`Plan Approval: off`), and build the runnable prototype plus smoke tests that directly exercise the success criteria.
3. **PoC Exit Decision (after `build-and-test` completes)**:
   - Summarize the **PoC Verdict** (`Proven` / `Disproven` / `Inconclusive`) against the Success Criteria, then present a structured exit choice via `question-rendering.md`:
     1. **Promote to `mvp`** — Re-scope this intent with `/aidlc --scope mvp` to carry validated findings into lean production design and testing.
     2. **Promote to `feature`** — Re-scope this intent with `/aidlc --scope feature` for the full production lifecycle.
     3. **Archive spike** — Mark the intent `- **Archived**: true` (`intent archive`) and log `POC_VERDICT` + `WORKFLOW_ARCHIVED` in `audit.md` so the spike stays on disk as reference without resuming.
     4. **Iterate spike** — Loop back with a refined hypothesis.

## Why these stages, why skip those

A proof of concept answers one question — "can this work?" — so it keeps only the stages that get to an answer: `intent-capture`, `reverse-engineering` (conditional on brownfield), `requirements-analysis`, `code-generation`, and `build-and-test`. Everything else (`domain-design`, `units-generation`, `nfr` work, `ci-pipeline`, and the `operation` phase) is skipped because a spike is throwaway until proven.

## Membership

Keyword triggers: `proof of concept`, `prototype`, `poc`, `spike` (or invoke directly via `/aidlc-poc`).
Initialization (3 stages) plus the 5-stage feasibility path execute (8 stages total); everything else is SKIP.
