---
name: aidlc-infrastructure-design
description: >
  Run the AI-DLC infrastructure-design stage (construction phase) in isolation without advancing
  the main workflow. Packages `/aidlc --stage infrastructure-design --single`.
---

# AI-DLC Lite Stage Runner — `infrastructure-design`

Run the **Infrastructure Design** stage in isolation (never advances `Current Stage` in `aidlc-state.md`):

1. Load `.agents/rules/aidlc-core.md`, `.agents/rules/aidlc-memory.md`, `.agents/workflows/protocols/stage-protocol.md`, and `.agents/workflows/protocols/stage-protocol-construction.md`.
2. Load `.agents/workflows/agents/aidlc-aws-platform-agent.md` and `.agents/workflows/stages/construction/infrastructure-design.md`.
3. Execute the stage steps, advisory checklists, and `aidlc-architecture-reviewer-agent` review unless `--review none`.
4. Write outputs under `<record>/construction/[<unit>/]infrastructure-design/`, log `STAGE_COMPLETED (single=true)` to `<record>/audit.md`, present the summary, and stop.
