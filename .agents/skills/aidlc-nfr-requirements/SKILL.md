---
name: aidlc-nfr-requirements
description: >
  Run the AI-DLC nfr-requirements stage (construction phase) in isolation without advancing
  the main workflow. Packages `/aidlc --stage nfr-requirements --single`.
---

# AI-DLC Lite Stage Runner — `nfr-requirements`

Run the **NFR Requirements** stage in isolation (never advances `Current Stage` in `aidlc-state.md`):

1. Load `.agents/rules/aidlc-core.md`, `.agents/rules/aidlc-memory.md`, `.agents/workflows/protocols/stage-protocol.md`, and `.agents/workflows/protocols/stage-protocol-construction.md`.
2. Load `.agents/workflows/agents/aidlc-architect-agent.md` and `.agents/workflows/stages/construction/nfr-requirements.md`.
3. Execute the stage steps, advisory checklists, and `aidlc-architecture-reviewer-agent` review unless `--review none`.
4. Write outputs under `<record>/construction/[<unit>/]nfr-requirements/`, log `STAGE_COMPLETED (single=true)` to `<record>/audit.md`, present the summary, and stop.
