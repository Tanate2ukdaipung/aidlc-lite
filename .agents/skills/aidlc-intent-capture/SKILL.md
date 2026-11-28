---
name: aidlc-intent-capture
description: >
  Run the AI-DLC intent-capture stage (ideation phase) in isolation without advancing
  the main workflow. Packages `/aidlc --stage intent-capture --single`.
---

# AI-DLC Lite Stage Runner — `intent-capture`

Run the **Intent Capture** stage in isolation (never advances `Current Stage` in `aidlc-state.md`):

1. Load `.agents/rules/aidlc-core.md`, `.agents/rules/aidlc-memory.md`, and `.agents/workflows/protocols/stage-protocol.md`.
2. Load `.agents/workflows/agents/aidlc-product-agent.md` and `.agents/workflows/stages/ideation/intent-capture.md`.
3. Execute the stage steps (including Q&A summary confirmation, advisory checklists under `.agents/workflows/sensors/`, and `aidlc-product-lead-agent` review unless `--review none`).
4. Write outputs under `<record>/ideation/intent-capture/`, log `STAGE_COMPLETED (single=true)` to `<record>/audit.md`, present the summary, and stop.
