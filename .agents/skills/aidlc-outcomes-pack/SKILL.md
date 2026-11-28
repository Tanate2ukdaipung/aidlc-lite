---
name: aidlc-outcomes-pack
description: >
  Generate a shareable executive OUTCOMES.md summary of the active AI-DLC Lite workflow's
  decisions, architecture, deliverables, and verification status (never advances workflow state).
---

# AI-DLC Lite — Outcomes Pack (`/aidlc-outcomes-pack`)

Read-only with respect to workflow state (never advances `Current Stage` or edits `aidlc-state.md`); writes only `OUTCOMES.md`:

1. Resolve `<record>` from `aidlc/active-space` and `aidlc/spaces/<space>/intents/active-intent`.
2. Read `<record>/aidlc-state.md`, `<record>/audit.md`, and key produced deliverables across completed phases.
3. Write `<record>/OUTCOMES.md` (or workspace `OUTCOMES.md` if requested) containing:
   - Executive summary & original intent
   - Scope, depth, and completed lifecycle phases
   - Key architectural & product decisions (with artifact links)
   - Verification, test results, and open risks / follow-ups
4. Present the output path and concise summary, then stop.
