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

        # Use canonical state-template.md field (`Lifecycle Phase`, M2 regression)
        (self.record / "aidlc-state.md").write_text(
            "# AI-DLC State\n\n"
            "- **Scope**: express\n"
            "- **Lifecycle Phase**: INCEPTION\n"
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

        # Transition active state to CONSTRUCTION (canonical Lifecycle Phase) and fold a second turn
        st = self.record / "aidlc-state.md"
        st.write_text(st.read_text(encoding="utf-8").replace("INCEPTION", "CONSTRUCTION"), encoding="utf-8")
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

    def test_stage_checks_unknown_stage_fails_and_fence_line_numbers_preserved(self) -> None:
        # M4: typo'd stage slug must fail with rc=1
        res_bad = run_cli(self.tmp, "check", "requirments-analysis", "--json")
        self.assertEqual(res_bad.returncode, 1)
        self.assertFalse(json.loads(res_bad.stdout)["ok"])

        # m1 + m2: ~~~ fences, 4-backtick fences, exact line numbers, ftp:// scheme, "No TODO" prose
        req_dir = self.record / "inception" / "requirements-analysis"
        req_dir.mkdir(parents=True)
        content = "\n".join([
            "# Requirements",                       # line 1
            "No TODO markers remain.",              # line 2 (must NOT flag)
            "No TBD/TODO markers remain.",          # line 3 (m1: must NOT flag)
            "No TBD or TODO items left.",           # line 4 (m1: must NOT flag)
            "See [ftp](ftp://example.com/a).",      # line 5 (must NOT flag)
            "~~~",                                  # line 6
            "TBD inside tilde fence",               # line 7
            "~~~",                                  # line 8
            "````markdown",                         # line 9
            "```",                                  # line 10
            "TODO inside 4-backtick",               # line 11
            "```",                                  # line 12
            "````",                                 # line 13
            "Real TBD on line 14.",                 # line 14 (MUST flag with :14!)
            "No TBD left; TODO: wire auth.",        # line 15 (n1: per-match negation still catches TODO!)
            "No TBD, TODO: wire auth.",             # line 16 (R5: comma does not negate following TODO!)
            "```",                                  # line 17 (unclosed fence)
            "TODO inside unclosed",                 # line 18 (must NOT flag)
        ])
        (req_dir / "requirements.md").write_text(content + "\n", encoding="utf-8")
        res = run_cli(self.tmp, "check", "requirements-analysis", "--json")
        self.assertEqual(res.returncode, 1)
        errs = json.loads(res.stdout)["errors"]
        self.assertEqual(len(errs), 3, f"Expected 3 errors (lines 14, 15, 16), got: {errs}")
        self.assertIn(":14 ", errs[0])
        self.assertIn(":15 ", errs[1])
        self.assertIn(":16 ", errs[2])

        # m3: both flat and per-unit construction files are checked
        flat_cg = self.record / "construction" / "code-generation"
        flat_cg.mkdir(parents=True)
        (flat_cg / "code-generation-plan.md").write_text("# Plan\nDone.\n", encoding="utf-8")
        (flat_cg / "code-generation-questions.md").write_text("[Answer]: Approve Plan\n", encoding="utf-8")
        (flat_cg / "unit-test-instructions.md").write_text("# Tests\nRun unittest.\n", encoding="utf-8")
        unit_cg = self.record / "construction" / "unit-01" / "code-generation"
        unit_cg.mkdir(parents=True)
        (unit_cg / "code-generation-plan.md").write_text("# Unit Plan\nTBD implement.\n", encoding="utf-8")
        res_cg = run_cli(self.tmp, "check", "code-generation", "--json")
        self.assertEqual(res_cg.returncode, 1)
        self.assertTrue(any("unit-01" in e for e in json.loads(res_cg.stdout)["errors"]))

    def test_usage_handles_non_dict_jsonl_and_initialization_phase(self) -> None:
        # m4 + m5: non-dict JSONL lines & bad usd do not crash; initialization counts in totals
        ledger = self.tmp / "aidlc" / ".aidlc-usage.jsonl"
        ledger.write_text(
            '[1, 2, 3]\n"just-a-string"\n'
            + json.dumps({"model": "m", "phase": "initialization", "input_tokens": 1000, "output_tokens": 0, "estimated_usd": "bad"}) + "\n"
            + json.dumps({"model": "m", "phase": "construction", "input_tokens": 3000, "output_tokens": 0, "estimated_usd": 0.01}) + "\n",
            encoding="utf-8",
        )
        r_u = run_cli(self.tmp, "usage", "--json")
        self.assertEqual(r_u.returncode, 0, r_u.stderr)
        self.assertEqual(json.loads(r_u.stdout)["total_tokens"], 4000)

        r_p = run_cli(self.tmp, "usage", "--by-phase", "--json")
        self.assertEqual(r_p.returncode, 0, r_p.stderr)
        pd = json.loads(r_p.stdout)
        self.assertEqual(pd["total_tokens"], 4000)
        self.assertEqual(pd["other_tokens"], 1000)
        self.assertEqual(pd["building_pct"], 75.0)

        # n2: text report prints Other bullet so percentages sum to 100%
        r_ptxt = run_cli(self.tmp, "usage", "--by-phase")
        self.assertEqual(r_ptxt.returncode, 0, r_ptxt.stderr)
        self.assertIn("Other (init/custom)", r_ptxt.stdout)
        self.assertIn("25.0%", r_ptxt.stdout)

        r_sl = run_cli(self.tmp, "statusline")
        self.assertEqual(r_sl.returncode, 0, r_sl.stderr)

    def test_context_pack_keeps_user_blockquote_and_warns_unknown_space(self) -> None:
        # m6: blockquote rule after blank line before first ## is kept
        proj_md = self.space_dir / "memory" / "project.md"
        proj_md.write_text("# Project Rules\n\n> Template intro\n\n> Always sign commits.\n\n## Code Style\n", encoding="utf-8")
        pack = context_pack.build_context_pack(self.tmp, space="default", record_dir=self.record)
        self.assertIn("Always sign commits.", pack["markdown"])

        # Unknown space reports a clear warning
        pack_missing = context_pack.build_context_pack(self.tmp, space="nonexistent-space", record_dir=None)
        self.assertTrue(pack_missing["warnings"])

    def test_stage_checks_enforces_mockup_parity_when_mockups_exist(self) -> None:
        # Seed an approved mockup artifact
        mk_dir = self.record / "inception" / "refined-mockups"
        mk_dir.mkdir(parents=True)
        (mk_dir / "screens.md").write_text("# Screens\n- Header icon rail\n- Animated pill\n", encoding="utf-8")

        # 1. code-generation plan without mockup reference triggers warning
        cg_dir = self.record / "construction" / "code-generation"
        cg_dir.mkdir(parents=True)
        (cg_dir / "code-generation-plan.md").write_text("# Plan\nImplement UI.\n", encoding="utf-8")
        (cg_dir / "code-generation-questions.md").write_text("[Answer]: Approve Plan\n", encoding="utf-8")
        (cg_dir / "unit-test-instructions.md").write_text("# Tests\nRun unittest.\n", encoding="utf-8")
        (cg_dir / "code-summary.md").write_text("# Summary\nDone.\n", encoding="utf-8")
        (cg_dir / "traceability.json").write_text(json.dumps({"entries": []}), encoding="utf-8")
        r_cg = run_cli(self.tmp, "check", "code-generation", "--json")
        self.assertEqual(r_cg.returncode, 0, r_cg.stdout)
        self.assertTrue(any("Mockup Element Checklist" in w for w in json.loads(r_cg.stdout)["warnings"]))

        # 2. build-and-test without `## Mockup Parity` fails with rc=1
        bt_dir = self.record / "construction" / "build-and-test"
        bt_dir.mkdir(parents=True)
        (bt_dir / "build-instructions.md").write_text("# Build\nRun make.\n", encoding="utf-8")
        (bt_dir / "test-results.md").write_text("# Results\n10/10 passed.\n", encoding="utf-8")
        (bt_dir / "cross-unit-traceability.md").write_text("# Trace\nOK.\n", encoding="utf-8")
        summary_p = bt_dir / "build-and-test-summary.md"
        summary_p.write_text("# Summary\nAll unit tests passed.\n", encoding="utf-8")
        r_bt_missing = run_cli(self.tmp, "check", "build-and-test", "--json")
        self.assertEqual(r_bt_missing.returncode, 1)
        self.assertTrue(any("Mockup Parity" in e for e in json.loads(r_bt_missing.stdout)["errors"]))

        # 3. build-and-test with a FAIL row in `## Mockup Parity` fails with rc=1
        summary_p.write_text(
            "# Summary\n\n## Mockup Parity\n"
            "| Element / State | Approved Mockup | Built UI Verification | Status |\n"
            "|---|---|---|---|\n"
            "| Sidebar rail | Icon rail | Missing collapse | FAIL |\n",
            encoding="utf-8",
        )
        r_bt_fail = run_cli(self.tmp, "check", "build-and-test", "--json")
        self.assertEqual(r_bt_fail.returncode, 1)
        self.assertTrue(any("Mockup Parity failed" in e for e in json.loads(r_bt_fail.stdout)["errors"]))

        # 4. M1 regression: header-only tables (padded/aligned separators, custom header) MUST fail
        for bad_empty in (
            "# Summary\n\n## Mockup Parity\n| Mockup Element | Implemented? | Verified In | Status |\n| --- | --- | --- | --- |\n",
            "# Summary\n\n## Mockup Parity\n| Screen | Status |\n|:---|---:|\n",
            "# Summary\n\n```markdown\n## Mockup Parity\n| Element | Status |\n|---|---|\n| Sidebar | PASS |\n```\n",
            "# Summary\n\n## Mockup Parity\n```markdown\n| Element | Status |\n|---|---|\n| Sidebar | PASS |\n```\n",
        ):
            summary_p.write_text(bad_empty, encoding="utf-8")
            r_empty = run_cli(self.tmp, "check", "build-and-test", "--json")
            self.assertEqual(r_empty.returncode, 1, f"Should fail for empty/fenced parity:\n{bad_empty}")

        # 5. M1 regression: decorated/failing/empty statuses, non-last Status column, repeat sections MUST fail
        for bad_status in (
            "| Sidebar | Icon | Check | **FAIL** |",
            "| Sidebar | Icon | Check | `FAIL` |",
            "| Sidebar | Icon | Check | ❌ FAIL |",
            "| Sidebar | Icon | Check | FAILED |",
            "| Sidebar | Icon | Check | FAIL — colour wrong |",
            "| Sidebar | Icon | Check | DRIFTED |",
            "| Sidebar | Icon | Check | NOT VERIFIED |",
            "| Sidebar | Icon | Check |  |",
            "| Sidebar | Icon | Check | PASS (FAIL on mobile) |",
        ):
            summary_p.write_text(
                "# Summary\n\n## Mockup Parity\n"
                "| Element | Mockup | Verification | Status |\n"
                "| --- | --- | --- | --- |\n"
                f"{bad_status}\n",
                encoding="utf-8",
            )
            r_bad = run_cli(self.tmp, "check", "build-and-test", "--json")
            self.assertEqual(r_bad.returncode, 1, f"Should fail for status row: {bad_status}")

        # Non-last Status column with FAIL fails; PASS with "Fixed earlier FAIL" in Notes passes
        summary_p.write_text(
            "# Summary\n\n## Mockup Parity\n"
            "| Element | Status | Notes |\n"
            "| --- | --- | --- |\n"
            "| Sidebar | FAIL | Needs fix |\n",
            encoding="utf-8",
        )
        self.assertEqual(run_cli(self.tmp, "check", "build-and-test", "--json").returncode, 1)

        summary_p.write_text(
            "# Summary\n\n## Mockup Parity\n"
            "| Element | Status | Notes |\n"
            "| --- | --- | --- |\n"
            "| Sidebar | ✅ **PASS** | Fixed earlier FAIL |\n"
            "| Footer | DEVIATION — approved compact height | User approved |\n",
            encoding="utf-8",
        )
        r_nonlast_ok = run_cli(self.tmp, "check", "build-and-test", "--json")
        self.assertEqual(r_nonlast_ok.returncode, 0, r_nonlast_ok.stdout)

        # Second ## Mockup Parity section with FAIL is NOT hidden by first passing section
        summary_p.write_text(
            "# Summary\n\n## Mockup Parity\n"
            "| Element | Status |\n|---|---|\n| Header | PASS |\n\n"
            "## Mockup Parity\n"
            "| Element | Status |\n|---|---|\n| Modal | ❌ FAIL |\n",
            encoding="utf-8",
        )
        self.assertEqual(run_cli(self.tmp, "check", "build-and-test", "--json").returncode, 1)

        # R3 + R4: FAIL after blank line is still caught; commented-out table fails;
        # exact "Status" beats "Status Notes"; "PASS — no drift" passes
        summary_p.write_text(
            "# Summary\n\n## Mockup Parity\n"
            "| Element | Status |\n| --- | --- |\n| Header | PASS |\n\n"
            "| Modal | FAIL |\n",
            encoding="utf-8",
        )
        self.assertEqual(run_cli(self.tmp, "check", "build-and-test", "--json").returncode, 1)

        summary_p.write_text(
            "# Summary\n\n<!--\n## Mockup Parity\n| Element | Status |\n| --- | --- |\n| Header | PASS |\n-->\n",
            encoding="utf-8",
        )
        self.assertEqual(run_cli(self.tmp, "check", "build-and-test", "--json").returncode, 1)

        # F2: separator row inserted between data rows must NOT turn a FAIL row into a header
        summary_p.write_text(
            "# Summary\n\n## Mockup Parity\n"
            "| Element | Status |\n| --- | --- |\n"
            "| Header | PASS |\n"
            "| Modal | FAIL |\n"
            "| --- | --- |\n"
            "| Footer | PASS |\n",
            encoding="utf-8",
        )
        self.assertEqual(run_cli(self.tmp, "check", "build-and-test", "--json").returncode, 1)

        summary_p.write_text(
            "# Summary\n\n## Mockup Parity\n"
            "| Element | Status Notes | Status |\n| --- | --- | --- |\n"
            "| Header | Checked visually | PASS — no drift |\n",
            encoding="utf-8",
        )
        r_r34_ok = run_cli(self.tmp, "check", "build-and-test", "--json")
        self.assertEqual(r_r34_ok.returncode, 0, r_r34_ok.stdout)

        # 6. m2 + m3: nested .html mockup detected; backend-only interaction-diagrams.md in rough-mockups skipped
        shutil.rmtree(mk_dir)
        rough_dir = self.record / "ideation" / "rough-mockups"
        rough_dir.mkdir(parents=True)
        (rough_dir / "interaction-diagrams.md").write_text("# API Flow\nClient -> Server\n", encoding="utf-8")
        summary_p.write_text("# Summary\nBackend API tests passed.\n", encoding="utf-8")
        r_backend = run_cli(self.tmp, "check", "build-and-test", "--json")
        self.assertEqual(r_backend.returncode, 0, r_backend.stdout)

        nested_html = mk_dir / "v2" / "home.html"
        nested_html.parent.mkdir(parents=True)
        nested_html.write_text("<html><body>Mockup</body></html>\n", encoding="utf-8")
        r_html = run_cli(self.tmp, "check", "build-and-test", "--json")
        self.assertEqual(r_html.returncode, 1)
        self.assertTrue(any("Mockup Parity" in e for e in json.loads(r_html.stdout)["errors"]))

        # 7. build-and-test with passing `## Mockup Parity` table succeeds with rc=0
        summary_p.write_text(
            "# Summary\n\n## Mockup Parity\n"
            "| Element / State | Approved Mockup | Built UI Verification | Status |\n"
            "| --- | --- | --- | --- |\n"
            "| Sidebar rail | Icon rail | Verified in browser | PASS |\n",
            encoding="utf-8",
        )
        r_bt_ok = run_cli(self.tmp, "check", "build-and-test", "--json")
        self.assertEqual(r_bt_ok.returncode, 0, r_bt_ok.stdout)


if __name__ == "__main__":
    unittest.main()
