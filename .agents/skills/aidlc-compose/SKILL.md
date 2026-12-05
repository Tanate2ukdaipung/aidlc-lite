---
name: aidlc-compose
description: >
  Adaptive workflow composer for AI-DLC Lite. Analyzes a task description, scan report,
  or live workflow state and proposes the minimum viable stage plan, stopping at an
  Approve / Edit / Reject gate before modifying aidlc-state.md.
---

# AI-DLC Lite — Adaptive Workflow Composer (`/aidlc-compose`)

1. Read `.agents/workflows/agents/aidlc-composer-agent.md`, `.agents/workflows/knowledge/aidlc-composer-agent/composing.md`, and `.agents/workflows/scope-matrix.md`.
2. Inspect the workspace and (if a workflow is already active) `<record>/aidlc-state.md`.
3. Assess implementation risk and entropy across intent ambiguity, codebase uncertainty, verification needs, and risk.
4. Propose a concise, justified **stage plan** (either a fresh scope grid for new work, or pending-stage `EXECUTE`/`SKIP` flips for an in-flight workflow — never flipping already-completed `[x]` or in-progress `[-]` stages).
5. Present the proposal via `.agents/skills/aidlc/question-rendering.md` with options **Approve**, **Approve and save as scope**, **Edit**, **Reject**, **Other**, and **STOP for the user's decision**.
6. Only on approval: create or update `<record>/aidlc-state.md` and append `RECOMPOSED` to `<record>/audit.md`. A custom plan belongs to its intent; write a reusable scope file only on **Approve and save as scope** or a later request to save it (see the composer agent's Step 10).
