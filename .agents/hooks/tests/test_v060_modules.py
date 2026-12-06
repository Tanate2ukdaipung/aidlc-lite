#!/usr/bin/env python3
"""Unit tests for AI-DLC Lite v0.6.0 modules: stage_checks, context_pack, and usage --by-phase."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
CLI_SCRIPT = REPO_ROOT / ".agents" / "hooks" / "aidlc_cli.py"
HOOKS_DIR = REPO_ROOT / ".agents" / "hooks"
if str(HOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(HOOKS_DIR))

from lib import context_pack, stage_checks, usage_ledger  # noqa: E402


def run_cli(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CLI_SCRIPT), "--root", str(root), *args],
        capture_output=True,
        text=True,
        check=False,
    )


class TestV060QualityLockedModules(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="aidlc-v060-test-"))
        # Copy stages definitions + default memory templates into tmp workspace
        shutil.copytree(REPO_ROOT / ".agents" / "workflows" / "stages", self.tmp / ".agents" / "workflows" / "stages")
        shutil.copytree(REPO_ROOT / "aidlc" / "spaces" / "default" / "memory", self.tmp / "aidlc" / "spaces" / "default" / "memory")

        self.space_dir = self.tmp / "aidlc" / "spaces" / "default"
        (self.tmp / "aidlc" / "active-space").write_text("default\n", encoding="utf-8")
        self.intent = "261207-v060-demo"
        (self.space_dir / "intents").mkdir(parents=True, exist_ok=True)
        (self.space_dir / "intents" / "active-intent").write_text(self.intent + "\n", encoding="utf-8")
        self.record = self.space_dir / "intents" / self.intent
        self.record.mkdir(parents=True, exist_ok=True)

        (self.record / "aidlc-state.md").write_text(
            "# AI-DLC State\n\n"
            "- **Scope**: express\n"
            "- **Current Phase**: inception\n"
            "- **Current Stage**: requirements-analysis\n"
            "- **Test Strategy**: Minimal\n",
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_stage_checks_passes_clean_stage_and_surfaces_assumed_decisions(self) -> None:
        req_dir = self.record / "inception" / "requirements-analysis"
        req_dir.mkdir(parents=True)
        (req_dir / "requirements.md").write_text(
            "# Requirements\n\n## FR-01\nAdd health endpoint. See [brief](../../brief.md).\n",
            encoding="utf-8",
        )
        (self.record / "brief.md").write_text("# Intent Brief\n\n- Goal: Health check\n", encoding="utf-8")
        (self.record / "decisions.md").write_text(
            "# Decision Ledger\n\n"
            "| ID | Topic | Decision | Source Stage | Status |\n"
            "|---|---|---|---|---|\n"
            "| D-01 | Auth | Public health endpoint | requirements-analysis | confirmed |\n"
            "| D-02 | Format | JSON response body | requirements-analysis | assumed |\n",
            encoding="utf-8",
        )
        # Check via CLI
        res = run_cli(self.tmp, "check", "requirements-analysis", "--json")
        self.assertEqual(res.returncode, 0, res.stdout + "\n" + res.stderr)
        data = json.loads(res.stdout)
        self.assertTrue(data["ok"])
        self.assertEqual(data["errors"], [])
        self.assertEqual(len(data["assumed_decisions"]), 1)
        self.assertIn("D-02", data["assumed_decisions"][0])

    def test_stage_checks_catches_placeholders_broken_links_and_bad_traceability(self) -> None:
        req_dir = self.record / "inception" / "requirements-analysis"
        req_dir.mkdir(parents=True)
        (req_dir / "requirements.md").write_text(
            "# Requirements\n\n"
            "Need to finalize TBD retry window.\n"
            "See [missing spec](does-not-exist.md).\n"
            "Template leak: {{PROJECT_NAME}}.\n",
            encoding="utf-8",
        )
        (req_dir / "requirements-analysis-questions.md").write_text(
            "## Q1\n[Answer]: \n",
            encoding="utf-8",
        )
        (req_dir / "traceability.json").write_text(
            json.dumps({"items": [{"id": "FR-01", "path": "src/missing_module.py"}]}),
            encoding="utf-8",
        )

        res = run_cli(self.tmp, "check", "requirements-analysis", "--json")
        self.assertEqual(res.returncode, 1)
        data = json.loads(res.stdout)
        self.assertFalse(data["ok"])
        joined = "\n".join(data["errors"])
        self.assertIn("TBD/TODO", joined)
        self.assertIn("broken relative link", joined)
        self.assertIn("template token", joined)
        self.assertIn("blank `[Answer]:`", joined)
        self.assertIn("src/missing_module.py", joined)

    def test_context_pack_skips_template_stubs_and_includes_brief_and_decisions(self) -> None:
        # Default team.md and project.md are unmodified template stubs; org.md has real rules.
        (self.record / "brief.md").write_text("# Brief\n- Goal: Ship fast\n", encoding="utf-8")
        (self.record / "decisions.md").write_text(
            "| ID | Topic | Decision | Source Stage | Status |\n"
            "|---|---|---|---|---|\n"
            "| D-01 | DB | SQLite | intent-capture | confirmed |\n",
            encoding="utf-8",
        )

        res = run_cli(self.tmp, "context-pack", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        pack = json.loads(res.stdout)
        self.assertEqual(pack["phase"], "inception")
        self.assertIn("aidlc/spaces/default/memory/org.md", pack["included_files"])
        self.assertIn("aidlc/spaces/default/memory/team.md", pack["skipped_stubs"])
        self.assertIn("aidlc/spaces/default/memory/project.md", pack["skipped_stubs"])
        self.assertIn("Ship fast", pack["markdown"])
        self.assertIn("SQLite", pack["markdown"])

        # Adding a real rule to project.md causes it to be included automatically
        proj_md = self.space_dir / "memory" / "project.md"
        proj_md.write_text(proj_md.read_text(encoding="utf-8") + "\n- Use pytest for all unit tests.\n", encoding="utf-8")
        pack2 = context_pack.build_context_pack(self.tmp, space="default", record_dir=self.record)
        self.assertIn("aidlc/spaces/default/memory/project.md", pack2["included_files"])
        self.assertNotIn("aidlc/spaces/default/memory/project.md", pack2["skipped_stubs"])
        self.assertIn("Use pytest for all unit tests.", pack2["markdown"])

    def test_usage_by_phase_artifact_proxy_and_exact_transcript(self) -> None:
        # 1. With no transcript ledger, falls back to clearly labeled artifact proxy
        inc = self.record / "inception" / "requirements-analysis"
        inc.mkdir(parents=True)
        (inc / "requirements.md").write_text("A" * 400, encoding="utf-8")
        con = self.record / "construction" / "code-generation"
        con.mkdir(parents=True)
        (con / "code-generation-plan.md").write_text("B" * 800, encoding="utf-8")

        r_proxy = run_cli(self.tmp, "usage", "--by-phase", "--json")
        self.assertEqual(r_proxy.returncode, 0, r_proxy.stderr)
        p_data = json.loads(r_proxy.stdout)
        self.assertEqual(p_data["source"], "artifact_proxy")
        self.assertFalse(p_data["has_telemetry"])
        self.assertEqual(p_data["planning_tokens"], 100)
        self.assertEqual(p_data["building_tokens"], 200)

        # 2. Folding transcript lines tags them with the active phase from aidlc-state.md
        tp = self.tmp / "transcript.jsonl"
        tp.write_text(
            json.dumps({"model": "claude-sonnet-4-20250514", "usage": {"input_tokens": 3000, "output_tokens": 1000}}) + "\n",
            encoding="utf-8",
        )
        added1 = usage_ledger.fold_transcript(self.tmp, "claude", {"transcript_path": str(tp)})
        self.assertEqual(added1, 1)

        # Transition active state to construction and fold a second turn
        st = self.record / "aidlc-state.md"
        st.write_text(st.read_text(encoding="utf-8").replace("inception", "construction"), encoding="utf-8")
        with tp.open("a", encoding="utf-8") as fh:
            fh.write(
                json.dumps({"model": "claude-sonnet-4-20250514", "usage": {"input_tokens": 5000, "output_tokens": 1000}}) + "\n"
            )
        added2 = usage_ledger.fold_transcript(self.tmp, "claude", {"transcript_path": str(tp)})
        self.assertEqual(added2, 1)

        r_exact = run_cli(self.tmp, "usage", "--by-phase", "--json")
        self.assertEqual(r_exact.returncode, 0, r_exact.stderr)
        e_data = json.loads(r_exact.stdout)
        self.assertEqual(e_data["source"], "transcript")
        self.assertTrue(e_data["has_telemetry"])
        self.assertEqual(e_data["planning_tokens"], 4000)
        self.assertEqual(e_data["building_tokens"], 6000)
        self.assertEqual(e_data["planning_pct"], 40.0)
        self.assertEqual(e_data["building_pct"], 60.0)


if __name__ == "__main__":
    unittest.main()
