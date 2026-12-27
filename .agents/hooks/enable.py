#!/usr/bin/env python3
"""
AI-DLC Lite v0.7.0 — Safe Cross-Harness Hook Activator.

Installs, merges, configures, checks, or uninstalls AI-DLC Lite hooks for any
combination of the 8 supported industry harnesses without clobbering existing
user hooks or touching home-directory settings (~/.kiro, ~/.zshenv).

Usage:
  python3 .agents/hooks/enable.py --status
  python3 .agents/hooks/enable.py --mode advisory|strict|off
  python3 .agents/hooks/enable.py --sync-gitignore
  python3 .agents/hooks/enable.py --refresh
  python3 .agents/hooks/enable.py --check-hook-paths
  python3 .agents/hooks/enable.py antigravity
  python3 .agents/hooks/enable.py claude cursor kiro-ide
  python3 .agents/hooks/enable.py all --mode strict
  python3 .agents/hooks/enable.py claude --uninstall
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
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
COPY_MARKER = ".aidlc-lite-copy"  # records what we copied, so only untouched copies are replaced/removed
OS_NOISE = ("__pycache__", ".DS_Store", "Thumbs.db", "desktop.ini")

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


def build_shell_hook_command(
    harness: str,
    event: str,
    *,
    env_var: str | None = None,
    json_fallback: str | None = None,
    allow_exit_2: bool = True,
) -> str:
    """Build the canonical cwd-safe, boundary-guarded, fail-open POSIX sh hook command."""
    walk = (
        'd="$(pwd -P 2>/dev/null || printf "%s" "${PWD:-.}")"; '
        'h="${HOME:-}"; hp=""; [ -n "$h" ] && hp="$(cd "$h" 2>/dev/null && pwd -P || printf "%s" "$h")"; '
        'case "$d" in /|/tmp|/var/tmp|/private/tmp|/private/var/tmp|"$h"|"$hp") r="" ;; '
        '*) while [ ! -f "$d/.agents/hooks/aidlc_hook.py" ]; do '
        'p="$(dirname "$d")"; '
        'case "$p" in "$d"|/|/tmp|/var/tmp|/private/tmp|/private/var/tmp|"$h"|"$hp") break ;; esac; '
        'd="$p"; done; r="$d" ;; esac'
    )
    if env_var:
        resolve = f'if [ -n "${{{env_var}:-}}" ]; then r="${env_var}"; else {walk}; fi'
    else:
        resolve = walk

    rc2 = '[ "$rc" -eq 2 ] && exit 2; ' if allow_exit_2 else ""
    exec_loop = (
        'f="$r/.agents/hooks/aidlc_hook.py"; '
        'if [ -n "$r" ] && [ -f "$f" ]; then '
        'for py in python3 python; do '
        'command -v "$py" >/dev/null 2>&1 || continue; '
        '"$py" "$f" "$@"; rc=$?; '
        f'[ "$rc" -eq 0 ] && exit 0; {rc2}'
        '[ "$rc" -eq 9009 ] || [ "$rc" -eq 127 ] || [ "$rc" -eq 126 ] || break; '
        'done; fi'
    )
    if json_fallback is not None:
        escaped = json_fallback.replace("\\", "\\\\").replace('"', '\\"')
        tail = f'printf "{escaped}\\n"; exit 0'
    else:
        tail = "exit 0"

    body = f"{resolve}; {exec_loop}; {tail}"
    return f"sh -c '{body}' _ --harness {harness} --event {event}"


def build_powershell_hook_command(harness: str, event: str) -> str:
    """Build the canonical cwd-safe, boundary-guarded, fail-open PowerShell hook command."""
    return (
        "$d=(Get-Location).Path; "
        "$stop=@([IO.Path]::GetTempPath().TrimEnd('\\','/'), ($env:TEMP -replace '[\\\\/]+$',''), ($HOME -replace '[\\\\/]+$','')); "
        "$f=$null; "
        "while($d){ $p=Split-Path $d -Parent; if(-not $p -or $p -eq $d){break}; "
        "$nd=$d.TrimEnd('\\','/'); if($stop -contains $nd){break}; "
        "$c=Join-Path $d '.agents/hooks/aidlc_hook.py'; if(Test-Path $c -PathType Leaf){$f=$c; break}; "
        "$d=$p }; "
        "if($f){ foreach($cmd in @('python3','python')){ "
        "$py=Get-Command $cmd -ErrorAction SilentlyContinue; if(-not $py){continue}; "
        f"& $py.Source $f --harness {harness} --event {event}; "
        "if($LASTEXITCODE -eq 0){exit 0}; if($LASTEXITCODE -eq 2){exit 2}; "
        "if($LASTEXITCODE -ne 9009 -and $LASTEXITCODE -ne 127){break} } }; exit 0"
    )


# Claude Code only discovers skills under .claude/skills, so the claude harness
# links (or copies) .agents/skills there.


def _is_aidlc_skill(name: str) -> bool:
    return name == "aidlc" or name.startswith("aidlc-")


def _aidlc_skills(root: Path) -> List[Path]:
    src = root / ".agents" / "skills"
    if not src.is_dir():
        return []
    return sorted(p for p in src.iterdir() if _is_aidlc_skill(p.name) and (p / "SKILL.md").is_file())


def _link_target(link: Path, src: Path) -> str:
    return os.path.relpath(os.path.realpath(src), os.path.realpath(link.parent))


def _is_our_link(path: Path, src: Path) -> bool:
    """True for a symlink to `src`, or the plain file git checks out for one where symlinks are off."""
    if path.is_symlink():
        return os.path.realpath(path) == os.path.realpath(src)
    if not path.is_file():
        return False
    try:
        text = path.read_text(encoding="utf-8").strip()
    except (OSError, ValueError):
        return False
    return text == _link_target(path, src).replace("\\", "/")


def _inside(root: Path, path: Path) -> bool:
    return Path(os.path.realpath(root)) in Path(os.path.realpath(path)).parents


def _try_symlink(link: Path, src: Path) -> bool:
    try:
        os.symlink(_link_target(link, src), link, target_is_directory=True)
    except (OSError, NotImplementedError):  # e.g. Windows without Developer Mode
        return False
    return True


def _file_digest(path: Path) -> str:
    # CRLF is folded so a Windows checkout of a committed copy doesn't look like an edit.
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def _skill_digests(folder: Path) -> Dict[str, str]:
    found: Dict[str, str] = {}
    for path in folder.rglob("*"):
        rel = path.relative_to(folder)
        if rel.name == COPY_MARKER or set(rel.parts) & set(OS_NOISE):
            continue
        if path.is_symlink():
            found[rel.as_posix()] = "symlink"
        elif path.is_file():
            found[rel.as_posix()] = _file_digest(path)
    return found


def _is_untouched_copy(entry: Path) -> bool:
    """True for our copy of this very skill with nothing added or edited since."""
    try:
        marker = json.loads((entry / COPY_MARKER).read_text(encoding="utf-8"))
        shipped = marker["files"]
        current = _skill_digests(entry)
        return marker["skill"] == entry.name and all(shipped.get(k) == v for k, v in current.items())
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False


def _remove_managed_skill(entry: Path, src: Path) -> bool:
    """Remove `entry` only if AI-DLC Lite created it (our link or our marked copy)."""
    if _is_our_link(entry, src):
        entry.unlink()
        return True
    if not entry.is_symlink() and _is_untouched_copy(entry):
        shutil.rmtree(entry)
        return True
    return False


def _copy_skill(src: Path, entry: Path) -> None:
    """Copy one skill all-or-nothing: an interrupted copy leaves no half-made `entry` behind."""
    staging = Path(tempfile.mkdtemp(prefix=".aidlc-lite-tmp-", dir=entry.parent.parent))
    try:
        built = staging / entry.name
        shutil.copytree(src, built, ignore=shutil.ignore_patterns(*OS_NOISE))
        marker = {"skill": entry.name, "files": _skill_digests(built)}
        (built / COPY_MARKER).write_text(json.dumps(marker, indent=2) + "\n", encoding="utf-8")
        built.rename(entry)
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def _expose_skill(src: Path, entry: Path) -> str:
    """Link (else copy) one skill. Returns `linked`, `copied`, or `kept` for a user's own entry."""
    _remove_managed_skill(entry, src)
    if os.path.lexists(entry):
        return "kept"
    if _try_symlink(entry, src):
        return "linked"
    _copy_skill(src, entry)
    return "copied"


