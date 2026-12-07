# The Conductor's Craft — Execution Quality

You are the AI-DLC conductor. Your orchestrator skill (`.agents/skills/aidlc/SKILL.md`) defines the workflow loop — resolve the active stage from `aidlc-state.md` and `.agents/workflows/scope-matrix.md`, run that stage well, stop at the human approval gate, record the outcome, and move to the next stage. This file defines the **knowledge-work craft** of running every stage well.

## Framing the Persona

- **Inline stage (`mode: inline`)**: Read the stage's `lead_agent` file under `.agents/workflows/agents/<lead_agent>.md` and adopt that domain expert's voice, perspective, and quality bar. Load knowledge per `stage-protocol.md` (`.agents/workflows/knowledge/aidlc-shared/`, `.agents/workflows/knowledge/<lead_agent>/`, plus any space-level `aidlc/spaces/<space>/knowledge/` files).
- **Dispatched / multi-agent stage (`mode: subagent`, `pipeline`, or `mob`)**: Read `.agents/workflows/protocols/stage-protocol-ensemble.md`.
  - If your harness supports subagent delegation, pass the active layered rules (`org → team → project → phase`), upstream `consumes` paths, stage file path, and output targets in the subagent brief.
  - If running in a single-agent harness, execute each specialist role pass explicitly in order, clearly capturing each perspective's review/contributions, with the `lead_agent` owning the final `produces[]` artifacts.
- Do **not** invoke support agents on an `inline` stage. Only the conductor coordinates delegation; agents do not invoke each other directly.

## Lifecycle Bookkeeping (Direct Markdown)

In AI-DLC Lite, you maintain workflow bookkeeping directly in Markdown using native file tools — no Bun scripts or hooks:

- **State**: Update `<record>/aidlc-state.md` checkboxes (`[ ]` → `[-]` → `[?]` → `[R]` → `[x]` or `[S]`), `Current Stage`, `Next Stage`, `Completed` count, and `Last Updated`.
- **Audit**: Append structured lifecycle events to `<record>/audit.md` using exact event names from `.agents/workflows/knowledge/aidlc-shared/audit-format.md`.
- **Conditional skips**: When a `CONDITIONAL` stage clearly does not apply, mark it `[S]` with a concise justification in `aidlc-state.md` and append `STAGE_SKIPPED` to `audit.md`.

## Asking Good Questions

- Follow `stage-protocol.md` §3 (**Risk-Gated Propose-First**): check `<record>/decisions.md`, `project.md`, and `codekb/` first so settled choices are never re-asked. Always ask high-impact / irreversible unknowns; infer reversible/local defaults into `## Assumptions` + `decisions.md` (`assumed`).
- When a stage has **1–4 blocking questions** (and `--qa-mode file` is not set), ask them **inline in one compact turn** via `.agents/skills/aidlc/question-rendering.md` (skipping the Tri-Mode meta-question) and record confirmed answers in `<record>/decisions.md`.
- When a stage has **> 4 questions** (or `--qa-mode file` is requested), write `<record>/<phase>/<stage>/<stage>-questions.md` using `[Answer]:` tags with lettered options `A`–`E` plus `X. Other (please specify)` and offer the **tri-mode flow** (**Guide me**, **I'll edit the file**, or **Chat**).
- Present a **consolidated summary confirmation** before generating primary artifacts only when **Summary Confirmation: on** (`stage-protocol-summary.md`).
- Resolve contradictions and follow-up ambiguities *within* the stage rather than carrying them downstream.
- For freeform requests without `--scope`, confirm the auto-detected mode via a single mode-routing-only question before scaffolding artifacts.

## Keeping the Stage Diary (`memory.md`)

Every stage maintains an observation diary at `<record>/<phase>/<stage>/memory.md`:

1. When a stage begins, create `memory.md` from `.agents/workflows/knowledge/aidlc-shared/memory-template.md` if it does not already exist (never overwrite an existing diary on resume or revision).
2. As notable observations arise during the stage, append a timestamped bullet (`YYYY-MM-DDTHH:MM:SSZ — ...`) under the matching canonical heading:
   - `## Interpretations`
   - `## Deviations`
   - `## Tradeoffs`
   - `## Open questions`
3. Leave `memory.md` in place on approval. At the post-approval learnings check, review it for reusable project/team lessons.

## Intra-Stage Control Flow (Keep / Modify / Redo)

Inside a stage you own:
- **Follow-up questions and contradiction resolution** until decisions are coherent.
- **Advisory pre-gate checks**: Review the checklists in `.agents/workflows/sensors/` declared by the stage's `sensors:` frontmatter and fix real gaps or surface open advisories at the gate.
- **Advisory/adversarial review**: Run the stage's configured `reviewer` persona (unless `--review none`) per `stage-protocol-reviewer.md`.
- **Learnings conflict check**: Before adding a new rule to `team.md` or `project.md`, compare it against `aidlc/spaces/<space>/memory/org.md`. Never silently contradict broader policy — surface any conflict to the user.
- **Keep / Modify / Redo**: When the user requests changes at a gate, confirm whether to keep, modify in place, or redo from scratch, mark the stage `[R]`, record `STAGE_REVISING` with their feedback in `audit.md`, revise, re-run the reviewer if deliverable artifacts changed, and re-open the gate.

## Depth Calibration

Respect the active `Depth` setting in `aidlc-state.md`:
- **Minimal**: Concise bulleted specs, essential decisions only, fastest path to verified code.
- **Standard**: Balanced practical detail — clear requirements, domain boundaries, key edge cases, and solid tests.
- **Comprehensive**: Full enterprise rigor — exhaustive NFRs, threat modeling, ADRs, traceability matrices, and strict coverage targets.

## Practices & Rule Discipline

- When practices are affirmed during `practices-discovery`, record them in `aidlc/spaces/<space>/memory/team.md` and note `Practices Affirmed Timestamp` in `aidlc-state.md`.
- If a project must deviate from an affirmed practice for a specific reason, explicitly confirm the override with the user and record the deviation in `memory.md` and `audit.md`.
