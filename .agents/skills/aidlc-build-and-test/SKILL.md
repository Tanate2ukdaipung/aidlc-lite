---
name: aidlc-build-and-test
description: >
  Run the AI-DLC build-and-test stage (construction phase) in isolation without advancing
  the main workflow. Packages `/aidlc --stage build-and-test --single`.
---

# AI-DLC Lite Stage Runner — `build-and-test`

Run the **Build and Test** stage in isolation (never advances `Current Stage` in `aidlc-state.md`):

1. Load `.agents/rules/aidlc-core.md`, `.agents/rules/aidlc-memory.md`, `.agents/workflows/protocols/stage-protocol.md`, and `.agents/workflows/protocols/stage-protocol-construction.md`.
2. Load `.agents/workflows/agents/aidlc-quality-agent.md` and `.agents/workflows/stages/construction/build-and-test.md`.
3. Execute build, lint, type-check, and test verification, and check advisory checklists (`required-sections`, `upstream-coverage`, `type-check`).
4. Write outputs under `<record>/construction/build-and-test/`, log `STAGE_COMPLETED (single=true)` to `<record>/audit.md`, present the summary, and stop.
