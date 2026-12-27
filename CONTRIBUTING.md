# Contributing to AI-DLC Lite

This guide documents the exact engineering conventions, verification gates, and version-handoff workflow used to maintain **AI-DLC Lite**. Both human contributors and AI coding agents should follow this playbook so every session edits, tests, and releases the repository consistently.

---

## 1. Non-Negotiable Invariants

1. **Zero runtime dependencies**: Pure Markdown methodology + Python 3 standard library only. Never introduce `bun`, `node`, `npm`, `pip` packages, or compiled binaries into the core toolset or installer.
2. **Cross-harness parity**: Changes to hook invocations, workspace-root resolution, or fail-open behavior must stay aligned across all 8 harness adapters under `.agents/hooks/adapters/` and `.agents/hooks.json`. Canonical command builders live in `.agents/hooks/enable.py` and are drift-tested in `.agents/hooks/tests/test_hooks.py`.
3. **Human approval gates stay mandatory**: Even in low-ceremony scopes (such as `poc`, where optional sub-stops like `Summary Confirmation` or `Plan Approval` default to `off`), human stage-approval gates and the append-only audit trail remain active.
4. **SHA-256 Git repository**: This repository uses `object-format=sha256`. CI workflows (see `.github/workflows/release.yml`) must use native `git clone` rather than actions that assume SHA-1.
5. **Never mutate `test-workspace/` fixtures in place**: Any live upgrade, hook, or workflow smoke test must copy `test-workspace/<project>` into a temporary directory under `/tmp` and clean it up afterward.
6. **Clean release bundles**: `scripts/build_release.py` packages **strictly git-tracked files** matching `ROOT_INCLUDE_FILES`, `.agents/`, and `aidlc/spaces/default/memory/`. Maintainer docs (`CONTRIBUTING.md`, `HANDOFF.md`), `scripts/`, `dist/`, and `test-workspace/` are intentionally excluded from user installation tarballs.

---

## 2. Repository Map

| Path | Responsibility |
|------|----------------|
| `AGENTS.md`, `CLAUDE.md` | Cross-harness agent entrypoints (included in release bundles) |
| `.agents/rules/` | Always-on methodology & layered memory rules (`aidlc-core.md`, `aidlc-memory.md`) |
| `.agents/skills/` | Agent Skills (`aidlc` orchestrator, scope shortcuts like `aidlc-poc`, stage runners, utilities) |
| `.agents/workflows/` | Pure-Markdown methodology: `scope-matrix.md`, `scopes/`, `protocols/`, `stages/`, `agents/`, `knowledge/`, `sensors/` |
| `.agents/hooks/` | Optional Python 3 hooks (`aidlc_hook.py`), team-scale CLI (`aidlc_cli.py`), adapter installer (`enable.py`), `lib/`, `adapters/`, `tests/` |
| `install.py`, `install.sh` | Safe brownfield/greenfield installer & verifier |
| `scripts/build_release.py` | Deterministic `tar.gz` / `zip` / `SHA256SUMS.txt` / `manifest.json` builder & installer verifier |
| `scripts/release_handoff.py` | Version-parity check, handoff validator, and cross-agent test-instruction generator |
| `CONTRIBUTING.md`, `HANDOFF.md` | Maintainer playbook and living version handoff snapshot |

---

## 3. Standard Development & Release Workflow

### Step 1 — Start from `HANDOFF.md`
Read [`HANDOFF.md`](HANDOFF.md) first to confirm:
- Latest version, commit SHA, tag push status, and upstream AI-DLC methodology baseline.
- Current test count, packaged file count, and active backlog items.

### Step 2 — Edit & Add Regression Tests
- Keep edits surgical and add unit test coverage under `.agents/hooks/tests/`:
  - Hook behavior & adapters → `test_hooks.py`
  - Claude Code skill links/copies (enable, upgrade, uninstall, doctor) → `test_claude_skills.py`
  - Scope frontmatter, matrix parity & skill checks → `test_scopes.py`
  - Team-scale CLI modules (usage, shards, unit board, workspace, code checks, documentkb) → `test_v040_modules.py`
  - Upstream methodology content & protocol modules → `test_upstream_content.py`
  - Release bundle hygiene & greenfield/brownfield installer → `test_release_bundle.py`

