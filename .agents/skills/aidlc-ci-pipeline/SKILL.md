---
name: aidlc-ci-pipeline
description: >
  Run the AI-DLC ci-pipeline stage (construction phase) in isolation without advancing
  the main workflow. Packages `/aidlc --stage ci-pipeline --single`.
---

# AI-DLC Lite Stage Runner — `ci-pipeline`

Run the **CI Pipeline** stage in isolation (never advances `Current Stage` in `aidlc-state.md`):

1. Load `.agents/rules/aidlc-core.md`, `.agents/rules/aidlc-memory.md`, `.agents/workflows/protocols/stage-protocol.md`, and `.agents/workflows/protocols/stage-protocol-construction.md`.
2. Load `.agents/workflows/agents/aidlc-pipeline-deploy-agent.md` and `.agents/workflows/stages/construction/ci-pipeline.md`.
3. Execute the stage steps and check advisory checklists (`required-sections`, `upstream-coverage`, `linter`, `type-check`).
4. Write outputs under `<record>/construction/ci-pipeline/`, log `STAGE_COMPLETED (single=true)` to `<record>/audit.md`, present the summary, and stop.
