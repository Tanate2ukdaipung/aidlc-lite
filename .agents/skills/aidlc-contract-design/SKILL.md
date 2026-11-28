---
name: aidlc-contract-design
description: >
  Run the AI-DLC contract-design stage (inception phase) in isolation without advancing
  the main workflow. Packages `/aidlc --stage contract-design --single`.
---

# AI-DLC Lite Stage Runner — `contract-design`

Run the **Contract Design** stage in isolation (never advances `Current Stage` in `aidlc-state.md`):

1. Load `.agents/rules/aidlc-core.md`, `.agents/rules/aidlc-memory.md`, and `.agents/workflows/protocols/stage-protocol.md`.
2. Load `.agents/workflows/agents/aidlc-architect-agent.md` and `.agents/workflows/stages/inception/contract-design.md`.
3. Execute the stage steps, advisory checklists, and `aidlc-architecture-reviewer-agent` review unless `--review none`.
4. Write outputs under `<record>/inception/contract-design/`, log `STAGE_COMPLETED (single=true)` to `<record>/audit.md`, present the summary, and stop.
