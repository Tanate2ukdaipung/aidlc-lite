#!/usr/bin/env python3
"""Unit tests for exposing `.agents/skills` to Claude Code (`.claude/skills`)."""

from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[3]
HOOKS_DIR = REPO_ROOT / ".agents" / "hooks"


def _load_enable():
    spec = importlib.util.spec_from_file_location("aidlc_enable_under_test", HOOKS_DIR / "enable.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _symlinks_supported() -> bool:
    with tempfile.TemporaryDirectory() as tmp:
        try:
            os.symlink(tmp, os.path.join(tmp, "probe"), target_is_directory=True)
        except (OSError, NotImplementedError):
            return False
    return True


enable = _load_enable()
needs_symlinks = unittest.skipUnless(_symlinks_supported(), "symlinks are not available here")


class SkillRepoCase(unittest.TestCase):
    """A throwaway repo with two AI-DLC skills and one user skill under `.agents/skills`."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="aidlc-lite-skills-test-"))
        shutil.copytree(HOOKS_DIR, self.tmp / ".agents" / "hooks", ignore=shutil.ignore_patterns("__pycache__"))
        self.src = self.tmp / ".agents" / "skills"
        for name in ("aidlc", "aidlc-poc", "team-tool"):
            self.write(self.src / name / "SKILL.md", f"{name}\n")
        self.dst = self.tmp / ".claude" / "skills"

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, path: Path, text: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def read(self, path: Path) -> str:
        return path.read_text(encoding="utf-8")

    def run_script(self, script: str, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(self.tmp / ".agents" / "hooks" / script), *args],
            cwd=str(self.tmp),
            capture_output=True,
            text=True,
            check=False,
        )

    def enable_cli(self, *args: str) -> str:
        res = self.run_script("enable.py", *args)
        self.assertEqual(res.returncode, 0, res.stderr)
        return res.stdout


@needs_symlinks
class TestSkillLinks(SkillRepoCase):
    def test_links_whole_directory_and_uninstall_keeps_user_skills(self) -> None:
        self.enable_cli("claude")
        self.enable_cli("--refresh")
        self.assertTrue(self.dst.is_symlink())
        self.assertFalse(Path(os.readlink(self.dst)).is_absolute())
        self.assertTrue((self.dst / "aidlc" / "SKILL.md").is_file())
        self.assertNotIn("Claude Skills", self.enable_cli("--status"))

        self.enable_cli("claude", "--uninstall")
        self.assertFalse(self.dst.is_symlink())
        self.assertFalse((self.dst / "aidlc").exists())
        self.assertTrue((self.dst / "team-tool" / "SKILL.md").is_file())
        self.assertTrue((self.src / "aidlc" / "SKILL.md").is_file())

    def test_existing_skills_dir_links_each_skill_and_leaves_users_own(self) -> None:
        self.write(self.dst / "mine" / "SKILL.md", "mine")
        self.write(self.dst / "aidlc-poc" / "SKILL.md", "user's own")
        out = self.enable_cli("claude")
        self.assertTrue((self.dst / "aidlc").is_symlink())
        self.assertFalse((self.dst / "team-tool").exists())
        self.assertIn("left untouched (your own or edited copies): aidlc-poc", out)
        self.assertIn("Claude Skills        : WARN (1 of 2", self.enable_cli("--status"))

        self.enable_cli("claude", "--uninstall")
        self.assertFalse(os.path.lexists(self.dst / "aidlc"))
        self.assertEqual(self.read(self.dst / "aidlc-poc" / "SKILL.md"), "user's own")
        self.assertTrue((self.dst / "mine").is_dir())

    def test_status_warns_when_links_are_missing(self) -> None:
        self.enable_cli("claude")
        self.dst.unlink()
        self.assertIn("Claude Skills        : WARN (2 of 2", self.enable_cli("--status"))

    def test_uninstall_keeps_users_symlinked_skills_folder(self) -> None:
        shared = self.tmp / "shared-skills"
        shared.mkdir()
        self.dst.parent.mkdir()
        os.symlink("../shared-skills", self.dst, target_is_directory=True)
        self.enable_cli("claude", "codex", "cursor")

        self.enable_cli("all", "--uninstall")
        self.assertTrue(self.dst.is_symlink())
        self.assertEqual(list(shared.iterdir()), [])
        self.assertFalse((self.tmp / ".codex" / "hooks.json").exists())
        self.assertFalse((self.tmp / ".cursor" / "hooks.json").exists())


class TestSkillCopies(SkillRepoCase):
    """Behavior where symlinks can't be created (e.g. Windows without Developer Mode)."""

    def setUp(self) -> None:
        super().setUp()
        patcher = mock.patch.object(enable.os, "symlink", side_effect=OSError("no symlinks"))
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_untouched_copies_are_upgraded_and_removed(self) -> None:
        enable.link_claude_skills(self.tmp)
        self.assertFalse((self.dst / "aidlc").is_symlink())
        # OS clutter and a CRLF checkout are not user edits
        self.write(self.dst / "aidlc" / ".DS_Store", "junk")
        (self.dst / "aidlc" / "SKILL.md").write_bytes(b"aidlc\r\n")
        self.write(self.src / "aidlc" / "SKILL.md", "upgraded")
        (self.dst / "aidlc-poc" / "SKILL.md").write_bytes(b"aidlc-poc\r\n")
        self.write(self.src / "aidlc-poc" / "SKILL.md", "poc v2\n")
        enable.link_claude_skills(self.tmp)
        self.assertEqual(self.read(self.dst / "aidlc" / "SKILL.md"), "upgraded")
        self.assertEqual(self.read(self.dst / "aidlc-poc" / "SKILL.md"), "poc v2\n")

        enable.unlink_claude_skills(self.tmp)
        self.assertFalse(self.dst.exists())

    def test_user_changes_to_copies_survive_refresh_and_uninstall(self) -> None:
        enable.link_claude_skills(self.tmp)
        shutil.copytree(self.dst / "aidlc-poc", self.dst / "aidlc-poc-ourteam")  # duplicated skill
        self.write(self.dst / "aidlc-poc" / "my-notes.md", "notes")  # added file
        self.write(self.dst / "aidlc" / "SKILL.md", "edited")  # edited file
        mine = [self.dst / "aidlc-poc-ourteam" / "SKILL.md", self.dst / "aidlc-poc" / "my-notes.md"]

        msg = enable.link_claude_skills(self.tmp)
        self.assertIn("left untouched (your own or edited copies): aidlc, aidlc-poc", msg)
        self.assertTrue(all(p.is_file() for p in mine))
        self.assertEqual(self.read(self.dst / "aidlc" / "SKILL.md"), "edited")

        msg = enable.unlink_claude_skills(self.tmp)
        self.assertTrue(all(p.is_file() for p in mine))
        self.assertIn("kept edited or duplicated skill copies", msg)

    def test_interrupted_copy_is_repaired_on_the_next_run(self) -> None:
        def half_copy(src, dst, **_kwargs):
            self.write(Path(dst) / "SKILL.md", "half")
            raise OSError("disk full")

        with mock.patch.object(enable.shutil, "copytree", side_effect=half_copy):
            with self.assertRaises(OSError):
                enable.link_claude_skills(self.tmp)
        self.assertFalse((self.dst / "aidlc").exists())
        self.assertEqual(list(self.dst.parent.glob(".aidlc-lite-tmp-*")), [])

        enable.link_claude_skills(self.tmp)
        self.assertEqual(self.read(self.dst / "aidlc" / "SKILL.md"), "aidlc\n")


class TestSkillRepair(SkillRepoCase):
    def test_replaces_git_placeholder_file(self) -> None:
        self.write(self.dst, "../.agents/skills")
        self.enable_cli("claude")
        self.assertTrue((self.dst / "aidlc" / "SKILL.md").is_file())

    def test_doctor_warns_instead_of_crashing_on_malformed_settings(self) -> None:
        self.write(self.tmp / ".claude" / "settings.json", '{ "a": 1, }')
        res = self.run_script("aidlc_cli.py", "workspace", "doctor")
        self.assertNotIn("Traceback", res.stderr)
        self.assertIn("settings.json could not be read", res.stdout)


class TestInstallerUninstallReport(unittest.TestCase):
    def test_does_not_claim_success_when_hook_removal_fails(self) -> None:
        tmp = Path(tempfile.mkdtemp(prefix="aidlc-lite-uninstall-test-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        install = [sys.executable, str(REPO_ROOT / "install.py"), str(tmp)]
        self.assertEqual(subprocess.run(install, capture_output=True, check=False).returncode, 0)
        (tmp / ".codex").mkdir()
        (tmp / ".codex" / "hooks.json").write_text("not json", encoding="utf-8")

        res = subprocess.run([*install, "--uninstall"], capture_output=True, text=True, check=False)
        self.assertIn("some hook registrations may remain", res.stdout)
        self.assertNotIn("removed AI-DLC Lite hook registrations", res.stdout)


if __name__ == "__main__":
    unittest.main()
