"""
AI-DLC Lite v0.4.0 — Auto-Detected Linter & Type-Check Runner (#2).

Runs ONLY tools that are installed AND configured in the workspace so
unconfigured repositories get zero noise.

- `run_file_checks(root, file_path, timeout=8)`:
    Fast single-file checks designed for `PostToolUse` hooks (hard 8s cap).
- `run_project_checks(root, timeout=30)`:
    Project-wide linters and type-checkers for on-demand `aidlc_cli.py checks`
    before Construction approval gates.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SKIP_DIRS = {
    ".git",
    ".agents",
    "aidlc",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    "dist",
    "build",
    "target",
    "test-workspace",
}

PY_EXTS = {".py"}
JS_TS_EXTS = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}
GO_EXTS = {".go"}


def _truncate_output(text: str, max_lines: int = 12, max_chars: int = 800) -> str:
    cleaned = text.strip()
    if not cleaned:
        return ""
    lines = cleaned.splitlines()
    if len(lines) > max_lines:
        lines = lines[:max_lines] + [f"... ({len(lines) - max_lines} more lines)"]
    out = "\n".join(lines)
    if len(out) > max_chars:
        out = out[:max_chars] + "..."
    return out


def _run_cmd(cmd: List[str], cwd: Path, timeout: float) -> Tuple[int, str]:
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=max(1.0, timeout),
            check=False,
        )
        combined = "\n".join(p for p in (proc.stdout.strip(), proc.stderr.strip()) if p)
        return proc.returncode, _truncate_output(combined)
    except subprocess.TimeoutExpired:
        return -1, f"Timed out after {int(timeout)}s"
    except (FileNotFoundError, OSError) as exc:
        return -2, str(exc)


def _pyproject_contains(root: Path, section: str) -> bool:
    pp = root / "pyproject.toml"
    if not pp.is_file():
        return False
    try:
        return section in pp.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return False


def _has_ruff_config(root: Path) -> bool:
    return (
        (root / "ruff.toml").is_file()
        or (root / ".ruff.toml").is_file()
        or _pyproject_contains(root, "[tool.ruff")
    )


def _has_mypy_config(root: Path) -> bool:
    return (
        (root / "mypy.ini").is_file()
        or (root / ".mypy.ini").is_file()
        or _pyproject_contains(root, "[tool.mypy")
    )


def _has_pyright_config(root: Path) -> bool:
    return (root / "pyrightconfig.json").is_file() or _pyproject_contains(root, "[tool.pyright")


def _has_biome_config(root: Path) -> bool:
    return (root / "biome.json").is_file() or (root / "biome.jsonc").is_file()


def _has_eslint_config(root: Path) -> bool:
    candidates = (
        "eslint.config.js",
        "eslint.config.mjs",
        "eslint.config.cjs",
        "eslint.config.ts",
        ".eslintrc",
        ".eslintrc.js",
        ".eslintrc.cjs",
        ".eslintrc.json",
        ".eslintrc.yml",
        ".eslintrc.yaml",
    )
    return any((root / c).is_file() for c in candidates)


def _find_local_bin(root: Path, name: str) -> Optional[Path]:
    for candidate in (
        root / "node_modules" / ".bin" / name,
        root / "node_modules" / ".bin" / f"{name}.cmd",
    ):
        if candidate.is_file():
            return candidate
    return None


def _rel_display(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except Exception:
        return path.name


def run_file_checks(
    root: Path,
    file_path: Path,
    *,
    timeout: float = 8.0,
) -> List[Dict[str, Any]]:
    """Run fast single-file checks on an edited source file (capped at `timeout`s)."""
    if not file_path.is_file():
        return []

    ext = file_path.suffix.lower()
    rel = _rel_display(root, file_path)
    results: List[Dict[str, Any]] = []
    deadline = time.monotonic() + timeout

    def remaining() -> float:
        return max(0.0, deadline - time.monotonic())

    def record(tool: str, cmd: List[str]) -> None:
        rem = remaining()
        if rem < 0.5:
            return
        rc, out = _run_cmd(cmd, root, rem)
        if rc == 0:
            status = "pass"
        elif rc == -1:
            status = "timeout"
        elif rc == -2:
            status = "skip"
        else:
            status = "fail"
        results.append({"tool": tool, "status": status, "output": out, "file": rel})

    if ext in PY_EXTS:
        record("py_compile", [sys.executable, "-m", "py_compile", str(file_path)])
        if shutil.which("ruff") and _has_ruff_config(root):
            record("ruff", ["ruff", "check", "--no-fix", str(file_path)])

    elif ext in JS_TS_EXTS:
        biome = _find_local_bin(root, "biome")
        eslint = _find_local_bin(root, "eslint")
        if biome and _has_biome_config(root):
            record("biome", [str(biome), "check", str(file_path)])
        elif eslint and _has_eslint_config(root):
            record("eslint", [str(eslint), str(file_path)])

    elif ext in GO_EXTS:
        if (root / "go.mod").is_file() and shutil.which("go"):
            record("go-vet", ["go", "vet", "./..."])

    return results


def _find_python_files(root: Path, max_files: int = 200) -> List[Path]:
    found: List[Path] = []
    for path in root.rglob("*.py"):
        try:
            rel_parts = path.relative_to(root).parts
        except Exception:
            continue
        if any(part in SKIP_DIRS for part in rel_parts):
            continue
        found.append(path)
        if len(found) >= max_files:
            break
    return sorted(found)


def run_project_checks(root: Path, *, timeout: float = 30.0) -> List[Dict[str, Any]]:
    """Run auto-detected project-wide linters & type-checkers on demand."""
    results: List[Dict[str, Any]] = []

    def record(tool: str, cmd: List[str]) -> None:
        rc, out = _run_cmd(cmd, root, timeout)
        if rc == 0:
            status = "pass"
        elif rc == -1:
            status = "timeout"
        elif rc == -2:
            status = "skip"
        else:
            status = "fail"
        results.append({"tool": tool, "status": status, "output": out})

    # Python checks
    py_files = _find_python_files(root)
    if py_files:
        record(
            "py_compile",
            [sys.executable, "-m", "py_compile", *[str(p) for p in py_files]],
        )
    if shutil.which("ruff") and _has_ruff_config(root):
        record("ruff", ["ruff", "check", "--no-fix", "."])
    if shutil.which("mypy") and _has_mypy_config(root):
        record("mypy", ["mypy", "."])
    if shutil.which("pyright") and _has_pyright_config(root):
        record("pyright", ["pyright"])

    # JS / TS checks
    biome = _find_local_bin(root, "biome")
    if biome and _has_biome_config(root):
        record("biome", [str(biome), "check", "."])
    eslint = _find_local_bin(root, "eslint")
    if eslint and _has_eslint_config(root):
        record("eslint", [str(eslint), "."])
    tsc = _find_local_bin(root, "tsc")
    if tsc and (root / "tsconfig.json").is_file():
        record("tsc", [str(tsc), "--noEmit"])

    # Go checks
    if (root / "go.mod").is_file() and shutil.which("go"):
        record("go-vet", ["go", "vet", "./..."])

    # Rust checks
    if (root / "Cargo.toml").is_file() and shutil.which("cargo"):
        record("cargo-check", ["cargo", "check"])

    return results


def format_check_warnings(results: List[Dict[str, Any]]) -> Optional[str]:
    """Return a concise advisory string for any failed checks, or None if all passed."""
    failures = [r for r in results if r.get("status") in {"fail", "timeout"}]
    if not failures:
        return None
    parts: List[str] = []
    for f in failures:
        target = f" ({f['file']})" if f.get("file") else ""
        detail = f": {f['output']}" if f.get("output") else ""
        parts.append(f"{f['tool']}{target}{detail}")
    return "AI-DLC Lite code-checks advisory: " + " | ".join(parts)
