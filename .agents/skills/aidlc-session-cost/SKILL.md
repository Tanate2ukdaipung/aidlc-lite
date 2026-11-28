---
name: aidlc-session-cost
description: >
  Read-only progress and activity summary for the active AI-DLC Lite workflow from
  aidlc-state.md and audit.md (never advances workflow state).
---

# AI-DLC Lite — Session & Progress Summary (`/aidlc-session-cost`)

Read-only diagnostic skill — never modifies `aidlc-state.md`, never advances stages, and never writes files:

1. Resolve `<record>` from `aidlc/active-space` and `aidlc/spaces/<space>/intents/active-intent`.
2. Read `<record>/aidlc-state.md` and `<record>/audit.md`.
3. Report a concise summary in chat:
   - Active intent, scope, depth, and test strategy
   - Stage counts (`completed [x]`, `skipped [S]`, `in-progress [-]/[?]/[R]`, `pending [ ]`)
   - Revision count (`STAGE_REVISING` events) and review count (`REVIEW_COMPLETED` events)
   - Artifacts generated so far (by phase)
4. Stop without modifying any file.
