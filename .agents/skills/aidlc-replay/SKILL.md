---
name: aidlc-replay
description: >
  Read-only chronological walkthrough of the active AI-DLC Lite workflow's decisions,
  gate approvals, revisions, and produced artifacts across legacy audit.md and per-clone
  audit shards (never advances workflow state).
---

# AI-DLC Lite — Audit Trail Replay (`/aidlc-replay`)

Read-only skill — never modifies workflow state or writes files:

1. Resolve `<record>` from `aidlc/active-space` and `aidlc/spaces/<space>/intents/active-intent`.
2. Run `python3 .agents/hooks/aidlc_cli.py audit replay` to read and chronologically merge legacy `<record>/audit.md` plus all per-clone `<record>/audit/*.md` shards (or read them directly with native file tools if Python is unavailable), alongside `<record>/aidlc-state.md`.
3. Present a clean chronological timeline of:
   - Workflow start, scope selection, and any recompositions or jumps
   - Key decisions recorded (`DECISION_RECORDED` / `QUESTION_ANSWERED`)
   - Reviews, revisions (`STAGE_REVISING`), and gate approvals (`GATE_APPROVED`)
   - Completed stages and their artifact links
4. Stop without modifying any file.
