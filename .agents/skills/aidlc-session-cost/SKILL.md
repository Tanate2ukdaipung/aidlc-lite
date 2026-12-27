---
name: aidlc-session-cost
description: >
  Read-only progress, merged audit activity, intent-scoped token/cost usage (including
  --by-phase breakdown and soft budget advisories), and host resource snapshot for the
  active AI-DLC Lite workflow (never advances workflow state).
---

# AI-DLC Lite — Session, Cost & Resource Summary (`/aidlc-session-cost`)

Read-only diagnostic skill — never modifies `aidlc-state.md`, never advances stages, and never writes workflow artifacts:

1. Resolve `<record>` from `aidlc/active-space` and `aidlc/spaces/<space>/intents/active-intent`.
2. Run:
   - `python3 .agents/hooks/aidlc_cli.py statusline`
   - `python3 .agents/hooks/aidlc_cli.py usage --intent <active-intent>` (or `--all-intents` for workspace-wide totals)
   - `python3 .agents/hooks/aidlc_cli.py usage --by-phase --intent <active-intent>`
   - `python3 .agents/hooks/aidlc_cli.py resources` (add `--hosts-from-config`, `--host <target>`, or `--tool docker|kubectl` only if the user asks about related remote hosts/tools)
   *(Fall back to reading `<record>/aidlc-state.md` and merged `<record>/audit.md` + `<record>/audit/*.md` directly if Python is unavailable.)*
3. Report a concise summary in chat:
   - Active intent, scope, depth, test strategy, and 1-line status bar
   - Stage counts (`completed [x]`, `skipped [S]`, `in-progress [-]/[?]/[R]`, `pending [ ]`)
   - Merged audit stats (`total_events`, `gates_approved`, `STAGE_REVISING` revision count, shard count)
   - Intent-scoped token & estimated USD telemetry + Planning vs. Building (`--by-phase`) split + any soft budget advisories (or clearly note when the active harness did not emit transcript telemetry)
   - Local host CPU, RAM, Disk capacity & recommended parallel concurrency (plus any soft pressure advisories)
   - Artifacts generated so far (by phase)
4. Stop without modifying any workflow state file.
