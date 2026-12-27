"""
Requirement-driven unit tests for AI-DLC Lite Resource Awareness (FR1-FR5, NFR1-NFR4).
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

HOOKS_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = HOOKS_DIR.parents[1]
if str(HOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(HOOKS_DIR))

import aidlc_hook  # noqa: E402
from lib import context_pack, host_resources, stage_checks, usage_ledger  # noqa: E402

CLI = HOOKS_DIR / "aidlc_cli.py"


def run_cli(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CLI), "--root", str(root), *args],
        capture_output=True,
        text=True,
    )


class ResourceAwarenessTests(unittest.TestCase):
    def setUp(self) -> None:
        self._td = tempfile.TemporaryDirectory()
        self.tmp = Path(self._td.name)
        self.space_dir = self.tmp / "aidlc" / "spaces" / "default"
        (self.space_dir / "memory" / "phases").mkdir(parents=True)
        (self.space_dir / "intents" / "261226-demo" / "inception" / "requirements-analysis").mkdir(parents=True)
        (self.tmp / "aidlc" / "active-space").write_text("default\n", encoding="utf-8")
        (self.space_dir / "intents" / "active-intent").write_text("261226-demo\n", encoding="utf-8")
        self.record = self.space_dir / "intents" / "261226-demo"
        (self.record / "aidlc-state.md").write_text(
            "# AI-DLC State Tracking\n\n"
            "## Project Information\n"
            "- **Scope**: express\n\n"
            "## Scope Configuration\n"
            "- **Test Strategy**: Minimal\n\n"
            "## Stage Progress\n"
            "- [x] reverse-engineering — EXECUTE\n"
            "- [-] requirements-analysis — EXECUTE\n\n"
            "## Current Status\n"
            "- **Lifecycle Phase**: INCEPTION\n"
            "- **Current Stage**: requirements-analysis\n"
            "- **Status**: Running\n",
            encoding="utf-8",
        )
        (self.record / "brief.md").write_text("# Brief\n- Goal: test\n", encoding="utf-8")
        (self.record / "decisions.md").write_text(
            "# Decision Ledger\n\n| ID | Topic | Decision | Source Stage | Status |\n|---|---|---|---|---|\n| D-01 | Scope | express | init | confirmed |\n",
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self._td.cleanup()

    # FR1.1 & FR5.1: Targeted preflight across all 14 personas + slimmed composer
    def test_all_14_personas_targeted_preflight_and_slim_composer(self) -> None:
        agents_dir = REPO_ROOT / ".agents" / "workflows" / "agents"
        personas = sorted(agents_dir.glob("*.md"))
        self.assertEqual(len(personas), 14, f"Expected 14 personas, found {len(personas)}")
        for p in personas:
            txt = p.read_text(encoding="utf-8")
            self.assertIn("<!-- aidlc-delegated-knowledge-preflight -->", txt, p.name)
            self.assertNotIn("ensure every readable Markdown file", txt, f"{p.name} still has blanket preflight")
            self.assertIn("targeted, on-demand", txt, p.name)

        composer = agents_dir / "aidlc-composer-agent.md"
        comp_text = composer.read_text(encoding="utf-8")
        self.assertLessEqual(len(comp_text.splitlines()), 250)
        self.assertLessEqual(len(comp_text.encode("utf-8")), 14 * 1024)
        for token in ("Front", "Report", "In-flight", "Step 10", "Approve and save as scope"):
            self.assertIn(token, comp_text)

    # FR1.2 & FR3.2: Phase-filtered org.md, --full opt-in, host snippet, size advisory
    def test_context_pack_phase_filtering_full_host_and_size_advisory(self) -> None:
        long_mandate = "- **Long rule**: First sentence stays concise. " + ("Extra detail. " * 40)
        (self.space_dir / "memory" / "org.md").write_text(
            "# Org Rules\n\n"
            "## Way of Working\nTrunk-based.\n\n"
            "## Deployment\nDeploy on merge to staging.\n\n"
            "## Code Style\nUse ruff.\n\n"
            "## Custom Team Standard\nAlways keep custom headings.\n\n"
            f"## Mandated\n{long_mandate}\n",
            encoding="utf-8",
        )
        # Default inception pack filters Deployment & Code Style, condenses long Mandated, keeps custom heading
        pack = context_pack.build_context_pack(self.tmp, space="default", record_dir=self.record)
        self.assertIn("Deployment", pack["omitted_org_sections"])
        self.assertIn("Code Style", pack["omitted_org_sections"])
        self.assertIn("Always keep custom headings.", pack["markdown"])
        self.assertNotIn("Deploy on merge to staging.", pack["markdown"])
        self.assertIn("First sentence stays concise.", pack["markdown"])
        self.assertIn("full text in org.md", pack["markdown"])
        self.assertIn("## Host Resources", pack["markdown"])
        self.assertIsNotNone(pack["host_resources"])

        # --full includes all org sections verbatim; --no-host omits Host Resources
        full_pack = context_pack.build_context_pack(
            self.tmp, space="default", record_dir=self.record, full=True, include_host=False
        )
        self.assertIn("Deploy on merge to staging.", full_pack["markdown"])
        self.assertIn("Use ruff.", full_pack["markdown"])
        self.assertNotIn("## Host Resources", full_pack["markdown"])
        self.assertIsNone(full_pack["host_resources"])

        # Exceeding max_context_pack_chars emits soft advisory without failing
        cfg_dir = self.tmp / ".agents" / "hooks"
        cfg_dir.mkdir(parents=True)
        (cfg_dir / "config.json").write_text(
            json.dumps({"resources": {"max_context_pack_chars": 100}}), encoding="utf-8"
        )
        warn_pack = context_pack.build_context_pack(self.tmp, space="default", record_dir=self.record)
        self.assertTrue(any("exceeds soft budget" in w for w in warn_pack["warnings"]))

    # FR1.3 & FR5.2: Rolling brief/decisions hygiene warnings + hook deduplication
    def test_stage_checks_context_hygiene_and_hook_deduplication(self) -> None:
        # Hook delegates directly to stage_checks single source of truth
        self.assertIs(aidlc_hook.PRODUCES_FILENAME_OVERRIDES, stage_checks.PRODUCES_FILENAME_OVERRIDES)
        self.assertIs(aidlc_hook.BUILD_AND_TEST_STRATEGY_EXCLUDES, stage_checks.BUILD_AND_TEST_STRATEGY_EXCLUDES)
        self.assertEqual(aidlc_hook.produces_to_filename("traceability"), "traceability.json")

        # Seed stage definition and deliverable
        stage_dir = self.tmp / ".agents" / "workflows" / "stages" / "inception"
        stage_dir.mkdir(parents=True)
        (stage_dir / "requirements-analysis.md").write_text(
            "---\nslug: requirements-analysis\nphase: inception\nproduces:\n  - requirements\n---\n# Req\n",
            encoding="utf-8",
        )
        (self.record / "inception" / "requirements-analysis" / "requirements.md").write_text(
            "# Requirements\n## FR1\n- Must work.\n", encoding="utf-8"
        )
        # Oversized brief.md (>35 lines) and decisions.md (>60 rows)
        (self.record / "brief.md").write_text("\n".join(f"line {i}" for i in range(42)), encoding="utf-8")
        dec_rows = [
            "# Decisions",
            "| ID | Topic | Decision | Source Stage | Status |",
            "|---|---|---|---|---|",
        ] + [f"| D-{i:02d} | T{i} | Dec {i} | req | confirmed |" for i in range(65)]
        (self.record / "decisions.md").write_text("\n".join(dec_rows), encoding="utf-8")

        res = stage_checks.check_stage(self.tmp, self.record, "requirements-analysis")
        self.assertTrue(res["ok"])  # Advisory only — never blocks!
        self.assertTrue(any("brief.md has 42 lines" in w for w in res["warnings"]))
        self.assertTrue(any("decisions.md has 65 rows" in w for w in res["warnings"]))

    # FR3.1 & NFR1/NFR3: Local parsers, disk, pressure classification, speed
    def test_host_resources_parsers_pressure_and_local_probe(self) -> None:
        linux_mem = "MemTotal:       16384000 kB\nMemFree:         1024000 kB\nMemAvailable:    4096000 kB\n"
        tot, avail = host_resources.parse_proc_meminfo(linux_mem)
        self.assertEqual(tot, 16000)
        self.assertEqual(avail, 4000)

        mac_vm = (
            "Mach Virtual Memory Statistics: (page size of 16384 bytes)\n"
            "Pages free:                               10000.\n"
            "Pages inactive:                           20000.\n"
            "Pages speculative:                         2000.\n"
            "Pages purgeable:                           4000.\n"
        )
        mtot, mavail = host_resources.parse_macos_vm_stat(mac_vm, 16 * 1024 * 1024 * 1024)
        self.assertEqual(mtot, 16384)
        self.assertEqual(mavail, (36000 * 16384) // (1024 * 1024))

        cfg = dict(host_resources.DEFAULT_RESOURCE_CONFIG)
        ok_p = host_resources.classify_pressure(
            cpu_cores=8, load_1m=2.0, ram_total_mb=16384, ram_available_mb=8192, disk_used_pct=50.0, cfg=cfg
        )
        self.assertEqual(ok_p["pressure"], "ok")
        self.assertEqual(ok_p["badges"], [])
        self.assertEqual(ok_p["recommended_concurrency"], 4)

        disk_p = host_resources.classify_pressure(
            cpu_cores=8, load_1m=1.0, ram_total_mb=16384, ram_available_mb=8192, disk_used_pct=92.0, cfg=cfg
        )
        self.assertEqual(disk_p["pressure"], "elevated")
        self.assertEqual(disk_p["badges"], ["DISK!"])
        self.assertEqual(disk_p["recommended_concurrency"], 2)

        high_p = host_resources.classify_pressure(
            cpu_cores=4, load_1m=8.0, ram_total_mb=8192, ram_available_mb=512, disk_used_pct=97.0, cfg=cfg
        )
        self.assertEqual(high_p["pressure"], "high")
        self.assertEqual(set(high_p["badges"]), {"CPU!", "RAM!", "DISK!"})
        self.assertEqual(high_p["recommended_concurrency"], 1)

        t0 = time.monotonic()
        local = host_resources.probe_local_resources(self.tmp)
        elapsed_ms = (time.monotonic() - t0) * 1000.0
        self.assertEqual(local["status"], "ok")
        self.assertGreaterEqual(local["cpu_cores"], 1)
        self.assertIsNotNone(local["disk_total_gb"])
        self.assertGreaterEqual(local["recommended_concurrency"], 1)
        self.assertLess(elapsed_ms, 500.0)

    # FR3.1 & NFR2: Remote SSH, Docker, Kubectl probes & fail-open behavior
    def test_remote_ssh_and_tool_probes_and_fail_open(self) -> None:
        sample_remote = (
            "OS=Linux\n"
            "CORES=4\n"
            "LOAD=10:00:00 up 5 days,  1 user,  load average: 6.40, 5.10, 4.20\n"
            "MEM_MB=8192,900\n"
            "DISK_KB=104857600,5242880,95%\n"
        )
        parsed = host_resources.parse_remote_probe_output("prod-box", sample_remote, host_resources.DEFAULT_RESOURCE_CONFIG)
        self.assertEqual(parsed["status"], "ok")
        self.assertEqual(parsed["cpu_cores"], 4)
        self.assertEqual(parsed["load_1m"], 6.4)
        self.assertEqual(parsed["ram_total_mb"], 8192)
        self.assertEqual(parsed["ram_available_mb"], 900)
        self.assertEqual(parsed["disk_used_pct"], 95.0)
        self.assertEqual(parsed["pressure"], "high")
        self.assertEqual(parsed["recommended_concurrency"], 1)

        # Reject option-injection SSH target cleanly
        bad = host_resources.probe_ssh_host("-oProxyCommand=evil")
        self.assertEqual(bad["status"], "unavailable")

        # Timeout degrades fail-open
        with mock.patch("lib.host_resources.shutil.which", return_value="/usr/bin/ssh"), mock.patch(
            "lib.host_resources.subprocess.run", side_effect=subprocess.TimeoutExpired(cmd="ssh", timeout=3)
        ):
            timed_out = host_resources.probe_ssh_host("slow-host", timeout=2)
        self.assertEqual(timed_out["status"], "unavailable")
        self.assertTrue(any("timed out" in a for a in timed_out["advisories"]))

        # Mocked kubectl top nodes triggers RAM! advisory
        fake_k = subprocess.CompletedProcess(
            args=["kubectl"], returncode=0, stdout="node-a 500m 25% 15Gi 92%\nnode-b 200m 10% 4Gi 30%\n", stderr=""
        )
        with mock.patch("lib.host_resources.shutil.which", return_value="/usr/local/bin/kubectl"), mock.patch(
            "lib.host_resources.subprocess.run", return_value=fake_k
        ):
            k_res = host_resources.probe_tool_resources("kubectl")
        self.assertEqual(k_res["status"], "ok")
        self.assertEqual(k_res["pressure"], "elevated")
        self.assertIn("RAM!", k_res["badges"])

        # CLI `resources --json` exits 0
        cli_res = run_cli(self.tmp, "resources", "--json")
        self.assertEqual(cli_res.returncode, 0, cli_res.stderr)
        data = json.loads(cli_res.stdout)
        self.assertIn("local", data)
        self.assertEqual(data["local"]["status"], "ok")

    # FR4.1-FR4.3: Intent-scoped usage tagging, filtering, soft budget & statusline
    def test_usage_intent_tagging_filtering_and_soft_budget(self) -> None:
        tp = self.tmp / "t1.jsonl"
        tp.write_text(
            json.dumps({"model": "gemini-3-pro", "usage": {"input_tokens": 6000, "output_tokens": 2000}}) + "\n",
            encoding="utf-8",
        )
        added = usage_ledger.fold_transcript(self.tmp, "antigravity", {"transcript_path": str(tp)})
        self.assertEqual(added, 1)

        # Verify row carries space, intent, phase, stage
        ledger = self.tmp / "aidlc" / ".aidlc-usage.jsonl"
        rows = [json.loads(ln) for ln in ledger.read_text(encoding="utf-8").splitlines() if ln.strip()]
        self.assertEqual(rows[0]["space"], "default")
        self.assertEqual(rows[0]["intent"], "261226-demo")
        self.assertEqual(rows[0]["phase"], "inception")
        self.assertEqual(rows[0]["stage"], "requirements-analysis")

        # Append a second intent's row + a legacy untagged row
        with ledger.open("a", encoding="utf-8") as fh:
            fh.write(
                json.dumps(
                    {
                        "timestamp": "2026-12-26T00:00:00Z",
                        "harness": "claude",
                        "intent": "261225-other",
                        "model": "claude-sonnet-4",
                        "phase": "construction",
                        "input_tokens": 10000,
                        "output_tokens": 1000,
                        "cache_read_tokens": 0,
                        "estimated_usd": 0.045,
                    }
                )
                + "\n"
            )
            fh.write(
                json.dumps(
                    {
                        "timestamp": "2026-12-24T00:00:00Z",
                        "harness": "claude",
                        "model": "claude-sonnet-4",
                        "phase": "inception",
                        "input_tokens": 500,
                        "output_tokens": 100,
                        "cache_read_tokens": 0,
                        "estimated_usd": 0.003,
                    }
                )
                + "\n"
            )

        # Configure soft token budget of 5000 tokens
        cfg_dir = self.tmp / ".agents" / "hooks"
        cfg_dir.mkdir(parents=True, exist_ok=True)
        (cfg_dir / "config.json").write_text(
            json.dumps({"resources": {"budget_tokens": 5000}}), encoding="utf-8"
        )

        # Intent-filtered CLI usage returns only 261226-demo (8000 tokens) + budget advisory
        r_int = run_cli(self.tmp, "usage", "--intent", "261226-demo", "--json")
        self.assertEqual(r_int.returncode, 0, r_int.stderr)
        u_int = json.loads(r_int.stdout)
        self.assertEqual(u_int["total_tokens"], 8000)
        self.assertTrue(u_int["budget"]["exceeded"])
        self.assertTrue(u_int["advisories"])

        # All-intents CLI usage returns combined 19600 tokens (including legacy row)
        r_all = run_cli(self.tmp, "usage", "--all-intents", "--json")
        self.assertEqual(r_all.returncode, 0, r_all.stderr)
        self.assertEqual(json.loads(r_all.stdout)["total_tokens"], 19600)

        # Statusline surfaces BUDGET! when budget is exceeded
        sl = usage_ledger.render_statusline(self.tmp)
        self.assertIn("BUDGET!", sl)


if __name__ == "__main__":
    unittest.main()
