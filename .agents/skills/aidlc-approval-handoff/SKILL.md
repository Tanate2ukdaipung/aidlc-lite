---
name: aidlc-approval-handoff
description: >
  Run the AI-DLC approval-handoff stage (ideation phase) in isolation without advancing
  the main workflow. Packages `/aidlc --stage approval-handoff --single`.
---

# AI-DLC Lite Stage Runner — `approval-handoff`

Run the **Approval Handoff** stage in isolation (never advances `Current Stage` in `aidlc-state.md`):

1. Load `.agents/rules/aidlc-core.md`, `.agents/rules/aidlc-memory.md`, and `.agents/workflows/protocols/stage-protocol.md`.
2. Load `.agents/workflows/agents/aidlc-delivery-agent.md` and `.agents/workflows/stages/ideation/approval-handoff.md`.
3. Execute the stage steps and check advisory checklists (`required-sections`, `upstream-coverage`).
4. Write outputs under `<record>/ideation/approval-handoff/`, log `STAGE_COMPLETED (single=true)` to `<record>/audit.md`, present the summary, and stop.
