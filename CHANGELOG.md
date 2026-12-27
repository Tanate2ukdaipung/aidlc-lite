# Changelog

All notable changes to **AI-DLC Lite** are documented in this file.

## [0.7.0] - 2026-12-27

Flow-wide Resource Awareness (LLM context/token diet, model-tier & read/output discipline, intent-scoped usage & soft budgets, and local + related remote host CPU/RAM/Disk awareness) plus Claude Code slash-command skill linking.

### Added
- **Local & Related-Host (SSH / Tool) CPU, RAM, and Disk Awareness**:
  - Added zero-dependency `.agents/hooks/lib/host_resources.py` and `python3 .agents/hooks/aidlc_cli.py resources [--host <ssh-target>] [--hosts-from-config] [--tool docker|kubectl] [--timeout N] [--json]`.
  - Automatically inspects local CPU cores, 1-min load ratio, RAM (macOS `sysctl`/`vm_stat`, Linux `/proc/meminfo`, safe fallback), and workspace Disk (`shutil.disk_usage`), computing pressure (`ok` | `elevated` | `high`), compact badges (`CPU!` / `RAM!` / `DISK!`), and `recommended_concurrency`.
  - Probes related remote hosts only on demand via strictly read-only, non-interactive `ssh -o BatchMode=yes -o ConnectTimeout=<sec>` or read-only `docker` / `kubectl` commands — always advisory and fail-open (`exit 0` on timeouts/unreachable hosts).
  - Embedded compact 1-line local host capacity into `aidlc_cli.py context-pack` (`--no-host` opt-out), pressure badges into `aidlc_cli.py statusline`, and advisory notes into `aidlc_hook.py` (`session-start`).
- **Flow-Wide Resource Discipline & Model-Tier Matrix**:
  - Added **§11 Resource Awareness Across Every Flow** in `.agents/rules/aidlc-core.md`, **§15 Resource Discipline** in `.agents/workflows/protocols/stage-protocol.md`, explicit model-tier & host-bounded parallelism guidance in `.agents/skills/aidlc/SKILL.md`, `stage-protocol-ensemble.md`, `stage-protocol-reviewer.md`, `stage-protocol-construction.md`, `stage-protocol-swarm.md`, and compute/remote-heavy stage docs (`reverse-engineering`, `build-and-test`, `deployment-execution`, `environment-provisioning`, `performance-validation`).
- **Configurable Soft Budgets & Context Hygiene Checks**:
  - Added `resources` threshold block to `.agents/hooks/config.json` (`warn_ram_pct`, `warn_cpu_load_ratio`, `warn_disk_pct`, `max_brief_lines`, `max_decisions_rows`, `max_context_pack_chars`, `remote_timeout_sec`, `budget_tokens`, `budget_usd`, `remote_hosts`).
  - Extended `aidlc_cli.py check <stage>` (`.agents/hooks/lib/stage_checks.py`) with non-blocking warnings when `brief.md > 35` lines or `decisions.md > 60` rows.
  - Added `.agents/hooks/tests/test_resource_awareness.py` and `.agents/hooks/tests/test_claude_skills.py` (raising unit test suite to `77/77`).

### Changed
- **Targeted Delegated Knowledge Loading (Context Diet)**: Replaced the blanket knowledge-directory preflight (~20k+ tokens/dispatch) across all 14 agent personas (`.agents/workflows/agents/*.md`) and `.agents/rules/aidlc-memory.md` with targeted, on-demand loading.
- **Phase-Filtered `context-pack`**: `.agents/hooks/lib/context_pack.py` filters phase-irrelevant standard `org.md` sections and condenses oversized boilerplate bullets by default (pass `--full` for verbatim `org.md`), emitting a soft advisory if the pack exceeds `max_context_pack_chars`.
- **Intent-Scoped Usage Telemetry & Model Rates**: `.agents/hooks/lib/usage_ledger.py` tags new rows with `space`, `intent`, `phase`, and `stage`, supports `aidlc_cli.py usage --intent <slug>` / `--all-intents`, surfaces soft budget advisories (`BUDGET!` in `statusline`, `context-pack`, and hooks), updates `/aidlc-session-cost` (`--by-phase`, `--intent`, `resources`), and refreshes `.agents/hooks/model-rates.json` with current model families.
- **Slimmed `aidlc-composer-agent.md` & Deduplicated Stage Helpers**: Trimmed `.agents/workflows/agents/aidlc-composer-agent.md` from 816 lines (~48.5 KB) to ~115 lines (~6.3 KB) of pure-Markdown AI-DLC Lite instructions, and refactored `.agents/hooks/aidlc_hook.py` to delegate stage-produces helpers directly to `.agents/hooks/lib/stage_checks.py`.

