#!/usr/bin/env python3
"""Unit tests for AI-DLC Lite release bundle builder and safe repo installer."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
BUILD_SCRIPT = REPO_ROOT / "scripts" / "build_release.py"
INSTALL_SCRIPT = REPO_ROOT / "install.py"
INSTALL_SH = REPO_ROOT / "install.sh"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class TestReleaseBundleAndInstaller(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="aidlc-release-test-"))
        self.dist_dir = self.tmp / "dist"

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_build_release_archives_checksums_and_hygiene(self) -> None:
        res = subprocess.run(
            [sys.executable, str(BUILD_SCRIPT), "--output-dir", str(self.dist_dir), "--verify"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stdout + "\n" + res.stderr)

        manifest = json.loads((self.dist_dir / "manifest.json").read_text(encoding="utf-8"))
        tag = manifest["tag"]
        tar_path = self.dist_dir / f"aidlc-lite-{tag}.tar.gz"
        zip_path = self.dist_dir / f"aidlc-lite-{tag}.zip"
        sums_path = self.dist_dir / "SHA256SUMS.txt"

        self.assertTrue(tar_path.is_file())
        self.assertTrue(zip_path.is_file())
        self.assertTrue(sums_path.is_file())

        # Verify SHA256SUMS matches actual archives
        sums_text = sums_path.read_text(encoding="utf-8")
        self.assertIn(f"{sha256_file(tar_path)}  {tar_path.name}", sums_text)
        self.assertIn(f"{sha256_file(zip_path)}  {zip_path.name}", sums_text)

        # Verify clean archive contents (has install.py, install.sh, .agents/; zero forbidden files)
        with tarfile.open(tar_path, "r:gz") as tf:
            names = tf.getnames()
        self.assertIn(f"aidlc-lite-{tag}/install.py", names)
        self.assertIn(f"aidlc-lite-{tag}/install.sh", names)
        self.assertIn(f"aidlc-lite-{tag}/.agents/hooks/aidlc_cli.py", names)
        self.assertIn(f"aidlc-lite-{tag}/aidlc/spaces/default/memory/org.md", names)
        for name in names:
            self.assertNotIn("__pycache__", name)
            self.assertNotIn("test-workspace", name)
            self.assertNotIn(".DS_Store", name)
            self.assertNotIn("/intents/", name)

        with zipfile.ZipFile(zip_path, "r") as zf:
            znames = zf.namelist()
        self.assertEqual(sorted(names), sorted(znames))

    def test_install_greenfield_from_zip_and_uninstall(self) -> None:
        # Build archives
        r_b = subprocess.run(
            [sys.executable, str(BUILD_SCRIPT), "--output-dir", str(self.dist_dir)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(r_b.returncode, 0, r_b.stderr)
        manifest = json.loads((self.dist_dir / "manifest.json").read_text(encoding="utf-8"))
        zip_path = self.dist_dir / f"aidlc-lite-{manifest['tag']}.zip"

        target = self.tmp / "greenfield"
        target.mkdir()

        # Dry run writes nothing
        r_dry = subprocess.run(
            [sys.executable, str(INSTALL_SCRIPT), "--from-archive", str(zip_path), str(target), "--dry-run"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(r_dry.returncode, 0, r_dry.stderr)
        self.assertFalse((target / ".agents").exists())

        # Real install with claude harness + strict mode + verify
        r_in = subprocess.run(
            [
                sys.executable,
                str(INSTALL_SCRIPT),
                "--from-archive",
                str(zip_path),
                str(target),
                "--harness",
                "claude",
                "--mode",
                "strict",
                "--verify",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(r_in.returncode, 0, r_in.stdout + "\n" + r_in.stderr)
        self.assertIn("wrote AGENTS.md", r_in.stdout)
        self.assertIn("wrote CLAUDE.md", r_in.stdout)
        self.assertNotIn("overwrote AGENTS.md", r_in.stdout)
        self.assertNotIn("overwrote CLAUDE.md", r_in.stdout)
        self.assertTrue((target / "AGENTS.md").is_file())
        self.assertTrue((target / "CLAUDE.md").is_file())
        self.assertTrue((target / ".claude" / "settings.json").is_file())
        self.assertTrue((target / ".agents" / ".aidlc-lite-version").is_file())
        self.assertTrue((target / "aidlc" / "spaces" / "default" / "memory" / "org.md").is_file())
        cfg = json.loads((target / ".agents" / "hooks" / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg["mode"], "strict")

        # Uninstall removes .agents/ AI-DLC files & managed blocks, preserves aidlc/
        r_un = subprocess.run(
            [sys.executable, str(INSTALL_SCRIPT), str(target), "--uninstall"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(r_un.returncode, 0, r_un.stderr)
        self.assertFalse((target / ".agents" / "hooks").exists())
        self.assertFalse((target / ".agents" / "workflows").exists())
        # F-2: greenfield uninstall cleans unmodified shipped AGENTS.md/CLAUDE.md and empty dirs
        self.assertFalse((target / "AGENTS.md").exists())
        self.assertFalse((target / "CLAUDE.md").exists())
        self.assertFalse((target / ".agents").exists())
        self.assertFalse((target / ".claude").exists())
        self.assertTrue((target / "aidlc" / "spaces" / "default" / "memory" / "org.md").is_file())

        # M1 regression: user-modified shipped AGENTS.md must survive BOTH upgrade and --uninstall
        mod_target = self.tmp / "greenfield-modified"
        mod_target.mkdir()
        r_m1 = subprocess.run(
            [sys.executable, str(INSTALL_SCRIPT), "--from-archive", str(zip_path), str(mod_target), "--harness", "claude"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(r_m1.returncode, 0, r_m1.stdout + "\n" + r_m1.stderr)
        agents_p = mod_target / "AGENTS.md"
        agents_p.write_text(agents_p.read_text(encoding="utf-8") + "\n## My Team Notes\nKeep this.\n", encoding="utf-8")
        # Upgrade must preserve user addition and emit clear merge notice (n5)
        r_m1_up = subprocess.run(
            [sys.executable, str(INSTALL_SCRIPT), "--from-archive", str(zip_path), str(mod_target)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(r_m1_up.returncode, 0, r_m1_up.stdout + "\n" + r_m1_up.stderr)
        self.assertIn("preserved modified AGENTS.md", r_m1_up.stdout)
        self.assertIn("## My Team Notes\nKeep this.", agents_p.read_text(encoding="utf-8"))

        # n4: user-added file inside .agents/hooks/ must survive --uninstall; n3: --dry-run uses "would remove"
        custom_hook = mod_target / ".agents" / "hooks" / "my_custom_hook.py"
        custom_hook.write_text("# user custom hook\n", encoding="utf-8")
        r_dry_un = subprocess.run(
            [sys.executable, str(INSTALL_SCRIPT), str(mod_target), "--uninstall", "--dry-run"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(r_dry_un.returncode, 0, r_dry_un.stdout + "\n" + r_dry_un.stderr)
        self.assertIn("would remove managed AI-DLC block from .gitignore", r_dry_un.stdout)
        self.assertTrue((mod_target / ".agents" / "hooks" / "aidlc_hook.py").is_file())

        # Uninstall must NOT delete modified AGENTS.md or custom user file inside .agents/hooks/
        r_m1_un = subprocess.run(
            [sys.executable, str(INSTALL_SCRIPT), str(mod_target), "--uninstall"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(r_m1_un.returncode, 0, r_m1_un.stdout + "\n" + r_m1_un.stderr)
        self.assertTrue(agents_p.is_file(), "M1: uninstall deleted user-modified AGENTS.md")
        self.assertIn("## My Team Notes\nKeep this.", agents_p.read_text(encoding="utf-8"))
        self.assertTrue(custom_hook.is_file(), "n4: uninstall deleted user-added file under .agents/hooks/")
        self.assertFalse((mod_target / ".agents" / "hooks" / "aidlc_hook.py").exists())

        # m4: legacy pre-0.6.1 install (stamp lacking managed_files) STILL preserves user-added files on uninstall
        legacy_target = self.tmp / "greenfield-legacy-stamp"
        legacy_target.mkdir()
        r_leg = subprocess.run(
            [sys.executable, str(INSTALL_SCRIPT), "--from-archive", str(zip_path), str(legacy_target)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(r_leg.returncode, 0, r_leg.stdout + "\n" + r_leg.stderr)
        stamp_p = legacy_target / ".agents" / ".aidlc-lite-version"
        stamp_data = json.loads(stamp_p.read_text(encoding="utf-8"))
        stamp_data.pop("managed_files", None)
        stamp_p.write_text(json.dumps(stamp_data, indent=2) + "\n", encoding="utf-8")
        legacy_custom = legacy_target / ".agents" / "hooks" / "legacy_custom.py"
        legacy_custom.write_text("# custom file on pre-0.6.1 install\n", encoding="utf-8")
        r_leg_un = subprocess.run(
            [sys.executable, str(INSTALL_SCRIPT), str(legacy_target), "--uninstall"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(r_leg_un.returncode, 0, r_leg_un.stdout + "\n" + r_leg_un.stderr)
        self.assertTrue(legacy_custom.is_file(), "m4: legacy uninstall deleted user-added file under .agents/hooks/")
        self.assertFalse((legacy_target / ".agents" / "hooks" / "aidlc_hook.py").exists())

        # R1 regression: running install.py --uninstall from INSIDE the target repo (no stamp)
        # must NEVER delete unrelated user skills/rules under .agents/
        self_target = self.tmp / "in-place-uninstall"
        self_target.mkdir()
        r_sp = subprocess.run(
            [sys.executable, str(INSTALL_SCRIPT), "--from-archive", str(zip_path), str(self_target)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(r_sp.returncode, 0, r_sp.stdout + "\n" + r_sp.stderr)
        shutil.copy2(INSTALL_SCRIPT, self_target / "install.py")
        (self_target / ".agents" / ".aidlc-lite-version").unlink()
        unrelated_skill = self_target / ".agents" / "skills" / "team-deploy" / "SKILL.md"
        unrelated_skill.parent.mkdir(parents=True, exist_ok=True)
        unrelated_skill.write_text("# Team Deploy Skill\nKeep me.\n", encoding="utf-8")
        unrelated_rule = self_target / ".agents" / "rules" / "team-rule.md"
        unrelated_rule.write_text("# Team Rule\nKeep me.\n", encoding="utf-8")
        r_self_un = subprocess.run(
            [sys.executable, str(self_target / "install.py"), str(self_target), "--uninstall"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(r_self_un.returncode, 0, r_self_un.stdout + "\n" + r_self_un.stderr)
        self.assertTrue(unrelated_skill.is_file(), "R1: in-place --uninstall deleted unrelated user skill!")
        self.assertTrue(unrelated_rule.is_file(), "R1: in-place --uninstall deleted unrelated user rule!")
        self.assertFalse((self_target / ".agents" / "hooks" / "aidlc_hook.py").exists())

    def test_install_brownfield_preserves_user_files_and_is_idempotent(self) -> None:
        target = self.tmp / "brownfield"
        (target / ".agents").mkdir(parents=True)
        (target / "aidlc" / "spaces" / "default" / "memory").mkdir(parents=True)

        # Seed brownfield custom files
        (target / "AGENTS.md").write_text("# My Repo Instructions\nDo not delete.\n", encoding="utf-8")
        (target / "CLAUDE.md").write_text("# My Claude Notes\nKeep custom instructions.\n", encoding="utf-8")
        (target / ".gitignore").write_text("my-secret-dir/\n", encoding="utf-8")
        (target / "aidlc" / "spaces" / "default" / "memory" / "project.md").write_text(
            "# Team Custom Project Rules\nRule X.\n", encoding="utf-8"
        )
        (target / ".agents" / "hooks.json").write_text(
            json.dumps({"my-custom-hook": {"PreToolUse": []}}, indent=2) + "\n", encoding="utf-8"
        )

        # Install via local install.sh wrapper
        r1 = subprocess.run(
            ["bash", str(INSTALL_SH), str(target), "--mode", "strict", "--verify"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(r1.returncode, 0, r1.stdout + "\n" + r1.stderr)

        # Verify all user content preserved
        agents_txt = (target / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("# My Repo Instructions\nDo not delete.", agents_txt)
        self.assertIn("<!-- >>> aidlc-lite managed", agents_txt)

        claude_txt = (target / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("# My Claude Notes\nKeep custom instructions.", claude_txt)
        self.assertIn("@AGENTS.md", claude_txt)

        gi_txt = (target / ".gitignore").read_text(encoding="utf-8")
        self.assertTrue(gi_txt.startswith("my-secret-dir/\n"))
        self.assertIn("# >>> aidlc-lite managed", gi_txt)

        self.assertEqual(
            (target / "aidlc" / "spaces" / "default" / "memory" / "project.md").read_text(encoding="utf-8"),
            "# Team Custom Project Rules\nRule X.\n",
        )
        # Missing template files (like org.md) were still seeded
        self.assertTrue((target / "aidlc" / "spaces" / "default" / "memory" / "org.md").is_file())

        hooks_json = json.loads((target / ".agents" / "hooks.json").read_text(encoding="utf-8"))
        self.assertIn("my-custom-hook", hooks_json)
        self.assertIn("aidlc-lite", hooks_json)

        # Upgrade re-install preserves mode=strict and does not duplicate managed blocks
        r2 = subprocess.run(
            [sys.executable, str(INSTALL_SCRIPT), str(target)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(r2.returncode, 0, r2.stderr)
        agents_txt2 = (target / "AGENTS.md").read_text(encoding="utf-8")
        self.assertEqual(agents_txt2.count("<!-- >>> aidlc-lite managed"), 1)
        cfg2 = json.loads((target / ".agents" / "hooks" / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg2["mode"], "strict")

        # Uninstall strips ONLY managed blocks and keeps user content intact
        r_un = subprocess.run(
            [sys.executable, str(INSTALL_SCRIPT), str(target), "--uninstall"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(r_un.returncode, 0, r_un.stderr)
        self.assertEqual(
            (target / "AGENTS.md").read_text(encoding="utf-8"),
            "# My Repo Instructions\nDo not delete.\n",
        )
        self.assertEqual(
            (target / ".gitignore").read_text(encoding="utf-8"),
            "my-secret-dir/\n",
        )
        hooks_after = json.loads((target / ".agents" / "hooks.json").read_text(encoding="utf-8"))
        self.assertIn("my-custom-hook", hooks_after)
        self.assertNotIn("aidlc-lite", hooks_after)


if __name__ == "__main__":
    unittest.main()
