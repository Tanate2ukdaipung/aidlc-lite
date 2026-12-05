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

## 3. Question Format & Tri-Mode Q&A

When a stage needs user input before generating artifacts:

### 3.1 Writing the Questions File
Create `<record>/<phase>/<stage>/<stage>-questions.md`:
- Group related questions under logical headings.
- Provide concrete, domain-grounded options `A` through `E` plus `X. Other (please specify)`.
- Include a clear recommended default where appropriate, marked `(Recommended)`.
- End every question with an empty `[Answer]: ` line.

### 3.2 Offering the Tri-Mode Choice
Present the interaction-mode structured question (via `question-rendering.md`):
1. **Guide me** — Walk through the questions interactively in chat (3–5 at a time), then record the user's answers into the questions file.
2. **I'll edit the file** — Wait while the user fills in `[Answer]:` tags directly in the file and replies when ready.
3. **Chat** — Discuss freely; extract concrete decisions and write them back into the questions file.
4. **Other** — User specifies how they want to proceed.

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

## 5. Agent Persona & Knowledge Loading

Before running any stage body:
1. Read active layered rules: `org.md` → `team.md` → `project.md` → `phases/<phase>.md` under `aidlc/spaces/<space>/memory/`.
2. Read the stage's `lead_agent` persona from `.agents/workflows/agents/<lead_agent>.md`.
3. Load reference guides as needed from:
   - `.agents/workflows/knowledge/aidlc-shared/`
   - `.agents/workflows/knowledge/<lead_agent>/`
   - `aidlc/spaces/<space>/knowledge/aidlc-shared/` (if present)
   - `aidlc/spaces/<space>/knowledge/<lead_agent>/` (if present)
4. Read every upstream artifact listed in the stage's `consumes:` frontmatter.
5. For multi-agent topologies (`pipeline`, `mob`, `subagent`), also follow `stage-protocol-ensemble.md`.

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

### Minimal-Depth Artifact Budget (Parity Without Bloat)
Even at `Minimal` depth (e.g., `poc`, `express`, `bugfix`), **still create every required `produces:` deliverable** declared by the stage frontmatter so file structure stays 100% consistent with AI-DLC v2.11.5 — keep secondary files ultra-concise (5–20 lines, zero filler prose):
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