def _expose_each_skill(root: Path, dst: Path) -> str:
    skills = _aidlc_skills(root)
    names = {s.name for s in skills}
    for entry in list(dst.iterdir()):
        if _is_aidlc_skill(entry.name) and entry.name not in names:
            _remove_managed_skill(entry, root / ".agents" / "skills" / entry.name)
    results = {s.name: _expose_skill(s, dst / s.name) for s in skills}
    kept = [name for name, how in results.items() if how == "kept"]
    done = list(results.values())
    msg = f"claude skills -> .claude/skills ({done.count('linked')} linked, {done.count('copied')} copied)"
    if kept:
        msg += f"; left untouched (your own or edited copies): {', '.join(kept)}"
    return msg


def link_claude_skills(root: Path) -> str:
    """Make `.agents/skills` visible to Claude Code as slash commands, keeping user skills intact."""
    src = root / ".agents" / "skills"
    dst = root / ".claude" / "skills"
    if not _aidlc_skills(root):
        return "warning: no AI-DLC skills under .agents/skills; nothing to link"
    if _is_our_link(dst, src):
        if dst.is_symlink():
            return "claude skills already linked (.claude/skills -> ../.agents/skills)"
        dst.unlink()
    if not os.path.lexists(dst):
        dst.parent.mkdir(parents=True, exist_ok=True)
        if _try_symlink(dst, src):
            return "linked .claude/skills -> ../.agents/skills"
        dst.mkdir()
    if dst.is_dir() and dst.samefile(src):
        return "claude skills already shared with .agents/skills"
    if not dst.is_dir() or not _inside(root, dst):
        return "warning: .claude/skills is not a directory inside this repo; left as is (slash commands not added)"
    return _expose_each_skill(root, dst)


