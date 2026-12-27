#!/usr/bin/env python3
"""
AI-DLC Lite — Safe, Zero-Dependency Repository Installer & Upgrader (Python 3 stdlib).

Installs or upgrades AI-DLC Lite into any target git repository from:
  1. A local clone of aidlc-lite (or an extracted release archive)
  2. A release archive directly via `--from-archive dist/aidlc-lite-vX.Y.Z.tar.gz` (or `.zip`)

Non-destructive guarantees:
  - NEVER overwrites existing `aidlc/spaces/*/memory/*.md`, `intents/`, `knowledge/`, or `codekb/`
  - NEVER clobbers a brownfield repo's custom `AGENTS.md`, `CLAUDE.md`, `.gitignore`, or `.agents/hooks.json`
  - Preserves your chosen hook `mode` and per-hook overrides in `.agents/hooks/config.json` on upgrade

Usage:
  python3 install.py /path/to/target-repo
  python3 install.py /path/to/target-repo --harness antigravity claude --mode advisory --verify
  python3 install.py --from-archive dist/aidlc-lite-v0.7.0.tar.gz /path/to/target-repo
  python3 install.py /path/to/target-repo --dry-run
  python3 install.py /path/to/target-repo --uninstall
"""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

HARNESSES = (
    "antigravity",
    "claude",
    "codex",
    "cursor",
    "copilot",
    "kiro-ide",
    "kiro-cli",
    "opencode",
    "all",
)
VALID_MODES = ("off", "advisory", "strict")

MD_MANAGED_BEGIN = "<!-- >>> aidlc-lite managed (do not edit inside; updated by install.py) >>> -->"
MD_MANAGED_END = "<!-- <<< aidlc-lite managed <<< -->"

AGENTS_POINTER_BLOCK = f"""{MD_MANAGED_BEGIN}
## AI-DLC Lite Workflow

This repository uses **AI-DLC Lite** (pure-Markdown AI-Driven Development Life Cycle, zero Bun).

- **Core rules**: `.agents/rules/aidlc-core.md` and `.agents/rules/aidlc-memory.md`
- **Orchestrator skill**: Invoke `/aidlc <task>` (or read `.agents/skills/aidlc/SKILL.md`)
- **Workspace state & layered memory**: `aidlc/spaces/<space>/memory/` and `aidlc/spaces/<space>/intents/`
- **Optional hooks & team CLI**: `python3 .agents/hooks/enable.py --status` and `python3 .agents/hooks/aidlc_cli.py --help`
{MD_MANAGED_END}"""

CLAUDE_POINTER_BLOCK = f"""{MD_MANAGED_BEGIN}
@AGENTS.md
{MD_MANAGED_END}"""

SKIP_COPY_NAMES = {"__pycache__", ".DS_Store", ".pytest_cache", ".mypy_cache", ".ruff_cache"}


def utc_now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_version(source_root: Path) -> str:
    cfg_path = source_root / ".agents" / "hooks" / "config.json"
    if cfg_path.is_file():
        try:
            ver = json.loads(cfg_path.read_text(encoding="utf-8")).get("version")
            if isinstance(ver, str) and ver.strip():
                return ver.strip()
        except (OSError, ValueError) as exc:
            print(f"[aidlc-lite] warning: could not read version from {cfg_path}: {exc}", file=sys.stderr)
    return "0.7.0"


def _is_safe_member_path(base: Path, member_name: str) -> bool:
    dest = (base / member_name).resolve()
    try:
        dest.relative_to(base.resolve())
        return True
    except ValueError:
        return False