### Step 3 — Bump Version Across All Version-Bearing Files
When cutting a release `X.Y.Z`, update all of the following (verified automatically by `python3 scripts/release_handoff.py --check`):

1. `.agents/hooks/config.json` (`"version"`) — **source of truth**
2. `.agents/skills/aidlc/SKILL.md` (`--version` output)
3. `.agents/hooks/aidlc_cli.py` (module docstring / version)
4. `.agents/hooks/aidlc_hook.py` (module docstring / version)
5. `.agents/hooks/enable.py` (module docstring / version)
6. `.agents/hooks/adapters/kiro-cli/aidlc-lite.kiro.hook`
7. `.agents/hooks/adapters/opencode/aidlc-lite.ts`
8. `.github/workflows/release.yml`
9. `install.py` (`DEFAULT_VERSION` / header)
10. `install.sh` (`DEFAULT_VERSION` / header)
11. `scripts/build_release.py` (fallback version)
12. `AGENTS.md`
13. `README.md` (version references, skill count, protocol count)
14. `INSTALL.md`
15. `CHANGELOG.md` (add `## [X.Y.Z] - YYYY-MM-DD` section)
16. `HANDOFF.md` (update release snapshot, verification baseline, and next-step notes)

Check for stray references to the previous version before committing:
```bash
git grep -n "<prev-version>" -- .agents/ install.py install.sh scripts/ AGENTS.md README.md INSTALL.md .github/
```

### Step 4 — Pre-Commit Verification Gate
Run the full unit test suite and release-handoff checker:
```bash
python3 -m unittest discover -s .agents/hooks/tests -v
python3 scripts/release_handoff.py --check
```

### Step 5 — Commit, Tag Locally, Then Rebuild `dist/`
> **Important:** `scripts/build_release.py` packages **git-tracked files only**. Always commit new files **before** building the final release archive so newly added skills/workflows are included and `dist/manifest.json` records the final commit SHA.

```bash
git add -A
git commit -m "Release vX.Y.Z: <concise summary>"
git tag -a vX.Y.Z -m "AI-DLC Lite vX.Y.Z — <summary>"
python3 scripts/build_release.py --verify
```

### Step 6 — Live Smoke Test & Independent Agent Testing
1. Run a live brownfield upgrade smoke test against a `/tmp` copy of a real project (e.g., `test-workspace/ai-notebook-v3`) using `dist/aidlc-lite-vX.Y.Z.tar.gz`, verifying:
   - `install.py <tmp-copy> --from-archive dist/aidlc-lite-vX.Y.Z.tar.gz --harness antigravity claude --verify`
   - Existing project tests still pass
   - New version features and hook edge cases behave as expected in both `advisory` and `strict` modes
2. Generate a copy-pasteable testing brief for a fresh independent agent session:
   ```bash
   python3 scripts/release_handoff.py --test-prompt
   ```
3. Only push `main` and tag `vX.Y.Z` to `origin` once the independent review/test pass is green and the maintainer explicitly approves publishing:
   ```bash
   git push origin main vX.Y.Z
   ```
   Pushing tag `vX.Y.Z` triggers `.github/workflows/release.yml` to build and publish the GitHub Release automatically.

---

## 4. Handoff Requirement on Every Version Commit

Before ending a session after committing a version, always update [`HANDOFF.md`](HANDOFF.md) with:
- Version, commit SHA, tag status (local vs pushed), and upstream methodology baseline
- What changed in the commit and any deliberate scope exclusions
- Verified test count, packaged file count, and live smoke test outcome
- Known quirks, edge cases, and candidate items for the next version

Run `python3 scripts/release_handoff.py --check` to confirm `HANDOFF.md`, `CHANGELOG.md`, and all version-bearing files are synchronized.