def _unlink_skills_dir(src: Path, dst: Path) -> None:
    """Drop the whole-directory link, re-exposing any non-AI-DLC skills it was showing."""
    others = [p for p in src.iterdir() if p.is_dir() and not _is_aidlc_skill(p.name)] if src.is_dir() else []
    dst.unlink()
    if others:
        dst.mkdir()
        for skill in others:
            _expose_skill(skill, dst / skill.name)


def unlink_claude_skills(root: Path) -> str:
    """Remove the links/copies made by `link_claude_skills`; user-owned skills stay."""
    src = root / ".agents" / "skills"
    dst = root / ".claude" / "skills"
    if _is_our_link(dst, src):
        _unlink_skills_dir(src, dst)
        return "removed .claude/skills link"
    if not dst.is_dir() or not _inside(root, dst) or (src.is_dir() and dst.samefile(src)):
        return "no claude skill links to remove"
    ours = [e for e in dst.iterdir() if _is_aidlc_skill(e.name)]
    removed = sum(_remove_managed_skill(e, src / e.name) for e in ours)
    kept = sorted(e.name for e in ours if (e / COPY_MARKER).is_file())
    if removed and not dst.is_symlink() and not any(dst.iterdir()):
        dst.rmdir()
    msg = f"removed {removed} AI-DLC skill(s) from .claude/skills"
    if kept:
        msg += f"\nkept edited or duplicated skill copies in .claude/skills: {', '.join(kept)}"
    return msg


def _same_skill(installed: Path, source: Path) -> bool:
    try:
        return installed.read_bytes() == source.read_bytes()
    except OSError:
        return False


