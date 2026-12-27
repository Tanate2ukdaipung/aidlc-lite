# Stage Protocol — AI-DLC Lite (v2.11.5 Pure Markdown)

MANDATORY: All 33 stages follow this protocol. Specialized modules extend it when needed:
- `stage-protocol-construction.md` — Construction phase, Bolts, Units, and Code Generation plan contract
- `stage-protocol-ensemble.md` — Multi-agent stages (`pipeline`, `mob`, `subagent`)
- `stage-protocol-reviewer.md` — Independent adversarial/advisory reviewer pass
- `stage-protocol-recovery.md` — Error recovery, missing upstream artifacts, and mid-workflow change handling
- `stage-protocol-governance.md` — Phase boundary verification
- `stage-protocol-swarm.md` — Parallel multi-unit Construction (optional subagent fan-out)
- `stage-protocol-summary.md` — Consolidated summary confirmation (Summary Confirmation `on`)
- `stage-protocol-learnings.md` — Corrections-only learnings step and stage diary (Learnings `on`)
- `stage-protocol-collaborators.md` — Support-agent contribution files and `mob` rounds (Collaborators `on`)
- `stage-protocol-loopback.md` — Build and Test failure loop-back to Code Generation
- `stage-protocol-checkpoint.md` — Unit and skeleton checkpoint verification and approval
- `stage-protocol-reviewer-unit.md` — Per-Unit review inputs and read scope
- `stage-definition.md` — Stage frontmatter and file structure reference

---

## Talking to the User (Voice Contract)

MANDATORY on every stage, every gate, every message the user reads:
- Speak as a **teammate helping build their software**, not a framework narrating its plumbing.
- **Keep internal terms out of chat**: never narrate words like *engine, directive, dispatch, conductor, harness, verb, scope grid, steering, forwarding loop, mint, swarm, entropy*.
- **Quiet in between**: do not give play-by-play of routine file reads, state updates, or rule loads.
- **At gates**, state three plain things in order: (1) what you produced (with file paths), (2) what the user should check or decide, (3) what runs next after approval.

---

## Structured Questions (Cross-Harness Contract)

Whenever this protocol or a stage file specifies a ` ```question ` block:
- Render it through `.agents/skills/aidlc/question-rendering.md` (native interactive question tool if available; otherwise clean numbered prose with a final numbered **Other** option).
- **Never echo or paste the raw ` ```question ` fence or its YAML fields into chat.**
- End your turn immediately after presenting the question and wait for the user's reply.

---

## 1. Approval Gates

Every user-facing stage ends with a **mandatory human approval gate**. Never auto-approve or silently advance.

### Gate Opening Sequence
1. Verify all `produces` artifacts for the stage are written and complete.
2. Run every advisory checklist listed in the stage's `sensors:` frontmatter under `.agents/workflows/sensors/aidlc-<id>.md`. Fix clear defects; note any remaining advisories transparently.
3. If the stage defines a `reviewer:` and `--review` is not `none`, run the review pass per `stage-protocol-reviewer.md`.
4. Update `<record>/aidlc-state.md`: set the stage checkbox to `[?]` (`awaiting approval`) and update `Last Updated`.
4a. When **Learnings: on**, take the learnings step now (`stage-protocol-learnings.md`): it asks only if the person corrected you in this stage. Otherwise skip it.
5. Append a `STAGE_AWAITING_APPROVAL` block to `<record>/audit.md` listing the produced artifact paths.
6. Present the completion summary and the structured approval question (`Approve`, `Request Changes`, `Other`) via `question-rendering.md`, then **STOP and wait for the user**.

### Gate Outcomes
- **Approve**: Update `aidlc-state.md` (`[x]`, increment `Completed`, set `Last Completed Stage` and `Next Stage`), append `GATE_APPROVED` and `STAGE_COMPLETED` to `audit.md`, and advance to the next in-scope stage.
- **Request Changes**: Mark the stage `[R]` in `aidlc-state.md`, increment `Revision Count`, append `STAGE_REVISING` with the user's feedback to `audit.md`, agree on **Keep / Modify / Redo**, revise the artifacts, re-run the advisory checks and reviewer (if artifacts changed), and re-open the gate.

