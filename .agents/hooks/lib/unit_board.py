"""
AI-DLC Lite v0.4.0 — Multi-Team Unit Claims, Team Board & Worktree Helper (#5).

Tracks parallel Construction Unit ownership in `<record>/units-claims.json`
and supports optional per-unit git worktrees stamped with gitignored
`aidlc/.aidlc-unit-scope.json` so teammates don't collide across units.

Completely inert on solo workflows where `units-claims.json` and
`.aidlc-unit-scope.json` are absent.
"""

from __future__ import annotations

import datetime as _dt
import json
import re
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

UNIT_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
RESERVED_CONSTRUCTION_DIRS = {"build-and-test", "ci-pipeline", "plans", "code"}
SCOPE_STAMP_REL = Path("aidlc") / ".aidlc-unit-scope.json"
CONSTRUCTION_UNIT_PATH_RE = re.compile(
    r"(?:^|/)aidlc/spaces/[^/]+/intents/[^/]+/construction/([^/]+)/"
)

BOARD_STAGE_CHECKS: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("Func Design", ("functional-design", "business-logic-model.md", "domain-entities.md")),
    ("NFR Req", ("nfr-requirements", "nfr-requirements.md")),
    ("NFR Design", ("nfr-design", "nfr-design-patterns.md")),
    ("Infra", ("infrastructure-design", "infrastructure-design.md")),
    ("Code Gen", ("code-generation", "code-generation-plan.md", "code-summary.md")),
)


def utc_now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _run_git(args: List[str], cwd: Path, timeout: int = 60) -> Tuple[int, str]:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        out = (proc.stdout + "\n" + proc.stderr).strip()
        return proc.returncode, out
    except subprocess.TimeoutExpired:
        return -1, f"git {args[0]} timed out"
    except FileNotFoundError:
        return -2, "git binary not found on PATH"


def _claims_path(record_dir: Path) -> Path:
    return record_dir / "units-claims.json"


def load_claims(record_dir: Path) -> Dict[str, Any]:
    path = _claims_path(record_dir)
    if not path.is_file():
        return {"version": "1", "units": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("units"), dict):
            return data
    except Exception:
        pass
    return {"version": "1", "units": {}}


