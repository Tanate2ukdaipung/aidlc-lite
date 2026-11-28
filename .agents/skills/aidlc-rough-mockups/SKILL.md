---
name: aidlc-rough-mockups
description: >
  Run the AI-DLC rough-mockups stage (ideation phase) in isolation without advancing
  the main workflow. Packages `/aidlc --stage rough-mockups --single`.
---

# AI-DLC Lite Stage Runner — `rough-mockups`

Run the **Rough Mockups** stage in isolation (never advances `Current Stage` in `aidlc-state.md`):

1. Load `.agents/rules/aidlc-core.md`, `.agents/rules/aidlc-memory.md`, and `.agents/workflows/protocols/stage-protocol.md`.
2. Load `.agents/workflows/agents/aidlc-design-agent.md` and `.agents/workflows/stages/ideation/rough-mockups.md`.
3. Execute the stage steps, run advisory checklists, and perform `aidlc-product-lead-agent` review unless `--review none`.
4. Write outputs under `<record>/ideation/rough-mockups/`, log `STAGE_COMPLETED (single=true)` to `<record>/audit.md`, present the summary, and stop.