### Fixed
- **Claude Code slash commands after install**: enabling the `claude` harness (`--harness claude` / `enable.py claude`) only wrote hooks, so `/aidlc` and the stage and scope commands were never registered. It now links `.agents/skills` to `.claude/skills` (per skill if that directory already exists, leaving user skills alone; copies where symlinks aren't available, and edited copies are never overwritten or deleted). `--uninstall` removes them, `enable.py --status` / `aidlc_cli.py workspace doctor` / `/aidlc --doctor` warn when they're missing or stale, and the docs mark the step as required.

## [0.6.1] - 2026-12-24

Real-world workflow refinements (from multi-release iterative and greenfield MVP sessions), progressive 5-Core-Mode disclosure, 3-layer Mockup-to-Code visual testing parity, and `v0.6.0` Round 2 QA polish (`n1–n5`).

### Added
- **3-Layer Mockup-to-Code & Visual Testing Parity** (prevents built UI drifting from approved mockups):
  - **Plan**: `stage-protocol-construction.md` requires a numbered **Mockup Element Checklist** in `code-generation-plan.md` whenever approved mockups exist.
  - **Testing Gate**: `build-and-test` requires an explicit `## Mockup Parity` verification table in `build-and-test-summary.md` (never declaring UI testing green on backend/unit tests alone).
  - **0-Token CLI Enforcement**: `.agents/hooks/lib/stage_checks.py` (`aidlc_cli.py check build-and-test` / `check code-generation`) automatically detects approved intent mockups (`.md`, `.html`, `.png`, `.svg`, etc.) and fails with `rc=1` if `## Mockup Parity` is missing, empty, fenced-only, or contains any row whose `Status` is not `PASS` or `DEVIATION`.
- **UI & Design System Memory**: Added `## UI & Design System` section to `aidlc/spaces/default/memory/project.md`, UI `--add refined-mockups` guidance on `express`, and multi-release version-to-version handoff guidance in `.agents/skills/aidlc/SKILL.md`.
- **Always-On Compaction-Safe CLI Rules**: Added `aidlc_cli.py context-pack` (stage start / post-`/compact`) and `aidlc_cli.py check <stage>` (pre-gate) directly to `.agents/rules/aidlc-core.md` so agents keep invoking 0-token checks across long multi-compaction sessions.

### Changed
- **`mvp` now defaults to `summary_confirmation: off`** (`.agents/workflows/scopes/aidlc-mvp.md`), eliminating double-approval per stage while keeping every stage gate and `Plan Approval: on` intact.
- **Progressive Scope Disclosure (5 Core Modes + 6 Specialized Scopes)**: `README.md`, `AGENTS.md`, and `.agents/skills/aidlc/SKILL.md` (`--help` & Step B) present `poc`, `bugfix`, `express`, `mvp`, and `feature` as the 5 everyday choices while keeping all 11 upstream scopes intact.
- **PoC-First Routing Hint & Continuous Loop Rules** in `.agents/skills/aidlc/SKILL.md`: recommends `poc` first → `Promote to mvp` when wrapping an unproven external platform, and explicitly instructs continuous execution from Initialization into Stage 1 and from gate approval into the next stage without extra pauses.

### Fixed
- **Per-match TODO/TBD negation** (`n1`, `.agents/hooks/lib/stage_checks.py`): `no|zero|without TBD/TODO` now exempts only the negated phrase rather than skipping the entire line.
- **Phase telemetry text breakdown** (`n2`, `.agents/hooks/lib/usage_ledger.py`): `format_phase_usage_report()` now prints the `Other (init/custom)` bullet when `other_tokens > 0` so Markdown percentages sum to 100%.
- **Surgical `--uninstall` & `--dry-run` polish** (`n3`, `n4`, `n5`, `install.py`): records installed `managed_files` in `.agents/.aidlc-lite-version` so `--uninstall` preserves user-added files inside `.agents/hooks/` and `.agents/workflows/`; fixes `--dry-run` `.gitignore` wording (`would remove`); adds a clear merge notice when upgrading over a modified shipped `AGENTS.md`.

## [0.6.0] - 2026-12-07

Quality-Locked Ship-First & Low-Token release — cuts Q&A turns and planning token usage while preserving 90–95% of Original AI-DLC engineering rigor, with **zero new ceremony switches** and **zero edits to the 33 stage files**.

### Added
- **Smart Mode Auto-Routing (Mode-Only Confirmation)** in `.agents/skills/aidlc/SKILL.md`:
  - `/aidlc <task>` now routes small-to-medium clear features to `express` (instead of defaulting everyday work to 33-stage `feature`), matches `poc` / `bugfix` / `security-patch` / `refactor` / `infra` / `mvp` / `feature` / `enterprise` automatically, and asks **one clean, mode-routing-only confirmation question** (skipped when `--scope` or `/aidlc-<scope>` is given explicitly).
- **Risk-Gated Propose-First & Inline Compact Q&A** in `.agents/workflows/protocols/stage-protocol.md` & `SKILL.md`:
  - High-impact / irreversible unknowns (auth/security, persistent schema, public API contracts, ambiguous business rules) are **always asked**, while reversible/local defaults are inferred and recorded as `[ASSUMED]` in `decisions.md`.
  - Eliminates the preliminary Tri-Mode meta-question when a stage has `<= 4` questions (asks inline with `Accept all recommended defaults & proceed`; `--qa-mode file` or `> 4` questions keeps file-based Q&A).
  - Enforces **Zero-Boilerplate Conciseness** (tables & bullets over prose without arbitrary line caps that trim edge cases or security constraints) and advisory fast-model hints for purely mechanical subagent steps.
- **Rolling Context Capsule & Answer-Once Decision Ledger**:
  - New templates `.agents/workflows/knowledge/aidlc-shared/brief-template.md` (`<= 35` lines) and `decisions-template.md` (`confirmed` | `assumed`), plus `DECISION_PROMOTED` in `audit-format.md`.
  - Downstream stages read `brief.md` + `decisions.md` first and perform targeted drill-down into only needed `consumes:` sections; independent reviewers explicitly audit every `assumed` decision row.
- **0-Token Pre-Gate Checks, Context Pack & Phase Telemetry** (Python 3 stdlib):
  - `.agents/hooks/lib/stage_checks.py` + `aidlc_cli.py check <stage> [--json]`: deterministic 0-token checks for `produces:`, blank `[Answer]:` / `TBD` / `TODO` / `{{...}}` placeholders, broken relative Markdown links, `traceability.json` target paths, and unconfirmed `assumed` rows.
  - `.agents/hooks/lib/context_pack.py` + `aidlc_cli.py context-pack [--phase P] [--json]`: bundles only non-empty layered memory rules (automatically skipping unmodified template stubs) plus `brief.md` and `decisions.md`.
  - Extended `.agents/hooks/lib/usage_ledger.py` + `aidlc_cli.py usage --by-phase [--json]`: tags transcript rows with active `phase`/`stage`, splits Planning (`ideation + inception`) vs Building (`construction`), and falls back cleanly to a clearly labeled artifact-size proxy when `transcriptPath` is unavailable.

### Fixed
- **Clean greenfield `install.py --uninstall`** (`v0.5.1` QA carryover **F-2**): removes unmodified shipped `AGENTS.md` / `CLAUDE.md` files and prunes empty installer-created directories (`.agents/`, `.claude/`, etc.) while preserving user-modified files and `aidlc/`.

## [0.5.1] - 2026-12-06

### Added
- **PoC Mode (`/aidlc-poc`)**:
  - New `.agents/skills/aidlc-poc/SKILL.md` shortcut skill (alongside `/aidlc-express`, `/aidlc-bugfix`, `/aidlc-mvp`, `/aidlc-feature`, `/aidlc-security-patch`).
  - Streamlined `.agents/workflows/scopes/aidlc-poc.md` with ultra-light ceremony (`guard_policy`, `sensors`, `learnings`, `summary_confirmation`, `plan_approval`, and `collaborators` all `off`; `review_cap: none`; `skeleton: off`; `runner: true`), keeping human approval gates and the audit trail active.
  - Added the **PoC Mode Contract**: concise **PoC Brief** (hypothesis, pass/fail success criteria, throwaway boundaries, optional time-box) in `intent-capture`, fast runnable build & smoke verification, `<record>/construction/poc-verdict.md`, and a mandatory **PoC Verdict & Exit Decision** (`Promote to mvp`, `Promote to feature`, `Archive spike`, or `Iterate spike`) wired into `.agents/skills/aidlc/SKILL.md` and `audit-format.md` (`POC_VERDICT`).

### Fixed
- **Pre-`0.5.0` `Plan Approval: off` scope fallback & archived guard** in `.agents/hooks/aidlc_hook.py`: when a pre-`0.5.0` `aidlc-state.md` omits `- **Plan Approval**:`, `hook_plan_approval_guard()` now reads `plan_approval` from `.agents/workflows/scopes/aidlc-<scope>.md` so legacy `poc` and `express` intents match `.agents/rules/aidlc-core.md` §9; intents marked `- **Archived**: true` also bypass the plan-approval guard cleanly.
- **Archived intent & skipped-stage statusline** in `.agents/hooks/lib/usage_ledger.py`: `aidlc_cli.py statusline` now returns `[AI-DLC] idle | <mode>` when the active intent is marked `- **Archived**: true`, and excludes `[S]` skipped stages from its `(done/total)` progress count (e.g., `8/8` for a finished PoC instead of `33/33`).
- **Scope-change ceremony re-application**: promoting a PoC (or changing `--scope` mid-workflow) now explicitly re-applies the target scope's frontmatter defaults (`depth`, `review_cap`, `skeleton`, and the 6 ceremony switches) into `aidlc-state.md` while preserving explicit user overrides (`CEREMONY_CHANGED`), and resets downstream `code-generation`/`build-and-test` to `[ ]` on PoC promotion.
- **Scope skeleton & skill-count consistency**: aligned `aidlc-poc.md` (`skeleton: off`) and `scope-matrix.md` (`workshop` `Skeleton: on`), added drift checks in `test_scopes.py` for all 11 scopes' `skeleton` field, `/aidlc-poc` presence, and `README.md` skill count (`43`).
- **Installer hygiene** in `install.py`: fixed fresh greenfield installs logging `wrote AGENTS.md` / `wrote CLAUDE.md` (instead of `overwrote ... (--force)`), and replaced silent exception suppression with clear warnings.
- **Repo cleanup**: removed internal `UPGRADE-PLAN-v2.11.5.md` from the repository root and fixed protocol (`14`) and skill (`43`) counts in `README.md`.

## [0.5.0] - 2026-12-05

Aligns the methodology with upstream **AI-DLC v2.11.5** (from v2.7.0). Engine-only upstream features (compiled stage graph and receipts, native `aidlc` binary and installer, plugin system, swarm/wave dispatch, reviewer-scope enforcement) are intentionally not ported.

### Changed
- **Scope ceremony model**: every scope now sets `guard_policy`, `sensors`, `learnings`, `summary_confirmation`, `plan_approval` and `collaborators` (defaults: Guard Policy `off` and Collaborators `off` everywhere except `enterprise`). `bugfix`, `refactor` and `security-patch` carry `existing_code: true`. `/aidlc` gains `--sensors`, `--learnings`, `--summary-confirmation`, `--plan-approval`, `--collaborators` and `--guard-policy`; `aidlc-state.md` records the values; the plan-approval hook honors `Plan Approval: off`.
- **`classic` is now 18 stages** (Inception and Construction through Build and Test; no walking skeleton, no CI Pipeline, no Operation). The previous 26-stage shape lives on as `workshop`. Existing intents keep the stage list in their state file.
- **`infra` is now 15 stages**: Code Generation writes the IaC under plan approval and Build and Test runs its static checks.
- **Learnings step asks only after a correction** (or keeps what you ask it to keep), before the gate. The standing "Anything to add for next time?" question is removed.
- **Approval rules**: replies are read in your own words, an approval is taken once, quick requests (scope change, `--skip`, `--add`) are done at once with the way back named.
- **Units**: rows keyed by `USx.y` (or `FR`), every mockup screen needs a Unit, `Reached through` answers for library/spec/packaging-only stories, `Deferred` rows for stories handled outside Construction. `refined-mockups` runs for any UI project.
- **Composer**: a project type you name wins over the scan, typed `--skip`/`--add` are kept, proposals carry guard policy and settings, a custom plan stays with its intent, and **Approve and save as scope** writes a reusable scope.
- **Unit branches and worktrees are scoped per intent** (`aidlc/<intent>/<unit>`, worktree `<repo>-<intent>-<unit>`). Existing claims keep their recorded branch.
- Sensor checklists (traceability, claim-sources, required-sections, upstream-coverage) carry the new upstream rules; `aidlc-core.md` gains ceremony and Markdown-hygiene sections.

### Added
- **Plan fingerprint** (`lib/plan_fingerprint.py`, `aidlc_cli.py plan stamp|status|show`): the approved code plan and unit-test instructions are hashed at approval; the plan guard treats a changed plan as unapproved. Plans approved before stamping stay approved.
- **`aidlc_cli.py workspace add-repo`** and `/aidlc intent add-repo`, with `knowledge/aidlc-shared/adding-a-repo.md`.
- **Commands**: `--project-type greenfield|brownfield`, `--skip`/`--add <stage>`, `intent archive|unarchive|list --all` (archived intents are not resumed), and a bare `/aidlc` that resumes without a menu.
- **Protocol modules**: `stage-protocol-summary`, `-learnings`, `-collaborators`, `-loopback`, `-checkpoint`, `-reviewer-unit` (14 protocols in total), loaded only when the matching switch or Construction event applies.
- **Construction behavior**: finished Units stay finished across scope changes, jumps and redos; the person's own files are protected; test commands run from the project root; confirmed system-package installs; bounded Build and Test loop-back (max 3 per intent); a recorded, person-approved Construction Verification Command at checkpoints.
- `knowledge/aidlc-product-agent/corner-checklist.md`, wired into requirements-analysis and functional-design.
- Drift tests: `test_scopes.py`, `test_upstream_content.py`, plus hook tests for the plan fingerprint, `Plan Approval: off` and archived intents.

### Upgrade notes
- Run `install.py --verify` to refresh hook configs; no state migration is needed. Intents created before 0.5.0 have no ceremony fields in `aidlc-state.md`; agents read them from the scope's frontmatter instead.
- Teams that relied on the old 26-stage `classic` should use `--scope workshop`, or keep running existing classic intents unchanged.

## [0.4.1] - 2026-12-02

### Fixed
- **Critical Hook Bug (`cd` into subfolder blocked all tools in Claude Code & other harnesses)**:
  - Updated all 8 harness adapters (`.agents/hooks.json`, Claude Code, Codex, Cursor, Copilot `bash` & `powershell`, Kiro IDE, Kiro CLI, and OpenCode) with a unified, boundary-guarded, fail-open wrapper (`build_shell_hook_command` / `build_powershell_hook_command` in `enable.py`):
    - Harnesses that export a project-dir env var (`CLAUDE_PROJECT_DIR`, `CODEX_PROJECT_DIR`, `CURSOR_PROJECT_DIR`, `KIRO_PROJECT_DIR`) trust that env var directly without walking above it; when unset (and on Antigravity, Copilot, and OpenCode), the wrapper walks up from `$PWD` with fixed-point termination (`$p = $d`, preventing infinite loops on UNC/`C:/`/`.` roots) and stops before `/`, `/tmp`, `/var/tmp`, `/private/tmp`, and `$HOME` (preventing untrusted ancestor execution, CWE-427).
    - Falls back cleanly from `python3` to `python` (Windows compatibility), avoids POSIX `exec` special built-in abort, maps missing-script / missing-Python / Windows Store `9009` stub failures to fail-open `exit 0` (emitting valid JSON `{"decision":"allow"}` / `{"permission":"allow"}` / `{}` on Antigravity & Cursor), while strictly preserving intentional `exit 2` blocks in `strict` mode.
    - Hardened OpenCode `aidlc-lite.ts` with boundary stops, `python3`/`python` fallback, and inner `JSON.parse` error handling so stdout warnings cannot swallow strict exit code `2`.
  - Hardened `resolve_workspace_root()` in `.agents/hooks/aidlc_hook.py` to prioritize explicit `AIDLC_WORKSPACE_ROOT`, payload project-dir fields (ignoring blank `workspacePaths`), and harness `*_PROJECT_DIR` env vars ahead of `payload["cwd"]`, tightened workspace markers so unrelated `src/aidlc/` folders cannot reset `strict` mode to `advisory`, and guarded candidate resolution against `OSError`/`ValueError`.
- **Automatic Upgrade & Path Verification**:
  - Added `--check-hook-paths` (validates JSON command fields & `.ts` plugins for bare relative paths and fail-open guards) and `--refresh` (rejects `--refresh --uninstall` and preserves `"enabled": false` on Antigravity) to `.agents/hooks/enable.py`, surfaced in `--status` and `/aidlc --doctor`.
  - Updated `install.py` to automatically `--refresh` already-enabled harness configs on upgrade, report refreshed harnesses in `--dry-run`, preserve `"enabled": false` in `.agents/hooks.json`, and run `enable.py --check-hook-paths` during `--verify`.
  - Added shell-hygiene rule to `.agents/rules/aidlc-core.md` (prefer subshells `(cd <subdir> && ...)` or repo-root/absolute paths).
  - Added comprehensive regression tests in `.agents/hooks/tests/test_hooks.py` covering all 8 adapters, paths with spaces, ancestor boundary stops, missing/stub `python3`, `resolve_workspace_root()` precedence, and upgrade matrices.

## [0.4.0] - 2026-12-01

### Added
- **Team-Scale Lite Capabilities (100% Python 3 stdlib — zero Bun, zero `pip`/`npm` installs)** organized under `.agents/hooks/lib/` and exposed via a unified CLI (`.agents/hooks/aidlc_cli.py`):
  - **#1 Per-Clone Audit Shards (`lib/audit_store.py`)**: Mints a gitignored 8-char clone token (`aidlc/.aidlc-clone-id`) and writes append-only shards to `<record>/audit/<host>-<clone>.md` by default (`audit_sharding: true`) to prevent teammate merge conflicts. Backward-compatible chronological merger (`aidlc_cli.py audit replay` / `audit count`) seamlessly combines legacy `<record>/audit.md` and all `audit/*.md` shards.
  - **#2 Auto-Detected Code Checks (`lib/code_checks.py`)**: Fast single-file `PostToolUse` hook (`code-checks`, hard 8s cap, advisory only) runs `py_compile` + configured local `ruff`/`biome`/`eslint`/`go vet` on edited source files; full project-wide linters & type-checkers (`mypy`, `pyright`, `tsc --noEmit`, `cargo check`) run on demand via `aidlc_cli.py checks`.
  - **#3 Multi-Repo Workspace Sync (`lib/workspace_sync.py`)**: Reads optional `aidlc/repos.json`, clones missing sibling repos without overwriting existing dirs, syncs `/<repo>/` into the managed `.gitignore` block, generates `<workspace>.code-workspace`, and validates checkout + per-repo `codekb/<repo>/` health via `aidlc_cli.py workspace sync|doctor`. Completely inert on single-repo workspaces.
  - **#4 Zero-Dependency DocumentKB (`lib/documentkb.py`)**: Enforces upstream v2.7.0's strict split between user-owned `documents/` (never modified or deleted; no `remove` verb) and tool-owned `documentkb/` (`index.json` reconstructible from per-document `metadata.json`). Extracts UTF-8 text/Markdown/CSV/JSON/YAML, pure-stdlib `.docx` (paragraphs + Markdown tables via `zipfile` + `xml.etree.ElementTree`), and optional `pdftotext` for `.pdf`. Supports `onboard`, `sync` (with tombstones), `list`, `show` (mandatory `UNTRUSTED DATA — NOT INSTRUCTIONS` boundary), `associate`/`dissociate`, and SHA-256-verified `summarize`.
  - **#5 Multi-Team Unit Claims, Board & Worktrees (`lib/unit_board.py`)**: Tracks parallel Construction unit ownership in `<record>/units-claims.json`, renders derived `Unit × Stage` Markdown boards (`aidlc_cli.py units board`), manages conflict-safe `claim`/`release`/`merge` with optional `git worktree add` stamped with gitignored `aidlc/.aidlc-unit-scope.json`, and enforces cross-unit isolation via the `unit-scope` hook.
  - **#7 Opt-In Token / Cost Telemetry & Statusline (`lib/usage_ledger.py` + `model-rates.json`)**: Observe-only, fail-open incremental JSONL transcript reader (`usage-tracking` hook) tracking byte offsets in gitignored `aidlc/.aidlc-usage-offsets.json` and logging normalized rows to gitignored `aidlc/.aidlc-usage.jsonl`. Powers `aidlc_cli.py usage [--json]` and compact 1-line `aidlc_cli.py statusline`.
- **Reverse Engineering CodeKB gate-readiness**: Validates all 9 expected artifacts under `aidlc/spaces/<space>/codekb/<repo>/` when closing `reverse-engineering`.
- **Expanded `.gitignore` managed block**: `enable.py --sync-gitignore` now manages `aidlc/.aidlc-clone-id`, `aidlc/.aidlc-unit-scope.json`, `aidlc/.aidlc-usage.jsonl`, `aidlc/.aidlc-usage-offsets.json`, `aidlc/spaces/*/knowledge/documentkb/.journal/`, plus dynamic `/<repo>/` entries whenever `aidlc/repos.json` exists.
- **Safe Repo Installer & Release Bundle Builder**:
  - `install.py` and `install.sh`: non-destructive installer/upgrader supporting local clones, `.tar.gz`/`.zip` release archives (`--from-archive`), and remote `curl | bash` (`AIDLC_REPO`/`AIDLC_REF`). Preserves brownfield `AGENTS.md`, `CLAUDE.md`, `.gitignore`, `.agents/hooks.json`, hook `config.json` mode, and all `aidlc/` user memory/intents; supports `--dry-run`, `--harness`, `--mode`, `--verify`, and `--uninstall`.
  - `scripts/build_release.py`: deterministic Python 3 stdlib release bundler producing `dist/aidlc-lite-v0.4.0.tar.gz`, `dist/aidlc-lite-v0.4.0.zip`, `dist/SHA256SUMS.txt`, and `dist/manifest.json` strictly from clean payload files with `--verify` smoke testing.
- **Comprehensive unit test suite** in `.agents/hooks/tests/test_v040_modules.py` and `.agents/hooks/tests/test_release_bundle.py` covering all 6 new modules, the installer, and release bundling alongside all existing hook tests.

### Updated
- Wired `aidlc_cli.py` verbs into `/aidlc-knowledge`, `/aidlc-replay`, `/aidlc-session-cost`, `/aidlc --doctor`, `stage-protocol-construction.md`, and `workspace-scaffold.md`; bumped `--version` to `0.4.0`.

## [0.3.0] - 2026-11-30

### Added
- **`gate-readiness` hook** in `.agents/hooks/aidlc_hook.py`: parses each stage's frontmatter `produces:` list directly (zero compiled `stage-graph.json`) with `Test Strategy`-aware filtering for `build-and-test`, warning in `advisory` mode or blocking `[?]` gate transitions in `strict` mode when required deliverables are missing.
- **`traceability.json` sensor validation** in `aidlc_hook.py`: verifies JSON syntax, non-empty entries, and that every declared `target` file path exists on disk.
- **Minimal-Depth Artifact Budget** in `stage-protocol.md` §8: preserves 100% deliverable parity with original AI-DLC v2.7.0 while keeping secondary files ultra-concise (5–20 lines) at `Minimal` depth.

### Improved
- **v2.7.0 Parity Alignment**:
  - Standardized intent record naming to date-first `<YYMMDD>-<label>/` and always scaffold `aidlc/spaces/<space>/knowledge/` + `<record>/verification/`.
  - Aligned Construction filenames (`code-summary.md`, `unit-test-instructions.md`, `traceability.json`, `build-instructions.md`, `build-and-test-summary.md`).
  - Added Pre-Gate Stage-Step & `produces:` Audit, mandatory tri-mode Q&A prompt, conditional gate options (`Add User Stories`, `Add Units Generation`), preferred native subagent delegation for `subagent`/`pipeline`/`mob` & `reviewer:` passes, and lightweight 1-click §13 Learnings Ritual (`LEARNING_CHECKED` / `LEARNING_PERSISTED`).
- Structured `.gitignore` into 3 layers: cross-stack defaults (OS, editors, logs, `.env*`, Python `__pycache__/`/`*.py[cod]`/`.venv/`, Node), a delimited `# >>> aidlc-lite managed ... >>>` block matching upstream v2.7.0's marker convention, and a dedicated `# Project / User-Specific Ignores` section.
- Added idempotent `python3 .agents/hooks/enable.py --sync-gitignore` helper (creates defaults on greenfield, appends or updates ONLY the managed block on brownfield without touching user rules) and `.gitignore` status reporting in `--status` and `/aidlc --doctor`.
- Updated `workspace-scaffold.md` and `README.md` with `.gitignore` sync and `.git/info/exclude` guidance, plus unit tests covering greenfield, brownfield, idempotency, managed-block upgrades, `gate-readiness`, and `traceability.json` validation.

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