def save_claims(record_dir: Path, data: Dict[str, Any]) -> Path:
    path = _claims_path(record_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return path


def _validate_unit_name(unit: str) -> str:
    cleaned = unit.strip()
    if not UNIT_NAME_RE.match(cleaned) or cleaned in RESERVED_CONSTRUCTION_DIRS:
        raise ValueError(
            f"Invalid unit name `{unit}`: use 1-64 alphanumeric/._- chars and not a reserved stage folder."
        )
    return cleaned


def _stage_marker(unit_dir: Path, indicators: Tuple[str, ...]) -> str:
    if not unit_dir.is_dir():
        return "-"
    for name in indicators:
        target = unit_dir / name
        if target.is_file() or (target.is_dir() and any(target.iterdir())):
            return "done"
    return "-"


def board(root: Path, record_dir: Path) -> str:
    """Render a derived Unit x Stage Markdown board from claims + construction/ artifacts."""
    claims_data = load_claims(record_dir)
    claims: Dict[str, Dict[str, Any]] = claims_data.get("units", {})

    discovered: set[str] = set(claims.keys())
    construction_dir = record_dir / "construction"
    if construction_dir.is_dir():
        for child in construction_dir.iterdir():
            if child.is_dir() and not child.name.startswith(".") and child.name not in RESERVED_CONSTRUCTION_DIRS:
                discovered.add(child.name)

    if not discovered:
        return "No Construction units found yet (claim a unit or create artifacts under `construction/<unit>/`)."

    stage_headers = [label for label, _ in BOARD_STAGE_CHECKS]
    lines = [
        "| Unit | Owner | Status | Branch | " + " | ".join(stage_headers) + " |",
        "|---|---|---|---|" + "|".join(["---"] * len(stage_headers)) + "|",
    ]
    for unit in sorted(discovered):
        entry = claims.get(unit, {})
        owner = entry.get("owner") or "-"
        status = entry.get("status") or "unclaimed"
        branch = f"`{entry['branch']}`" if entry.get("branch") else "-"
        unit_dir = construction_dir / unit
        stage_cells = [_stage_marker(unit_dir, ind) for _, ind in BOARD_STAGE_CHECKS]
        lines.append(
            f"| `{unit}` | {owner} | {status} | {branch} | " + " | ".join(stage_cells) + " |"
        )
    return "\n".join(lines)


def claim(
    root: Path,
    record_dir: Path,
    unit: str,
    owner: str,
    *,
    worktree: bool = False,
    base: str = "main",
    force: bool = False,
    worktree_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Claim a Construction unit, optionally creating an isolated git worktree + scope stamp."""
    unit_name = _validate_unit_name(unit)
    owner_clean = owner.strip()
    if not owner_clean:
        raise ValueError("Owner name is required (`--owner <name>`).")

    data = load_claims(record_dir)
    existing = data["units"].get(unit_name)
    if (
        existing
        and existing.get("status") == "claimed"
        and existing.get("owner") != owner_clean
        and not force
    ):
        raise ValueError(
            f"Unit `{unit_name}` is already claimed by `{existing.get('owner')}`. "
            "Coordinate with them or pass `--force` to take over."
        )

    # Scope the branch and worktree by intent so two intents with a Unit of the same
    # name never share (or fight over) one branch.
    intent_slug = record_dir.name
    branch = f"aidlc/{intent_slug}/{unit_name}"
    wt_rel: Optional[str] = None

    if worktree:
        target = worktree_dir.resolve() if worktree_dir else (root.resolve().parent / f"{root.resolve().name}-{intent_slug}-{unit_name}")
        if not target.exists():
            # Create new branch from base; fallback if branch already exists
            rc, out = _run_git(["worktree", "add", "-b", branch, str(target), base], root)
            if rc != 0:
                rc2, out2 = _run_git(["worktree", "add", str(target), branch], root)
                if rc2 != 0:
                    raise RuntimeError(f"Failed to create git worktree: {out or out2}")
        stamp_path = target / SCOPE_STAMP_REL
        stamp_path.parent.mkdir(parents=True, exist_ok=True)
        stamp_path.write_text(
            json.dumps(
                {
                    "unit": unit_name,
                    "owner": owner_clean,
                    "branch": branch,
                    "stamped_at": utc_now_iso(),
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        wt_rel = str(target)

    entry = {
        "owner": owner_clean,
        "branch": branch,
        "worktree_path": wt_rel,
        "status": "claimed",
        "updated_at": utc_now_iso(),
    }
    data["units"][unit_name] = entry
    save_claims(record_dir, data)
    return {"unit": unit_name, **entry}


def release(
    root: Path,
    record_dir: Path,
    unit: str,
    *,
    remove_worktree: bool = False,
) -> Dict[str, Any]:
    """Release a unit claim (and optionally remove its git worktree)."""
    unit_name = _validate_unit_name(unit)
    data = load_claims(record_dir)
    entry = data["units"].get(unit_name)
    if not entry:
        raise ValueError(f"Unit `{unit_name}` is not registered in units-claims.json.")

    wt_removed = False
    wt_path = entry.get("worktree_path")
    if remove_worktree and wt_path:
        wt = Path(wt_path)
        if wt.exists():
            # Clean our own scope stamp first so git worktree remove only refuses on real user edits
            stamp = wt / SCOPE_STAMP_REL
            if stamp.is_file():
                try:
                    stamp.unlink()
                except Exception:
                    pass
            rc, out = _run_git(["worktree", "remove", str(wt)], root)
            if rc != 0:
                raise RuntimeError(f"Failed to remove worktree `{wt}`: {out}")
            wt_removed = True

    entry["status"] = "released"
    entry["owner"] = None
    if wt_removed:
        entry["worktree_path"] = None
    entry["updated_at"] = utc_now_iso()
    data["units"][unit_name] = entry
    save_claims(record_dir, data)
    return {"unit": unit_name, "worktree_removed": wt_removed, **entry}


def merge_unit(
    root: Path,
    record_dir: Path,
    unit: str,
    *,
    strategy: str = "squash",
    target: str = "main",
) -> Dict[str, Any]:
    """Verify clean worktree & repo, then merge the unit branch into `target`."""
    unit_name = _validate_unit_name(unit)
    data = load_claims(record_dir)
    entry = data["units"].get(unit_name)
    if not entry:
        raise ValueError(f"Unit `{unit_name}` is not registered in units-claims.json.")

    branch = entry.get("branch")
    if not branch:
        raise ValueError(f"Unit `{unit_name}` has no associated git branch.")

    # Verify worktree (if present) is clean
    wt_path = entry.get("worktree_path")
    if wt_path and Path(wt_path).is_dir():
        rc_wt, out_wt = _run_git(["status", "--porcelain"], Path(wt_path))
        if rc_wt != 0:
            raise RuntimeError(f"Unable to inspect worktree `{wt_path}`: {out_wt}")
        if out_wt.strip():
            raise ValueError(
                f"Worktree `{wt_path}` has uncommitted changes. Commit or stash before merging."
            )

    # Verify main repo is clean
    rc_root, out_root = _run_git(["status", "--porcelain"], root)
    if rc_root != 0:
        raise RuntimeError(f"Unable to inspect git status in `{root}`: {out_root}")
    if out_root.strip():
        raise ValueError(
            "Main workspace has uncommitted changes. Commit or stash before merging."
        )

    rc_co, out_co = _run_git(["checkout", target], root)
    if rc_co != 0:
        raise RuntimeError(f"Failed to checkout `{target}`: {out_co}")

    if strategy == "squash":
        rc_m, out_m = _run_git(["merge", "--squash", branch], root)
        if rc_m != 0:
            raise RuntimeError(f"Squash merge of `{branch}` failed: {out_m}")
        rc_c, out_c = _run_git(["commit", "-m", f"Merge AI-DLC unit {unit_name}"], root)
        if rc_c != 0:
            raise RuntimeError(f"Commit after squash merge failed: {out_c}")
    else:
        rc_m, out_m = _run_git(
            ["merge", "--no-ff", branch, "-m", f"Merge AI-DLC unit {unit_name}"], root
        )
        if rc_m != 0:
            raise RuntimeError(f"Merge of `{branch}` failed: {out_m}")

    entry["status"] = "merged"
    entry["updated_at"] = utc_now_iso()
    data["units"][unit_name] = entry
    save_claims(record_dir, data)
    return {"unit": unit_name, "merged_into": target, "strategy": strategy, **entry}


def check_unit_scope(root: Path, file_path: Optional[str]) -> Optional[str]:
    """
    Hook helper: if this checkout carries `aidlc/.aidlc-unit-scope.json`, warn/block
    writes targeting a DIFFERENT unit's `construction/<other-unit>/` subtree.
    """
    if not file_path:
        return None
    stamp_path = root / SCOPE_STAMP_REL
    if not stamp_path.is_file():
        return None

    try:
        stamp = json.loads(stamp_path.read_text(encoding="utf-8"))
        stamped_unit = str(stamp.get("unit", "")).strip()
    except Exception:
        return None
    if not stamped_unit:
        return None

    p = Path(file_path)
    try:
        rel = p.resolve().relative_to(root.resolve()).as_posix() if p.is_absolute() else p.as_posix().lstrip("./")
    except Exception:
        rel = file_path.replace("\\", "/")

    m = CONSTRUCTION_UNIT_PATH_RE.search(rel)
    if not m:
        return None

    target_unit = m.group(1)
    if target_unit in RESERVED_CONSTRUCTION_DIRS or target_unit == stamped_unit:
        return None

    return (
        f"Unit scope guard: this worktree is scoped to unit `{stamped_unit}`, "
        f"but the edit targets `{target_unit}` (`{rel}`). "
        "Switch worktrees or remove `aidlc/.aidlc-unit-scope.json` if intentional."
    )
