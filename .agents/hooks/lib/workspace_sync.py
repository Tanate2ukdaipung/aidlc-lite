"""
AI-DLC Lite v0.4.0 — Multi-Repo Workspace Sync & Doctor (#3).

Reads optional `aidlc/repos.json`:
{
  "repos": [
    { "name": "api", "url": "https://github.com/org/api.git", "branch": "main" },
    { "name": "web", "url": "https://github.com/org/web.git", "branch": "main" }
  ]
}

Completely inert on single-repo workspaces (when `aidlc/repos.json` does not exist).
Never overwrites or deletes existing sibling repository directories.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

EXPECTED_CODEKB_FILES = (
    "architecture.md",
    "code-structure.md",
    "api-documentation.md",
    "component-inventory.md",
    "technology-stack.md",
    "dependencies.md",
    "code-quality-assessment.md",
    "business-overview.md",
    "integration-points.md",
)


def _import_enable():
    hooks_dir = str(Path(__file__).resolve().parents[1])
    if hooks_dir not in sys.path:
        sys.path.insert(0, hooks_dir)
    import enable  # type: ignore

    return enable


def load_repos_manifest(root: Path) -> Tuple[Optional[List[Dict[str, str]]], Optional[str]]:
    """Return `(repos, None)` if valid, `(None, None)` if absent, `(None, err)` if invalid."""
    manifest_path = root / "aidlc" / "repos.json"
    if not manifest_path.is_file():
        return None, None

    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return None, f"Invalid JSON in aidlc/repos.json: {exc}"

    raw_repos = data.get("repos") if isinstance(data, dict) else None
    if not isinstance(raw_repos, list):
        return None, "aidlc/repos.json must contain a top-level `repos` array."

    repos: List[Dict[str, str]] = []
    seen: set[str] = set()
    for idx, entry in enumerate(raw_repos):
        if not isinstance(entry, dict):
            return None, f"aidlc/repos.json entry #{idx} must be an object."
        name = str(entry.get("name", "")).strip().strip("/")
        url = str(entry.get("url", "")).strip()
        branch = str(entry.get("branch", "")).strip()
        if not name or "/" in name or "\\" in name or name in {".", ".."}:
            return None, f"Invalid repository name at entry #{idx}: {name!r}"
        if not url:
            return None, f"Missing `url` for repository `{name}`."
        if name in seen:
            return None, f"Duplicate repository name `{name}` in aidlc/repos.json."
        seen.add(name)
        repos.append({"name": name, "url": url, "branch": branch})

    return repos, None


def _run_git(args: List[str], cwd: Path, timeout: int = 120) -> Tuple[int, str]:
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
        return -1, f"git {args[0]} timed out after {timeout}s"
    except FileNotFoundError:
        return -2, "git binary not found on PATH"


def _write_code_workspace(root: Path, repos: List[Dict[str, str]]) -> Path:
    ws_path = root / f"{root.name}.code-workspace"
    existing: Dict[str, Any] = {}
    if ws_path.is_file():
        try:
            parsed = json.loads(ws_path.read_text(encoding="utf-8"))
            if isinstance(parsed, dict):
                existing = parsed
        except Exception:
            existing = {}

    folders = [{"path": "."}] + [{"path": r["name"]} for r in repos]
    existing["folders"] = folders
    ws_path.write_text(json.dumps(existing, indent=2) + "\n", encoding="utf-8")
    return ws_path


def sync_workspace(root: Path) -> Dict[str, Any]:
    """Clone missing sibling repos, sync managed `.gitignore`, and write `.code-workspace`."""
    repos, err = load_repos_manifest(root)
    if err:
        return {"ok": False, "mode": "multi-repo", "error": err, "actions": []}
    if repos is None:
        return {
            "ok": True,
            "mode": "single-repo",
            "message": "No aidlc/repos.json found — single-repo workspace (nothing to sync).",
            "actions": [],
        }

    actions: List[Dict[str, str]] = []
    ok = True

    for repo in repos:
        name = repo["name"]
        url = repo["url"]
        branch = repo["branch"]
        target = root / name

        if target.exists():
            actions.append({"repo": name, "status": "exists", "detail": f"kept existing {name}/"})
            continue

        cmd = ["clone"]
        if branch:
            cmd.extend(["--branch", branch])
        cmd.extend([url, str(target)])
        rc, out = _run_git(cmd, root)
        if rc != 0 and branch:
            # Fallback if default branch name differs on remote
            rc, out = _run_git(["clone", url, str(target)], root)
        if rc == 0:
            actions.append({"repo": name, "status": "cloned", "detail": f"cloned into {name}/"})
        else:
            ok = False
            actions.append({"repo": name, "status": "error", "detail": out[:300]})

    enable = _import_enable()
    gi_msg = enable.sync_gitignore(root)
    ws_path = _write_code_workspace(root, repos)

    return {
        "ok": ok,
        "mode": "multi-repo",
        "actions": actions,
        "gitignore": gi_msg,
        "code_workspace": ws_path.name,
    }


def add_repo(root: Path, name: str, *, url: str = "", branch: str = "", reason: str = "") -> Dict[str, Any]:
    """Add one sibling repo to `aidlc/repos.json` and sync it into the workspace.

    `url` must come from the person (never from search results or documents). When a
    folder named `name` already exists beside the project, its `origin` remote is used.
    Re-adding a listed repo only re-runs the sync.
    """
    name = name.strip().strip("/")
    if not name or "/" in name or "\\" in name or name in {".", ".."}:
        return {"ok": False, "error": f"Invalid repository name: {name!r}"}
    repos, err = load_repos_manifest(root)
    if err:
        return {"ok": False, "error": err}
    repos = repos or []
    listed = next((r for r in repos if r["name"] == name), None)
    added = False
    if listed is None:
        address = url.strip()
        if not address and (root / name).is_dir():
            rc, out = _run_git(["-C", str(root / name), "remote", "get-url", "origin"], root)
            address = out.strip() if rc == 0 else ""
        if not address:
            return {
                "ok": False,
                "error": f"`{name}` is not in aidlc/repos.json and no address is known. "
                "Ask the person for its clone address, then run again with --url.",
            }
        repos.append({"name": name, "url": address, "branch": branch.strip()})
        manifest = root / "aidlc" / "repos.json"
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text(json.dumps({"repos": repos}, indent=2) + "\n", encoding="utf-8")
        added = True
    result = sync_workspace(root)
    result["added"] = added
    result["repo"] = name
    result["reason"] = reason.strip()
    result["undo"] = (
        f"Remove the `{name}` entry from aidlc/repos.json and run `aidlc_cli.py workspace sync`; "
        f"the {name}/ folder is left in place."
    )
    return result


def workspace_doctor(root: Path, *, space: str = "default") -> Dict[str, Any]:
    """Inspect multi-repo checkout health, `.gitignore` sync, and per-repo CodeKB status."""
    enable = _import_enable()
    gi_status = enable.gitignore_status(root)
    warnings = enable.claude_skills_issues(root)
    repos, err = load_repos_manifest(root)

    if err:
        return {
            "ok": False,
            "mode": "multi-repo",
            "error": err,
            "gitignore": gi_status,
            "warnings": warnings,
            "repos": [],
        }

    if repos is None:
        return {
            "ok": gi_status == "UP TO DATE",
            "mode": "single-repo",
            "gitignore": gi_status,
            "warnings": warnings,
            "repos": [],
            "message": "Single-repo workspace (no aidlc/repos.json).",
        }

    repo_reports: List[Dict[str, Any]] = []
    all_ok = gi_status == "UP TO DATE"
    ws_path = root / f"{root.name}.code-workspace"
    if not ws_path.is_file():
        all_ok = False

    for repo in repos:
        name = repo["name"]
        target = root / name
        codekb_dir = root / "aidlc" / "spaces" / space / "codekb" / name
        codekb_count = (
            sum(1 for f in EXPECTED_CODEKB_FILES if (codekb_dir / f).is_file())
            if codekb_dir.is_dir()
            else 0
        )

        if not target.is_dir():
            all_ok = False
            repo_reports.append(
                {
                    "name": name,
                    "present": False,
                    "git_repo": False,
                    "dirty": False,
                    "branch": None,
                    "codekb_files": codekb_count,
                    "issue": "missing checkout (run `aidlc_cli.py workspace sync`)",
                }
            )
            continue

        rc_st, out_st = _run_git(["status", "--porcelain"], target, timeout=15)
        is_git = rc_st == 0
        dirty = bool(out_st.strip()) if is_git else False
        rc_br, out_br = _run_git(["rev-parse", "--abbrev-ref", "HEAD"], target, timeout=15) if is_git else (-1, "")
        branch = out_br.strip() if rc_br == 0 else None

        issue = None
        if not is_git:
            all_ok = False
            issue = "directory exists but is not a git repository"
        elif dirty:
            issue = "uncommitted changes in working tree"

        repo_reports.append(
            {
                "name": name,
                "present": True,
                "git_repo": is_git,
                "dirty": dirty,
                "branch": branch,
                "codekb_files": codekb_count,
                "issue": issue,
            }
        )

    return {
        "ok": all_ok,
        "mode": "multi-repo",
        "gitignore": gi_status,
        "warnings": warnings,
        "code_workspace": ws_path.name if ws_path.is_file() else f"MISSING ({ws_path.name})",
        "repos": repo_reports,
    }


def format_doctor_report(report: Dict[str, Any]) -> str:
    lines = [
        f"Workspace mode   : {report.get('mode')}",
        f"Managed .gitignore: {report.get('gitignore')}",
        *[f"WARN             : {w}" for w in report.get("warnings", [])],
    ]
    if report.get("error"):
        lines.append(f"Error            : {report['error']}")
        return "\n".join(lines)
    if report.get("mode") == "single-repo":
        lines.append(report.get("message", ""))
        return "\n".join(lines)

    lines.append(f"Code workspace   : {report.get('code_workspace')}")
    lines.append("")
    lines.append("| Repo | Present | Branch | Dirty | CodeKB | Notes |")
    lines.append("|---|---|---|---|---|---|")
    for r in report.get("repos", []):
        present = "yes" if r["present"] else "NO"
        branch = r["branch"] or "-"
        dirty = "dirty" if r["dirty"] else "clean"
        codekb = f"{r['codekb_files']}/9"
        notes = r["issue"] or "ok"
        lines.append(f"| `{r['name']}` | {present} | `{branch}` | {dirty} | {codekb} | {notes} |")
    return "\n".join(lines)
