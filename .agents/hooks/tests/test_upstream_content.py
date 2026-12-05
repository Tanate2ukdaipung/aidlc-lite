"""Drift tests for methodology content ported from upstream AI-DLC 2.11.x."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
AGENTS = REPO_ROOT / ".agents"
WORKFLOWS = AGENTS / "workflows"
CLI = AGENTS / "hooks" / "aidlc_cli.py"
CHECKLIST = ".agents/workflows/knowledge/aidlc-product-agent/corner-checklist.md"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


class TestPortedContent(unittest.TestCase):
    def test_corner_checklist_exists_and_is_wired(self) -> None:
        self.assertTrue((REPO_ROOT / CHECKLIST).is_file())
        for stage in ("inception/requirements-analysis.md", "construction/functional-design.md"):
            self.assertIn(CHECKLIST, read(WORKFLOWS / "stages" / stage), stage)

    def test_units_generation_reads_mockups(self) -> None:
        text = read(WORKFLOWS / "stages" / "inception" / "units-generation.md")
        for needle in ("artifact: mockups", "interaction-spec", "Reached through", "`Deferred`"):
            self.assertIn(needle, text, needle)

    def test_refined_mockups_no_longer_needs_rough_mockups(self) -> None:
        text = read(WORKFLOWS / "stages" / "inception" / "refined-mockups.md")
        self.assertIn("condition: Execute when user-facing UI exists; for APIs", text)
        self.assertNotIn("rough mockups were produced in Ideation", text)

    def test_sensor_checklists_carry_new_rules(self) -> None:
        expected = {
            "aidlc-traceability.md": "`Deferred`",
            "aidlc-claim-sources.md": "`<document>`",
            "aidlc-required-sections.md": "edge block",
            "aidlc-upstream-coverage.md": "optional artifacts",
        }
        for name, needle in expected.items():
            self.assertIn(needle, read(WORKFLOWS / "sensors" / name), name)

    def test_composer_offers_save_as_scope(self) -> None:
        self.assertIn("Approve and save as scope", read(WORKFLOWS / "agents" / "aidlc-composer-agent.md"))
        self.assertIn("Approve and save as scope", read(AGENTS / "skills" / "aidlc-compose" / "SKILL.md"))

    def test_skill_documents_add_repo(self) -> None:
        self.assertIn("intent add-repo", read(AGENTS / "skills" / "aidlc" / "SKILL.md"))
        self.assertTrue((WORKFLOWS / "knowledge" / "aidlc-shared" / "adding-a-repo.md").is_file())


class TestProtocolModules(unittest.TestCase):
    MODULES = ("summary", "learnings", "collaborators", "loopback", "checkpoint", "reviewer-unit")

    def test_modules_exist_and_are_loaded_by_skill(self) -> None:
        skill = read(AGENTS / "skills" / "aidlc" / "SKILL.md")
        for name in self.MODULES:
            module = WORKFLOWS / "protocols" / f"stage-protocol-{name}.md"
            self.assertTrue(module.is_file(), name)
            self.assertIn(f"stage-protocol-{name}.md", skill, name)

    def test_protocol_count_is_documented(self) -> None:
        count = len(list((WORKFLOWS / "protocols").glob("stage-protocol*.md"))) + len(
            list((WORKFLOWS / "protocols").glob("stage-definition.md"))
        )
        self.assertIn(f"{count} protocols", read(AGENTS / "skills" / "aidlc" / "SKILL.md"))

    def test_learnings_asks_only_after_corrections(self) -> None:
        proto = read(WORKFLOWS / "protocols" / "stage-protocol.md")
        self.assertNotIn("Anything to add for next time?", proto)
        self.assertNotIn("Anything to add for next time?", read(AGENTS / "skills" / "aidlc" / "SKILL.md"))
        self.assertIn("corrected you", read(WORKFLOWS / "protocols" / "stage-protocol-learnings.md"))

    def test_construction_protocol_keeps_finished_work(self) -> None:
        text = read(WORKFLOWS / "protocols" / "stage-protocol-construction.md")
        for needle in ("Finished Units stay finished", "Your files stay yours", "aidlc/<intent-slug>/<unit>"):
            self.assertIn(needle, text, needle)


class TestAddRepo(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="aidlc-add-repo-"))
        (self.tmp / "aidlc").mkdir()
        self.remote = self.tmp / "remote-svc"
        subprocess.run(["git", "init", "-q", str(self.remote)], check=True)
        subprocess.run(
            ["git", "-C", str(self.remote), "-c", "user.email=t@example.com", "-c", "user.name=t",
             "commit", "-q", "--allow-empty", "-m", "init"],
            check=True,
        )

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(CLI), "--root", str(self.tmp), "workspace", "add-repo", *args],
            capture_output=True, text=True, check=False,
        )

    def test_add_repo_requires_an_address(self) -> None:
        res = self.run_cli("ghost", "--json")
        self.assertEqual(res.returncode, 1)
        self.assertIn("clone address", json.loads(res.stdout)["error"])
        self.assertFalse((self.tmp / "aidlc" / "repos.json").exists())

    def test_add_repo_records_clones_and_is_idempotent(self) -> None:
        res = self.run_cli("svc", "--url", str(self.remote), "--reason", "contract change", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)
        self.assertTrue(data["added"])
        self.assertTrue((self.tmp / "svc" / ".git").exists())
        manifest = json.loads(read(self.tmp / "aidlc" / "repos.json"))
        self.assertEqual([r["name"] for r in manifest["repos"]], ["svc"])
        again = json.loads(self.run_cli("svc", "--json").stdout)
        self.assertFalse(again["added"])
        self.assertIn("undo", again)

    def test_add_repo_rejects_bad_names(self) -> None:
        res = self.run_cli("../escape", "--url", str(self.remote), "--json")
        self.assertEqual(res.returncode, 1)
        self.assertIn("Invalid repository name", json.loads(res.stdout)["error"])


if __name__ == "__main__":
    unittest.main()
