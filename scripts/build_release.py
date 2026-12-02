#!/usr/bin/env python3
"""
AI-DLC Lite — Deterministic Release Bundle Builder (Python 3 stdlib only).

Builds clean, reproducible installation archives into `dist/` (gitignored):
  - dist/aidlc-lite-v<version>.tar.gz
  - dist/aidlc-lite-v<version>.zip
  - dist/SHA256SUMS.txt
  - dist/manifest.json

Collects strictly git-tracked payload files so local scratch, `test-workspace/`,
`__pycache__/`, `.DS_Store`, and machine-local `aidlc/.aidlc-*` files can never
leak into a release bundle.

Usage:
  python3 scripts/build_release.py
  python3 scripts/build_release.py --verify
  python3 scripts/build_release.py --output-dir /tmp/out --version 0.4.0
"""

from __future__ import annotations

import argparse
import datetime as _dt
import gzip
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path
from typing import Dict, List, Tuple

ROOT_INCLUDE_FILES = {
    "AGENTS.md",
    "CLAUDE.md",
    "README.md",
    "INSTALL.md",
    "CHANGELOG.md",
    "LICENSE",
    "NOTICE",
    "install.py",
    "install.sh",
}
INCLUDE_PREFIXES = (
    ".agents/",
    "aidlc/spaces/default/memory/",
)
FORBIDDEN_SEGMENTS = {
    "__pycache__",
    ".DS_Store",
    "test-workspace",
    ".git",
    "dist",
    "node_modules",
}


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def read_version(root: Path) -> str:
    cfg = root / ".agents" / "hooks" / "config.json"
    if cfg.is_file():
        try:
            ver = json.loads(cfg.read_text(encoding="utf-8")).get("version")
            if isinstance(ver, str) and ver.strip():
                return ver.strip()
        except Exception:
            pass
    return "0.4.0"


def git_metadata(root: Path) -> Tuple[str, int]:
    """Return `(short_sha, commit_unix_timestamp)` for reproducible builds."""
    sha = "unknown"
    mtime = 1700000000
    try:
        r_sha = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(root),
            capture_output=True,
            text=True,
            check=False,
        )
        if r_sha.returncode == 0 and r_sha.stdout.strip():
            sha = r_sha.stdout.strip()
        r_ts = subprocess.run(
            ["git", "log", "-1", "--format=%ct"],
            cwd=str(root),
            capture_output=True,
            text=True,
            check=False,
        )
        if r_ts.returncode == 0 and r_ts.stdout.strip().isdigit():
            mtime = int(r_ts.stdout.strip())
    except Exception:
        pass
    return sha, mtime


def _is_payload_path(rel_posix: str) -> bool:
    parts = rel_posix.split("/")
    if any(seg in FORBIDDEN_SEGMENTS for seg in parts):
        return False
    if any(seg.startswith(".aidlc-") for seg in parts):
        return False
    if rel_posix.endswith((".pyc", ".pyo")):
        return False
    if rel_posix in ROOT_INCLUDE_FILES:
        return True
    return any(rel_posix.startswith(prefix) for prefix in INCLUDE_PREFIXES)


def collect_payload_files(root: Path) -> List[str]:
    """Collect sorted repo-relative POSIX paths for the release bundle."""
    res = subprocess.run(
        ["git", "ls-files"],
        cwd=str(root),
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode == 0 and res.stdout.strip():
        candidates = [line.strip() for line in res.stdout.splitlines() if line.strip()]
        # Always include root release files if present on disk (e.g., before initial commit)
        for rf in ROOT_INCLUDE_FILES:
            if (root / rf).is_file():
                candidates.append(rf)
    else:
        # Fallback if invoked outside git
        candidates = []
        for p in root.rglob("*"):
            if p.is_file():
                candidates.append(p.relative_to(root).as_posix())

    selected = sorted(
        rel for rel in set(candidates) if _is_payload_path(rel) and (root / rel).is_file()
    )
    if not selected:
        raise RuntimeError("No payload files found to package.")

    # Guard against accidental leak of forbidden paths
    for rel in selected:
        if "intents/" in rel or rel.endswith((".pyc", ".pyo")):
            raise RuntimeError(f"Forbidden file leaked into release payload: {rel}")

    return selected


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_tar_gz(root: Path, files: List[str], out_path: Path, top_dir: str, mtime: int) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("wb") as raw_fh:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw_fh, mtime=mtime) as gz_fh:
            with tarfile.open(fileobj=gz_fh, mode="w", format=tarfile.PAX_FORMAT) as tf:
                for rel in files:
                    src = root / rel
                    data = src.read_bytes()
                    info = tarfile.TarInfo(name=f"{top_dir}/{rel}")
                    info.size = len(data)
                    info.mtime = mtime
                    info.uid = 0
                    info.gid = 0
                    info.uname = ""
                    info.gname = ""
                    is_exec = bool(src.stat().st_mode & stat.S_IXUSR) or rel in {
                        "install.py",
                        "install.sh",
                        ".agents/hooks/aidlc_hook.py",
                        ".agents/hooks/aidlc_cli.py",
                        ".agents/hooks/enable.py",
                    }
                    info.mode = 0o755 if is_exec else 0o644
                    with src.open("rb") as sf:
                        tf.addfile(info, sf)