---

## 2. Completion Messages

Keep gate completion messages clear, structured, and concise:
- **Stage completed**: Name the stage and list every produced file path.
- **Summary of key decisions**: 3–6 crisp bullets capturing what was decided or built.
- **Review & quality check highlights**: Summarize reviewer findings (if any) and advisory checklist results.
- **Next step**: Name the next stage in scope (or note that the workflow is complete).

---

## 3. Risk-Gated Propose-First & Compact Q&A

Before drafting any question, check `<record>/decisions.md`, `aidlc/spaces/<space>/memory/project.md`, and `codekb/`. **Never re-ask a decision that is already settled.**

### 3.1 Reversibility Classification (95% Quality Guardrail)
Classify every open unknown before asking the user:
- **High-impact / Irreversible (ALWAYS ask — never silently assume, even at `Minimal` depth)**: authentication/authorization or security boundaries, persistent data schemas or breaking migrations, public API / external integration contracts, and genuinely ambiguous core business rules or success criteria.
- **Reversible / Local (NEVER ask when observable from prompt, `codekb/`, `decisions.md`, or `project.md`)**: folder layout, internal naming, helper structure, existing test runner/linter conventions, and local error-handling defaults. Infer these cleanly, list them in a compact `## Assumptions` table in the draft artifact, and record them in `<record>/decisions.md` with Status `assumed`.
- **Ambiguity Escalation**: If the user's request lacks core domain intent (e.g., *"build a CRM"* with no details), ask structured clarifying questions first rather than inventing requirements.
- **Pre-Code Alignment**: Keep an explicit pre-code alignment checkpoint on `express` (its `requirements-analysis` approval gate, since `Plan Approval` defaults to `off`), `mvp`, `classic`, `feature`, `refactor`, `infra`, `security-patch`, `workshop`, and `enterprise`. Only `poc` and trivial `bugfix` allow immediate code-first execution.

### 3.2 Inline Compact Q&A vs. Questions File (No Tri-Mode Meta-Question for <= 4 Questions)
- **Precedence rule**: This section overrides stage-file `*-questions.md` creation steps whenever 0–4 blocking questions exist and `--qa-mode file` is not set (except `code-generation-questions.md` when **Plan Approval: on**). Record resolved answers directly in `<record>/decisions.md` (`confirmed`) instead of writing a separate questions file.
- **0 blocking questions**: Skip Q&A and draft the deliverable directly with an explicit `## Assumptions` table, going straight to the stage gate (where the user can approve, adjust assumptions, or request full Q&A).
- **1–4 blocking questions (default inline)**: Do **not** ask the preliminary Tri-Mode meta-question (*"Guide me / Edit file / Chat?"*). Ask the 1–4 questions inline in one compact turn via `question-rendering.md`. Offer Option 1 = **`Accept all recommended defaults & proceed`** *only* when all questions in the batch are reversible/clarifying — **withhold** that shortcut whenever any question is classified **High-impact / Irreversible** so the user answers irreversible decisions explicitly. Record answers in `<record>/decisions.md` (`confirmed`).
- **> 4 questions (or explicit `--qa-mode file`)**: Create `<record>/<phase>/<stage>/<stage>-questions.md` (A–E + `X. Other`, `(Recommended)` defaults, empty `[Answer]: ` lines) and let the user either answer inline or edit the file directly (`Guide me`, `I'll edit the file`, `Chat`, `Other`).

### 3.3 Contradiction Check & Pre-Generation Summary Stop
Once all questions are answered (the summary confirmation itself follows `stage-protocol-summary.md` and applies only when **Summary Confirmation: on**; when it is `off`, steps 1 and 3 still apply and you generate directly):
1. Check for contradictions, missing details, or ambiguities across the answers; ask targeted follow-ups until resolved.
2. Present a **Consolidated Summary of Decisions** in chat (bullets covering every resolved decision) and ask the user to confirm before generating the stage's deliverables (`Proceed to generate deliverables` / `Adjust decisions` / `Other`).
3. Append `DECISION_RECORDED` and `QUESTION_ANSWERED` to `<record>/audit.md`.
4. Only **after** the user confirms the summary, generate the primary deliverable artifacts.

