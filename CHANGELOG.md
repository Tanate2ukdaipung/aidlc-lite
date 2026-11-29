# Changelog

All notable changes to **AI-DLC Lite** are documented in this file.

## [0.2.0] - 2026-11-29

### Added
- **Universal Cross-Harness Hooks (Python 3 stdlib only, zero Bun, zero pip packages)**:
  - Single hook core at `.agents/hooks/aidlc_hook.py` with fail-open error handling and 3 modes (`off`, `advisory` default, `strict` opt-in via `AIDLC_HOOK_MODE` or `.agents/hooks/config.json`).
  - 6 Lite hooks replacing v2.7.0's 17 Bun hooks: `session-resume`, `audit-write`, `advisory-sensors`, `plan-approval-guard`, `safety-guard`, and `checkpoint`.
  - Ready-to-use adapters for **8 industry harnesses** under `.agents/hooks/adapters/`: Antigravity / Gemini CLI (`.agents/hooks.json`, enabled by default), Claude Code (`.claude/settings.json`), OpenAI Codex (`.codex/hooks.json`), Cursor (`.cursor/hooks.json`), GitHub Copilot (`.github/hooks/aidlc.json`), Kiro IDE (`.kiro/hooks/aidlc-lite-*.json`), Kiro CLI (`.kiro/hooks/aidlc-lite.kiro.hook`), and OpenCode (`.opencode/plugin/aidlc-lite.ts`).
  - Safe opt-in activator/uninstaller at `.agents/hooks/enable.py` that merges cleanly without clobbering existing user hooks or touching `~/.kiro` / `~/.zshenv`.
  - Full unit test suite at `.agents/hooks/tests/test_hooks.py` covering all 8 harnesses, 6 hooks, advisory/strict/off modes, and safe merge/uninstall.

## [0.1.0] - 2026-11-28

### Added
- Pure-Markdown, zero-dependency port of **AWS AI-DLC Workflows v2.7.0** methodology.
- Industry-standard cross-harness entrypoints: `AGENTS.md`, `CLAUDE.md`, `.agents/rules/`, `.agents/skills/`, `.agents/workflows/`, and `aidlc/`.
- Full v2.7.0 methodology coverage:
  - 11 scopes + static `scope-matrix.md`
  - 33 stage workflows across all 5 phases (Initialization, Ideation, Inception, Construction, Operation)
  - 8 stage protocol modules
  - 14 domain-expert, reviewer, and composer personas
  - 59 methodology & agent reference guides
  - 6 advisory pre-gate sensor checklists (replacing strict hooks)
  - 42 Agent Skills (orchestrator, 6 utility skills, 5 scope shortcuts, 30 isolated stage runners)
  - Layered `org → team → project → phase` policy memory under `aidlc/spaces/default/memory/`

### Removed (vs. Upstream AI-DLC v2.7.0)
- Zero `bun` installation and zero `~/.zshenv` modifications.
- Zero TypeScript CLI tools (`.kiro/tools/*.ts`).
- Zero strict hook scripts (`.kiro/hooks/*`) and zero `~/.kiro/settings/permissions.yaml` edits.
