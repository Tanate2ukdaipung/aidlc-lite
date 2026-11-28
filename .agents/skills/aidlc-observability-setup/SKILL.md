---
name: aidlc-observability-setup
description: >
  Run the AI-DLC observability-setup stage (operation phase) in isolation without advancing
  the main workflow. Packages `/aidlc --stage observability-setup --single`.
---

# AI-DLC Lite Stage Runner — `observability-setup`

Run the **Observability Setup** stage in isolation (never advances `Current Stage` in `aidlc-state.md`):

1. Load `.agents/rules/aidlc-core.md`, `.agents/rules/aidlc-memory.md`, and `.agents/workflows/protocols/stage-protocol.md`.
2. Load `.agents/workflows/agents/aidlc-operations-agent.md` and `.agents/workflows/stages/operation/observability-setup.md`.
3. Execute the stage steps and check advisory checklists (`required-sections`, `upstream-coverage`).
4. Write outputs under `<record>/operation/observability-setup/`, log `STAGE_COMPLETED (single=true)` to `<record>/audit.md`, present the summary, and stop.