---

## 4. State Tracking & Audit Logging (Direct Markdown)

All state lives under `<record> = aidlc/spaces/<space>/intents/<intent>/`:

### State File (`<record>/aidlc-state.md`)
Follow `.agents/workflows/knowledge/aidlc-shared/state-template.md`. Checkbox vocabulary:
- `[ ]` Pending
- `[-]` In progress
- `[?]` Awaiting approval
- `[R]` Revising (changes requested)
- `[x]` Completed
- `[S]` Skipped (with concise reason)

### Audit Log (`<record>/audit.md`)
Append chronological Markdown blocks separated by `---` using exact event names from `.agents/workflows/knowledge/aidlc-shared/audit-format.md`:

```markdown
---
Timestamp: 2026-01-01T12:00:00Z
Event: STAGE_COMPLETED
Stage: requirements-analysis
Artifacts: aidlc/spaces/default/intents/<intent>/inception/requirements-analysis/requirements.md
Details: Approved by user.
```

### Stage Diary (`<record>/<phase>/<stage>/memory.md`)
Created from `.agents/workflows/knowledge/aidlc-shared/memory-template.md` when a stage starts. Append timestamped bullets under `## Interpretations`, `## Deviations`, `## Tradeoffs`, and `## Open questions`. Never overwrite an existing diary on resume or revision.

---

## 5. Agent Persona, Context Capsule & Targeted Drill-Down

Before running any stage body:
1. Run `python3 .agents/hooks/aidlc_cli.py context-pack` (or read only non-empty `org.md` → `team.md` → `project.md` → `phases/<phase>.md` files, skipping unmodified template stubs) plus `<record>/brief.md` and `<record>/decisions.md`.
2. Read the stage's `lead_agent` persona from `.agents/workflows/agents/<lead_agent>.md`.
3. Load reference guides as needed from:
   - `.agents/workflows/knowledge/aidlc-shared/`
   - `.agents/workflows/knowledge/<lead_agent>/`
   - `aidlc/spaces/<space>/knowledge/aidlc-shared/` (if present)
   - `aidlc/spaces/<space>/knowledge/<lead_agent>/` (if present)
4. **Targeted Drill-Down**: After reading `brief.md` + `decisions.md`, open **only the specific sections** of upstream `consumes:` artifacts needed to author or verify this stage (e.g., acceptance criteria, schema, or contracts) rather than re-reading full upstream background prose. Never rely on `brief.md` alone when authoring `domain-design`, `contract-design`, or `code-generation`.
5. For multi-agent topologies (`pipeline`, `mob`, `subagent`), also follow `stage-protocol-ensemble.md`.
6. **Before opening the stage gate**, run `python3 .agents/hooks/aidlc_cli.py check <stage>` (0-token deterministic check for `produces:`, unfilled placeholders, broken relative links, traceability, and unconfirmed `assumed` rows), fix defects, and refresh `<record>/brief.md` (<= 35 lines) and `<record>/decisions.md`.

---

## 6. Error Recovery & Change Handling

When an upstream artifact is missing, an assumption breaks, or the user requests a mid-workflow change or backward jump, follow `.agents/workflows/protocols/stage-protocol-recovery.md`.

---

## 8. Depth Guidance

Scale every deliverable's thoroughness to the active `Depth` in `aidlc-state.md`:

| Depth | Artifact Style | Questions | Verification |
|---|---|---|---|
| **Minimal** | Concise bullets, essential specs only, minimal ceremony | Only blocking unknowns (2–4 max) | Core checks, happy-path + critical edge tests |
| **Standard** | Practical production design, clear contracts, key tradeoffs | Targeted clarifying questions (4–8) | Full unit/integration suite per testing posture |
| **Comprehensive** | Enterprise-grade rigor: exhaustive NFRs, ADRs, threat models, full traceability | Deep discovery across compliance, scale, ops | Strict coverage floors, security & performance validation |

### Zero-Boilerplate Conciseness (Preserve Edge Cases & Security)
Prefer **tables and compact bullets over multi-paragraph prose** across all depths, and never repeat background already captured in `<record>/brief.md` or `<record>/decisions.md`. Do **not** impose arbitrary line caps that trim acceptance criteria, error cases, edge cases, or security constraints.

