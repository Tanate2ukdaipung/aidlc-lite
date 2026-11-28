---
name: aidlc-refined-mockups
description: >
  Run the AI-DLC refined-mockups stage (inception phase) in isolation without advancing
  the main workflow. Packages `/aidlc --stage refined-mockups --single`.
---

# AI-DLC Lite Stage Runner — `refined-mockups`

Run the **Refined Mockups** stage in isolation (never advances `Current Stage` in `aidlc-state.md`):

1. Load `.agents/rules/aidlc-core.md`, `.agents/rules/aidlc-memory.md`, and `.agents/workflows/protocols/stage-protocol.md`.
2. Load `.agents/workflows/agents/aidlc-design-agent.md` and `.agents/workflows/stages/inception/refined-mockups.md`.
3. Execute the stage steps, advisory checklists, and `aidlc-product-lead-agent` review unless `--review none`.
4. Write outputs under `<record>/inception/refined-mockups/`, log `STAGE_COMPLETED (single=true)` to `<record>/audit.md`, present the summary, and stop.