def extract_archive(archive_path: Path, tmp_dir: Path) -> Path:
    """Safely extract `.tar.gz`/`.tgz` or `.zip` archive and return payload root."""
    if not archive_path.is_file():
        raise FileNotFoundError(f"Archive not found: {archive_path}")

    lower = archive_path.name.lower()
    if lower.endswith((".tar.gz", ".tgz", ".tar")):
        with tarfile.open(archive_path, "r:*") as tf:
            for member in tf.getmembers():
                if not _is_safe_member_path(tmp_dir, member.name):
                    raise ValueError(f"Unsafe path in tar archive: {member.name}")
            try:
                tf.extractall(tmp_dir, filter="data")
            except TypeError:
                tf.extractall(tmp_dir)
    elif lower.endswith(".zip"):
        with zipfile.ZipFile(archive_path, "r") as zf:
            for name in zf.namelist():
                if not _is_safe_member_path(tmp_dir, name):
                    raise ValueError(f"Unsafe path in zip archive: {name}")
            zf.extractall(tmp_dir)
    else:
        raise ValueError(f"Unsupported archive format: {archive_path.name} (expected .tar.gz or .zip)")

    # Detect single top-level directory (e.g., aidlc-lite-v0.4.0/)
    entries = [p for p in tmp_dir.iterdir() if not p.name.startswith(".")]
    if len(entries) == 1 and entries[0].is_dir() and (entries[0] / ".agents").is_dir():
        return entries[0]
    if (tmp_dir / ".agents").is_dir():
        return tmp_dir
    raise ValueError(f"Archive {archive_path.name} does not contain an `.agents/` directory.")


def _copy_tree_filtered(
    src: Path,
    dst: Path,
    *,
    dry_run: bool,
    target_root: Optional[Path] = None,
    recorded_files: Optional[List[str]] = None,
) -> int:
    """Copy directory tree skipping `__pycache__`, `.pyc`, and `.DS_Store`. Returns file count."""
    count = 0
    for root_str, dirs, files in os.walk(src):
        dirs[:] = [d for d in sorted(dirs) if d not in SKIP_COPY_NAMES]
        rel_dir = Path(root_str).relative_to(src)
        for fname in sorted(files):
            if fname in SKIP_COPY_NAMES or fname.endswith((".pyc", ".pyo")):
                continue
            s_file = Path(root_str) / fname
            d_file = dst / rel_dir / fname
            if not dry_run:
                d_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(s_file, d_file)
            if recorded_files is not None and target_root is not None:
                try:
                    recorded_files.append(d_file.relative_to(target_root).as_posix())
                except ValueError:
                    pass
            count += 1
    return count


def _merge_hooks_json(src_path: Path, dst_path: Path, *, dry_run: bool) -> str:
    src_data = json.loads(src_path.read_text(encoding="utf-8"))
    if not dst_path.is_file():
        if not dry_run:
            dst_path.parent.mkdir(parents=True, exist_ok=True)
            dst_path.write_text(json.dumps(src_data, indent=2) + "\n", encoding="utf-8")
        return "created .agents/hooks.json"

    try:
        existing = json.loads(dst_path.read_text(encoding="utf-8"))
        if not isinstance(existing, dict):
            existing = {}
    except Exception:
        existing = {}

    merged = dict(existing)
    if "aidlc-lite" in src_data:
        entry = dict(src_data["aidlc-lite"])
        if isinstance(existing.get("aidlc-lite"), dict) and existing["aidlc-lite"].get("enabled") is False:
            entry["enabled"] = False
        merged["aidlc-lite"] = entry
    if not dry_run:
        dst_path.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")
    return "merged aidlc-lite entry into .agents/hooks.json (preserved user entries)"


def _merge_config_json(src_path: Path, dst_path: Path, *, dry_run: bool) -> str:
    src_cfg = json.loads(src_path.read_text(encoding="utf-8"))
    if not dst_path.is_file():
        if not dry_run:
            dst_path.parent.mkdir(parents=True, exist_ok=True)
            dst_path.write_text(json.dumps(src_cfg, indent=2) + "\n", encoding="utf-8")
        return "created .agents/hooks/config.json"

    try:
        existing = json.loads(dst_path.read_text(encoding="utf-8"))
        if not isinstance(existing, dict):
            existing = {}
    except Exception:
        existing = {}

    merged = dict(src_cfg)
    if existing.get("mode") in VALID_MODES:
        merged["mode"] = existing["mode"]
    if "audit_sharding" in existing:
        merged["audit_sharding"] = bool(existing["audit_sharding"])
    if isinstance(existing.get("hooks"), dict):
        hooks = dict(src_cfg.get("hooks", {}))
        hooks.update({str(k): bool(v) for k, v in existing["hooks"].items()})
        merged["hooks"] = hooks

    if not dry_run:
        dst_path.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")
    return f"upgraded .agents/hooks/config.json (preserved mode={merged['mode']})"


