---
name: aidlc-feasibility
description: >
  Run the AI-DLC feasibility stage (ideation phase) in isolation without advancing
  the main workflow. Packages `/aidlc --stage feasibility --single`.
---

# AI-DLC Lite Stage Runner — `feasibility`

Run the **Feasibility** stage in isolation (never advances `Current Stage` in `aidlc-state.md`):

1. Load `.agents/rules/aidlc-core.md`, `.agents/rules/aidlc-memory.md`, and `.agents/workflows/protocols/stage-protocol.md`.
2. Load `.agents/workflows/agents/aidlc-architect-agent.md` and `.agents/workflows/stages/ideation/feasibility.md`.
3. Execute the stage steps and check advisory checklists (`required-sections`, `upstream-coverage`).
4. Write outputs under `<record>/ideation/feasibility/`, log `STAGE_COMPLETED (single=true)` to `<record>/audit.md`, present the summary, and stop.
