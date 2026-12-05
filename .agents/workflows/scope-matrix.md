# AI-DLC Lite — Authoritative Scope & Stage Matrix (v2.11.5)

This matrix replaces the compiled `stage-graph.json` and `scope-grid.json` from full AI-DLC v2.11.5. Use it to determine stage ordering, execution eligibility per scope, lead/support agents, reviewers, and advisory pre-gate checklists.

## 1. Scopes Overview (11 Scopes)

| Scope | Default Depth | Skeleton | Executed Stages | Description |
|---|---|---|---|---|
| `poc` | Minimal | off | 8 | Rapid time-boxed prototype or technical spike |
| `bugfix` | Minimal | off | 9 | Root-cause diagnosis, targeted fix, and regression verification |
| `express` | Minimal | off | 10 | Fast path for clear, small features with requirement-driven tests |
| `refactor` | Standard | off | 10 | Behavior-preserving restructuring of existing code |
| `security-patch` | Standard | off | 10 | Targeted security vulnerability remediation and validation |
| `infra` | Standard | on | 15 | Infrastructure, IaC, and operational environment changes |
| `mvp` | Standard | on | 23 | Lean end-to-end product launch |
| `classic` | Standard | off | 18 | Inception → Construction through Build and Test (skips Ideation, CI Pipeline and Operation) |
| `workshop` | Standard | off | 26 | Guided hands-on learning / workshop build |
| `feature` | Standard | on | 33 | Full-lifecycle feature delivery at Standard depth (default fallback) |
| `enterprise` | Comprehensive | on | 33 | Full-lifecycle delivery at Comprehensive depth with full governance |

See `.agents/workflows/scopes/aidlc-<scope>.md` for keyword triggers and detailed rationale for each scope.

## 2. Complete 33-Stage Graph & Scope Execution Matrix

Legend: `✓` = EXECUTE (subject to `CONDITIONAL` applicability), `—` = SKIP.

Scopes key: `bug` = bugfix, `cls` = classic, `ent` = enterprise, `exp` = express, `fea` = feature, `inf` = infra, `mvp` = mvp, `poc` = poc, `ref` = refactor, `sec` = security-patch, `wrk` = workshop.

