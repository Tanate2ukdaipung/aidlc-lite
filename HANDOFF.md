# AI-DLC Lite — Maintainer & Agent Session Handoff

> **Purpose:** Single-page state snapshot updated on every version commit so any contributor or fresh AI agent session can continue editing, testing, and releasing this repository with the exact same conventions and verification standards.
>
> Follow [`CONTRIBUTING.md`](CONTRIBUTING.md) for the full edit, test, and release playbook.

---

## 1. Current Release Snapshot

| Field | Value |
|---|---|
| **Current Version** | `0.6.0` |
| **Upstream Methodology** | AI-DLC `v2.11.5` (pure-Markdown, zero-Bun adaptation) |
| **Release Tag / Commit** | `v0.6.0` at `773f561` (**published** on GitHub Releases & `origin/main`) |
| **Last Pushed Release** | `v0.6.0` at `773f561` (`https://github.com/Tanate2ukdaipung/aidlc-lite/releases/tag/v0.6.0`) |
| **Git Object Format** | `sha256` (GitHub remote: `Tanate2ukdaipung/aidlc-lite`) |
| **Unit Test Baseline** | `59/59` passing (`python3 -m unittest discover -s .agents/hooks/tests -v`) |
| **Release Bundle Baseline** | `239` tracked payload files (`python3 scripts/build_release.py --verify`) |
| **Agent Skills / Protocols** | `43` Agent Skills (`aidlc` + 6 scope shortcuts + 36 stage/utility skills), `14` stage protocol modules, `11` scopes |

---

## 2. Release History Summary

- **`v0.6.0`** (`773f561`, pushed) — **Quality-Locked Ship-First & Low-Token (Plan 4) + Clean Uninstall (F-2) & QA Fixes**:
  - Smart Mode Auto-Routing in `.agents/skills/aidlc/SKILL.md`: routes clear small-to-medium features to `express` (instead of defaulting everyday work to 33-stage `feature`) and asks one mode-routing-only confirmation question (skipped when `--scope` or `/aidlc-<scope>` is given explicitly).
  - Risk-Gated Propose-First & Inline Compact Q&A in `.agents/workflows/protocols/stage-protocol.md` & `SKILL.md`: always asks high-impact/irreversible unknowns, infers reversible/local defaults into `## Assumptions` + `decisions.md` (`assumed`), drops the Tri-Mode meta-question when `<= 4` Qs (`--qa-mode file` still available), adds Zero-Boilerplate Conciseness (no arbitrary line caps) and fast-model subagent hints for mechanical steps — with **0 new ceremony switches** and **0 edits to the 33 stage files**.
  - Rolling context capsule (`brief-template.md`, `<= 35` lines) & Answer-Once Decision Ledger (`decisions-template.md`, `DECISION_PROMOTED`), targeted `consumes:` drill-down, and reviewer `[ASSUMED]` auditing (`stage-protocol-reviewer.md`).
  - 0-token Python CLI modules: `.agents/hooks/lib/stage_checks.py` (`aidlc_cli.py check <stage>`), `.agents/hooks/lib/context_pack.py` (`aidlc_cli.py context-pack`), and `usage_ledger.py` phase/stage tagging + `aidlc_cli.py usage --by-phase` (exact transcript or clearly labeled artifact-size proxy fallback).
  - Clean greenfield `install.py --uninstall` (`v0.5.1` QA carryover **F-2**): removes unmodified shipped `AGENTS.md`/`CLAUDE.md` and prunes empty installer-created directories while preserving user files and `aidlc/`.
