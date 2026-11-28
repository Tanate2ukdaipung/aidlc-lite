---
name: aidlc-practices-discovery
description: >
  Run the AI-DLC practices-discovery stage (inception phase) in isolation without advancing
  the main workflow. Packages `/aidlc --stage practices-discovery --single`.
---

# AI-DLC Lite Stage Runner — `practices-discovery`

Run the **Practices Discovery** stage in isolation (never advances `Current Stage` in `aidlc-state.md`):

1. Load `.agents/rules/aidlc-core.md`, `.agents/rules/aidlc-memory.md`, `.agents/workflows/protocols/stage-protocol.md`, and `.agents/workflows/protocols/stage-protocol-ensemble.md`.
2. Load `.agents/workflows/agents/aidlc-pipeline-deploy-agent.md` and `.agents/workflows/stages/inception/practices-discovery.md`.
3. Execute the discovery, interview, and affirmation flow (only update `team.md`/`project.md` after explicit user approval).
4. Write outputs under `<record>/inception/practices-discovery/`, log `STAGE_COMPLETED (single=true)` to `<record>/audit.md`, present the summary, and stop.