| # | Phase | Stage Slug | Exec | Mode | Lead Agent | Reviewer | Advisory Checklists (`sensors`) | bug | cls | ent | exp | fea | inf | mvp | poc | ref | sec | wrk |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.1 | initialization | `workspace-scaffold` | ALWAYS | inline | orchestrator | — | — | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 0.2 | initialization | `workspace-detection` | ALWAYS | inline | orchestrator | — | — | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 0.3 | initialization | `state-init` | ALWAYS | inline | orchestrator | — | — | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 1.1 | ideation | `intent-capture` | ALWAYS | inline | `aidlc-product-agent` | `aidlc-product-lead-agent` | claim-sources, required-sections, upstream-coverage | — | — | ✓ | — | ✓ | — | ✓ | ✓ | — | — | — |
| 1.2 | ideation | `market-research` | COND | inline | `aidlc-product-agent` | — | required-sections, upstream-coverage | — | — | ✓ | — | ✓ | — | — | — | — | — | — |
| 1.3 | ideation | `feasibility` | COND | inline | `aidlc-architect-agent` | — | required-sections, upstream-coverage | — | — | ✓ | — | ✓ | — | ✓ | — | — | — | — |
| 1.4 | ideation | `scope-definition` | ALWAYS | inline | `aidlc-product-agent` | — | required-sections, upstream-coverage | — | — | ✓ | — | ✓ | — | ✓ | — | — | — | — |
| 1.5 | ideation | `team-formation` | COND | inline | `aidlc-delivery-agent` | — | required-sections, upstream-coverage | — | — | ✓ | — | ✓ | — | — | — | — | — | — |
| 1.6 | ideation | `rough-mockups` | COND | inline | `aidlc-design-agent` | `aidlc-product-lead-agent` | required-sections, upstream-coverage | — | — | ✓ | — | ✓ | — | ✓ | — | — | — | — |
| 1.7 | ideation | `approval-handoff` | ALWAYS | inline | `aidlc-delivery-agent` | — | required-sections, upstream-coverage | — | — | ✓ | — | ✓ | — | — | — | — | — | — |
| 2.1 | inception | `reverse-engineering` | COND | pipeline | `aidlc-developer-agent` | — | required-sections, upstream-coverage | ✓ | ✓ | ✓ | ✓ | ✓ | — | ✓ | ✓ | ✓ | ✓ | ✓ |
| 2.2 | inception | `practices-discovery` | COND | subagent | `aidlc-pipeline-deploy-agent` | — | required-sections, upstream-coverage | — | ✓ | ✓ | — | ✓ | ✓ | ✓ | — | — | — | ✓ |
| 2.3 | inception | `requirements-analysis` | ALWAYS | inline | `aidlc-product-agent` | `aidlc-product-lead-agent` | required-sections, upstream-coverage | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 2.4 | inception | `user-stories` | COND | mob | `aidlc-product-agent` | `aidlc-product-lead-agent` | required-sections, upstream-coverage, traceability | — | ✓ | ✓ | — | ✓ | — | ✓ | — | — | — | ✓ |
| 2.5 | inception | `refined-mockups` | COND | inline | `aidlc-design-agent` | `aidlc-product-lead-agent` | required-sections, upstream-coverage | — | ✓ | ✓ | — | ✓ | — | ✓ | — | — | — | ✓ |
| 2.6 | inception | `domain-design` | COND | inline | `aidlc-architect-agent` | `aidlc-architecture-reviewer-agent` | required-sections, upstream-coverage, traceability | — | ✓ | ✓ | — | ✓ | — | ✓ | — | — | — | ✓ |
| 2.7 | inception | `units-generation` | ALWAYS | inline | `aidlc-architect-agent` | `aidlc-architecture-reviewer-agent` | required-sections, upstream-coverage, traceability | — | ✓ | ✓ | — | ✓ | — | ✓ | — | — | — | ✓ |
| 2.8 | inception | `contract-design` | COND | inline | `aidlc-architect-agent` | `aidlc-architecture-reviewer-agent` | required-sections, upstream-coverage | — | ✓ | ✓ | — | ✓ | — | ✓ | — | — | — | ✓ |
| 2.9 | inception | `delivery-planning` | ALWAYS | inline | `aidlc-delivery-agent` | — | required-sections, upstream-coverage | — | ✓ | ✓ | — | ✓ | — | ✓ | — | — | — | ✓ |
| 3.1 | construction | `functional-design` | COND | inline | `aidlc-architect-agent` | `aidlc-architecture-reviewer-agent` | required-sections, upstream-coverage, linter, type-check, traceability | — | ✓ | ✓ | — | ✓ | — | ✓ | — | ✓ | — | ✓ |
| 3.2 | construction | `nfr-requirements` | COND | inline | `aidlc-architect-agent` | `aidlc-architecture-reviewer-agent` | required-sections, upstream-coverage, linter, type-check, traceability | — | ✓ | ✓ | — | ✓ | ✓ | ✓ | — | — | ✓ | ✓ |
| 3.3 | construction | `nfr-design` | COND | inline | `aidlc-architect-agent` | `aidlc-architecture-reviewer-agent` | required-sections, upstream-coverage, linter, type-check, traceability | — | ✓ | ✓ | — | ✓ | ✓ | ✓ | — | — | — | ✓ |
| 3.4 | construction | `infrastructure-design` | COND | inline | `aidlc-aws-platform-agent` | `aidlc-architecture-reviewer-agent` | required-sections, upstream-coverage, linter, type-check, traceability | — | ✓ | ✓ | — | ✓ | ✓ | ✓ | — | — | — | ✓ |
| 3.5 | construction | `code-generation` | ALWAYS | subagent | `aidlc-developer-agent` | `aidlc-architecture-reviewer-agent` | required-sections, linter, type-check, traceability | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 3.6 | construction | `build-and-test` | ALWAYS | inline | `aidlc-quality-agent` | — | required-sections, upstream-coverage, type-check | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 3.7 | construction | `ci-pipeline` | COND | inline | `aidlc-pipeline-deploy-agent` | — | required-sections, upstream-coverage, linter, type-check | — | — | ✓ | — | ✓ | ✓ | ✓ | — | — | — | ✓ |
| 4.1 | operation | `deployment-pipeline` | COND | inline | `aidlc-pipeline-deploy-agent` | — | required-sections, upstream-coverage | ✓ | — | ✓ | ✓ | ✓ | ✓ | — | — | ✓ | ✓ | ✓ |
| 4.2 | operation | `environment-provisioning` | COND | inline | `aidlc-aws-platform-agent` | — | required-sections, upstream-coverage | — | — | ✓ | — | ✓ | ✓ | — | — | — | — | ✓ |
| 4.3 | operation | `deployment-execution` | COND | inline | `aidlc-pipeline-deploy-agent` | — | required-sections, upstream-coverage | ✓ | — | ✓ | ✓ | ✓ | ✓ | — | — | ✓ | ✓ | ✓ |
| 4.4 | operation | `observability-setup` | COND | inline | `aidlc-operations-agent` | — | required-sections, upstream-coverage | — | — | ✓ | ✓ | ✓ | ✓ | — | — | — | — | ✓ |
| 4.5 | operation | `incident-response` | COND | inline | `aidlc-operations-agent` | — | required-sections, upstream-coverage | — | — | ✓ | — | ✓ | — | — | — | — | — | ✓ |
| 4.6 | operation | `performance-validation` | COND | inline | `aidlc-quality-agent` | — | required-sections, upstream-coverage | — | — | ✓ | — | ✓ | — | — | — | — | — | ✓ |
| 4.7 | operation | `feedback-optimization` | COND | inline | `aidlc-operations-agent` | — | required-sections, upstream-coverage | — | — | ✓ | — | ✓ | — | — | — | — | — | ✓ |

## 3. File Path Convention

- Stage workflow file: `.agents/workflows/stages/<phase>/<slug>.md`
- Lead / reviewer agent persona: `.agents/workflows/agents/<agent>.md`
- Advisory sensor checklist: `.agents/workflows/sensors/aidlc-<sensor>.md`
- Stage outputs: `aidlc/spaces/<space>/intents/<intent>/<phase>/<slug>/`
- Stage diary: `aidlc/spaces/<space>/intents/<intent>/<phase>/<slug>/memory.md`
