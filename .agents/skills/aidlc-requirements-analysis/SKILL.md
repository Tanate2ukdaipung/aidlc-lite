---
name: aidlc-requirements-analysis
description: >
  Run the AI-DLC requirements-analysis stage (inception phase) in isolation without advancing
  the main workflow. Packages `/aidlc --stage requirements-analysis --single`.
---

# AI-DLC Lite Stage Runner — `requirements-analysis`

Run the **Requirements Analysis** stage in isolation (never advances `Current Stage` in `aidlc-state.md`):

1. Load `.agents/rules/aidlc-core.md`, `.agents/rules/aidlc-memory.md`, and `.agents/workflows/protocols/stage-protocol.md`.
2. Load `.agents/workflows/agents/aidlc-product-agent.md` and `.agents/workflows/stages/inception/requirements-analysis.md`.
3. Execute the stage steps (including Q&A, pre-generation summary confirmation, advisory checklists, and `aidlc-product-lead-agent` review unless `--review none`).
4. Write outputs under `<record>/inception/requirements-analysis/`, log `STAGE_COMPLETED (single=true)` to `<record>/audit.md`, present the summary, and stop.