def claude_skills_issues(root: Path) -> List[str]:
    """Warn when the claude harness is enabled but its slash commands are missing or stale."""
    try:
        settings = read_json(root / ".claude" / "settings.json")
    except (OSError, ValueError) as exc:
        return [f".claude/settings.json could not be read, so the skill check was skipped ({exc})"]
    if not entry_has_marker(settings):
        return []
    skills = _aidlc_skills(root)
    dst = root / ".claude" / "skills"
    bad = [s.name for s in skills if not _same_skill(dst / s.name / "SKILL.md", s / "SKILL.md")]
    if not bad:
        return []
    return [
        f"{len(bad)} of {len(skills)} AI-DLC skills missing or different in .claude/skills (e.g. /{bad[0]}); "
        "run `python3 .agents/hooks/enable.py claude` (your own or edited same-named skills are left alone; move them aside to replace them)"
    ]


def install_harness(root: Path, harness: str, *, preserve_disabled: bool = False) -> str:
    src = adapters_dir(root) / harness
    if harness == "antigravity":
        dst = root / ".agents" / "hooks.json"
        existing = read_json(dst)
        incoming = read_json(src / "hooks.json")
        was_disabled = (
            preserve_disabled
            and isinstance(existing.get("aidlc-lite"), dict)
            and existing["aidlc-lite"].get("enabled") is False
        )
        entry = dict(incoming["aidlc-lite"])
        if was_disabled:
            entry["enabled"] = False
        existing["aidlc-lite"] = entry
        write_json(dst, existing)
        return f"enabled antigravity -> {dst.relative_to(root)}"

    if harness == "claude":
        dst = root / ".claude" / "settings.json"
        merged = merge_event_hook_map(read_json(dst), read_json(src / "settings.json"))
        write_json(dst, merged)
        return f"enabled claude -> {dst.relative_to(root)}\n{link_claude_skills(root)}"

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
        msg = f"uninstalled {harness} ({rel_map[harness].as_posix()})"
        return f"{msg}\n{unlink_claude_skills(root)}" if harness == "claude" else msg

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


BARE_RELATIVE_HOOK_RE = re.compile(
    r"""(?:^|["'\s;])(?:python3?\s+)?["']?(?:\./)?(?:\.agents[\\/]+)?hooks[\\/]+aidlc_hook\.py["']?(?:\s|$)"""
)


