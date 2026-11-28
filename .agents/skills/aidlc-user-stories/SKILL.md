---
name: aidlc-user-stories
description: >
  Run the AI-DLC user-stories stage (inception phase) in isolation without advancing
  the main workflow. Packages `/aidlc --stage user-stories --single`.
---

# AI-DLC Lite Stage Runner — `user-stories`

Run the **User Stories** mob stage in isolation (never advances `Current Stage` in `aidlc-state.md`):

1. Load `.agents/rules/aidlc-core.md`, `.agents/rules/aidlc-memory.md`, `.agents/workflows/protocols/stage-protocol.md`, and `.agents/workflows/protocols/stage-protocol-ensemble.md`.
2. Load `.agents/workflows/agents/aidlc-product-agent.md` and `.agents/workflows/stages/inception/user-stories.md`.
3. Execute the mob perspectives (`design`, `developer`, `quality`), lead integration, advisory checklists, and `aidlc-product-lead-agent` review unless `--review none`.
4. Write outputs under `<record>/inception/user-stories/`, log `STAGE_COMPLETED (single=true)` to `<record>/audit.md`, present the summary, and stop.
