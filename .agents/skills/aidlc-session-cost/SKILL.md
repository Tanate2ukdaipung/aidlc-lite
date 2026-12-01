---
name: aidlc-session-cost
description: >
  Read-only progress, merged audit activity, and optional token/cost summary for the
  active AI-DLC Lite workflow from aidlc-state.md, audit shards, and usage telemetry
  (never advances workflow state).
---

# AI-DLC Lite — Session & Progress Summary (`/aidlc-session-cost`)

Read-only diagnostic skill — never modifies `aidlc-state.md`, never advances stages, and never writes workflow artifacts:

1. Resolve `<record>` from `aidlc/active-space` and `aidlc/spaces/<space>/intents/active-intent`.
2. Run `python3 .agents/hooks/aidlc_cli.py usage` (or read `<record>/aidlc-state.md` and merged `<record>/audit.md` + `<record>/audit/*.md` directly if Python is unavailable).
3. Report a concise summary in chat:
   - Active intent, scope, depth, and test strategy (and 1-line bar from `python3 .agents/hooks/aidlc_cli.py statusline`)
   - Stage counts (`completed [x]`, `skipped [S]`, `in-progress [-]/[?]/[R]`, `pending [ ]`)
   - Merged audit stats (`total_events`, `gates_approved`, `STAGE_REVISING` revision count, shard count)
   - Token & estimated USD telemetry from `aidlc/.aidlc-usage.jsonl` (using `.agents/hooks/model-rates.json`), or clearly state if no token telemetry was recorded on the active harness
   - Artifacts generated so far (by phase)
4. Stop without modifying any workflow state file.
