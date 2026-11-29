# Changelog

All notable changes to **AI-DLC Lite** are documented in this file.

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