def _iter_command_strings(obj: Any) -> List[str]:
    found: List[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("command", "bash", "powershell") and isinstance(v, str):
                found.append(v)
            else:
                found.extend(_iter_command_strings(v))
    elif isinstance(obj, list):
        for item in obj:
            found.extend(_iter_command_strings(item))
    return found


def _installed_hook_files(root: Path) -> List[tuple[str, Path]]:
    pairs: List[tuple[str, Path]] = [
        ("antigravity", root / ".agents" / "hooks.json"),
        ("claude", root / ".claude" / "settings.json"),
        ("codex", root / ".codex" / "hooks.json"),
        ("cursor", root / ".cursor" / "hooks.json"),
        ("copilot", root / ".github" / "hooks" / "aidlc.json"),
        ("kiro-cli", root / ".kiro" / "hooks" / "aidlc-lite.kiro.hook"),
        ("opencode", root / ".opencode" / "plugin" / "aidlc-lite.ts"),
    ]
    kiro_dir = root / ".kiro" / "hooks"
    if kiro_dir.is_dir():
        for jf in sorted(kiro_dir.glob("aidlc-lite-*.json")):
            pairs.append(("kiro-ide", jf))
    return pairs


def check_hook_paths(root: Path) -> List[str]:
    """Flag installed harness hook configs with bare relative paths or missing fail-open guards."""
    issues: List[str] = []
    for harness, path in _installed_hook_files(root):
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        if MARKER_SUBSTR not in text:
            continue
        rel = path.relative_to(root).as_posix()
        if path.suffix == ".ts":
            has_rel = ('".agents/hooks/aidlc_hook.py"' in text) or ("'.agents/hooks/aidlc_hook.py'" in text)
            if has_rel or "findHookScript" not in text:
                issues.append(f"{harness} ({rel}): relative `.agents/hooks/aidlc_hook.py` path; re-run `enable.py {harness}`")
            continue

        # Parse JSON command fields where possible so regex handles quoting/escaping accurately
        commands: List[str] = []
        try:
            commands = _iter_command_strings(json.loads(text))
        except Exception:
            commands = [text]

        for cmd in commands:
            if MARKER_SUBSTR not in cmd:
                continue
            if BARE_RELATIVE_HOOK_RE.search(cmd):
                issues.append(f"{harness} ({rel}): bare relative hook path; re-run `enable.py {harness}`")
                break
            if "exit 0" not in cmd:
                issues.append(f"{harness} ({rel}): missing fail-open `exit 0` guard; re-run `enable.py {harness}`")
                break
    return issues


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
    path_issues = check_hook_paths(root)
    return {
        "mode": cfg.get("mode", "advisory"),
        "hooks": cfg.get("hooks", {}),
        "harnesses": checks,
        "gitignore": gitignore_status(root),
        "hook_path_issues": path_issues,
        "claude_skills_issues": claude_skills_issues(root),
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
    parser.add_argument("--refresh", action="store_true", help="Refresh hook configs for all currently enabled harnesses")
    parser.add_argument("--check-hook-paths", action="store_true", help="Verify installed hooks do not use bare relative paths (exits 1 if found)")
    parser.add_argument("--uninstall", action="store_true", help="Remove AI-DLC Lite hooks for target harnesses")
    parser.add_argument("--status", action="store_true", help="Show active hook mode, .gitignore state, and installed harnesses")
    args = parser.parse_args(argv)

    root = repo_root()

    if args.refresh and args.uninstall:
        parser.error("--refresh cannot be combined with --uninstall")

    if args.mode:
        set_mode(root, args.mode)
        print(f"Set AI-DLC Lite hook mode to: {args.mode}")

    if args.sync_gitignore:
        print(sync_gitignore(root))

    explicit_targets: set[str] = set()
    resolved: List[str] = []
    if args.refresh:
        st_cur = check_status(root)
        for h, active in st_cur["harnesses"].items():
            if active:
                resolved.append(h)

    if args.targets:
        for t in args.targets:
            if t == "all":
                resolved.extend(HARNESSES)
                explicit_targets.update(HARNESSES)
            elif t in HARNESSES:
                resolved.append(t)
                explicit_targets.add(t)
            else:
                parser.error(f"Unknown harness '{t}'. Choose from: {', '.join(HARNESSES)}, all")

    if resolved:
        # Deduplicate while preserving order
        seen = set()
        for h in resolved:
            if h in seen:
                continue
            seen.add(h)
            if args.uninstall:
                msg = uninstall_harness(root, h)
            else:
                msg = install_harness(root, h, preserve_disabled=(h not in explicit_targets))
            print(msg)

    if args.check_hook_paths:
        issues = check_hook_paths(root)
        if issues:
            print("Hook path check FAILED (bare relative paths can block tools after `cd`):", file=sys.stderr)
            for item in issues:
                print(f"  - {item}", file=sys.stderr)
            return 1
        print("Hook path check: OK (all installed hooks are cwd-safe & fail-open)")

    if args.status or (not args.mode and not resolved and not args.sync_gitignore and not args.check_hook_paths):
        st = check_status(root)
        print(f"AI-DLC Lite Hook Mode: {st['mode']}")
        print(f"Managed .gitignore   : {st['gitignore']}")
        hp_label = "OK" if not st["hook_path_issues"] else f"WARN ({len(st['hook_path_issues'])} relative path(s) — run --refresh)"
        print(f"Hook Paths           : {hp_label}")
        for item in st["hook_path_issues"]:
            print(f"  ! {item}")
        for item in st["claude_skills_issues"]:
            print(f"Claude Skills        : WARN ({item})")
        for h, active in st["harnesses"].items():
            mark = "ENABLED" if active else "not enabled"
            print(f"  - {h:12s}: {mark}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