def build_zip(root: Path, files: List[str], out_path: Path, top_dir: str, mtime: int) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    dt = _dt.datetime.fromtimestamp(mtime, _dt.timezone.utc)
    zip_dt = (max(1980, dt.year), dt.month, dt.day, dt.hour, dt.minute, dt.second)

    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel in files:
            src = root / rel
            zi = zipfile.ZipInfo(filename=f"{top_dir}/{rel}", date_time=zip_dt)
            is_exec = bool(src.stat().st_mode & stat.S_IXUSR) or rel in {
                "install.py",
                "install.sh",
                ".agents/hooks/aidlc_hook.py",
                ".agents/hooks/aidlc_cli.py",
                ".agents/hooks/enable.py",
            }
            mode = 0o100755 if is_exec else 0o100644
            zi.external_attr = mode << 16
            zi.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(zi, src.read_bytes())


def verify_bundle(root: Path, tar_path: Path) -> None:
    """Smoke-test installing the built `.tar.gz` into greenfield + brownfield temp repos."""
    tmp = Path(tempfile.mkdtemp(prefix="aidlc-release-verify-"))
    try:
        installer = root / "install.py"

        # 1. Greenfield install
        gf = tmp / "greenfield-repo"
        gf.mkdir()
        r1 = subprocess.run(
            [sys.executable, str(installer), "--from-archive", str(tar_path), str(gf), "--verify"],
            capture_output=True,
            text=True,
            check=False,
        )
        if r1.returncode != 0:
            raise RuntimeError(f"Greenfield verification failed:\n{r1.stdout}\n{r1.stderr}")

        # 2. Brownfield install (preserve existing AGENTS.md, .gitignore, project.md)
        bf = tmp / "brownfield-repo"
        (bf / "aidlc" / "spaces" / "default" / "memory").mkdir(parents=True)
        (bf / "AGENTS.md").write_text("# Existing Project Rules\nKeep me intact.\n", encoding="utf-8")
        (bf / ".gitignore").write_text("my-custom-output/\n", encoding="utf-8")
        (bf / "aidlc" / "spaces" / "default" / "memory" / "project.md").write_text(
            "# Custom Project Policy\nNever overwrite.\n", encoding="utf-8"
        )
        r2 = subprocess.run(
            [sys.executable, str(installer), "--from-archive", str(tar_path), str(bf), "--harness", "claude", "--verify"],
            capture_output=True,
            text=True,
            check=False,
        )
        if r2.returncode != 0:
            raise RuntimeError(f"Brownfield verification failed:\n{r2.stdout}\n{r2.stderr}")

        if "Keep me intact." not in (bf / "AGENTS.md").read_text(encoding="utf-8"):
            raise RuntimeError("Brownfield AGENTS.md user content was not preserved!")
        if "my-custom-output/" not in (bf / ".gitignore").read_text(encoding="utf-8"):
            raise RuntimeError("Brownfield .gitignore user lines were not preserved!")
        if "Never overwrite." not in (bf / "aidlc" / "spaces" / "default" / "memory" / "project.md").read_text(encoding="utf-8"):
            raise RuntimeError("Brownfield aidlc/ memory was overwritten!")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def build_release(
    root: Path,
    *,
    output_dir: Path,
    version: str | None = None,
    verify: bool = False,
) -> Dict[str, object]:
    ver = (version or read_version(root)).lstrip("v")
    tag = f"v{ver}"
    top_dir = f"aidlc-lite-{tag}"
    sha, mtime = git_metadata(root)
    files = collect_payload_files(root)

    output_dir.mkdir(parents=True, exist_ok=True)
    tar_path = output_dir / f"{top_dir}.tar.gz"
    zip_path = output_dir / f"{top_dir}.zip"
    sums_path = output_dir / "SHA256SUMS.txt"
    manifest_path = output_dir / "manifest.json"

    build_tar_gz(root, files, tar_path, top_dir, mtime)
    build_zip(root, files, zip_path, top_dir, mtime)

    tar_sha = sha256_file(tar_path)
    zip_sha = sha256_file(zip_path)
    sums_path.write_text(
        f"{tar_sha}  {tar_path.name}\n{zip_sha}  {zip_path.name}\n",
        encoding="utf-8",
    )

    manifest = {
        "name": "aidlc-lite",
        "version": ver,
        "tag": tag,
        "git_commit": sha,
        "built_at": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "file_count": len(files),
        "artifacts": [
            {"filename": tar_path.name, "size_bytes": tar_path.stat().st_size, "sha256": tar_sha},
            {"filename": zip_path.name, "size_bytes": zip_path.stat().st_size, "sha256": zip_sha},
        ],
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    if verify:
        verify_bundle(root, tar_path)

    return manifest


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build deterministic AI-DLC Lite release archives in dist/.")
    parser.add_argument("--version", help="Override version (defaults to .agents/hooks/config.json)")
    parser.add_argument("--output-dir", default="dist", help="Output directory (default: dist)")
    parser.add_argument("--verify", action="store_true", help="Verify bundle installs cleanly on greenfield & brownfield repos")
    args = parser.parse_args(argv)

    root = repo_root()
    out_dir = Path(args.output_dir)
    if not out_dir.is_absolute():
        out_dir = root / out_dir

    manifest = build_release(root, output_dir=out_dir, version=args.version, verify=args.verify)
    print(f"Built AI-DLC Lite {manifest['tag']} ({manifest['file_count']} files, commit {manifest['git_commit']}):")
    for art in manifest["artifacts"]:  # type: ignore[index]
        kb = art["size_bytes"] / 1024.0
        print(f"  - {out_dir / art['filename']} ({kb:.1f} KB, sha256={art['sha256'][:12]}...)")
    print(f"  - {out_dir / 'SHA256SUMS.txt'}")
    print(f"  - {out_dir / 'manifest.json'}")
    if args.verify:
        print("Verification: PASSED (greenfield + brownfield archive installs clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
