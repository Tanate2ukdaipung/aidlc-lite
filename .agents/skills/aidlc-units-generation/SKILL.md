---
name: aidlc-units-generation
description: >
  Run the AI-DLC units-generation stage (inception phase) in isolation without advancing
  the main workflow. Packages `/aidlc --stage units-generation --single`.
---

# AI-DLC Lite Stage Runner — `units-generation`

Run the **Units Generation** stage in isolation (never advances `Current Stage` in `aidlc-state.md`):

1. Load `.agents/rules/aidlc-core.md`, `.agents/rules/aidlc-memory.md`, and `.agents/workflows/protocols/stage-protocol.md`.
2. Load `.agents/workflows/agents/aidlc-architect-agent.md` and `.agents/workflows/stages/inception/units-generation.md`.
3. Execute the stage steps, advisory checklists (`required-sections`, `upstream-coverage`, `traceability`), and `aidlc-architecture-reviewer-agent` review unless `--review none`.
4. Write outputs under `<record>/inception/units-generation/`, log `STAGE_COMPLETED (single=true)` to `<record>/audit.md`, present the summary, and stop.
