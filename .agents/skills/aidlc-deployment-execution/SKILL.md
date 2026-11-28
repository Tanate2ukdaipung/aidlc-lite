---
name: aidlc-deployment-execution
description: >
  Run the AI-DLC deployment-execution stage (operation phase) in isolation without advancing
  the main workflow. Packages `/aidlc --stage deployment-execution --single`.
---

# AI-DLC Lite Stage Runner — `deployment-execution`

Run the **Deployment Execution** stage in isolation (never advances `Current Stage` in `aidlc-state.md`):

1. Load `.agents/rules/aidlc-core.md`, `.agents/rules/aidlc-memory.md`, and `.agents/workflows/protocols/stage-protocol.md`.
2. Load `.agents/workflows/agents/aidlc-pipeline-deploy-agent.md` and `.agents/workflows/stages/operation/deployment-execution.md`.
3. Execute the stage steps and check advisory checklists (`required-sections`, `upstream-coverage`).
4. Write outputs under `<record>/operation/deployment-execution/`, log `STAGE_COMPLETED (single=true)` to `<record>/audit.md`, present the summary, and stop.
