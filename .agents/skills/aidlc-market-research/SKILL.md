---
name: aidlc-market-research
description: >
  Run the AI-DLC market-research stage (ideation phase) in isolation without advancing
  the main workflow. Packages `/aidlc --stage market-research --single`.
---

# AI-DLC Lite Stage Runner — `market-research`

Run the **Market Research** stage in isolation (never advances `Current Stage` in `aidlc-state.md`):

1. Load `.agents/rules/aidlc-core.md`, `.agents/rules/aidlc-memory.md`, and `.agents/workflows/protocols/stage-protocol.md`.
2. Load `.agents/workflows/agents/aidlc-product-agent.md` and `.agents/workflows/stages/ideation/market-research.md`.
3. Execute the stage steps and check advisory checklists (`required-sections`, `upstream-coverage`).
4. Write outputs under `<record>/ideation/market-research/`, log `STAGE_COMPLETED (single=true)` to `<record>/audit.md`, present the summary, and stop.