def _upsert_managed_md_block(existing: str, block: str) -> str:
    begin = existing.find(MD_MANAGED_BEGIN)
    end = existing.find(MD_MANAGED_END)
    if begin != -1 and end != -1 and end > begin:
        return f"{existing[:begin]}{block}{existing[end + len(MD_MANAGED_END):]}"
    prefix = existing if existing.endswith("\n") else f"{existing}\n"
    sep = "\n" if prefix.endswith("\n\n") else "\n\n"
    return f"{prefix.rstrip()}{sep}{block}\n"


def _strip_managed_md_block(existing: str) -> Tuple[str, bool]:
    begin = existing.find(MD_MANAGED_BEGIN)
    end = existing.find(MD_MANAGED_END)
    if begin == -1 or end == -1 or end <= begin:
        return existing, False
    before = existing[:begin].rstrip()
    after = existing[end + len(MD_MANAGED_END) :].lstrip("\n")
    if before and after:
        return f"{before}\n\n{after}", True
    if before:
        return f"{before}\n", True
    return after, True


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _read_install_stamp(target_root: Path) -> Dict[str, Any]:
    stamp_path = target_root / ".agents" / ".aidlc-lite-version"
    if not stamp_path.is_file():
        return {}
    try:
        data = json.loads(stamp_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _install_agents_md(src_root: Path, target_root: Path, *, force: bool, dry_run: bool) -> str:
    src = src_root / "AGENTS.md"
    dst = target_root / "AGENTS.md"
    if not src.is_file():
        return "skipped AGENTS.md (not in source)"
    src_text = src.read_text(encoding="utf-8")

    existed = dst.is_file()
    if not existed or force:
        if not dry_run:
            dst.write_text(src_text, encoding="utf-8")
        return "overwrote AGENTS.md (--force)" if existed else "wrote AGENTS.md"

    cur = dst.read_text(encoding="utf-8")
    recorded_sha = str(_read_install_stamp(target_root).get("shipped_agents_sha256") or "")
    cur_sha = _sha256_text(cur)
    if cur == src_text or (recorded_sha and cur_sha == recorded_sha):
        if not dry_run:
            dst.write_text(src_text, encoding="utf-8")
        return "updated AI-DLC Lite AGENTS.md"
    if cur.lstrip().startswith("# AI-DLC Lite (") and not recorded_sha:
        # Legacy pre-0.6.0 install without recorded hash: replace only if standard ending is untouched
        if cur.rstrip().endswith("offer to resume from the last checkpoint."):
            if not dry_run:
                dst.write_text(src_text, encoding="utf-8")
            return "updated AI-DLC Lite AGENTS.md"

    updated = _upsert_managed_md_block(cur, AGENTS_POINTER_BLOCK)
    if updated == cur:
        return "AGENTS.md managed block already up to date"
    if not dry_run:
        dst.write_text(updated, encoding="utf-8")
    if cur.lstrip().startswith("# AI-DLC Lite ("):
        return (
            "preserved modified AGENTS.md and appended managed AI-DLC block "
            "(review/merge older AI-DLC text above the block)"
        )
    return "updated managed AI-DLC block in existing AGENTS.md (user content preserved)"


def _install_claude_md(src_root: Path, target_root: Path, *, force: bool, dry_run: bool) -> str:
    src = src_root / "CLAUDE.md"
    dst = target_root / "CLAUDE.md"
    src_text = src.read_text(encoding="utf-8") if src.is_file() else "@AGENTS.md\n"

    existed = dst.is_file()
    if not existed or force:
        if not dry_run:
            dst.write_text(src_text, encoding="utf-8")
        return "overwrote CLAUDE.md (--force)" if existed else "wrote CLAUDE.md"

    cur = dst.read_text(encoding="utf-8")
    if "@AGENTS.md" in cur and MD_MANAGED_BEGIN not in cur:
        return "kept existing CLAUDE.md (already imports @AGENTS.md)"

    updated = _upsert_managed_md_block(cur, CLAUDE_POINTER_BLOCK)
    if updated == cur:
        return "CLAUDE.md managed block already up to date"
    if not dry_run:
        dst.write_text(updated, encoding="utf-8")
    return "updated managed AI-DLC block in existing CLAUDE.md (user content preserved)"


def _install_aidlc_templates(src_root: Path, target_root: Path, *, dry_run: bool) -> Tuple[int, int]:
    """Copy `aidlc/spaces/default/memory/` template files ONLY if missing. Returns (copied, preserved)."""
    src_mem = src_root / "aidlc" / "spaces" / "default" / "memory"
    dst_mem = target_root / "aidlc" / "spaces" / "default" / "memory"
    copied = 0
    preserved = 0
    if not src_mem.is_dir():
        return 0, 0

    for root_str, dirs, files in os.walk(src_mem):
        dirs[:] = [d for d in sorted(dirs) if d not in SKIP_COPY_NAMES]
        rel = Path(root_str).relative_to(src_mem)
        for fname in sorted(files):
            if fname in SKIP_COPY_NAMES:
                continue
            s_file = Path(root_str) / fname
            d_file = dst_mem / rel / fname
            if d_file.exists():
                preserved += 1
                continue
            if not dry_run:
                d_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(s_file, d_file)
            copied += 1
    return copied, preserved


def install_into_repo(
    src_root: Path,
    target_root: Path,
    *,
    harnesses: List[str],
    mode: Optional[str],
    force: bool,
    dry_run: bool,
    verify: bool,
    source_label: str,
) -> int:
    src_agents = src_root / ".agents"
    if not src_agents.is_dir():
        print(f"Error: source `{src_root}` does not contain `.agents/`.", file=sys.stderr)
        return 1

    target_root = target_root.expanduser().resolve()
    if src_root.resolve() == target_root:
        print("Error: target repository cannot be the same directory as the AI-DLC Lite source.", file=sys.stderr)
        return 1

    version = read_version(src_root)
    prefix = "[dry-run] " if dry_run else ""
    print(f"{prefix}Installing AI-DLC Lite v{version} into: {target_root}")

    if not dry_run:
        target_root.mkdir(parents=True, exist_ok=True)

    # 1. Copy .agents/{rules,skills,workflows,hooks}
    total_copied = 0
    managed_files: List[str] = []
    for sub in ("rules", "skills", "workflows"):
        s_dir = src_agents / sub
        if s_dir.is_dir():
            total_copied += _copy_tree_filtered(
                s_dir,
                target_root / ".agents" / sub,
                dry_run=dry_run,
                target_root=target_root,
                recorded_files=managed_files,
            )

    # Copy .agents/hooks/* while preserving user's config.json
    src_hooks = src_agents / "hooks"
    dst_hooks = target_root / ".agents" / "hooks"
    if src_hooks.is_dir():
        for root_str, dirs, files in os.walk(src_hooks):
            dirs[:] = [d for d in sorted(dirs) if d not in SKIP_COPY_NAMES]
            rel_dir = Path(root_str).relative_to(src_hooks)
            for fname in sorted(files):
                if fname in SKIP_COPY_NAMES or fname.endswith((".pyc", ".pyo")):
                    continue
                if rel_dir == Path(".") and fname == "config.json":
                    continue  # merged separately to preserve user's mode
                s_file = Path(root_str) / fname
                d_file = dst_hooks / rel_dir / fname
                if not dry_run:
                    d_file.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(s_file, d_file)
                managed_files.append(d_file.relative_to(target_root).as_posix())
                total_copied += 1

    print(f"  - {prefix}synced .agents/ payload ({total_copied} files)")

    if (src_hooks / "config.json").is_file():
        print(f"  - {prefix}{_merge_config_json(src_hooks / 'config.json', dst_hooks / 'config.json', dry_run=dry_run)}")
        managed_files.append(".agents/hooks/config.json")

    if (src_agents / "hooks.json").is_file():
        print(f"  - {prefix}{_merge_hooks_json(src_agents / 'hooks.json', target_root / '.agents' / 'hooks.json', dry_run=dry_run)}")

    # 2. Seed aidlc/spaces/default/memory/ ONLY where missing
    mem_copied, mem_preserved = _install_aidlc_templates(src_root, target_root, dry_run=dry_run)
    print(f"  - {prefix}aidlc/ layered memory templates: {mem_copied} created, {mem_preserved} existing preserved")

    # 3. Safe AGENTS.md and CLAUDE.md
    print(f"  - {prefix}{_install_agents_md(src_root, target_root, force=force, dry_run=dry_run)}")
    print(f"  - {prefix}{_install_claude_md(src_root, target_root, force=force, dry_run=dry_run)}")

    # 4. Write install stamp (including shipped AGENTS.md hash & managed file list for safe uninstall)
    if not dry_run:
        stamp_path = target_root / ".agents" / ".aidlc-lite-version"
        shipped_agents = src_root / "AGENTS.md"
        stamp_data: Dict[str, Any] = {
            "version": version,
            "installed_at": utc_now_iso(),
            "source": source_label,
            "managed_files": sorted(set(managed_files)),
        }
        if shipped_agents.is_file():
            stamp_data["shipped_agents_sha256"] = _sha256_text(shipped_agents.read_text(encoding="utf-8"))
        stamp_path.write_text(json.dumps(stamp_data, indent=2) + "\n", encoding="utf-8")

    # 5. Sync managed .gitignore block + optional harness activation / mode via target's enable.py
    enabler = target_root / ".agents" / "hooks" / "enable.py"
    if dry_run:
        def _file_has_marker(p: Path, marker: str = "aidlc_hook.py") -> bool:
            try:
                return p.is_file() and marker in p.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                return False

        existing_harnesses: List[str] = []
        if _file_has_marker(target_root / ".agents" / "hooks.json", "aidlc-lite"):
            existing_harnesses.append("antigravity")
        if _file_has_marker(target_root / ".claude" / "settings.json"):
            existing_harnesses.append("claude")
        if _file_has_marker(target_root / ".codex" / "hooks.json"):
            existing_harnesses.append("codex")
        if _file_has_marker(target_root / ".cursor" / "hooks.json"):
            existing_harnesses.append("cursor")
        if (target_root / ".github" / "hooks" / "aidlc.json").is_file():
            existing_harnesses.append("copilot")
        if any((target_root / ".kiro" / "hooks").glob("aidlc-lite-*.json")):
            existing_harnesses.append("kiro-ide")
        if (target_root / ".kiro" / "hooks" / "aidlc-lite.kiro.hook").is_file():
            existing_harnesses.append("kiro-cli")
        if (target_root / ".opencode" / "plugin" / "aidlc-lite.ts").is_file():
            existing_harnesses.append("opencode")
        print("  - [dry-run] would run `python3 .agents/hooks/enable.py --sync-gitignore --refresh`")
        if existing_harnesses:
            print(f"  - [dry-run] would refresh existing harness configs: {', '.join(existing_harnesses)}")
        if harnesses or mode:
            print(f"  - [dry-run] would configure harnesses={harnesses or ['(existing)']} mode={mode or '(unchanged)'}")
        if "claude" in existing_harnesses or {"claude", "all"} & set(harnesses):
            print("  - [dry-run] would link .agents/skills into .claude/skills")
        if verify:
            print("  - [dry-run] would run post-install verification (--status, --check-hook-paths, statusline, workspace doctor)")
        return 0

    cmd = [sys.executable, str(enabler), "--sync-gitignore", "--refresh"]
    if mode:
        cmd.extend(["--mode", mode])
    if harnesses:
        cmd.extend(harnesses)
    res = subprocess.run(cmd, cwd=str(target_root), capture_output=True, text=True, check=False)
    if res.returncode != 0:
        print(f"Warning: enable.py returned {res.returncode}: {res.stderr.strip()}", file=sys.stderr)
        return res.returncode
    for line in res.stdout.strip().splitlines():
        print(f"  - {line}")

    # 6. Optional post-install verification
    if verify:
        print("\nRunning post-install verification...")
        cli = target_root / ".agents" / "hooks" / "aidlc_cli.py"
        for vcmd in (
            [sys.executable, str(enabler), "--status"],
            [sys.executable, str(enabler), "--check-hook-paths"],
            [sys.executable, str(cli), "statusline"],
            [sys.executable, str(cli), "workspace", "doctor"],
        ):
            vres = subprocess.run(vcmd, cwd=str(target_root), capture_output=True, text=True, check=False)
            if vres.returncode != 0:
                print(f"Verification failed for {' '.join(vcmd)}: {vres.stderr.strip()}", file=sys.stderr)
                return vres.returncode
            for line in vres.stdout.strip().splitlines():
                print(f"  {line}")

    print(f"\nDone! AI-DLC Lite v{version} is ready in {target_root}.")
    print("Next step: open the repo in your AI coding agent and run `/aidlc --doctor`.")
    if not (target_root / ".claude" / "skills" / "aidlc" / "SKILL.md").is_file():
        print(
            "Claude Code users: `/aidlc` slash commands require `python3 .agents/hooks/enable.py claude` "
            "(or re-run install.py with `--harness claude`)."
        )
    return 0


def uninstall_from_repo(target_root: Path, *, dry_run: bool) -> int:
    target_root = target_root.expanduser().resolve()
    prefix = "[dry-run] " if dry_run else ""
    verb_remove = "would remove" if dry_run else "removed"
    verb_clean = "would clean" if dry_run else "cleaned"
    verb_prune = "would prune" if dry_run else "pruned"
    print(f"{prefix}Uninstalling AI-DLC Lite from: {target_root}")

    # Capture install stamp (shipped AGENTS.md hash + managed file list) before deleting .agents/.aidlc-lite-version
    stamp = _read_install_stamp(target_root)
    recorded_agents_sha = str(stamp.get("shipped_agents_sha256") or "")
    recorded_managed = stamp.get("managed_files") if isinstance(stamp.get("managed_files"), list) else []
    source_root = Path(__file__).resolve().parent
    source_agents_path = source_root / "AGENTS.md"
    source_agents_sha = (
        _sha256_text(source_agents_path.read_text(encoding="utf-8")) if source_agents_path.is_file() else ""
    )
    if not recorded_managed:
        source_agents_dir = source_root / ".agents"
        target_agents_dir = target_root / ".agents"
        same_agents_dir = False
        if source_agents_dir.is_dir() and target_agents_dir.exists():
            try:
                same_agents_dir = source_agents_dir.samefile(target_agents_dir)
            except OSError:
                same_agents_dir = source_agents_dir.resolve() == target_agents_dir.resolve()
        if source_agents_dir.is_dir() and not same_agents_dir:
            recorded_managed = [
                f".agents/{p.relative_to(source_agents_dir).as_posix()}"
                for p in sorted(source_agents_dir.rglob("*"))
                if p.is_file()
                and "__pycache__" not in p.parts
                and not p.name.endswith(".pyc")
                and p.relative_to(source_agents_dir).as_posix() != "hooks.json"
            ]

    enabler = target_root / ".agents" / "hooks" / "enable.py"
    if enabler.is_file():
        if dry_run:
            print("  - [dry-run] would run `enable.py all --uninstall`")
        else:
            res = subprocess.run(
                [sys.executable, str(enabler), "all", "--uninstall"],
                cwd=str(target_root),
                capture_output=True,
                text=True,
                check=False,
            )
            if res.returncode != 0:
                print(f"  - warning: enable.py uninstall returned {res.returncode}: {res.stderr.strip()}")
                print("  - warning: some hook registrations may remain; check your harness config files")
            else:
                print("  - removed AI-DLC Lite hook registrations from all harnesses")
            for line in res.stdout.splitlines():
                if line.startswith("kept "):
                    print(f"  - {line}")

    # Remove AI-DLC managed paths under .agents/ (preserving user-added files when managed_files is recorded)
    removed_count = 0
    agents_root = (target_root / ".agents").resolve()
    if recorded_managed:
        for rel_item in list(recorded_managed) + [".agents/.aidlc-lite-version"]:
            if not isinstance(rel_item, str) or not rel_item.startswith(".agents/"):
                continue
            cand = (target_root / rel_item).resolve()
            try:
                cand.relative_to(agents_root)
            except ValueError:
                continue
            if cand.is_file() or cand.is_symlink():
                if not dry_run:
                    cand.unlink()
                removed_count += 1
        # Clean Python bytecode caches inside .agents/hooks/
        hooks_dir = target_root / ".agents" / "hooks"
        if hooks_dir.is_dir():
            for pyc_dir in sorted(hooks_dir.rglob("__pycache__"), reverse=True):
                if pyc_dir.is_dir():
                    if not dry_run:
                        shutil.rmtree(pyc_dir)
    else:
        remove_paths = [
            target_root / ".agents" / "rules" / "aidlc-core.md",
            target_root / ".agents" / "rules" / "aidlc-memory.md",
            target_root / ".agents" / "hooks",
            target_root / ".agents" / "workflows",
            target_root / ".agents" / ".aidlc-lite-version",
        ]
        skills_dir = target_root / ".agents" / "skills"
        if skills_dir.is_dir():
            for child in sorted(skills_dir.iterdir()):
                if child.name == "aidlc" or child.name.startswith("aidlc-"):
                    remove_paths.append(child)
        for p in remove_paths:
            if p.exists():
                if not dry_run:
                    if p.is_dir():
                        shutil.rmtree(p)
                    else:
                        p.unlink()
                removed_count += 1
    print(f"  - {prefix}{verb_remove} {removed_count} AI-DLC Lite path(s) under .agents/")

    # Strip aidlc-lite key from .agents/hooks.json (delete file only if empty)
    hj = target_root / ".agents" / "hooks.json"
    if hj.is_file():
        try:
            data = json.loads(hj.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "aidlc-lite" in data:
                data.pop("aidlc-lite", None)
                if not dry_run:
                    if data:
                        hj.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
                    else:
                        hj.unlink()
                print(f"  - {prefix}{verb_clean} aidlc-lite entry from .agents/hooks.json")
        except Exception as exc:
            print(f"  - {prefix}warning: skipped .agents/hooks.json cleanup ({exc})")

    # Clean managed blocks (brownfield) or UNMODIFIED shipped AI-DLC files (greenfield) for AGENTS.md and CLAUDE.md
    removed_agents = False
    for md_name in ("AGENTS.md", "CLAUDE.md"):
        md_path = target_root / md_name
        if not md_path.is_file():
            continue
        cur = md_path.read_text(encoding="utf-8")
        cleaned, changed = _strip_managed_md_block(cur)
        if changed:
            if not dry_run:
                if cleaned.strip():
                    md_path.write_text(cleaned, encoding="utf-8")
                else:
                    md_path.unlink()
            print(f"  - {prefix}{verb_remove} managed AI-DLC block from {md_name} (user content preserved)")
        elif md_name == "AGENTS.md":
            cur_sha = _sha256_text(cur)
            if (recorded_agents_sha and cur_sha == recorded_agents_sha) or (
                source_agents_sha and cur_sha == source_agents_sha
            ):
                if not dry_run:
                    md_path.unlink()
                removed_agents = True
                print(f"  - {prefix}{verb_remove} unmodified shipped AGENTS.md")
            elif cur.lstrip().startswith("# AI-DLC Lite ("):
                print(f"  - {prefix}kept modified AGENTS.md (user edits detected)")
        elif md_name == "CLAUDE.md":
            if cur.strip() == "@AGENTS.md":
                if not dry_run:
                    md_path.unlink()
                print(f"  - {prefix}{verb_remove} shipped CLAUDE.md")
            elif removed_agents and "@AGENTS.md" in cur:
                print(f"  - {prefix}note: kept custom CLAUDE.md (still references @AGENTS.md)")

    # Prune empty installer-created directories bottom-up (never removes non-empty user dirs or aidlc/)
    pruned_dirs: List[str] = []
    agents_dir = target_root / ".agents"
    if agents_dir.is_dir():
        for sub_dir in sorted(agents_dir.rglob("*"), key=lambda p: len(p.parts), reverse=True):
            if sub_dir.is_dir() and not any(sub_dir.iterdir()):
                if not dry_run:
                    try:
                        sub_dir.rmdir()
                    except OSError:
                        continue
                pruned_dirs.append(sub_dir.relative_to(target_root).as_posix())
    for rel_dir in (
        ".agents",
        ".claude",
        ".cursor",
        ".codex",
        ".github/hooks",
        ".kiro/hooks",
        ".kiro/agents",
        ".kiro",
        ".opencode/plugins",
        ".opencode",
    ):
        d = target_root / rel_dir
        if d.is_dir() and not any(d.iterdir()):
            if not dry_run:
                try:
                    d.rmdir()
                except OSError:
                    continue
            pruned_dirs.append(rel_dir)
    if pruned_dirs:
        print(f"  - {prefix}{verb_prune} {len(pruned_dirs)} empty directory(ies)")

    # Clean managed block from .gitignore
    gi_path = target_root / ".gitignore"
    if gi_path.is_file():
        gi_text = gi_path.read_text(encoding="utf-8")
        gi_begin = "# >>> aidlc-lite managed"
        gi_end = "# <<< aidlc-lite managed <<<"
        b_idx = gi_text.find(gi_begin)
        e_idx = gi_text.find(gi_end)
        if b_idx != -1 and e_idx != -1 and e_idx > b_idx:
            before = gi_text[:b_idx].rstrip()
            after = gi_text[e_idx + len(gi_end) :].lstrip("\n")
            new_gi = f"{before}\n\n{after}" if (before and after) else (f"{before}\n" if before else after)
            if not dry_run:
                gi_path.write_text(new_gi, encoding="utf-8")
            print(f"  - {prefix}{verb_remove} managed AI-DLC block from .gitignore (user lines preserved)")

    print("Note: `aidlc/` (your team memory, knowledge, and intent artifacts) was intentionally preserved.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="install.py",
        description="Install or upgrade AI-DLC Lite safely into a target git repository.",
    )
    parser.add_argument(
        "target",
        nargs="?",
        default=".",
        help="Path to the target repository (default: current directory `.`)",
    )
    parser.add_argument(
        "--from-archive",
        help="Install directly from a release archive (.tar.gz or .zip)",
    )
    parser.add_argument(
        "--harness",
        nargs="+",
        choices=HARNESSES,
        default=[],
        help="Enable AI-DLC Lite hooks for one or more harnesses (antigravity is enabled by default)",
    )
    parser.add_argument(
        "--mode",
        choices=VALID_MODES,
        help="Set hook mode in target's .agents/hooks/config.json (default: preserve existing or advisory)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing AGENTS.md and CLAUDE.md (still preserves aidlc/ memory & artifacts)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview actions without modifying any files",
    )
    parser.add_argument(
        "--uninstall",
        action="store_true",
        help="Remove AI-DLC Lite managed files and blocks from target repo (preserves aidlc/)",
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Run post-install health checks (enable.py --status, statusline, workspace doctor)",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    target_root = Path(args.target)

    if args.uninstall:
        return uninstall_from_repo(target_root, dry_run=args.dry_run)

    if args.from_archive:
        archive = Path(args.from_archive).expanduser().resolve()
        tmp_dir = Path(tempfile.mkdtemp(prefix="aidlc-install-"))
        try:
            src_root = extract_archive(archive, tmp_dir)
            return install_into_repo(
                src_root,
                target_root,
                harnesses=args.harness,
                mode=args.mode,
                force=args.force,
                dry_run=args.dry_run,
                verify=args.verify,
                source_label=f"archive:{archive.name}",
            )
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    src_root = Path(__file__).resolve().parent
    return install_into_repo(
        src_root,
        target_root,
        harnesses=args.harness,
        mode=args.mode,
        force=args.force,
        dry_run=args.dry_run,
        verify=args.verify,
        source_label=f"local:{src_root}",
    )


if __name__ == "__main__":
    sys.exit(main())
