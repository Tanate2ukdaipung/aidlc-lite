---
name: aidlc-reverse-engineering
description: >
  Run the AI-DLC reverse-engineering stage (inception phase) in isolation without advancing
  the main workflow. Packages `/aidlc --stage reverse-engineering --single`.
---

# AI-DLC Lite Stage Runner — `reverse-engineering`

Run the **Reverse Engineering** pipeline stage in isolation (never advances `Current Stage` in `aidlc-state.md`):

1. Load `.agents/rules/aidlc-core.md`, `.agents/rules/aidlc-memory.md`, `.agents/workflows/protocols/stage-protocol.md`, and `.agents/workflows/protocols/stage-protocol-ensemble.md`.
2. Load `.agents/workflows/stages/inception/reverse-engineering.md`, `.agents/workflows/agents/aidlc-developer-agent.md`, and `.agents/workflows/agents/aidlc-architect-agent.md`.
3. Execute the Developer scan → Architect synthesis pipeline and publish the 9 artifacts to `aidlc/spaces/<space>/codekb/<repo>/`.
4. Log `STAGE_COMPLETED (single=true)` to `<record>/audit.md`, present the summary, and stop.
