# AI-DLC Lite (v2.7.0 Methodology — Pure Markdown)

**AI-DLC Lite** is a zero-dependency, pure-Markdown, industry-standard edition of [AWS AI-DLC Workflows (`awslabs/aidlc-workflows` v2.7.0)](https://github.com/awslabs/aidlc-workflows).

It preserves the **complete AI-DLC v2.7.0 methodology** — all 11 scopes, 4 lifecycle phases (+ initialization), 33 stages, 14 specialist & reviewer personas, layered `org → team → project → phase` policy memory, 59 reference knowledge guides, and 6 quality checklists — while stripping out every runtime dependency and strict hook mechanism.

## What Was Removed vs. Full AI-DLC v2.7.0

| Removed from v2.7.0 | Replaced in AI-DLC Lite |
|---|---|
| `bun` installation & `~/.zshenv` edits | **Not required** — zero external runtime |
| 69 TypeScript CLI tools (`.kiro/tools/*.ts`) | **Pure-Markdown orchestration** in `.agents/skills/aidlc/SKILL.md` + static `.agents/workflows/scope-matrix.md` |
| 42 strict hook files (`.kiro/hooks/*.json`, `*.kiro.hook`, `*.ts`) | **Advisory pre-gate checklists** under `.agents/workflows/sensors/` + explicit human approval gates |
| `~/.kiro/settings/permissions.yaml` global edit | **Not required** — self-contained inside the workspace |
| Kiro-only paths & harness lock-in | **Industry-standard layout**: `AGENTS.md`, `CLAUDE.md`, `.agents/{rules,skills,workflows}`, `aidlc/` |

## Cross-Harness Industry-Standard Compatibility

AI-DLC Lite uses the open `AGENTS.md` + `.agents/` Agent Skills standard so it works across modern AI coding agents out of the box:

| Agent / IDE | Discovery Path | Setup Needed |
|---|---|---|
| **Antigravity / Gemini CLI** | `AGENTS.md`, `.agents/rules/`, `.agents/skills/`, `.agents/workflows/` | Works out of the box |
| **OpenAI Codex** | `AGENTS.md`, `.agents/skills/` | Works out of the box |
| **Cursor / Windsurf** | `AGENTS.md`, `.agents/skills/` | Works out of the box |
| **OpenCode** | `AGENTS.md`, `.agents/skills/` | Works out of the box |
| **GitHub Copilot** | `AGENTS.md`, `.agents/skills/` | Works out of the box |
| **Kiro IDE / Kiro CLI** | Reads `AGENTS.md` & `.agents/skills/` (for older builds expecting `.kiro/skills`, symlink `.kiro/skills -> ../.agents/skills`) | Works out of the box (optional symlink for legacy builds) |
| **Claude Code** | Reads `CLAUDE.md` (`@AGENTS.md`) (optional symlink `.claude/skills -> ../.agents/skills` for slash-command discovery) | Works out of the box (optional symlink for `/aidlc` menu) |

Optional symlinks if a specific IDE only scans its legacy folder:
```bash
# Optional — only if your IDE build does not scan .agents/skills directly:
mkdir -p .kiro && ln -s ../.agents/skills .kiro/skills
mkdir -p .claude && ln -s ../.agents/skills .claude/skills
```

## Directory Structure

```text
aidlc-lite/
├── AGENTS.md                        # Universal cross-harness entrypoint
├── CLAUDE.md                        # @AGENTS.md bridge for Claude Code
├── README.md                        # This file
├── .gitignore                       # Clean AI-DLC ignore rules
├── .agents/
│   ├── rules/                       # Always-on methodology & layered memory rules
│   │   ├── aidlc-core.md
│   │   └── aidlc-memory.md
│   ├── skills/                      # 43 Agent Skills (zero bun)
│   │   ├── aidlc/                   # Main orchestrator + universal question-rendering annex
│   │   ├── aidlc-init/              # Workspace init runner
│   │   ├── aidlc-compose/           # Adaptive workflow composer
│   │   ├── aidlc-knowledge/         # Team & document knowledge management
│   │   ├── aidlc-session-cost/      # Session & artifact metrics summary
│   │   ├── aidlc-replay/            # Audit trail walkthrough
│   │   ├── aidlc-outcomes-pack/     # Executive OUTCOMES.md generator
│   │   ├── aidlc-{express,feature,bugfix,mvp,security-patch}/
│   │   └── aidlc-<stage>/           # 30 isolated single-stage runners
│   └── workflows/                   # Full v2.7.0 pure-Markdown methodology
│       ├── conductor.md             # Execution quality craft
│       ├── scope-matrix.md          # Authoritative 11-scope × 33-stage table
│       ├── scopes/                  # 11 scope definitions
│       ├── protocols/               # 8 stage protocol modules
│       ├── stages/                  # 33 stage workflows (initialization, ideation, inception, construction, operation)
│       ├── agents/                  # 14 domain-expert & reviewer personas
│       ├── knowledge/               # 59 methodology & agent reference guides
│       └── sensors/                 # 6 advisory pre-gate quality checklists
└── aidlc/
    ├── active-space                 # "default"
    └── spaces/default/memory/       # Layered org → team → project → phase rules
```

## Quick Start

1. Open this workspace (or copy `AGENTS.md`, `CLAUDE.md`, `.agents/`, `aidlc/`, and `.gitignore` into your project root).
2. In your AI coding agent, run:
   - `/aidlc --doctor` — Verify the installation.
   - `/aidlc Build a REST API for inventory management` — Start a workflow with auto-detected scope.
   - `/aidlc --scope express Add healthcheck endpoint` — Start a fast 10-stage workflow.
   - `/aidlc --scope bugfix Fix token refresh race condition` — Start a focused bugfix workflow.
   - `/aidlc --status` / `/aidlc --resume` — Check progress or resume across sessions.
   - `/aidlc-<stage>` — Run any individual stage in isolation (e.g., `/aidlc-requirements-analysis`, `/aidlc-domain-design`).

## Scopes at a Glance

| Scope | Depth | Stages | Best For |
|---|---|---|---|
| `poc` | Minimal | 8 | Rapid time-boxed prototype / spike |
| `bugfix` | Minimal | 9 | Root-cause diagnosis, fix, and regression test |
| `express` | Minimal | 10 | Small, clear features with lightweight design & tests |
| `refactor` | Standard | 10 | Behavior-preserving code restructuring |
| `security-patch` | Standard | 10 | Targeted vulnerability remediation |
| `infra` | Standard | 13 | Infrastructure & IaC changes |
| `mvp` | Standard | 23 | Lean end-to-end product launch |
| `classic` | Standard | 26 | Inception → Construction → Operation (skips Ideation) |
| `workshop` | Standard | 26 | Guided workshop / hands-on build |
| `feature` | Standard | 33 | Full-lifecycle feature delivery (default fallback) |
| `enterprise` | Comprehensive | 33 | Full governance, threat modeling, ADRs, and compliance |