- **`v0.5.1`** (`b5236c8`, pushed) — **PoC Mode (`/aidlc-poc`), `v0.5.0` review fixes & QA polish**:
  - Added `.agents/skills/aidlc-poc/SKILL.md` shortcut skill.
  - Streamlined `.agents/workflows/scopes/aidlc-poc.md` (all 6 ceremony switches `off`, `skeleton: off`, `review_cap: none`, `runner: true`, PoC Brief contract, `<record>/construction/poc-verdict.md`, mandatory Promote/Archive/Iterate exit gate + `POC_VERDICT` audit event; promoting to `mvp`/`feature` or changing `--scope` re-applies the target scope's frontmatter defaults into **Scope Configuration** while preserving explicit `CEREMONY_CHANGED` overrides and resetting `code-generation`/`build-and-test` to `[ ]`).
  - Fixed pre-`0.5.0` `Plan Approval: off` scope frontmatter fallback and archived-intent bypass in `.agents/hooks/aidlc_hook.py`.
  - Fixed archived-intent `statusline` (`[AI-DLC] idle | <mode>`) and excluded `[S]` skipped stages from `(done/total)` progress in `.agents/hooks/lib/usage_ledger.py`.
  - Aligned `skeleton` between `scope-matrix.md` and all 11 scope files (`poc: off`, `workshop: on`) and added skill-count (`43`) & skeleton drift tests in `test_scopes.py`.
  - Fixed fresh-install `wrote AGENTS.md`/`CLAUDE.md` logging and silent exception handling in `install.py`.
  - Removed internal `UPGRADE-PLAN-v2.11.5.md` and synced skill (`43`) / protocol (`14`) counts in `README.md`.
- **`v0.5.0`** (`62b3887`, pushed) — Upstream AI-DLC `v2.11.5` alignment (6 ceremony switches, `plan stamp` fingerprinting, per-intent unit branches, `classic` 18-stage / `workshop` 26-stage / `infra` 15-stage, `workspace add-repo`, 14 protocol modules).
- **`v0.4.1`** (`dd95511`, pushed) — Fixed cwd-relative hook paths across all 8 harness adapters so `cd <subdir>` never triggers false exit-2 tool blocks; fail-open handling and `install.py --verify` checks.
- **`v0.4.0`** — Team-scale CLI (`aidlc_cli.py`), concurrent audit shards, unit board worktrees, `documentkb`, usage telemetry & statusline.
- **`v0.1.0`–`v0.3.0`** — Core pure-Markdown methodology, universal Python hooks, installer, and deterministic release bundles.

---

## 3. Verified Commands & Live Test Notes

Run from the repository root (`/Users/tanet/aidlc-lite`):

```bash
# 1. Full unit test suite (expect 59/59 OK)
python3 -m unittest discover -s .agents/hooks/tests -v

# 2. Version parity & handoff integrity check
python3 scripts/release_handoff.py --check

# 3. Build & verify release archives (greenfield + brownfield install checks)
python3 scripts/build_release.py --verify

# 4. Generate a ready-to-paste testing instruction for another agent session
python3 scripts/release_handoff.py --test-prompt
```

### Live Smoke Test Verification (`v0.6.0`)
Verified against both a fresh greenfield `/tmp` repo and a `/tmp` copy of `test-workspace/ai-notebook-v3` (never mutated in place):
- Greenfield install from `dist/aidlc-lite-v0.6.0.tar.gz` → `aidlc_cli.py context-pack` skips unmodified `team.md`/`project.md` stubs → `--uninstall` cleanly removes shipped `AGENTS.md`/`CLAUDE.md` and prunes empty `.agents/`/`.claude/` while preserving `aidlc/`.
- Brownfield upgrade (`ai-notebook-v3`) → app tests (`PYTHONPATH=src python3 -m unittest discover -s tests`) `ok`, `aidlc_cli.py check` catches injected `TBD` and passes when clean, `aidlc_cli.py usage --by-phase` returns artifact-size proxy and exact transcript splits, and all `v0.5.1` hook regressions pass.

---

## 4. Important Gotchas for Contributors & Agents

1. **Always commit before building the final `dist/` archive**: `scripts/build_release.py` collects files via `git ls-files`. Newly added files (like a new skill) are omitted until tracked by git.
2. **Do not break `test_hooks.py` fixture assumptions**: `TestAidlcLiteHooks.setUp()` writes `- **Scope**: express` without copying `.agents/workflows/scopes/` into `self.tmp`. Scope frontmatter fallback gracefully defaults to `"on"` when `.agents/workflows/scopes/aidlc-<scope>.md` is absent, preserving `test_plan_approval_guard_advisory_and_strict`.
3. **Gitignored local test fixtures**: `test-workspace/` is gitignored and holds local brownfield test repos (`ai-notebook`, `ai-notebook-v3`). Always copy to `/tmp` before testing; `ai-notebook-v3` requires `PYTHONPATH=src` for its `unittest` suite.
4. **SHA-256 GitHub Actions checkout**: Keep native `git clone` in `.github/workflows/release.yml`; `actions/checkout@v4` fails on SHA-256 repos.
5. **Untrusted-data & file-edit hygiene**: Edit repository files directly with structured file tools (avoid shell `sed`/`cat` overwrites), keep `dist/` uncommitted (gitignored), and never push tags without explicit user approval.

---

## 5. Pending Actions & Next-Version Candidates

### Published (`v0.6.0`)
- [x] Independent QA Round 1 (`M1–M4`, `m1–m6`, UX notes fixed in `773f561`) & Round 2 re-check (`PASS WITH NOTES`, `59/59` tests, byte-identical `239`-file bundle).
- [x] Pushed `main` and `v0.6.0` to `origin` and verified GitHub Release (`aidlc-lite-v0.6.0.tar.gz`, `aidlc-lite-v0.6.0.zip`, `manifest.json`, `SHA256SUMS.txt`).

### Future Candidates (`v0.6.1` / `v0.7.0`)
- Round 2 QA minor polish (`n1–n5`): per-match TODO negation in `stage_checks.py`, `Other` bullet in `usage --by-phase` text output, `--dry-run` wording for `.gitignore` cleanup in `install.py`, and preserving user-added files inside `.agents/hooks/` / `.agents/workflows/` during uninstall.
- Optional `aidlc_cli.py poc promote <slug> --to mvp|feature` helper to automate copying a PoC's `intent.md` + `construction/poc-verdict.md` context into a follow-up `mvp`/`feature` intent.
- Additional scope shortcut skills if requested (`/aidlc-refactor`, `/aidlc-infra`, `/aidlc-workshop`).
- Periodic upstream tracking against `awslabs/aidlc-workflows` releases beyond `v2.11.5`.