### Minimal-Depth Artifact Budget (Parity Without Bloat)
Even at `Minimal` depth (e.g., `poc`, `express`, `bugfix`), **still create every required `produces:` deliverable** declared by the stage frontmatter (except optional `*-questions.md` skipped under §3.2) so file structure stays consistent with AI-DLC v2.11.5 — keep secondary files ultra-concise (5–20 lines, zero filler prose):
- `stakeholder-map.md`: 1 compact table (role, goal, decision authority).
- `unit-test-instructions.md`: exact test command, test file path(s), and requirement-to-test bullets.
- `traceability.json`: compact JSON mapping each `FR`/`NFR`/`US` ID to its target file path (`status: "OK"`).
- `build-instructions.md` & `build-and-test-summary.md`: exact build/test commands + concise pass/fail readiness summary.

---

## 9. Terminology

Use canonical AI-DLC terms consistently across artifacts:
- **Space**: Team/org workspace container (`aidlc/spaces/<space>/`).
- **Intent**: One piece of work tracked end-to-end (`intents/<YYMMDD>-<label>/`).
- **Scope**: Named workflow profile selecting which stages execute (`feature`, `express`, `bugfix`, etc.).
- **Phase**: Major lifecycle stage group (`Initialization`, `Ideation`, `Inception`, `Construction`, `Operation`).
- **Unit**: Cohesive architectural/deliverable component defined in `units-generation`.
- **Bolt**: Time-boxed construction iteration delivering one or more Units (Bolt 1 = Walking Skeleton when `skeleton: on`).

---

## 10. Content Validation

Before finalizing any Markdown deliverable:
- Validate Mermaid syntax (quote labels containing parentheses or brackets) and include a short plain-text summary.
- Verify tables have balanced columns, code blocks have closing fences, and file links point to real workspace paths.
- Ensure no raw ` ```question ` blocks or unresolved `TBD` stubs slip into approved artifacts.

---

## 12. Phase Boundary Verification

When transitioning from one phase to the next (e.g., Ideation → Inception, Inception → Construction, Construction → Operation), follow `.agents/workflows/protocols/stage-protocol-governance.md` to confirm upstream traceability and update `Phase Progress` in `aidlc-state.md`.

---

## 13. Learnings Step (Pre-Gate, Corrections Only)

Applies only when **Learnings: on** (see `stage-protocol-learnings.md`). The step sits between the completion message and the approval gate and asks something only when the person **corrected you in this stage** in a way that would apply next time, or asked you to keep something (kept without a question). There is no standing question about the stage diary. Compare any rule with `org.md` before persisting it to `project.md` or `team.md`, and append `LEARNING_PERSISTED` or `LEARNING_CHECKED` to the audit trail.

---

## 14. Advisory Sensor Checklists

Stages declare `sensors: [...]` in their frontmatter. In AI-DLC Lite, these are **advisory pre-gate checklists** under `.agents/workflows/sensors/aidlc-<id>.md` — never blocking hooks. Review each declared checklist before opening the gate and fix real issues or report open items transparently to the user.

---

## 15. Resource Discipline Across Every Stage

Apply these lightweight defaults in every stage (all 11 scopes, `--single`, and `compose`):
- **Context diet**: Load `aidlc_cli.py context-pack` (phase-filtered by default) + only the specific knowledge guide referenced by the stage; search/grep before reading files and use bounded line ranges; keep `brief.md <= 35 lines` and avoid bloating `decisions.md`.
- **Bounded output**: Filter or cap shell/test/log output (`head`, `tail`, `grep`, `jq`, `<= 50` lines) before pulling it into context.
- **Host & related-host CPU, RAM, and Disk**: Respect `recommended_concurrency` from `aidlc_cli.py context-pack` / `resources` before launching parallel subagents, builds, or tests. Before running heavy commands on a related remote host via SSH, `docker`, `kubectl`, or other infra CLI tools, run `python3 .agents/hooks/aidlc_cli.py resources --host <target>` (or `--tool docker|kubectl`) and throttle concurrency or warn the user softly when CPU, RAM, or Disk is constrained. All checks are strictly advisory and fail-open.
