#!/usr/bin/env python3
"""
AI-DLC Lite v0.4.0 — Safe Cross-Harness Hook Activator.

Installs, merges, configures, checks, or uninstalls AI-DLC Lite hooks for any
combination of the 8 supported industry harnesses without clobbering existing
user hooks or touching home-directory settings (~/.kiro, ~/.zshenv).

Usage:
  python3 .agents/hooks/enable.py --status
  python3 .agents/hooks/enable.py --mode advisory|strict|off
  python3 .agents/hooks/enable.py --sync-gitignore
  python3 .agents/hooks/enable.py antigravity
  python3 .agents/hooks/enable.py claude cursor kiro-ide
  python3 .agents/hooks/enable.py all --mode strict
  python3 .agents/hooks/enable.py claude --uninstall
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List

HARNESSES = (
    "antigravity",
    "claude",
    "codex",
    "cursor",
    "copilot",
    "kiro-ide",
    "kiro-cli",
    "opencode",
)
VALID_MODES = ("off", "advisory", "strict")
MARKER_SUBSTR = "aidlc_hook.py"

GITIGNORE_BEGIN = (
    "# >>> aidlc-lite managed (do not edit inside; sync via `python3 .agents/hooks/enable.py --sync-gitignore`) >>>"
)
GITIGNORE_END = "# <<< aidlc-lite managed <<<"
MANAGED_GITIGNORE_LINES = (
    "# Per-user session cursors & machine-local scratch (ignored to prevent teammate merge conflicts)",
    "aidlc/active-space",
    "aidlc/spaces/*/intents/active-intent",
    "aidlc/spaces/*/intents/*/.aidlc-*",
    "aidlc/.aidlc-clone-id",
    "aidlc/.aidlc-unit-scope.json",
    "aidlc/.aidlc-usage.jsonl",
    "aidlc/.aidlc-usage-offsets.json",
    "aidlc/spaces/*/knowledge/documentkb/.journal/",
    "aidlc/diagnostics/",
)
DEFAULT_GITIGNORE_TOP = """# ============================================================================
# 1. Common Defaults (OS, editors, logs, secrets, Python, Node)
# ============================================================================
logs
*.log
.env
.env.local
.env.*.local
*.local
__pycache__/
*.py[cod]
.venv/
node_modules/
dist/
build/
.DS_Store
.vscode/*
!.vscode/extensions.json
.idea/
"""
DEFAULT_GITIGNORE_BOTTOM = """
# ============================================================================
# 2. Project / User-Specific Ignores (never overwritten by aidlc-lite)
# ============================================================================
# Add repo-specific build outputs, datasets, or local scratch paths below.
# For private machine-local ignores, use `.git/info/exclude` or `~/.config/git/ignore`.
"""


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def adapters_dir(root: Path) -> Path:
    return root / ".agents" / "hooks" / "adapters"


def read_json(path: Path) -> Dict[str, Any]:
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def entry_has_marker(entry: Any) -> bool:
    return MARKER_SUBSTR in json.dumps(entry)


def merge_event_hook_map(existing: Dict[str, Any], incoming: Dict[str, Any]) -> Dict[str, Any]:
    """Merge {"hooks": {event: [entries...]}} without duplicating AI-DLC entries."""
    out = dict(existing)
    if "version" in incoming and "version" not in out:
        out["version"] = incoming["version"]
    existing_hooks = dict(out.get("hooks", {})) if isinstance(out.get("hooks"), dict) else {}
    for event, entries in incoming.get("hooks", {}).items():
        cur_list = existing_hooks.get(event, [])
        if not isinstance(cur_list, list):
            cur_list = []
        filtered = [e for e in cur_list if not entry_has_marker(e)]
        filtered.extend(entries)
        existing_hooks[event] = filtered
    out["hooks"] = existing_hooks
    return out


def remove_event_hook_map(existing: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(existing)
    hooks = out.get("hooks")
    if not isinstance(hooks, dict):
        return out
    cleaned_hooks: Dict[str, Any] = {}
    for event, entries in hooks.items():
        if isinstance(entries, list):
            kept = [e for e in entries if not entry_has_marker(e)]
            if kept:
                cleaned_hooks[event] = kept
        else:
            cleaned_hooks[event] = entries
    if cleaned_hooks:
        out["hooks"] = cleaned_hooks
    else:
        out.pop("hooks", None)
    return out


def install_harness(root: Path, harness: str) -> str:
    src = adapters_dir(root) / harness
    if harness == "antigravity":
        dst = root / ".agents" / "hooks.json"
        existing = read_json(dst)
        incoming = read_json(src / "hooks.json")
        existing["aidlc-lite"] = incoming["aidlc-lite"]
        write_json(dst, existing)
        return f"enabled antigravity -> {dst.relative_to(root)}"

    if harness == "claude":
        dst = root / ".claude" / "settings.json"
        merged = merge_event_hook_map(read_json(dst), read_json(src / "settings.json"))
        write_json(dst, merged)
        return f"enabled claude -> {dst.relative_to(root)}"

    if harness == "codex":
        dst = root / ".codex" / "hooks.json"
        merged = merge_event_hook_map(read_json(dst), read_json(src / "hooks.json"))
        write_json(dst, merged)
        return f"enabled codex -> {dst.relative_to(root)}"

    if harness == "cursor":
        dst = root / ".cursor" / "hooks.json"
        merged = merge_event_hook_map(read_json(dst), read_json(src / "hooks.json"))
        write_json(dst, merged)
        return f"enabled cursor -> {dst.relative_to(root)}"

    if harness == "copilot":
        dst = root / ".github" / "hooks" / "aidlc.json"
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src / "aidlc.json", dst)
        return f"enabled copilot -> {dst.relative_to(root)}"

    if harness == "kiro-ide":
        dst_dir = root / ".kiro" / "hooks"
        dst_dir.mkdir(parents=True, exist_ok=True)
        copied = []
        for f in sorted(src.glob("aidlc-lite-*.json")):
            shutil.copy2(f, dst_dir / f.name)
            copied.append(f.name)
        return f"enabled kiro-ide -> .kiro/hooks/ ({len(copied)} files)"

    if harness == "kiro-cli":
        dst = root / ".kiro" / "hooks" / "aidlc-lite.kiro.hook"
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src / "aidlc-lite.kiro.hook", dst)
        return f"enabled kiro-cli -> {dst.relative_to(root)}"

    if harness == "opencode":
        dst = root / ".opencode" / "plugin" / "aidlc-lite.ts"
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src / "aidlc-lite.ts", dst)
        return f"enabled opencode -> {dst.relative_to(root)}"

    raise ValueError(f"Unknown harness: {harness}")


def uninstall_harness(root: Path, harness: str) -> str:
    if harness == "antigravity":
        dst = root / ".agents" / "hooks.json"
        if dst.is_file():
            data = read_json(dst)
            data.pop("aidlc-lite", None)
            if data:
                write_json(dst, data)
            else:
                dst.unlink()
        return "uninstalled antigravity (.agents/hooks.json)"

    if harness in ("claude", "codex", "cursor"):
        rel_map = {
            "claude": Path(".claude/settings.json"),
            "codex": Path(".codex/hooks.json"),
            "cursor": Path(".cursor/hooks.json"),
        }
        dst = root / rel_map[harness]
        if dst.is_file():
            cleaned = remove_event_hook_map(read_json(dst))
            if cleaned and cleaned != {"version": 1}:
                write_json(dst, cleaned)
            else:
                dst.unlink()
        return f"uninstalled {harness} ({rel_map[harness].as_posix()})"

    if harness == "copilot":
        dst = root / ".github" / "hooks" / "aidlc.json"
        if dst.is_file():
            dst.unlink()
        return "uninstalled copilot (.github/hooks/aidlc.json)"

    if harness == "kiro-ide":
        removed = 0
        for f in (root / ".kiro" / "hooks").glob("aidlc-lite-*.json"):
            f.unlink()
            removed += 1
        return f"uninstalled kiro-ide ({removed} files removed)"

    if harness == "kiro-cli":
        dst = root / ".kiro" / "hooks" / "aidlc-lite.kiro.hook"
        if dst.is_file():
            dst.unlink()
        return "uninstalled kiro-cli (.kiro/hooks/aidlc-lite.kiro.hook)"

    if harness == "opencode":
        dst = root / ".opencode" / "plugin" / "aidlc-lite.ts"
        if dst.is_file():
            dst.unlink()
        return "uninstalled opencode (.opencode/plugin/aidlc-lite.ts)"

    raise ValueError(f"Unknown harness: {harness}")


def set_mode(root: Path, mode: str) -> None:
    cfg_path = root / ".agents" / "hooks" / "config.json"
    cfg = read_json(cfg_path)
    cfg["mode"] = mode
    write_json(cfg_path, cfg)


def _managed_repo_gitignore_lines(root: Path | None) -> List[str]:
    if root is None:
        return []
    repos_path = root / "aidlc" / "repos.json"
    if not repos_path.is_file():
        return []
    try:
        data = json.loads(repos_path.read_text(encoding="utf-8"))
    except Exception:
        return []
    repos = data.get("repos") if isinstance(data, dict) else None
    if not isinstance(repos, list):
        return []
    names: List[str] = []
    for entry in repos:
        if isinstance(entry, dict):
            name = str(entry.get("name", "")).strip().strip("/")
            if name and "/" not in name and name not in {".", ".."} and name not in names:
                names.append(name)
    if not names:
        return []
    return ["# Multi-repo sibling checkouts (from aidlc/repos.json)", *[f"/{n}/" for n in names]]


def render_managed_gitignore_block(root: Path | None = None) -> str:
    extra = _managed_repo_gitignore_lines(root)
    return "\n".join([GITIGNORE_BEGIN, *MANAGED_GITIGNORE_LINES, *extra, GITIGNORE_END])


def render_gitignore(existing: str, root: Path | None = None) -> str:
    """Idempotently inject or update only the managed AI-DLC Lite .gitignore block."""
    block = render_managed_gitignore_block(root)
    if not existing:
        return f"{DEFAULT_GITIGNORE_TOP}\n{block}\n{DEFAULT_GITIGNORE_BOTTOM}"

    begin = existing.find(GITIGNORE_BEGIN)
    end = existing.find(GITIGNORE_END)
    if begin != -1 and end != -1 and end > begin:
        return f"{existing[:begin]}{block}{existing[end + len(GITIGNORE_END):]}"

    prefix = existing if existing.endswith("\n") else f"{existing}\n"
    return f"{prefix}\n{block}\n"


def sync_gitignore(root: Path) -> str:
    gi_path = root / ".gitignore"
    existed = gi_path.is_file()
    before = gi_path.read_text(encoding="utf-8") if existed else ""
    after = render_gitignore(before, root=root)
    if existed and after == before:
        return ".gitignore managed block already up to date"
    gi_path.write_text(after, encoding="utf-8")
    if not existed:
        return "created .gitignore (defaults + aidlc-lite managed block + user section)"
    if GITIGNORE_BEGIN in before and GITIGNORE_END in before:
        return "updated aidlc-lite managed block in .gitignore (user lines preserved)"
    return "appended aidlc-lite managed block to existing .gitignore (user lines preserved)"


def gitignore_status(root: Path) -> str:
    gi_path = root / ".gitignore"
    if not gi_path.is_file():
        return "MISSING (.gitignore not found)"
    text = gi_path.read_text(encoding="utf-8")
    begin = text.find(GITIGNORE_BEGIN)
    end = text.find(GITIGNORE_END)
    if begin == -1 or end == -1 or end <= begin:
        return "MISSING managed block (run --sync-gitignore)"
    current_block = text[begin : end + len(GITIGNORE_END)]
    if current_block == render_managed_gitignore_block(root):
        return "UP TO DATE"
    return "STALE (run --sync-gitignore)"


def check_status(root: Path) -> Dict[str, Any]:
    cfg = read_json(root / ".agents" / "hooks" / "config.json")
    checks = {
        "antigravity": "aidlc-lite" in read_json(root / ".agents" / "hooks.json"),
        "claude": entry_has_marker(read_json(root / ".claude" / "settings.json")),
        "codex": entry_has_marker(read_json(root / ".codex" / "hooks.json")),
        "cursor": entry_has_marker(read_json(root / ".cursor" / "hooks.json")),
        "copilot": (root / ".github" / "hooks" / "aidlc.json").is_file(),
        "kiro-ide": any((root / ".kiro" / "hooks").glob("aidlc-lite-*.json")),
        "kiro-cli": (root / ".kiro" / "hooks" / "aidlc-lite.kiro.hook").is_file(),
        "opencode": (root / ".opencode" / "plugin" / "aidlc-lite.ts").is_file(),
    }
    return {
        "mode": cfg.get("mode", "advisory"),
        "hooks": cfg.get("hooks", {}),
        "harnesses": checks,
        "gitignore": gitignore_status(root),
    }


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AI-DLC Lite cross-harness hook activator")
    parser.add_argument(
        "targets",
        nargs="*",
        help=f"Harnesses to enable/uninstall: {', '.join(HARNESSES)}, or 'all'",
    )
    parser.add_argument("--mode", choices=VALID_MODES, help="Set hook mode in .agents/hooks/config.json")
    parser.add_argument("--sync-gitignore", action="store_true", help="Safely create or update only the aidlc-lite managed block in .gitignore")
    parser.add_argument("--uninstall", action="store_true", help="Remove AI-DLC Lite hooks for target harnesses")
    parser.add_argument("--status", action="store_true", help="Show active hook mode, .gitignore state, and installed harnesses")
    args = parser.parse_args(argv)

    root = repo_root()

    if args.mode:
        set_mode(root, args.mode)
        print(f"Set AI-DLC Lite hook mode to: {args.mode}")

    if args.sync_gitignore:
        print(sync_gitignore(root))

    if args.targets:
        resolved: List[str] = []
        for t in args.targets:
            if t == "all":
                resolved.extend(HARNESSES)
            elif t in HARNESSES:
                resolved.append(t)
            else:
                parser.error(f"Unknown harness '{t}'. Choose from: {', '.join(HARNESSES)}, all")
        # Deduplicate while preserving order
        seen = set()
        for h in resolved:
            if h in seen:
                continue
            seen.add(h)
            msg = uninstall_harness(root, h) if args.uninstall else install_harness(root, h)
            print(msg)

    if args.status or (not args.mode and not args.targets and not args.sync_gitignore):
        st = check_status(root)
        print(f"AI-DLC Lite Hook Mode: {st['mode']}")
        print(f"Managed .gitignore   : {st['gitignore']}")
        for h, active in st["harnesses"].items():
            mark = "ENABLED" if active else "not enabled"
            print(f"  - {h:12s}: {mark}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
