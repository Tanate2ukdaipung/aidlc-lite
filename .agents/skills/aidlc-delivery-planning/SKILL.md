---
name: aidlc-delivery-planning
description: >
  Run the AI-DLC delivery-planning stage (inception phase) in isolation without advancing
  the main workflow. Packages `/aidlc --stage delivery-planning --single`.
---

# AI-DLC Lite Stage Runner — `delivery-planning`

Run the **Delivery Planning** stage in isolation (never advances `Current Stage` in `aidlc-state.md`):

1. Load `.agents/rules/aidlc-core.md`, `.agents/rules/aidlc-memory.md`, and `.agents/workflows/protocols/stage-protocol.md`.
2. Load `.agents/workflows/agents/aidlc-delivery-agent.md` and `.agents/workflows/stages/inception/delivery-planning.md`.
3. Execute the stage steps and check advisory checklists (`required-sections`, `upstream-coverage`).
4. Write outputs under `<record>/inception/delivery-planning/`, log `STAGE_COMPLETED (single=true)` to `<record>/audit.md`, present the summary, and stop.
