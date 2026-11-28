---
name: aidlc-performance-validation
description: >
  Run the AI-DLC performance-validation stage (operation phase) in isolation without advancing
  the main workflow. Packages `/aidlc --stage performance-validation --single`.
---

# AI-DLC Lite Stage Runner — `performance-validation`

Run the **Performance Validation** stage in isolation (never advances `Current Stage` in `aidlc-state.md`):

1. Load `.agents/rules/aidlc-core.md`, `.agents/rules/aidlc-memory.md`, and `.agents/workflows/protocols/stage-protocol.md`.
2. Load `.agents/workflows/agents/aidlc-quality-agent.md` and `.agents/workflows/stages/operation/performance-validation.md`.
3. Execute the stage steps and check advisory checklists (`required-sections`, `upstream-coverage`).
4. Write outputs under `<record>/operation/performance-validation/`, log `STAGE_COMPLETED (single=true)` to `<record>/audit.md`, present the summary, and stop.
