---
name: aidlc-code-generation
description: >
  Run the AI-DLC code-generation stage (construction phase) in isolation without advancing
  the main workflow. Enforces Plan Approval before generating code. Packages `/aidlc --stage code-generation --single`.
---

# AI-DLC Lite Stage Runner — `code-generation`

Run the **Code Generation** stage in isolation (never advances `Current Stage` in `aidlc-state.md`):

1. Load `.agents/rules/aidlc-core.md`, `.agents/rules/aidlc-memory.md`, `.agents/workflows/protocols/stage-protocol.md`, and `.agents/workflows/protocols/stage-protocol-construction.md`.
2. Load `.agents/workflows/agents/aidlc-developer-agent.md` and `.agents/workflows/stages/construction/code-generation.md`.
3. **Part 1 (Plan)**: Write `code-generation-plan.md` with the resolved Testing Contract and stop for explicit **Plan Approval** before touching source code.
4. **Part 2 (Generate)**: After approval, implement code and tests, run advisory checklists (`linter`, `type-check`, `traceability`), run `aidlc-architecture-reviewer-agent` unless `--review none`, log `STAGE_COMPLETED (single=true)` to `<record>/audit.md`, and stop.
