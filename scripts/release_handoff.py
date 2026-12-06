#!/usr/bin/env python3
"""
AI-DLC Lite — Release Parity Checker & Cross-Agent Handoff Prompt Generator
(Python 3 stdlib only, zero external dependencies).

Usage:
  python3 scripts/release_handoff.py --check
  python3 scripts/release_handoff.py --check --allow-dirty
  python3 scripts/release_handoff.py --test-prompt
  python3 scripts/release_handoff.py --test-prompt --out /tmp/test-prompt.md
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Tuple

VERSION_FILES: Tuple[str, ...] = (
    ".agents/hooks/config.json",
    ".agents/skills/aidlc/SKILL.md",
    ".agents/hooks/aidlc_cli.py",
    ".agents/hooks/aidlc_hook.py",
    ".agents/hooks/enable.py",
    ".agents/hooks/adapters/kiro-cli/aidlc-lite.kiro.hook",
    ".agents/hooks/adapters/opencode/aidlc-lite.ts",
    ".github/workflows/release.yml",
    "install.py",
    "install.sh",
    "scripts/build_release.py",
    "AGENTS.md",
    "README.md",
    "INSTALL.md",
)


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def git(root: Path, *args: str) -> Tuple[int, str, str]:
    p = subprocess.run(
        ["git", *args],
        cwd=str(root),
        capture_output=True,
        text=True,
        check=False,
    )
    return p.returncode, p.stdout.strip(), p.stderr.strip()


def read_version(root: Path) -> str:
    cfg = root / ".agents" / "hooks" / "config.json"
    data = json.loads(cfg.read_text(encoding="utf-8"))
    ver = str(data.get("version", "")).strip()
    if not ver:
        raise RuntimeError(f"Missing 'version' in {cfg}")
    return ver


def extract_changelog_section(root: Path, version: str) -> str:
    text = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    pattern = re.compile(
        rf"^## \[{re.escape(version)}\][^\n]*\n(.*?)(?=^## \[|\Z)",
        re.MULTILINE | re.DOTALL,
    )
    m = pattern.search(text)
    return m.group(1).strip() if m else ""


def previous_tag(root: Path, current_tag: str) -> Optional[str]:
    rc, out, _ = git(root, "tag", "--sort=-v:refname")
    if rc != 0 or not out:
        return None
    tags = [t.strip() for t in out.splitlines() if t.strip()]
    for tag in tags:
        if tag != current_tag:
            return tag
    return None


def run_check(root: Path, allow_dirty: bool = False) -> int:
    version = read_version(root)
    tag = f"v{version}"
    errors: List[str] = []
    warnings: List[str] = []

    print(f"AI-DLC Lite Release & Handoff Check (version {version})")
    print("-" * 56)

    for rel in VERSION_FILES:
        path = root / rel
        if not path.is_file():
            errors.append(f"Missing version-bearing file: {rel}")
            continue
        content = path.read_text(encoding="utf-8")
        if version not in content:
            errors.append(f"Version {version} not found in {rel}")

    changelog = root / "CHANGELOG.md"
    if not changelog.is_file() or f"## [{version}]" not in changelog.read_text(encoding="utf-8"):
        errors.append(f"CHANGELOG.md missing heading '## [{version}]'")

    handoff = root / "HANDOFF.md"
    if not handoff.is_file():
        errors.append("HANDOFF.md is missing")
    else:
        htext = handoff.read_text(encoding="utf-8")
        if version not in htext:
            errors.append(f"HANDOFF.md does not reference version {version}")

    contributing = root / "CONTRIBUTING.md"
    if not contributing.is_file():
        errors.append("CONTRIBUTING.md is missing")

    rc_tag, tag_sha, _ = git(root, "rev-parse", "--short", f"{tag}^{{commit}}")
    rc_head, head_sha, _ = git(root, "rev-parse", "--short", "HEAD")
    if rc_tag == 0 and tag_sha:
        print(f"Git tag     : {tag} -> {tag_sha} (HEAD is {head_sha})")
        if handoff.is_file() and tag_sha not in handoff.read_text(encoding="utf-8"):
            msg = f"HANDOFF.md does not mention current tag {tag} commit SHA ({tag_sha})"
            if allow_dirty:
                warnings.append(msg)
            else:
                errors.append(msg)
    else:
        warnings.append(f"Git tag {tag} does not exist locally yet (HEAD is {head_sha})")

    rc_st, st_out, _ = git(root, "status", "--porcelain")
    if rc_st == 0 and st_out:
        msg = f"Working tree has uncommitted changes ({len(st_out.splitlines())} path(s))"
        if allow_dirty:
            warnings.append(msg)
        else:
            errors.append(msg)
    else:
        print("Git status  : clean")

    print(f"Files check : {len(VERSION_FILES)} version files + CHANGELOG.md + HANDOFF.md + CONTRIBUTING.md")

    for w in warnings:
        print(f"[WARN] {w}")
    for e in errors:
        print(f"[FAIL] {e}")

    if errors:
        print("\nResult: FAILED")
        return 1

    print("\nResult: PASSED")
    return 0


def build_test_prompt(root: Path) -> str:
    version = read_version(root)
    tag = f"v{version}"
    rc_tag, tag_sha, _ = git(root, "rev-parse", "--short", f"{tag}^{{commit}}")
    rc_head, head_sha, _ = git(root, "rev-parse", "--short", "HEAD")
    target_ref = tag if rc_tag == 0 else "HEAD"
    target_sha = tag_sha if rc_tag == 0 else head_sha

    prev = previous_tag(root, tag)
    diff_stat = ""
    if prev:
        rc_diff, out_diff, _ = git(root, "diff", "--stat", f"{prev}..{target_ref}")
        if rc_diff == 0:
            diff_stat = out_diff

    changelog_body = extract_changelog_section(root, version) or "(See CHANGELOG.md)"

    lines = [
        f"# Independent Testing & Verification Instruction — AI-DLC Lite `{tag}`",
        "",
        f"You are an independent QA & review agent validating **AI-DLC Lite `{tag}`** (`{target_ref}` @ `{target_sha}`) in `{root}`.",
        "",
        "## Rules",
        "- **Read-only on this repository**: Do NOT edit, commit, tag, or push anything in `{}`.".format(root),
        "- **Isolate all live tests**: Copy any fixture (such as `test-workspace/ai-notebook-v3`) into `/tmp` before running installs, upgrades, hooks, or workflow tests, and clean up `/tmp` afterward.",
        "- Read `HANDOFF.md` and `CONTRIBUTING.md` first to understand the project invariants and verification baseline.",
        "",
        f"## Release Scope (`{tag}`)",
        "",
        changelog_body,
        "",
    ]
    if prev and diff_stat:
        lines.extend([
            f"## Diff Summary (`{prev}..{target_ref}`)",
            "```text",
            diff_stat,
            "```",
            "",
        ])

    lines.extend([
        "## Required Test Matrix",
        "",
        "1. **Static, Version Parity & Hygiene Audit**",
        "   - Run `python3 scripts/release_handoff.py --check` and confirm zero failures.",
        f"   - Inspect `git log -3 --oneline --decorate` and verify `{tag}` points to the expected release commit.",
        f"   - Check `git grep` for stale references to `{prev.lstrip('v') if prev else 'the previous version'}` outside historical notes.",
        "2. **Unit Test Suite & Deterministic Release Bundle**",
        "   - Run `python3 -m unittest discover -s .agents/hooks/tests -v` — expect 100% pass.",
        "   - Run `python3 scripts/build_release.py --verify --output-dir /tmp/aidlc-qa-dist` (use `/tmp` so you don't overwrite local `dist/`).",
        "   - Inspect the built tarball to confirm new skills/workflows are present and `CONTRIBUTING.md`, `HANDOFF.md`, `scripts/`, `test-workspace/`, and `__pycache__` are excluded.",
        "3. **Live Greenfield + Brownfield Upgrade Tests (in `/tmp`)**",
        f"   - Greenfield: install from `/tmp/aidlc-qa-dist/aidlc-lite-{tag}.tar.gz` into `/tmp/aidlc-qa-green` with `--harness antigravity claude --verify`, then test `--uninstall`.",
        "   - Brownfield: copy `test-workspace/ai-notebook-v3` (if present) into `/tmp/aidlc-qa-brown`, upgrade from the tarball with `--harness antigravity claude --verify`, verify existing user files and `aidlc/` artifacts survive intact, and confirm app tests stay green (`PYTHONPATH=src python3 -m unittest discover -s tests`).",
        "4. **Behavioral Hook & Regression Checks (in `/tmp` brownfield copy)**",
        "   - Switch hooks to `strict` mode in `.agents/hooks/config.json`. (Fixture caveat: neutralize any existing `[Answer]: Approve Plan` in `construction/code-generation/code-generation-questions.md` to `Pending` first so unapproved-plan checks test the guard accurately.)",
        "   - Test pre-`0.5.0` `poc` intent (no `- **Plan Approval**:` line in `aidlc-state.md`): `pre-tool` Write on app code exits `0` via scope frontmatter fallback; explicit `- **Plan Approval**: on` exits `2`.",
        "   - Test `plan stamp` + tamper detection: unapproved/changed plan blocks (`exit 2`).",
        "   - Test `- **Archived**: true`: `aidlc_cli.py statusline` returns `[AI-DLC] idle | strict`, `session-start` hook returns `{}`, and `pre-tool` plan-approval guard exits `0`.",
        "   - Test running a hook from a nested subfolder (`aidlc/spaces/default/intents/...`): resolves repo root without exit-2 failure.",
        "5. **Methodology & Ergonomics Spot-Check**",
        "   - Review `.agents/skills/aidlc-poc/SKILL.md`, `.agents/workflows/scopes/aidlc-poc.md`, `.agents/skills/aidlc/SKILL.md`, `.agents/workflows/scope-matrix.md`, and `.agents/workflows/knowledge/aidlc-shared/audit-format.md` for contradictions or missing links.",
        "",
        "## Required Report Format",
        "1. **Verdict**: `PASS` | `PASS WITH NOTES` | `FAIL`",
        "2. **Test Matrix Table**: Check | Command / Scenario | Status | Evidence",
        "3. **Findings**: Grouped by `Critical`, `Major`, `Minor`, and `UX / Ergonomics Notes` (with exact file paths & line numbers).",
        "4. **Publish Recommendation**: Explicit `Ready to push main + {}` or `Hold pending fixes`.".format(tag),
    ])
    return "\n".join(lines) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="AI-DLC Lite release parity & handoff helper")
    parser.add_argument("--check", action="store_true", help="Verify version parity, CHANGELOG.md, HANDOFF.md, and git state")
    parser.add_argument("--allow-dirty", action="store_true", help="Treat uncommitted changes as warnings instead of failures")
    parser.add_argument("--test-prompt", action="store_true", help="Print a copy-pasteable independent-agent testing instruction")
    parser.add_argument("--out", help="Write --test-prompt output to a file instead of stdout")
    args = parser.parse_args(argv)

    root = repo_root()
    if not args.check and not args.test_prompt:
        parser.print_help()
        return 2

    rc = 0
    if args.check:
        rc = run_check(root, allow_dirty=args.allow_dirty)

    if args.test_prompt:
        prompt = build_test_prompt(root)
        if args.out:
            Path(args.out).write_text(prompt, encoding="utf-8")
            print(f"Wrote testing prompt to {args.out}")
        else:
            print(prompt)

    return rc


if __name__ == "__main__":
    raise SystemExit(main())
