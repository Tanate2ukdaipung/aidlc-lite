#!/usr/bin/env python3
"""Unit tests for AI-DLC Lite v0.2.0 universal Python 3 hooks and adapters."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
HOOK_SCRIPT = REPO_ROOT / ".agents" / "hooks" / "aidlc_hook.py"
ENABLE_SCRIPT = REPO_ROOT / ".agents" / "hooks" / "enable.py"
ADAPTERS_DIR = REPO_ROOT / ".agents" / "hooks" / "adapters"


def invoke_hook(
    harness: str,
    event: str,
    payload: dict,
    env_extra: dict | None = None,
) -> tuple[int, dict, str]:
    env = dict(os.environ)
    env.pop("AIDLC_HOOK_MODE", None)
    env.pop("AIDLC_DISABLE_HOOKS", None)
    env.pop("AIDLC_ALLOW_DESTRUCTIVE", None)
    if env_extra:
        env.update(env_extra)
    proc = subprocess.run(
        [sys.executable, str(HOOK_SCRIPT), "--harness", harness, "--event", event],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        env=env,
        check=False,
    )
    out = json.loads(proc.stdout.strip()) if proc.stdout.strip() else {}
    return proc.returncode, out, proc.stderr


def read_all_audit_text(record_dir: Path) -> str:
    parts: list[str] = []
    legacy = record_dir / "audit.md"
    if legacy.is_file():
        parts.append(legacy.read_text(encoding="utf-8"))
    shards_dir = record_dir / "audit"
    if shards_dir.is_dir():
        for shard in sorted(shards_dir.glob("*.md")):
            parts.append(shard.read_text(encoding="utf-8"))
    return "\n".join(parts)


class TestAidlcLiteHooks(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="aidlc-lite-hook-test-"))
        # Minimal workspace tree with hooks config + active intent
        (self.tmp / ".agents" / "hooks").mkdir(parents=True)
        shutil.copy2(REPO_ROOT / ".agents" / "hooks" / "config.json", self.tmp / ".agents" / "hooks" / "config.json")
        (self.tmp / "aidlc").mkdir(parents=True)
        (self.tmp / "aidlc" / "active-space").write_text("default\n", encoding="utf-8")
        self.record = self.tmp / "aidlc" / "spaces" / "default" / "intents" / "demo-20261129"
        self.record.mkdir(parents=True)
        (self.tmp / "aidlc" / "spaces" / "default" / "intents" / "active-intent").write_text(
            "demo-20261129\n", encoding="utf-8"
        )
        (self.record / "aidlc-state.md").write_text(
            "\n".join(
                [
                    "# AI-DLC State Tracking",
                    "## Project Information",
                    "- **Scope**: express",
                    "## Scope Configuration",
                    "- **Depth**: Minimal",
                    "## Stage Progress",
                    "- [-] code-generation — EXECUTE",
                    "## Current Status",
                    "- **Lifecycle Phase**: CONSTRUCTION",
                    "- **Current Stage**: code-generation",
                    "- **Next Stage**: build-and-test",
                    "- **Status**: Running",
                    "",
                ]
            ),
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_all_adapter_json_files_valid(self) -> None:
        json_files = list(ADAPTERS_DIR.rglob("*.json")) + list(ADAPTERS_DIR.rglob("*.kiro.hook"))
        self.assertGreaterEqual(len(json_files), 9)
        for jf in json_files:
            data = json.loads(jf.read_text(encoding="utf-8"))
            self.assertIsInstance(data, dict, f"Invalid JSON object in {jf}")
        # Root .agents/hooks.json also valid
        root_hooks = json.loads((REPO_ROOT / ".agents" / "hooks.json").read_text(encoding="utf-8"))
        self.assertIn("aidlc-lite", root_hooks)

    def test_session_resume_all_harnesses(self) -> None:
        cases = [
            ("antigravity", {"cwd": str(self.tmp), "workspacePaths": [str(self.tmp)]}),
            ("claude", {"cwd": str(self.tmp), "source": "resume"}),
            ("codex", {"cwd": str(self.tmp)}),
            ("cursor", {"cwd": str(self.tmp), "hook_event_name": "sessionStart"}),
            ("copilot", {"cwd": str(self.tmp)}),
            ("kiro-ide", {"cwd": str(self.tmp)}),
            ("kiro-cli", {"cwd": str(self.tmp)}),
            ("opencode", {"cwd": str(self.tmp)}),
        ]
        for harness, payload in cases:
            code, out, _ = invoke_hook(harness, "session-start", payload)
            self.assertEqual(code, 0, f"{harness} failed session-start")
            if harness == "antigravity":
                msg = out["injectSteps"][0]["systemMessage"]["systemMessage"]
            elif harness == "cursor":
                msg = out["additional_context"]
            else:
                msg = out["additionalContext"]
            self.assertIn("demo-20261129", msg, f"{harness} missing intent in resume context")
            self.assertIn("code-generation", msg, f"{harness} missing stage in resume context")

        audit_text = read_all_audit_text(self.record)
        self.assertIn("Event: SESSION_STARTED", audit_text)
        self.assertIn("Event: SESSION_RESUMED", audit_text)

    def test_audit_write_and_advisory_sensors(self) -> None:
        req_dir = self.record / "inception" / "requirements-analysis"
        req_dir.mkdir(parents=True)
        req_file = req_dir / "requirements.md"
        # Intentionally trigger sensors: no H1, TBD placeholder, unbalanced fence, no FR/NFR ID
        req_file.write_text("## Overview\nTBD\n```mermaid\ngraph TD\nA-->B\n", encoding="utf-8")

        code, out, _ = invoke_hook(
            "claude",
            "post-tool",
            {"cwd": str(self.tmp), "tool_name": "Write", "tool_input": {"file_path": str(req_file)}},
        )
        self.assertEqual(code, 0)
        ctx = out.get("additionalContext", "")
        self.assertIn("missing top-level H1", ctx)
        self.assertIn("unbalanced Markdown/Mermaid", ctx)
        self.assertIn("unresolved placeholder", ctx)
        self.assertIn("FR/NFR", ctx)

        audit_text = read_all_audit_text(self.record)
        self.assertIn("Event: ARTIFACT_UPDATED", audit_text)

        # Clean deliverable produces no sensor warnings
        req_file.write_text("# Requirements\n\n## Functional Requirements\n- FR1: Health endpoint\n", encoding="utf-8")
        code2, out2, _ = invoke_hook(
            "antigravity",
            "post-tool",
            {
                "cwd": str(self.tmp),
                "toolCall": {"name": "write_file", "args": {"Path": str(req_file)}},
            },
        )
        self.assertEqual(code2, 0)
        self.assertEqual(out2, {})

    def test_plan_approval_guard_advisory_and_strict(self) -> None:
        src_file = self.tmp / "src" / "app.py"
        # Advisory mode: warns, exits 0
        code, out, _ = invoke_hook(
            "antigravity",
            "pre-tool",
            {
                "cwd": str(self.tmp),
                "toolCall": {"name": "write_file", "args": {"Path": str(src_file)}},
            },
        )
        self.assertEqual(code, 0)
        self.assertEqual(out.get("decision"), "allow")
        self.assertIn("Plan Approval required", out.get("reason", ""))

        # Strict mode (Antigravity -> decision: deny, exit 0)
        code_s, out_s, _ = invoke_hook(
            "antigravity",
            "pre-tool",
            {
                "cwd": str(self.tmp),
                "toolCall": {"name": "write_file", "args": {"Path": str(src_file)}},
            },
            env_extra={"AIDLC_HOOK_MODE": "strict"},
        )
        self.assertEqual(code_s, 0)
        self.assertEqual(out_s.get("decision"), "deny")

        # Strict mode (Claude -> decision: block, exit 2)
        code_c, out_c, _ = invoke_hook(
            "claude",
            "pre-tool",
            {"cwd": str(self.tmp), "tool_name": "Write", "tool_input": {"file_path": str(src_file)}},
            env_extra={"AIDLC_HOOK_MODE": "strict"},
        )
        self.assertEqual(code_c, 2)
        self.assertEqual(out_c.get("decision"), "block")

        # Strict mode (Cursor -> permission: deny, exit 2)
        code_cur, out_cur, _ = invoke_hook(
            "cursor",
            "pre-tool",
            {"cwd": str(self.tmp), "tool_name": "edit_file", "file_path": str(src_file)},
            env_extra={"AIDLC_HOOK_MODE": "strict"},
        )
        self.assertEqual(code_cur, 2)
        self.assertEqual(out_cur.get("permission"), "deny")

        # Writing inside aidlc/ is ALWAYS allowed even in strict mode
        plan_dir = self.record / "construction" / "code-generation"
        plan_dir.mkdir(parents=True)
        plan_file = plan_dir / "code-generation-plan.md"
        code_ok, out_ok, _ = invoke_hook(
            "claude",
            "pre-tool",
            {"cwd": str(self.tmp), "tool_name": "Write", "tool_input": {"file_path": str(plan_file)}},
            env_extra={"AIDLC_HOOK_MODE": "strict"},
        )
        self.assertEqual(code_ok, 0)

        # Once plan + Approve Plan exist, src edits are allowed in strict mode
        plan_file.write_text("# Plan\n## Steps\n- Build app\n", encoding="utf-8")
        (plan_dir / "code-generation-questions.md").write_text(
            "## Plan Approval\n[Answer]: Approve Plan\n", encoding="utf-8"
        )
        code_pass, out_pass, _ = invoke_hook(
            "claude",
            "pre-tool",
            {"cwd": str(self.tmp), "tool_name": "Write", "tool_input": {"file_path": str(src_file)}},
            env_extra={"AIDLC_HOOK_MODE": "strict"},
        )
        self.assertEqual(code_pass, 0)
        self.assertEqual(out_pass, {})

    def test_safety_guard_and_override(self) -> None:
        # Strict blocks destructive command
        code, out, _ = invoke_hook(
            "kiro-ide",
            "pre-tool",
            {"cwd": str(self.tmp), "toolName": "execute_bash", "toolInput": {"command": "rm -rf aidlc/"}},
            env_extra={"AIDLC_HOOK_MODE": "strict"},
        )
        self.assertEqual(code, 2)
        self.assertEqual(out.get("decision"), "block")

        # Override allows it
        code2, _, _ = invoke_hook(
            "kiro-ide",
            "pre-tool",
            {"cwd": str(self.tmp), "toolName": "execute_bash", "toolInput": {"command": "rm -rf aidlc/"}},
            env_extra={"AIDLC_HOOK_MODE": "strict", "AIDLC_ALLOW_DESTRUCTIVE": "1"},
        )
        self.assertEqual(code2, 0)

    def test_checkpoint_and_off_mode(self) -> None:
        code, _, _ = invoke_hook("claude", "pre-compact", {"cwd": str(self.tmp)})
        self.assertEqual(code, 0)
        self.assertTrue((self.record / ".aidlc-recovery.md").is_file())

        code2, _, _ = invoke_hook("claude", "subagent-stop", {"cwd": str(self.tmp), "subagent_type": "aidlc-developer-agent"})
        self.assertEqual(code2, 0)

        code3, _, _ = invoke_hook("claude", "session-end", {"cwd": str(self.tmp), "reason": "exit"})
        self.assertEqual(code3, 0)

        audit = read_all_audit_text(self.record)
        self.assertIn("Event: SESSION_COMPACTED", audit)
        self.assertIn("Event: SUBAGENT_COMPLETED", audit)
        self.assertIn("Event: SESSION_ENDED", audit)

        # Off mode produces no-op even on strict destructive command
        code_off, out_off, _ = invoke_hook(
            "claude",
            "pre-tool",
            {"cwd": str(self.tmp), "tool_name": "Bash", "tool_input": {"command": "git push --force"}},
            env_extra={"AIDLC_HOOK_MODE": "off"},
        )
        self.assertEqual(code_off, 0)
        self.assertEqual(out_off, {})

    def test_enable_script_safe_merge_and_uninstall(self) -> None:
        # Copy .agents/hooks into temp repo to test enable.py end-to-end safely
        shutil.copytree(REPO_ROOT / ".agents" / "hooks", self.tmp / ".agents" / "hooks", dirs_exist_ok=True)
        # Seed existing user hook in .claude/settings.json
        claude_settings = self.tmp / ".claude" / "settings.json"
        claude_settings.parent.mkdir(parents=True)
        claude_settings.write_text(
            json.dumps(
                {
                    "customKey": True,
                    "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "echo user"}]}]},
                }
            ),
            encoding="utf-8",
        )
        enabler = self.tmp / ".agents" / "hooks" / "enable.py"
        res = subprocess.run([sys.executable, str(enabler), "all", "--mode", "strict"], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stderr)

        merged = json.loads(claude_settings.read_text(encoding="utf-8"))
        self.assertTrue(merged["customKey"])
        self.assertEqual(len(merged["hooks"]["PreToolUse"]), 2)
        self.assertTrue((self.tmp / ".codex" / "hooks.json").is_file())
        self.assertTrue((self.tmp / ".cursor" / "hooks.json").is_file())
        self.assertTrue((self.tmp / ".github" / "hooks" / "aidlc.json").is_file())
        self.assertTrue((self.tmp / ".kiro" / "hooks" / "aidlc-lite-pre-tool.json").is_file())
        self.assertTrue((self.tmp / ".kiro" / "hooks" / "aidlc-lite.kiro.hook").is_file())
        self.assertTrue((self.tmp / ".opencode" / "plugin" / "aidlc-lite.ts").is_file())

        # Uninstall all preserves pre-existing user hook in .claude/settings.json
        res_u = subprocess.run([sys.executable, str(enabler), "all", "--uninstall"], capture_output=True, text=True, check=False)
        self.assertEqual(res_u.returncode, 0, res_u.stderr)
        after = json.loads(claude_settings.read_text(encoding="utf-8"))
        self.assertTrue(after["customKey"])
        self.assertEqual(len(after["hooks"]["PreToolUse"]), 1)
        self.assertIn("echo user", json.dumps(after["hooks"]["PreToolUse"]))
        self.assertFalse((self.tmp / ".github" / "hooks" / "aidlc.json").exists())
        self.assertFalse((self.tmp / ".opencode" / "plugin" / "aidlc-lite.ts").exists())

    def test_sync_gitignore_greenfield_brownfield_and_idempotent(self) -> None:
        shutil.copytree(REPO_ROOT / ".agents" / "hooks", self.tmp / ".agents" / "hooks", dirs_exist_ok=True)
        enabler = self.tmp / ".agents" / "hooks" / "enable.py"
        gi = self.tmp / ".gitignore"

        # 1. Greenfield: creates common defaults + managed block + user section
        r1 = subprocess.run([sys.executable, str(enabler), "--sync-gitignore"], capture_output=True, text=True, check=False)
        self.assertEqual(r1.returncode, 0, r1.stderr)
        self.assertIn("created .gitignore", r1.stdout)
        txt1 = gi.read_text(encoding="utf-8")
        self.assertIn("__pycache__/", txt1)
        self.assertIn("aidlc/active-space", txt1)
        self.assertIn("# <<< aidlc-lite managed <<<", txt1)

        # 2. Idempotent: second run makes no change
        r2 = subprocess.run([sys.executable, str(enabler), "--sync-gitignore"], capture_output=True, text=True, check=False)
        self.assertEqual(r2.returncode, 0)
        self.assertIn("already up to date", r2.stdout)

        # 3. Brownfield: existing custom rules preserved, managed block appended
        gi.write_text("# My custom app ignores\ncustom-build/\nmy-secret.key\n", encoding="utf-8")
        r3 = subprocess.run([sys.executable, str(enabler), "--sync-gitignore"], capture_output=True, text=True, check=False)
        self.assertEqual(r3.returncode, 0)
        self.assertIn("appended aidlc-lite managed block", r3.stdout)
        txt3 = gi.read_text(encoding="utf-8")
        self.assertTrue(txt3.startswith("# My custom app ignores\ncustom-build/\nmy-secret.key\n"))
        self.assertIn("aidlc/spaces/*/intents/*/.aidlc-*", txt3)

        # 4. Upgrade stale managed block while preserving rules above AND below
        stale = (
            "top-user-rule/\n"
            "# >>> aidlc-lite managed (do not edit inside; sync via `python3 .agents/hooks/enable.py --sync-gitignore`) >>>\n"
            "old-stale-entry\n"
            "# <<< aidlc-lite managed <<<\n"
            "bottom-user-rule/\n"
        )
        gi.write_text(stale, encoding="utf-8")
        r4 = subprocess.run([sys.executable, str(enabler), "--sync-gitignore"], capture_output=True, text=True, check=False)
        self.assertEqual(r4.returncode, 0)
        self.assertIn("updated aidlc-lite managed block", r4.stdout)
        txt4 = gi.read_text(encoding="utf-8")
        self.assertIn("top-user-rule/\n", txt4)
        self.assertIn("\nbottom-user-rule/\n", txt4)
        self.assertNotIn("old-stale-entry", txt4)
        self.assertIn("aidlc/diagnostics/", txt4)

    def test_gate_readiness_detects_missing_produces_and_strategy_filter(self) -> None:
        shutil.copytree(REPO_ROOT / ".agents" / "workflows" / "stages", self.tmp / ".agents" / "workflows" / "stages")
        state_file = self.record / "aidlc-state.md"

        # 1. intent-capture missing stakeholder-map.md -> advisory warns, strict blocks
        ic_dir = self.record / "ideation" / "intent-capture"
        ic_dir.mkdir(parents=True)
        (ic_dir / "intent-statement.md").write_text("# Intent\n## Summary\nDemo\n", encoding="utf-8")
        (ic_dir / "intent-capture-questions.md").write_text("# Questions\n", encoding="utf-8")

        payload_ic = {
            "cwd": str(self.tmp),
            "toolCall": {
                "name": "edit_file",
                "args": {"Path": str(state_file), "Replacement": "- [?] intent-capture — EXECUTE"},
            },
        }
        code_adv, out_adv, _ = invoke_hook("antigravity", "pre-tool", payload_ic)
        self.assertEqual(code_adv, 0)
        self.assertEqual(out_adv.get("decision"), "allow")
        self.assertIn("stakeholder-map.md", out_adv.get("reason", ""))

        code_str, out_str, _ = invoke_hook(
            "antigravity", "pre-tool", payload_ic, env_extra={"AIDLC_HOOK_MODE": "strict"}
        )
        self.assertEqual(code_str, 0)
        self.assertEqual(out_str.get("decision"), "deny")
        self.assertIn("stakeholder-map.md", out_str.get("reason", ""))

        # Once stakeholder-map.md exists, strict allows [?]
        (ic_dir / "stakeholder-map.md").write_text("# Stakeholders\n## Roles\n- Dev\n", encoding="utf-8")
        code_ok, out_ok, _ = invoke_hook(
            "antigravity", "pre-tool", payload_ic, env_extra={"AIDLC_HOOK_MODE": "strict"}
        )
        self.assertEqual(code_ok, 0)
        self.assertEqual(out_ok.get("decision"), "allow")

        # 2. build-and-test with Test Strategy: Minimal -> requires 4 core files, NOT performance/security/integration
        state_file.write_text(
            state_file.read_text(encoding="utf-8") + "\n- **Test Strategy**: Minimal\n",
            encoding="utf-8",
        )
        bt_dir = self.record / "construction" / "build-and-test"
        bt_dir.mkdir(parents=True)
        (bt_dir / "test-results.md").write_text("# Results\n## Summary\nPASS\n", encoding="utf-8")
        (bt_dir / "cross-unit-traceability.md").write_text("# Trace\n## Matrix\nOK\n", encoding="utf-8")

        payload_bt = {
            "cwd": str(self.tmp),
            "tool_name": "Edit",
            "tool_input": {"file_path": str(state_file), "new_string": "- [?] build-and-test — EXECUTE"},
        }
        code_bt1, out_bt1, _ = invoke_hook(
            "claude", "pre-tool", payload_bt, env_extra={"AIDLC_HOOK_MODE": "strict"}
        )
        self.assertEqual(code_bt1, 2)
        self.assertIn("build-instructions.md", out_bt1.get("reason", ""))
        self.assertIn("build-and-test-summary.md", out_bt1.get("reason", ""))
        self.assertNotIn("performance-test-instructions.md", out_bt1.get("reason", ""))

        # Add the 2 missing Minimal deliverables -> strict now passes without performance/security files
        (bt_dir / "build-instructions.md").write_text("# Build\n## Steps\nrun\n", encoding="utf-8")
        (bt_dir / "build-and-test-summary.md").write_text("# Summary\n## Readiness\nPASS\n", encoding="utf-8")
        code_bt2, out_bt2, _ = invoke_hook(
            "claude", "pre-tool", payload_bt, env_extra={"AIDLC_HOOK_MODE": "strict"}
        )
        self.assertEqual(code_bt2, 0)
        self.assertEqual(out_bt2, {})

    def test_traceability_json_sensor_validation(self) -> None:
        cg_dir = self.record / "construction" / "code-generation"
        cg_dir.mkdir(parents=True)
        trace = cg_dir / "traceability.json"

        # Broken target path triggers advisory sensor
        trace.write_text(
            json.dumps({"stage": "code-generation", "entries": [{"id": "FR1", "target": "src/missing.py", "status": "OK"}]}),
            encoding="utf-8",
        )
        code, out, _ = invoke_hook(
            "claude", "post-tool", {"cwd": str(self.tmp), "tool_name": "Write", "tool_input": {"file_path": str(trace)}}
        )
        self.assertEqual(code, 0)
        self.assertIn("src/missing.py", out.get("additionalContext", ""))

        # Valid existing target path passes cleanly
        (self.tmp / "src").mkdir(parents=True, exist_ok=True)
        (self.tmp / "src" / "real.py").write_text("print('ok')\n", encoding="utf-8")
        trace.write_text(
            json.dumps({"stage": "code-generation", "entries": [{"id": "FR1", "target": "src/real.py", "status": "OK"}]}),
            encoding="utf-8",
        )
        code2, out2, _ = invoke_hook(
            "claude", "post-tool", {"cwd": str(self.tmp), "tool_name": "Write", "tool_input": {"file_path": str(trace)}}
        )
        self.assertEqual(code2, 0)
        self.assertEqual(out2, {})

    def test_gate_readiness_reverse_engineering_codekb(self) -> None:
        shutil.copytree(REPO_ROOT / ".agents" / "workflows" / "stages", self.tmp / ".agents" / "workflows" / "stages")
        state_file = self.record / "aidlc-state.md"
        payload_re = {
            "cwd": str(self.tmp),
            "toolCall": {
                "name": "edit_file",
                "args": {"Path": str(state_file), "Replacement": "- [?] reverse-engineering — EXECUTE"},
            },
        }
        # 1. No codekb/<repo>/ yet -> strict denies
        c1, o1, _ = invoke_hook("antigravity", "pre-tool", payload_re, env_extra={"AIDLC_HOOK_MODE": "strict"})
        self.assertEqual(c1, 0)
        self.assertEqual(o1.get("decision"), "deny")
        self.assertIn("missing CodeKB directory", o1.get("reason", ""))

        # 2. Partial CodeKB (8 of 9 files) -> strict denies naming missing file
        repo_kb = self.tmp / "aidlc" / "spaces" / "default" / "codekb" / "demo-repo"
        repo_kb.mkdir(parents=True)
        re_files = [
            "business-overview.md",
            "architecture.md",
            "code-structure.md",
            "api-documentation.md",
            "component-inventory.md",
            "technology-stack.md",
            "dependencies.md",
            "code-quality-assessment.md",
            "reverse-engineering-timestamp.md",
        ]
        for fname in re_files[:-1]:
            (repo_kb / fname).write_text(f"# {fname}\n## Summary\nOK\n", encoding="utf-8")

        c2, o2, _ = invoke_hook("antigravity", "pre-tool", payload_re, env_extra={"AIDLC_HOOK_MODE": "strict"})
        self.assertEqual(c2, 0)
        self.assertEqual(o2.get("decision"), "deny")
        self.assertIn("reverse-engineering-timestamp.md", o2.get("reason", ""))

        # 3. All 9 CodeKB files present -> strict allows
        (repo_kb / re_files[-1]).write_text("# Timestamp\n## Scope\nFull\n", encoding="utf-8")
        c3, o3, _ = invoke_hook("antigravity", "pre-tool", payload_re, env_extra={"AIDLC_HOOK_MODE": "strict"})
        self.assertEqual(c3, 0)
        self.assertEqual(o3.get("decision"), "allow")

    def test_adapters_work_from_nested_subfolder_and_fail_open(self) -> None:
        # Install full hooks directory + all 8 adapters into temp repo
        shutil.copytree(REPO_ROOT / ".agents" / "hooks", self.tmp / ".agents" / "hooks", dirs_exist_ok=True)
        enabler = self.tmp / ".agents" / "hooks" / "enable.py"
        r_en = subprocess.run(
            [sys.executable, str(enabler), "all", "--mode", "advisory"],
            cwd=str(self.tmp),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(r_en.returncode, 0, r_en.stderr)

        # 1. --check-hook-paths passes across all 8 installed harnesses
        r_chk = subprocess.run(
            [sys.executable, str(enabler), "--check-hook-paths"],
            cwd=str(self.tmp),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(r_chk.returncode, 0, r_chk.stdout + r_chk.stderr)

        # 2. Exact repro: run Claude PreToolUse command from deep intent subfolder WITHOUT CLAUDE_PROJECT_DIR
        claude_cfg = json.loads((self.tmp / ".claude" / "settings.json").read_text(encoding="utf-8"))
        claude_pre_cmd = claude_cfg["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
        deep_dir = self.record / "inception" / "requirements-analysis"
        deep_dir.mkdir(parents=True)

        env_clean = dict(os.environ)
        env_clean.pop("CLAUDE_PROJECT_DIR", None)
        env_clean.pop("AIDLC_HOOK_MODE", None)
        env_clean.pop("AIDLC_WORKSPACE_ROOT", None)

        res_sub = subprocess.run(
            claude_pre_cmd,
            shell=True,
            cwd=str(deep_dir),
            input=json.dumps({"cwd": str(deep_dir), "tool_name": "Bash", "tool_input": {"command": "ls"}}),
            text=True,
            capture_output=True,
            env=env_clean,
            check=False,
        )
        self.assertEqual(res_sub.returncode, 0, f"Claude hook failed from subfolder: {res_sub.stderr}")

        # 3. Same Claude command in strict mode STILL blocks destructive command (exit 2) from deep subfolder
        env_strict = dict(env_clean)
        env_strict["AIDLC_HOOK_MODE"] = "strict"
        res_blk = subprocess.run(
            claude_pre_cmd,
            shell=True,
            cwd=str(deep_dir),
            input=json.dumps({"cwd": str(deep_dir), "tool_name": "Bash", "tool_input": {"command": "rm -rf aidlc/"}}),
            text=True,
            capture_output=True,
            env=env_strict,
            check=False,
        )
        self.assertEqual(res_blk.returncode, 2, "Strict safety-guard should still block with exit 2")

        # 4. Fail-open: running Claude PreToolUse outside any repo (e.g. /tmp) NEVER exits 2
        isolated_dir = Path(tempfile.mkdtemp(prefix="aidlc-no-repo-"))
        try:
            res_missing = subprocess.run(
                claude_pre_cmd,
                shell=True,
                cwd=str(isolated_dir),
                input=json.dumps({"cwd": str(isolated_dir), "tool_name": "Bash", "tool_input": {"command": "ls"}}),
                text=True,
                capture_output=True,
                env=env_clean,
                check=False,
            )
            self.assertEqual(res_missing.returncode, 0, f"Missing hook must fail open (exit 0), got {res_missing.returncode}")

            # Antigravity PreToolUse also returns valid allow JSON when script missing
            agy_cfg = json.loads((self.tmp / ".agents" / "hooks.json").read_text(encoding="utf-8"))
            agy_pre_cmd = agy_cfg["aidlc-lite"]["PreToolUse"][0]["hooks"][0]["command"]
            res_agy_missing = subprocess.run(
                agy_pre_cmd,
                shell=True,
                cwd=str(isolated_dir),
                input=json.dumps({"cwd": str(isolated_dir), "toolCall": {"name": "run_command", "args": {"CommandLine": "ls"}}}),
                text=True,
                capture_output=True,
                env=env_clean,
                check=False,
            )
            self.assertEqual(res_agy_missing.returncode, 0)
            self.assertEqual(json.loads(res_agy_missing.stdout.strip()).get("decision"), "allow")
        finally:
            shutil.rmtree(isolated_dir, ignore_errors=True)

        # 5. Legacy bare relative .claude/settings.json is flagged by --check-hook-paths and fixed by --refresh
        legacy_claude = {
            "hooks": {
                "PreToolUse": [
                    {
                        "matcher": "Write|Edit|MultiEdit|Bash",
                        "hooks": [
                            {
                                "type": "command",
                                "command": "python3 .agents/hooks/aidlc_hook.py --harness claude --event pre-tool",
                            }
                        ],
                    }
                ]
            }
        }
        (self.tmp / ".claude" / "settings.json").write_text(json.dumps(legacy_claude, indent=2), encoding="utf-8")
        r_bad = subprocess.run(
            [sys.executable, str(enabler), "--check-hook-paths"],
            cwd=str(self.tmp),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(r_bad.returncode, 1)
        self.assertIn("bare relative hook path", r_bad.stderr)

        r_fix = subprocess.run(
            [sys.executable, str(enabler), "--refresh", "--check-hook-paths"],
            cwd=str(self.tmp),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(r_fix.returncode, 0, r_fix.stdout + r_fix.stderr)


if __name__ == "__main__":
    unittest.main()
