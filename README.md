# AI-DLC Lite (v2.11.5 Methodology — Pure Markdown)

**AI-DLC Lite** is an independent, zero-dependency, pure-Markdown community adaptation of the methodology from [`awslabs/aidlc-workflows` v2.11.5](https://github.com/awslabs/aidlc-workflows) (MIT-0).

It carries the **AI-DLC v2.11.5 workflow methodology** — all 11 scopes, 4 lifecycle phases (+ initialization), 33 stages, 14 specialist & reviewer personas, layered `org → team → project → phase` policy memory, 63 reference knowledge guides, and 6 quality checklists — while stripping out every runtime dependency and strict hook mechanism. Engine-only upstream features are intentionally not ported: the compiled stage graph and receipts, native `aidlc` binary and installer, plugin system, swarm/wave dispatch, and reviewer-scope enforcement. Methodology ported from upstream since v2.7.0 is listed in [CHANGELOG.md](CHANGELOG.md).

## What Was Removed vs. Full AI-DLC v2.11.5

| Removed from v2.11.5 | Replaced in AI-DLC Lite |
|---|---|
| Compiled stage graph, receipts, native binary, plugins, swarm/wave dispatch | **Markdown protocols** + `scope-matrix.md`; agents follow the rules, the optional Python hooks only warn or block in `strict` mode |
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
| **Claude Code** | Reads `CLAUDE.md` (`@AGENTS.md`); slash commands are discovered only under `.claude/skills` | **Required for `/aidlc`**: `--harness claude` or `enable.py claude` |

**Claude Code (required for slash commands).** Without this step, `/aidlc` and the stage and scope commands are not registered:
```bash
python3 .agents/hooks/enable.py claude   # or: install.py <repo> --harness claude
```
It enables the hooks and links `.agents/skills` to `.claude/skills`. If `.claude/skills` already exists, each AI-DLC skill is linked inside it and your own skills are left alone. Where symlinks aren't available (some Windows setups) the skills are copied instead; re-run the command (or `enable.py --refresh`) after upgrading. A copy you have edited or added files to is kept, not overwritten. Restart Claude Code afterwards. `enable.py claude --uninstall` removes the links and unedited copies.

Optional symlink for older Kiro builds that only scan their legacy folder:
```bash
mkdir -p .kiro && ln -s ../.agents/skills .kiro/skills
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
│   │   ├── aidlc-{poc,express,feature,bugfix,mvp,security-patch}/
│   │   └── aidlc-<stage>/           # 30 isolated single-stage runners
│   └── workflows/                   # Full v2.11.5 pure-Markdown methodology
│       ├── conductor.md             # Execution quality craft
│       ├── scope-matrix.md          # Authoritative 11-scope × 33-stage table
│       ├── scopes/                  # 11 scope definitions
│       ├── protocols/               # 14 stage protocol modules
│       ├── stages/                  # 33 stage workflows (initialization, ideation, inception, construction, operation)
│       ├── agents/                  # 14 domain-expert & reviewer personas
│       ├── knowledge/               # 63 methodology, template & agent reference guides
│       └── sensors/                 # 6 advisory pre-gate quality checklists
└── aidlc/
    ├── active-space                 # "default"
    └── spaces/default/memory/       # Layered org → team → project → phase rules
```

## Install Into Any Repository (From GitHub Release)

`install.py` (and its `install.sh` wrapper) safely installs or upgrades AI-DLC Lite in any greenfield or brownfield repository without overwriting your existing `AGENTS.md`, `CLAUDE.md`, `.gitignore`, `.agents/hooks.json` user entries, or `aidlc/` layered memory & intents. See **[INSTALL.md](INSTALL.md)** for full options, harness flags, upgrades, and uninstall instructions.

### Option A — Ask Your AI Coding Agent to Install It

Open your target project repo in **Antigravity, Claude Code, Codex, Cursor, Copilot, Kiro, or OpenCode** and paste:

```markdown
Install AI-DLC Lite v0.7.0 from https://github.com/Tanate2ukdaipung/aidlc-lite/releases/tag/v0.7.0 into this repo:
1. Download `aidlc-lite-v0.7.0.tar.gz` and `SHA256SUMS.txt` into `/tmp/aidlc-lite-install`.
2. Verify the SHA-256 checksum against `SHA256SUMS.txt` (`shasum -a 256 -c` / `sha256sum -c`).
3. Extract and run:
   `python3 /tmp/aidlc-lite-install/aidlc-lite-v0.7.0/install.py . --from-archive /tmp/aidlc-lite-install/aidlc-lite-v0.7.0.tar.gz --harness <antigravity|claude|codex|cursor|copilot|kiro-ide|kiro-cli|opencode> --mode advisory --verify`
4. Delete `/tmp/aidlc-lite-install` and show `git status --short` (do not commit yet).
```

### Option B — Install From GitHub Release in Your Terminal

```bash
# 1. Download & verify the v0.7.0 release bundle, then install into the current repo:
VERSION="v0.7.0" && TMP_DIR="$(mktemp -d)"
curl -fsSL "https://github.com/Tanate2ukdaipung/aidlc-lite/releases/download/${VERSION}/aidlc-lite-${VERSION}.tar.gz" -o "${TMP_DIR}/aidlc-lite-${VERSION}.tar.gz"
curl -fsSL "https://github.com/Tanate2ukdaipung/aidlc-lite/releases/download/${VERSION}/SHA256SUMS.txt" -o "${TMP_DIR}/SHA256SUMS.txt"
(cd "${TMP_DIR}" && grep "aidlc-lite-${VERSION}.tar.gz" SHA256SUMS.txt | shasum -a 256 -c -)
tar -xzf "${TMP_DIR}/aidlc-lite-${VERSION}.tar.gz" -C "${TMP_DIR}"
python3 "${TMP_DIR}/aidlc-lite-${VERSION}/install.py" . --harness antigravity --mode advisory --verify
rm -rf "${TMP_DIR}"

# 2. Or quick pinned one-liner from the v0.7.0 release tag:
AIDLC_REF="v0.7.0" curl -fsSL https://raw.githubusercontent.com/Tanate2ukdaipung/aidlc-lite/v0.7.0/install.sh \
  | bash -s -- /path/to/your-repo --verify

# 3. Preview without writing (`--dry-run`) or cleanly uninstall (`--uninstall`, preserves `aidlc/`):
python3 install.py /path/to/your-repo --dry-run
python3 install.py /path/to/your-repo --uninstall
```

### Upgrading to `v0.7.0` (From an Earlier Version)

Re-running the installer on an existing repository upgrades AI-DLC Lite **in place** without overwriting your project work, memory, or hook mode:

```bash
# Optional: preview what will change without modifying any files
AIDLC_REF="v0.7.0" curl -fsSL https://raw.githubusercontent.com/Tanate2ukdaipung/aidlc-lite/v0.7.0/install.sh \
  | bash -s -- . --dry-run

# Upgrade in place and verify hook paths & workspace health
# (omit --mode to keep your existing advisory/strict setting; existing harnesses auto-refresh)
AIDLC_REF="v0.7.0" curl -fsSL https://raw.githubusercontent.com/Tanate2ukdaipung/aidlc-lite/v0.7.0/install.sh \
  | bash -s -- . --verify
```

Or paste this into your AI coding agent inside the target repository:

```markdown
Upgrade AI-DLC Lite in this repo to v0.7.0 from https://github.com/Tanate2ukdaipung/aidlc-lite/releases/tag/v0.7.0:
1. Download `aidlc-lite-v0.7.0.tar.gz` and `SHA256SUMS.txt` into `/tmp/aidlc-lite-upgrade`.
2. Verify the SHA-256 checksum (`shasum -a 256 -c` / `sha256sum -c`).
3. Extract and run `python3 /tmp/aidlc-lite-upgrade/aidlc-lite-v0.7.0/install.py . --from-archive /tmp/aidlc-lite-upgrade/aidlc-lite-v0.7.0.tar.gz --verify` (omit `--mode` so my existing hook mode is preserved).
4. Delete `/tmp/aidlc-lite-upgrade`, run `/aidlc --doctor` and `/aidlc --version`, and show `git status --short` (do not commit yet).
```

**What's upgraded vs. preserved:**
- **Updated**: `.agents/{rules,skills,workflows,hooks}` (including `v0.7.0` flow-wide resource awareness, `aidlc_cli.py resources`, targeted persona knowledge loading, intent-scoped usage/budgets, and Claude Code skill registration), already-registered harness hook configs (refreshed automatically), and managed blocks in `AGENTS.md` / `.gitignore`.
- **Preserved**: `aidlc/` (all spaces, `org.md`/`team.md`/`project.md`, knowledge, codekb, and active/past intents), your `.agents/hooks/config.json` `mode` (`advisory` or `strict`) and disabled hooks, custom user files under `.agents/`, and custom lines in `AGENTS.md` / `CLAUDE.md` / `.gitignore`.
- **Upgrading from pre-`0.6.x`**: Active intents automatically backfill `brief.md` and `decisions.md` on `/aidlc --resume`. Because `project.md` is preserved untouched, add a `## UI & Design System` heading manually if you want persistent UI tokens across releases. If you edited a previously shipped `AGENTS.md`, the installer keeps your edits and prints a merge notice.

### Build a Local Release Bundle (`dist/`)

```bash
# Generates deterministic dist/aidlc-lite-v0.7.0.{tar.gz,zip}, SHA256SUMS.txt, and manifest.json
# and verifies greenfield + brownfield archive installs automatically:
python3 scripts/build_release.py --verify
```

## Quick Start (`v0.7.0`)

1. Install into your project using `install.py` / `install.sh` above (or open this workspace directly).
2. In your AI coding agent (Claude Code: enable the `claude` harness first, or the commands below won't exist), run:
   - `/aidlc --doctor` — Verify the installation and hook paths.
   - `/aidlc Build a REST API for inventory management` — **Smart Mode Auto-Routing**: detects the best-fit scope from the **5 Core Modes** (routing clear small/medium features to `express`, suggesting `poc` first when wrapping an unproven external platform) and asks a single mode-routing-only confirmation question.
   - **Skip routing with scope shortcuts**: `/aidlc-poc <idea>` (8-stage spike with Promote/Archive exit gate), `/aidlc-express <feature>`, `/aidlc-bugfix <bug>`, `/aidlc-mvp <product>`, `/aidlc-feature <feature>`, or `/aidlc-security-patch <issue>`.
   - `/aidlc --qa-mode file` — Force classic `*-questions.md` file Q&A even when a stage has `<= 4` blocking questions (by default, **Risk-Gated Propose-First** asks high-impact/irreversible decisions inline, tracks reversible defaults as `[ASSUMED]` in `<record>/decisions.md`, and keeps `<record>/brief.md` compact).
   - `/aidlc --status` / `/aidlc --resume` — Check progress or resume across sessions (automatically backfilling `brief.md`/`decisions.md` on pre-`0.6.0` intents).
   - `/aidlc-<stage>` — Run any individual stage in isolation (e.g., `/aidlc-requirements-analysis`, `/aidlc-domain-design`).
3. Optional 0-token CLI helpers (invoked automatically via always-on rules across compactions):
   - `python3 .agents/hooks/aidlc_cli.py context-pack` — Bundle phase-filtered non-empty memory rules + `brief.md` + `decisions.md` + local host CPU/RAM/Disk snapshot (`--full`, `--no-host`).
   - `python3 .agents/hooks/aidlc_cli.py resources [--host <ssh-target> | --tool docker|kubectl]` — Inspect local host and optional remote/container CPU, RAM, and Disk capacity + recommended parallel concurrency (read-only, fail-open).
   - `python3 .agents/hooks/aidlc_cli.py check <stage>` — Run deterministic 0-token pre-gate checks (`produces:`, placeholders, links, `traceability.json`, `[ASSUMED]` decisions, `brief.md`/`decisions.md` size hygiene, and `## Mockup Parity` when approved mockups exist).
   - `python3 .agents/hooks/aidlc_cli.py usage --by-phase [--intent <slug>]` — Compare Planning (`ideation + inception`) vs. Building (`construction`) token usage with optional soft budget advisories.

## Optional Universal Hooks & Team-Scale CLI (`v0.7.0` — Python 3 Stdlib, Zero Bun)

AI-DLC Lite works 100% as pure Markdown (`v0.1.0`), and ships **10 lightweight, advisory-by-default hooks** plus a **unified zero-Bun CLI** written purely in **Python 3 stdlib** (`.agents/hooks/aidlc_hook.py`, `.agents/hooks/aidlc_cli.py`, `.agents/hooks/lib/` — zero Bun, zero `npm`/`pip` packages, zero `~/.kiro/settings/permissions.yaml` edits).

| Hook | Event | Default (`advisory`) | Opt-in (`strict`) |
|---|---|---|---|
| `session-resume` | `SessionStart` | Injects active intent/stage resume context & logs `SESSION_STARTED`/`SESSION_RESUMED` | Same |
| `audit-write` | `PostToolUse` | Auto-appends `ARTIFACT_UPDATED` to per-clone shard `audit/<host>-<clone>.md` (or legacy `audit.md`) | Same |
| `advisory-sensors` | `PostToolUse` | Warns on missing H1/H2, leftover `TBD`/`TODO`, unbalanced fences, missing traceability IDs, and broken `traceability.json` target paths | Same |
| `code-checks` | `PostToolUse` | Runs fast single-file `py_compile` + configured local `ruff`/`biome`/`eslint`/`go vet` (hard 8s cap, advisory only) | Same (never blocks editing) |
| `gate-readiness` | `PreToolUse` / `PostToolUse` | Reads the stage's frontmatter `produces:` list (strategy-aware for `build-and-test`, 9 CodeKB files for `reverse-engineering`, optional `*-questions.md` skipped under inline Q&A) and warns if any required deliverable is missing when marking `[?]` | **Blocks** marking `[?]` until deliverables exist |
| `plan-approval-guard` | `PreToolUse` | Warns if editing app source during `code-generation` before `[Answer]: Approve Plan` (stands aside when `Plan Approval: off` as in `poc`/`express`, or when `Archived: true`) | **Blocks** edit |
| `unit-scope` | `PreToolUse` | When a worktree carries `aidlc/.aidlc-unit-scope.json`, warns if editing another unit's `construction/<other>/` subtree | **Blocks** cross-unit edit |
| `safety-guard` | `PreToolUse` | Warns on destructive `rm -rf aidlc`, `git push --force`, `git reset --hard` | **Blocks** command |
| `checkpoint` | `PreCompact` / `SubagentStop` / `SessionEnd` | Logs checkpoints & writes `.aidlc-recovery.md` on compaction | Same |
| `usage-tracking` | `PostToolUse` / `SessionEnd` | Incrementally folds new JSONL lines from harness `transcriptPath` into gitignored `aidlc/.aidlc-usage.jsonl` (<5ms, fail-open) | Same |

### Unified Team-Scale CLI (`python3 .agents/hooks/aidlc_cli.py`)

| Command | Purpose |
|---|---|
| `aidlc_cli.py audit replay [--limit N]` / `audit count` | Chronological merged reader across legacy `audit.md` + all per-clone `audit/*.md` shards |
| `aidlc_cli.py check <stage> [--json]` | 0-token deterministic pre-gate check (`produces:`, unfilled `[Answer]:`/`TBD`/`TODO`/`{{...}}`, broken relative links, `traceability.json`, and unconfirmed `[ASSUMED]` decisions) |
| `aidlc_cli.py checks [--file PATH]` | Auto-detected project-wide linters & type-checkers (`py_compile`, `ruff`, `mypy`, `pyright`, `biome`, `eslint`, `tsc`, `go vet`, `cargo check`) |
| `aidlc_cli.py context-pack [--phase P] [--full] [--no-host]` | Compact phase-filtered digest of non-empty memory rules + `<record>/brief.md` + `<record>/decisions.md` + local host CPU/RAM/Disk snapshot |
| `aidlc_cli.py resources [--host TARGET] [--tool docker\|kubectl]` | Zero-dependency local host and optional read-only remote SSH/`docker`/`kubectl` CPU, RAM, and Disk capacity check with safe `recommended_concurrency` |
| `aidlc_cli.py workspace add-repo <name> [--url] [--reason]` | Add one sibling repo to `aidlc/repos.json`, clone it with your own git, and sync `.gitignore` / `.code-workspace` (an address must come from you) |
| `aidlc_cli.py plan stamp\|status\|show [--unit U]` | Fingerprint the approved code plan; a plan changed after approval needs approval again (`status` exits 1 on `changed`) |
| `aidlc_cli.py workspace sync` / `workspace doctor` | Multi-repo `aidlc/repos.json` clone sync, managed `.gitignore` `/<repo>/` entries, `.code-workspace`, and per-repo CodeKB health |
| `aidlc_cli.py docs onboard\|sync\|list\|show\|associate\|dissociate\|summarize` | Zero-dep DocumentKB (UTF-8 + pure-stdlib `.docx` + optional `pdftotext` for `.pdf`), strict `UNTRUSTED DATA` boundary, SHA-256 summary guard |
| `aidlc_cli.py units board\|claim\|release\|merge` | Multi-team Construction unit claims (`units-claims.json`), derived `Unit × Stage` board, and scoped `git worktree` helper (branches are `aidlc/<intent>/<unit>`) |
| `aidlc_cli.py usage [--by-phase] [--json]` | Merged audit activity + optional token/cost rollup (`--by-phase` splits Planning vs Building, with artifact-size proxy fallback when transcripts are unavailable) |
| `aidlc_cli.py statusline` | Compact 1-line terminal bar (`[AI-DLC] <intent> \| <scope> \| <stage> (<done>/<total>) \| <mode>`) |

### Enable Hooks for Your Harness (8 Supported Harnesses)

`.agents/hooks.json` (Antigravity / Gemini CLI) is active out of the box in `advisory` mode. Activate or disable any harness safely without clobbering your existing hooks:

```bash
# Check current mode, hook-path health, and enabled harnesses
python3 .agents/hooks/enable.py --status
python3 .agents/hooks/enable.py --check-hook-paths

# Refresh already-enabled harness configs after upgrading AI-DLC Lite
python3 .agents/hooks/enable.py --refresh

# Enable hooks for one or more harnesses (claude also adds the /aidlc slash commands):
# antigravity | claude | codex | cursor | copilot | kiro-ide | kiro-cli | opencode | all
python3 .agents/hooks/enable.py claude cursor kiro-ide

# Switch mode (advisory = default, strict = blocking guards, off = pure v0.1.0 Markdown)
python3 .agents/hooks/enable.py --mode strict
# Or override per-session via env var:
# AIDLC_HOOK_MODE=strict  |  AIDLC_HOOK_MODE=off  |  AIDLC_ALLOW_DESTRUCTIVE=1

# Cleanly remove AI-DLC Lite hooks for a harness
python3 .agents/hooks/enable.py claude --uninstall

# Safely create or update ONLY the `# >>> aidlc-lite managed >>>` block in .gitignore
# (preserves all project/user-specific ignore rules above and below)
python3 .agents/hooks/enable.py --sync-gitignore

# Run full unit test suite (hook core + team-scale modules + release bundler)
python3 -m unittest discover -s .agents/hooks/tests -v
```

### `.gitignore` Strategy (Defaults + Managed Block + User Rules)

`.gitignore` is organized into three sections:
1. **Common Defaults**: Cross-stack OS, editor, log, `.env*`, Python (`__pycache__/`, `*.py[cod]`, `.venv/`), and Node (`node_modules/`, `dist/`, `build/`) ignores.
2. **Managed AI-DLC Lite Block** (`# >>> aidlc-lite managed ... >>>` … `# <<< aidlc-lite managed <<<`): Ignores per-user cursors and local scratch (`aidlc/active-space`, `active-intent`, `.aidlc-*`, `aidlc/diagnostics/`). Updated idempotently via `python3 .agents/hooks/enable.py --sync-gitignore` without overwriting user lines.
3. **Project / User-Specific Ignores**: Everything outside the managed markers belongs to your project and is never overwritten. For personal machine-local ignores that shouldn't be committed at all, use `.git/info/exclude` or `~/.config/git/ignore`.

## Scopes at a Glance (5 Core Modes + 6 Specialized Scopes)

### 5 Core Modes (Everyday Work)

| Scope | Depth | Stages | Best For |
|---|---|---|---|
| `poc` | Minimal | 8 | Rapid time-boxed prototype / spike (`/aidlc-poc`, Promote/Archive exit gate) |
| `bugfix` | Minimal | 9 | Root-cause diagnosis, fix, and regression test (`/aidlc-bugfix`) |
| `express` | Minimal | 10 | Small-to-medium clear single-repo features — **auto-routed default** for everyday clear tasks (`/aidlc-express`) |
| `mvp` | Standard | 23 | Lean end-to-end product launch (`/aidlc-mvp`, no double summary confirmation) |
| `feature` | Standard | 33 | Broad, cross-cutting full-lifecycle feature delivery (`/aidlc-feature`) |

### 6 Specialized Scopes (Auto-Matched by Domain Signals or `--scope <name>`)

| Scope | Depth | Stages | Best For |
|---|---|---|---|
| `security-patch` | Standard | 10 | Targeted vulnerability / CVE / auth remediation (`/aidlc-security-patch`) |
| `refactor` | Standard | 10 | Behavior-preserving code restructuring |
| `infra` | Standard | 15 | Infrastructure, Terraform, Docker, K8s & IaC changes |
| `classic` | Standard | 18 | Inception → Construction through Build and Test (skips Ideation, CI Pipeline, Operation) |
| `workshop` | Standard | 26 | Guided workshop / hands-on lab build |
| `enterprise` | Comprehensive | 33 | Full governance, threat modeling, ADRs, and compliance |

## License, Attribution & Disclaimer

- **License**: Released under the **[MIT No Attribution (MIT-0)](LICENSE)** license — matching upstream `awslabs/aidlc-workflows`. Provided **"AS IS"**, without warranty of any kind, express or implied, and with no liability for any damages arising from use of the software.
- **Upstream Attribution**: Adapted from [`awslabs/aidlc-workflows`](https://github.com/awslabs/aidlc-workflows) (`v2.11.5`, licensed under MIT-0). See [NOTICE](NOTICE).
- **Trademark & Non-Affiliation Disclaimer**: **AI-DLC Lite** is an independent community project and is **not affiliated with, sponsored by, or endorsed by** Amazon Web Services, Inc. (AWS), Amazon.com, Inc., Anthropic, Google, OpenAI, Cursor, GitHub, Microsoft, or any other referenced vendor. All product names and trademarks belong to their respective owners and are used strictly for descriptive compatibility purposes.
