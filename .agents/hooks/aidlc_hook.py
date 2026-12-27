#!/usr/bin/env python3
"""
AI-DLC Lite v0.7.0 — Universal Cross-Harness Hook Core (Python 3 stdlib only).

Zero external dependencies (no Bun, no pip packages, no jq).
Supports 8 industry agent harnesses:
  antigravity, claude, codex, cursor, copilot, kiro-ide, kiro-cli, opencode

Modes (via AIDLC_HOOK_MODE env var or .agents/hooks/config.json):
  - off      : no-op (pure v0.1.0 Markdown behavior)
  - advisory : (default) log audit events, inject resume context, warn on guard violations
  - strict   : enforce blocking guards (plan-approval-guard, safety-guard)

Always fails open on malformed input or unexpected runtime errors so a hook
never locks out or breaks the user's workflow.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_HOOKS_DIR = str(Path(__file__).resolve().parent)
if _HOOKS_DIR not in sys.path:
    sys.path.insert(0, _HOOKS_DIR)

from lib import audit_store, code_checks, host_resources, plan_fingerprint, stage_checks, unit_board, usage_ledger  # noqa: E402

VALID_MODES = {"off", "advisory", "strict"}
VALID_HARNESSES = {
    "auto",
    "antigravity",
    "claude",
    "codex",
    "cursor",
    "copilot",
    "kiro-ide",
    "kiro-cli",
    "opencode",
}
VALID_EVENTS = {
    "session-start",
    "pre-tool",
    "post-tool",
    "pre-compact",
    "subagent-stop",
    "session-end",
}

WRITE_TOOL_PATTERNS = (
    "write",
    "edit",
    "patch",
    "replace",
    "create_file",
    "fs_write",
    "str_replace",
    "multiedit",
    "notebookedit",
)
SHELL_TOOL_PATTERNS = (
    "bash",
    "shell",
    "run_command",
    "run_shell",
    "terminal",
    "execute",
    "exec",
)

DESTRUCTIVE_CMD_PATTERNS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(r"(?:^|[;&|]\s*)rm\s+-[a-zA-Z]*[rf][a-zA-Z]*\s+[^\n]*\b(?:aidlc|\.agents)(?:/|\b)"),
        "Destructive deletion of AI-DLC workspace files (`aidlc/` or `.agents/`).",
    ),
    (
        re.compile(r"\bgit\s+push\b[^\n]*(?:--force\b|-f\b|--force-with-lease\b)"),
        "Force-pushing git history (`git push --force`).",
    ),
    (
        re.compile(r"\bgit\s+reset\s+--hard\b"),
        "Destructive `git reset --hard` that discards uncommitted work.",
    ),
    (
        re.compile(r"\bgit\s+clean\s+-[a-zA-Z]*f"),
        "Destructive `git clean -f` that removes untracked files.",
    ),
)

TRACEABLE_DELIVERABLES = {
    "requirements.md": (r"\b(?:FR|NFR)\d+", "FR/NFR requirement IDs (e.g., FR1, NFR1)"),
    "stories.md": (r"\b(?:US|AC)[-_]?\d+", "User story / acceptance criteria IDs (e.g., US-01, AC-1)"),
    "unit-of-work.md": (r"\bUNIT[-_]?\d+", "Unit identifiers (e.g., UNIT-01)"),
}

PRODUCES_FILENAME_OVERRIDES = stage_checks.PRODUCES_FILENAME_OVERRIDES
BUILD_AND_TEST_STRATEGY_EXCLUDES = stage_checks.BUILD_AND_TEST_STRATEGY_EXCLUDES


def utc_now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_stdin_json() -> Dict[str, Any]:
    try:
        if sys.stdin is None or sys.stdin.isatty():
            return {}
        raw = sys.stdin.read()
        if not raw or not raw.strip():
            return {}
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except Exception:
        return {}


def _is_aidlc_workspace_root(path: Path) -> bool:
    """Match genuine AI-DLC workspace roots without tripping on unrelated `src/aidlc/` dirs."""
    return (
        (path / ".agents" / "hooks" / "config.json").is_file()
        or (path / ".agents" / "hooks" / "aidlc_hook.py").is_file()
        or (path / ".agents" / "rules" / "aidlc-core.md").is_file()
        or (path / "aidlc" / "spaces").is_dir()
    )


def resolve_workspace_root(payload: Dict[str, Any]) -> Path:
    candidates: List[str] = []

    # 1. Explicit override env var
    explicit_env = os.environ.get("AIDLC_WORKSPACE_ROOT")
    if explicit_env and explicit_env.strip():
        candidates.append(explicit_env.strip())

    # 2. Explicit workspace/project root fields from hook payload
    for key in ("project_dir", "projectDir", "workspaceRoot", "workspace_root"):
        val = payload.get(key)
        if isinstance(val, str) and val.strip():
            candidates.append(val.strip())

    for list_key in ("workspacePaths", "workspace_roots", "workspaceRoots"):
        vals = payload.get(list_key)
        if isinstance(vals, list) and vals and isinstance(vals[0], str) and vals[0].strip():
            candidates.append(vals[0].strip())

    # 3. Harness-provided project dir env vars (authoritative over drifted subfolder `cwd`)
    for env_key in (
        "CLAUDE_PROJECT_DIR",
        "KIRO_PROJECT_DIR",
        "CURSOR_PROJECT_DIR",
        "CODEX_PROJECT_DIR",
    ):
        val = os.environ.get(env_key)
        if val and val.strip():
            candidates.append(val.strip())

    # 4. Payload cwd (walks up to nearest genuine AI-DLC workspace root)
    cwd_val = payload.get("cwd")
    if isinstance(cwd_val, str) and cwd_val.strip():
        candidates.append(cwd_val.strip())

    # 5. Script's own repo root: <repo>/.agents/hooks/aidlc_hook.py -> <repo>
    script_repo = Path(__file__).resolve().parents[2]
    candidates.append(str(script_repo))
    candidates.append(os.getcwd())

    for cand in candidates:
        try:
            p = Path(cand).expanduser()
            if not p.exists():
                continue
            p = p.resolve()
        except (OSError, ValueError):
            continue
        # Walk up if invoked from .agents/ or a nested intent/source subdirectory
        for cur in (p, *p.parents):
            try:
                if _is_aidlc_workspace_root(cur):
                    return cur
            except OSError:
                continue
    return script_repo


def load_config(root: Path) -> Tuple[str, Dict[str, bool], Dict[str, Any]]:
    cfg_path = root / ".agents" / "hooks" / "config.json"
    mode = "advisory"
    options: Dict[str, Any] = {"audit_sharding": True}
    hooks: Dict[str, bool] = {
        "session-resume": True,
        "audit-write": True,
        "advisory-sensors": True,
        "gate-readiness": True,
        "plan-approval-guard": True,
        "safety-guard": True,
        "checkpoint": True,
        "code-checks": True,
        "unit-scope": True,
        "usage-tracking": True,
    }
    if cfg_path.is_file():
        try:
            data = json.loads(cfg_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                cfg_mode = str(data.get("mode", mode)).lower().strip()
                if cfg_mode in VALID_MODES:
                    mode = cfg_mode
                if "audit_sharding" in data:
                    options["audit_sharding"] = bool(data["audit_sharding"])
                cfg_hooks = data.get("hooks")
                if isinstance(cfg_hooks, dict):
                    for k, v in cfg_hooks.items():
                        hooks[str(k)] = bool(v)
        except Exception:
            pass

    env_mode = os.environ.get("AIDLC_HOOK_MODE", "").lower().strip()
    if env_mode in VALID_MODES:
        mode = env_mode

    env_shard = os.environ.get("AIDLC_AUDIT_SHARDING", "").lower().strip()
    if env_shard in {"0", "false", "no", "off"}:
        options["audit_sharding"] = False
    elif env_shard in {"1", "true", "yes", "on"}:
        options["audit_sharding"] = True

    disabled_raw = os.environ.get("AIDLC_DISABLE_HOOKS", "")
    for name in disabled_raw.split(","):
        cleaned = name.strip()
        if cleaned:
            hooks[cleaned] = False

    return mode, hooks, options


def detect_harness(harness: str, payload: Dict[str, Any]) -> str:
    if harness != "auto":
        return harness
    if "toolCall" in payload or "conversationId" in payload or "workspacePaths" in payload:
        return "antigravity"
    if "hook_event_name" in payload and payload.get("hook_event_name") in (
        "sessionStart",
        "sessionEnd",
        "preToolUse",
        "postToolUse",
        "preCompact",
    ):
        return "cursor"
    if "toolName" in payload or "toolInput" in payload:
        return "kiro-ide"
    if "tool" in payload and "args" in payload:
        return "opencode"
    return "claude"


def normalize_tool_payload(payload: Dict[str, Any]) -> Tuple[str, str, str]:
    """Return (tool_name_lower, target_file_path, shell_command)."""
    tool_name = ""
    args: Dict[str, Any] = {}

    if isinstance(payload.get("toolCall"), dict):
        tc = payload["toolCall"]
        tool_name = str(tc.get("name", ""))
        if isinstance(tc.get("args"), dict):
            args = tc["args"]
    else:
        tool_name = str(
            payload.get("tool_name")
            or payload.get("toolName")
            or payload.get("tool")
            or ""
        )
        for ak in ("tool_input", "toolInput", "args", "input", "parameters"):
            val = payload.get(ak)
            if isinstance(val, dict):
                args = val
                break

    # Extract file path across harness conventions
    file_path = ""
    for pk in (
        "Path",
        "TargetFile",
        "file_path",
        "filePath",
        "path",
        "target_file",
        "filename",
    ):
        val = args.get(pk) or payload.get(pk)
        if isinstance(val, str) and val.strip():
            file_path = val.strip()
            break

    # Extract shell command across harness conventions
    command = ""
    for ck in ("CommandLine", "command", "cmd", "script", "bash"):
        val = args.get(ck) or payload.get(ck)
        if isinstance(val, str) and val.strip():
            command = val.strip()
            break

    return tool_name.lower().strip(), file_path, command


def is_write_tool(tool_name: str, file_path: str) -> bool:
    if any(p in tool_name for p in WRITE_TOOL_PATTERNS):
        return True
    return bool(file_path) and not is_shell_tool(tool_name, "")


def is_shell_tool(tool_name: str, command: str) -> bool:
    if any(p in tool_name for p in SHELL_TOOL_PATTERNS):
        return True
    return bool(command) and not tool_name


def resolve_active_record(root: Path) -> Tuple[str, Optional[str], Optional[Path]]:
    space = "default"
    active_space_file = root / "aidlc" / "active-space"
    if active_space_file.is_file():
        try:
            text = active_space_file.read_text(encoding="utf-8").strip()
            if text:
                space = text.splitlines()[0].strip()
        except Exception:
            pass

    active_intent_file = root / "aidlc" / "spaces" / space / "intents" / "active-intent"
    if not active_intent_file.is_file():
        return space, None, None
    try:
        intent = active_intent_file.read_text(encoding="utf-8").strip()
        if not intent:
            return space, None, None
        intent = intent.splitlines()[0].strip()
        record_dir = root / "aidlc" / "spaces" / space / "intents" / intent
        if record_dir.is_dir():
            return space, intent, record_dir
    except Exception:
        pass
    return space, None, None


def parse_state_fields(state_path: Path) -> Dict[str, str]:
    fields: Dict[str, str] = {}
    if not state_path.is_file():
        return fields
    try:
        content = state_path.read_text(encoding="utf-8")
    except Exception:
        return fields

    for m in re.finditer(r"^\s*-\s+\*\*([^*]+)\*\*:\s*(.+?)\s*$", content, re.MULTILINE):
        fields[m.group(1).strip()] = m.group(2).strip()

    # Check active stage checkboxes
    active_stages = re.findall(r"^\s*-\s+\[-\]\s+([a-z0-9-]+)", content, re.MULTILINE)
    if active_stages:
        fields["_active_checkbox_stage"] = active_stages[0]
    awaiting = re.findall(r"^\s*-\s+\[\?\]\s+([a-z0-9-]+)", content, re.MULTILINE)
    if awaiting:
        fields["_awaiting_gate_stage"] = awaiting[0]
    return fields


def append_audit_event(
    root: Path,
    record_dir: Path,
    event: str,
    extra_fields: Dict[str, str],
    *,
    sharding: bool = True,
) -> None:
    cleaned: Dict[str, str] = {}
    for k, v in extra_fields.items():
        if v:
            cleaned[k] = " ".join(str(v).splitlines()).strip()
    try:
        audit_store.append_event(root, record_dir, event, cleaned, sharding=sharding)
    except Exception:
        pass


def to_rel_path(root: Path, raw_path: str) -> Optional[Path]:
    if not raw_path:
        return None
    try:
        p = Path(raw_path).expanduser()
        if not p.is_absolute():
            p = (root / p).resolve()
        else:
            p = p.resolve()
        return p.relative_to(root.resolve())
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Hook Implementations (6 Lite Hooks)
# ---------------------------------------------------------------------------


def hook_session_resume(root: Path, payload: Dict[str, Any], *, sharding: bool = True) -> Optional[str]:
    space, intent, record_dir = resolve_active_record(root)
    if not record_dir or not intent:
        return None

    state_path = record_dir / "aidlc-state.md"
    if not state_path.is_file():
        return None

    fields = parse_state_fields(state_path)
    if fields.get("Archived", "").strip().lower() == "true":
        return None
    status = fields.get("Status", "Running")
    scope = fields.get("Scope", "unknown")
    phase = fields.get("Lifecycle Phase", "unknown")
    stage = fields.get("Current Stage") or fields.get("_active_checkbox_stage") or "unknown"
    next_stage = fields.get("Next Stage", "none")
    depth = fields.get("Depth", "Standard")

    source = str(payload.get("source") or "startup").lower()
    event_name = "SESSION_RESUMED" if source == "resume" else "SESSION_STARTED"
    append_audit_event(
        root,
        record_dir,
        event_name,
        {"Source": source, "Space": space, "Intent": intent, "Current Stage": stage},
        sharding=sharding,
    )

    recovery_note = ""
    recovery_file = record_dir / ".aidlc-recovery.md"
    if recovery_file.is_file():
        recovery_note = f" Recovery breadcrumb found at `{recovery_file.relative_to(root)}`."

    resource_note = ""
    try:
        res_cfg = host_resources.load_resource_config(root)
        local_res = host_resources.probe_local_resources(root, cfg=res_cfg)
        advs = list(local_res.get("advisories", []))
        budget = usage_ledger.check_budget_advisory(root, intent=intent, cfg=res_cfg)
        advs.extend(budget.get("advisories", []))
        if advs:
            resource_note = " Resource advisory: " + "; ".join(advs) + "."
    except Exception:
        pass

    return (
        f"AI-DLC Lite active workflow detected (`space={space}`, `intent={intent}`): "
        f"Scope={scope}, Depth={depth}, Phase={phase}, Current Stage={stage}, "
        f"Next={next_stage}, Status={status}. "
        f"State: `aidlc/spaces/{space}/intents/{intent}/aidlc-state.md`.{recovery_note}{resource_note}"
    )


def hook_audit_and_sensors(
    root: Path,
    file_path: str,
    run_audit: bool,
    run_sensors: bool,
    *,
    sharding: bool = True,
) -> List[str]:
    advisories: List[str] = []
    rel = to_rel_path(root, file_path)
    if rel is None:
        return advisories

    parts = rel.parts
    # Match aidlc/spaces/<space>/intents/<intent>/...
    if len(parts) < 6 or parts[0] != "aidlc" or parts[1] != "spaces" or parts[3] != "intents":
        return advisories

    space, intent = parts[2], parts[4]
    leaf = parts[-1]
    record_dir = root / "aidlc" / "spaces" / space / "intents" / intent
    if not record_dir.is_dir():
        return advisories

    # Ignore audit log / shards and internal scratch breadcrumbs
    if leaf == "audit.md" or (len(parts) >= 6 and parts[5] == "audit") or leaf.startswith(".aidlc-"):
        return advisories

    if run_audit:
        append_audit_event(
            root,
            record_dir,
            "ARTIFACT_UPDATED",
            {"Path": rel.as_posix(), "Space": space, "Intent": intent},
            sharding=sharding,
        )

    if not run_sensors:
        return advisories

    # Validate traceability.json schema & verify target files exist on disk
    if leaf == "traceability.json":
        full_path = root / rel
        if full_path.is_file():
            issues = validate_traceability_json(root, full_path)
            if issues:
                advisories.append(
                    f"[AI-DLC Lite advisory sensor] `{rel.as_posix()}`: " + "; ".join(issues) + "."
                )
        return advisories

    # Advisory structural sensors only for Markdown stage deliverables
    if not leaf.endswith(".md") or leaf in ("aidlc-state.md", "memory.md", "review.md", "project-description.md"):
        return advisories
    if leaf.endswith("-questions.md"):
        return advisories

    full_path = root / rel
    if not full_path.is_file():
        return advisories
    try:
        text = full_path.read_text(encoding="utf-8")
    except Exception:
        return advisories

    issues: List[str] = []
    if not re.search(r"^#\s+\S", text, re.MULTILINE):
        issues.append("missing top-level H1 heading (`# ...`)")
    if not re.search(r"^##\s+\S", text, re.MULTILINE):
        issues.append("missing H2 section headings (`## ...`)")

    # Check unbalanced code/Mermaid fences
    fence_lines = re.findall(r"^\s*`{3,}", text, re.MULTILINE)
    if len(fence_lines) % 2 != 0:
        issues.append("unbalanced Markdown/Mermaid code fence (```)")

    # Check unresolved placeholders outside HTML comments
    stripped = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    placeholders = re.findall(r"\b(?:TBD|TODO)\b|\[fill in\]", stripped)
    if placeholders:
        issues.append(f"{len(placeholders)} unresolved placeholder(s) (TBD/TODO/[fill in])")

    # Check traceability IDs on core traceable deliverables
    if leaf in TRACEABLE_DELIVERABLES:
        pattern, desc = TRACEABLE_DELIVERABLES[leaf]
        if not re.search(pattern, stripped):
            issues.append(f"no {desc} found")

    if issues:
        advisories.append(
            f"[AI-DLC Lite advisory sensor] `{rel.as_posix()}`: " + "; ".join(issues) + "."
        )
    return advisories


def validate_traceability_json(root: Path, trace_path: Path) -> List[str]:
    issues: List[str] = []
    try:
        data = json.loads(trace_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"invalid JSON ({exc})"]

    if isinstance(data, list):
        entries = data
    elif isinstance(data, dict):
        entries = data.get("entries") or data.get("mappings") or []
    else:
        return ["expected JSON object with 'entries' list or JSON array"]

    if not isinstance(entries, list) or not entries:
        return ["no traceability entries declared"]

    missing_targets: List[str] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        target = entry.get("target") or entry.get("file") or entry.get("path")
        if isinstance(target, str) and target.strip():
            tpath = Path(target.strip())
            resolved = tpath if tpath.is_absolute() else (root / tpath)
            if not resolved.exists():
                missing_targets.append(target.strip())
    if missing_targets:
        shown = ", ".join(missing_targets[:5])
        issues.append(f"target file(s) not found on disk: {shown}")
    return issues


def extract_written_text(payload: Dict[str, Any]) -> str:
    args: Dict[str, Any] = {}
    if isinstance(payload.get("toolCall"), dict) and isinstance(payload["toolCall"].get("args"), dict):
        args = payload["toolCall"]["args"]
    else:
        for ak in ("tool_input", "toolInput", "args", "input", "parameters"):
            if isinstance(payload.get(ak), dict):
                args = payload[ak]
                break
    parts: List[str] = []
    for k in ("Replacement", "Content", "new_string", "content", "new_str", "text", "patch"):
        val = args.get(k)
        if isinstance(val, str) and val.strip():
            parts.append(val)
    return "\n".join(parts)


def find_stage_file(root: Path, stage_slug: str) -> Tuple[Optional[str], Optional[Path]]:
    stages_root = root / ".agents" / "workflows" / "stages"
    if not stages_root.is_dir():
        return None, None
    for phase_dir in sorted(stages_root.iterdir()):
        if not phase_dir.is_dir():
            continue
        cand = phase_dir / f"{stage_slug}.md"
        if cand.is_file():
            return phase_dir.name, cand
    return None, None


def parse_stage_produces(stage_file: Path) -> List[str]:
    return stage_checks.parse_stage_produces(stage_file)


def produces_to_filename(stem: str) -> str:
    return stage_checks.produces_to_filename(stem)


def hook_gate_readiness(root: Path, file_path: str, payload: Dict[str, Any], *, from_disk: bool = False) -> Optional[str]:
    rel = to_rel_path(root, file_path)
    if rel is None or rel.name != "aidlc-state.md":
        return None
    parts = rel.parts
    if len(parts) < 6 or parts[0] != "aidlc" or parts[1] != "spaces" or parts[3] != "intents":
        return None

    record_dir = root / "aidlc" / "spaces" / parts[2] / "intents" / parts[4]
    if not record_dir.is_dir():
        return None

    text = ""
    if from_disk:
        state_file = root / rel
        if state_file.is_file():
            try:
                text = state_file.read_text(encoding="utf-8")
            except Exception:
                return None
    else:
        text = extract_written_text(payload)
    if not text:
        return None

    awaiting_stages = re.findall(r"^\s*-\s+\[\?\]\s+([a-z0-9-]+)", text, re.MULTILINE)
    if not awaiting_stages:
        return None

    state_fields = parse_state_fields(record_dir / "aidlc-state.md")
    test_strategy = state_fields.get("Test Strategy", "Standard").lower().strip()

    missing_summary: List[str] = []
    for slug in awaiting_stages:
        phase, stage_file = find_stage_file(root, slug)
        if not phase or not stage_file or phase == "initialization":
            continue
        stems = parse_stage_produces(stage_file)
        if not stems:
            continue
        if slug == "reverse-engineering":
            codekb_root = root / "aidlc" / "spaces" / parts[2] / "codekb"
            repo_dirs = (
                [d for d in sorted(codekb_root.iterdir()) if d.is_dir()]
                if codekb_root.is_dir()
                else []
            )
            if not repo_dirs:
                missing_summary.append(
                    f"`reverse-engineering` missing CodeKB directory under `aidlc/spaces/{parts[2]}/codekb/<repo>/` "
                    f"({len(stems)} required artifacts)"
                )
                continue
            for rdir in repo_dirs:
                missing_re = [
                    produces_to_filename(stem)
                    for stem in stems
                    if not (rdir / produces_to_filename(stem)).is_file()
                ]
                if missing_re:
                    missing_summary.append(
                        f"`reverse-engineering` (`codekb/{rdir.name}`) missing: {', '.join(missing_re)}"
                    )
            continue
        if slug == "build-and-test":
            excluded = BUILD_AND_TEST_STRATEGY_EXCLUDES.get(test_strategy, set())
            stems = [s for s in stems if s not in excluded]

        missing_for_stage: List[str] = []
        stage_dir = record_dir / phase / slug
        for stem in stems:
            # Under v0.6.0 Risk-Gated Propose-First (stage-protocol.md §3.2), `*-questions.md`
            # files are optional when <= 4 inline questions or 0 blocking questions ran
            # (except `code-generation-questions.md` when Plan Approval is active).
            if stem.endswith("-questions") and stem != "code-generation-questions":
                continue
            fname = produces_to_filename(stem)
            direct_ok = (stage_dir / fname).is_file()
            unit_ok = phase == "construction" and any((record_dir / "construction").glob(f"*/{slug}/{fname}"))
            if not direct_ok and not unit_ok:
                missing_for_stage.append(fname)
        if missing_for_stage:
            missing_summary.append(f"`{slug}` missing: {', '.join(missing_for_stage)}")

    if not missing_summary:
        return None
    return (
        "Gate readiness check: cannot mark stage awaiting approval `[?]` while declared "
        "deliverables are missing — " + "; ".join(missing_summary) + "."
    )


def is_code_generation_active(state_fields: Dict[str, str]) -> bool:
    cur = state_fields.get("Current Stage", "").lower()
    chk = state_fields.get("_active_checkbox_stage", "").lower()
    return cur == "code-generation" or chk == "code-generation"


def has_approved_code_gen_plan(record_dir: Path) -> bool:
    construction_dir = record_dir / "construction"
    if not construction_dir.is_dir():
        return False

    plan_files = list(construction_dir.rglob("code-generation-plan.md"))
    if not plan_files:
        return False

    for qfile in construction_dir.rglob("code-generation-questions.md"):
        try:
            content = qfile.read_text(encoding="utf-8")
            if re.search(r"\[Answer\]\s*:\s*Approve\s+Plan\b", content, re.IGNORECASE):
                # A stamped approval only holds while the plan is unchanged.
                if plan_fingerprint.status(qfile.parent) == "changed":
                    continue
                return True
        except Exception:
            continue
    return False


def _scope_frontmatter_value(root: Path, scope: str, key: str) -> Optional[str]:
    slug = re.sub(r"[^a-z0-9-]+", "", scope.strip().lower())
    if not slug:
        return None
    scope_file = root / ".agents" / "workflows" / "scopes" / f"aidlc-{slug}.md"
    if not scope_file.is_file():
        return None
    try:
        text = scope_file.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return None
    fm = re.match(r"---\r?\n(.*?)\r?\n---\r?\n", text, re.DOTALL)
    if not fm:
        return None
    m = re.search(rf"^{re.escape(key)}:\s*(.+?)\s*$", fm.group(1), re.MULTILINE)
    return m.group(1).strip().strip("\"'") if m else None


def hook_plan_approval_guard(root: Path, file_path: str) -> Optional[str]:
    if not file_path:
        return None
    rel = to_rel_path(root, file_path)
    if rel is None:
        return None

    # Always allow writing workflow records, rules, skills, or docs under aidlc/ and .agents/
    if rel.parts and rel.parts[0] in ("aidlc", ".agents"):
        return None

    _, _, record_dir = resolve_active_record(root)
    if not record_dir:
        return None
    state_fields = parse_state_fields(record_dir / "aidlc-state.md")
    if state_fields.get("Archived", "").strip().lower() == "true":
        return None
    if not is_code_generation_active(state_fields):
        return None

    # Scopes such as express and poc set `Plan Approval: off`: the plan is shown
    # in one line and the build starts, so the guard stands aside. For pre-0.5.0
    # intents without ceremony fields in aidlc-state.md, fall back to the scope's frontmatter.
    plan_approval = state_fields.get("Plan Approval", "").strip().lower()
    if not plan_approval:
        plan_approval = (_scope_frontmatter_value(root, state_fields.get("Scope", ""), "plan_approval") or "on").lower()
    if plan_approval == "off":
        return None

    if has_approved_code_gen_plan(record_dir):
        return None

    return (
        f"Code Generation Plan Approval required before editing `{rel.as_posix()}`. "
        f"Write `code-generation-plan.md` and record `[Answer]: Approve Plan` in "
        f"`code-generation-questions.md` after explicit user approval, then run "
        f"`python3 .agents/hooks/aidlc_cli.py plan stamp` to record the approved plan. "
        f"If the plan or its test instructions changed after approval, ask for approval again."
    )


def hook_safety_guard(command: str) -> Optional[str]:
    if not command or os.environ.get("AIDLC_ALLOW_DESTRUCTIVE") == "1":
        return None
    for pattern, reason in DESTRUCTIVE_CMD_PATTERNS:
        if pattern.search(command):
            return (
                f"Safety guard triggered: {reason} "
                f"Confirm with the user or set AIDLC_ALLOW_DESTRUCTIVE=1 if intentional."
            )
    return None


def hook_code_checks(root: Path, file_path: str) -> Optional[str]:
    rel = to_rel_path(root, file_path)
    if rel is None:
        return None
    if rel.parts and rel.parts[0] in ("aidlc", ".agents", ".git"):
        return None
    full_path = root / rel
    if not full_path.is_file():
        return None
    results = code_checks.run_file_checks(root, full_path, timeout=8.0)
    return code_checks.format_check_warnings(results)


def hook_checkpoint(root: Path, event: str, payload: Dict[str, Any], *, sharding: bool = True) -> None:
    space, intent, record_dir = resolve_active_record(root)
    if not record_dir or not intent:
        return
    fields = parse_state_fields(record_dir / "aidlc-state.md")
    stage = fields.get("Current Stage") or fields.get("_active_checkbox_stage") or "unknown"
    phase = fields.get("Lifecycle Phase", "unknown")
    status = fields.get("Status", "Running")

    if event == "pre-compact":
        append_audit_event(
            root,
            record_dir,
            "SESSION_COMPACTED",
            {"Current Stage": stage, "Phase": phase, "Status": status},
            sharding=sharding,
        )
        recovery_path = record_dir / ".aidlc-recovery.md"
        try:
            recovery_path.write_text(
                "\n".join(
                    [
                        "# AI-DLC Lite Recovery Breadcrumb",
                        f"- **Saved At**: {utc_now_iso()}",
                        f"- **Space**: {space}",
                        f"- **Intent**: {intent}",
                        f"- **Phase**: {phase}",
                        f"- **Current Stage**: {stage}",
                        f"- **Status**: {status}",
                        "",
                    ]
                ),
                encoding="utf-8",
            )
        except Exception:
            pass
    elif event == "subagent-stop":
        agent = str(
            payload.get("subagent_type")
            or payload.get("agent_name")
            or payload.get("agentName")
            or "subagent"
        )
        append_audit_event(
            root,
            record_dir,
            "SUBAGENT_COMPLETED",
            {"Agent": agent, "Current Stage": stage},
            sharding=sharding,
        )
    elif event == "session-end":
        reason = str(payload.get("reason") or "session_end")
        append_audit_event(
            root,
            record_dir,
            "SESSION_ENDED",
            {"Reason": reason, "Current Stage": stage},
            sharding=sharding,
        )


# ---------------------------------------------------------------------------
# Harness-Specific Output Formatting
# ---------------------------------------------------------------------------


def emit_json(obj: Dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(obj) + "\n")
    sys.stdout.flush()


def format_and_exit(
    harness: str,
    event: str,
    *,
    block_reason: Optional[str] = None,
    advisory: Optional[str] = None,
    context: Optional[str] = None,
) -> int:
    if event == "session-start":
        if not context:
            emit_json({})
            return 0
        if harness == "antigravity":
            emit_json({"injectSteps": [{"systemMessage": {"systemMessage": context}}]})
        elif harness == "cursor":
            emit_json({"additional_context": context})
        else:
            emit_json({"additionalContext": context})
        return 0

    if event == "pre-tool":
        if block_reason:
            if harness == "antigravity":
                emit_json({"decision": "deny", "reason": block_reason})
                return 0
            if harness == "cursor":
                emit_json(
                    {
                        "permission": "deny",
                        "user_message": block_reason,
                        "agent_message": block_reason,
                    }
                )
                sys.stderr.write(block_reason + "\n")
                return 2
            emit_json({"decision": "block", "reason": block_reason})
            sys.stderr.write(block_reason + "\n")
            return 2

        if advisory:
            if harness == "antigravity":
                emit_json({"decision": "allow", "reason": advisory})
            elif harness == "cursor":
                emit_json({"permission": "allow", "agent_message": advisory})
            else:
                emit_json({"additionalContext": advisory})
            return 0

        if harness == "antigravity":
            emit_json({"decision": "allow"})
        elif harness == "cursor":
            emit_json({"permission": "allow"})
        else:
            emit_json({})
        return 0

    # post-tool, pre-compact, subagent-stop, session-end
    if harness == "antigravity":
        if advisory:
            sys.stderr.write(advisory + "\n")
        emit_json({})
        return 0

    if advisory:
        if harness == "cursor":
            emit_json({"agent_message": advisory})
        else:
            emit_json({"additionalContext": advisory})
        return 0

    emit_json({})
    return 0


def run(harness_arg: str, event: str, payload: Dict[str, Any]) -> int:
    harness = detect_harness(harness_arg, payload)
    root = resolve_workspace_root(payload)
    mode, enabled, options = load_config(root)
    sharding = bool(options.get("audit_sharding", True))

    if mode == "off":
        return format_and_exit(harness, event)

    if event == "session-start":
        ctx = hook_session_resume(root, payload, sharding=sharding) if enabled.get("session-resume", True) else None
        return format_and_exit(harness, event, context=ctx)

    if event == "pre-tool":
        tool_name, file_path, command = normalize_tool_payload(payload)
        warnings: List[str] = []

        if enabled.get("safety-guard", True) and is_shell_tool(tool_name, command):
            w = hook_safety_guard(command)
            if w:
                warnings.append(w)

        if enabled.get("plan-approval-guard", True) and is_write_tool(tool_name, file_path):
            w = hook_plan_approval_guard(root, file_path)
            if w:
                warnings.append(w)

        if enabled.get("unit-scope", True) and is_write_tool(tool_name, file_path):
            w = unit_board.check_unit_scope(root, file_path)
            if w:
                warnings.append(w)

        if enabled.get("gate-readiness", True) and is_write_tool(tool_name, file_path):
            w = hook_gate_readiness(root, file_path, payload, from_disk=False)
            if w:
                warnings.append(w)

        if warnings:
            msg = " ".join(warnings)
            if mode == "strict":
                return format_and_exit(harness, event, block_reason=msg)
            return format_and_exit(harness, event, advisory=f"[AI-DLC Lite advisory] {msg}")
        return format_and_exit(harness, event)

    if event == "post-tool":
        advisories: List[str] = []
        if enabled.get("usage-tracking", True):
            added = usage_ledger.fold_transcript(root, harness, payload)
            if added > 0:
                try:
                    _, active_intent, _ = resolve_active_record(root)
                    b = usage_ledger.check_budget_advisory(root, intent=active_intent)
                    for adv in b.get("advisories", []):
                        advisories.append(f"[AI-DLC Lite resource advisory] {adv}.")
                except Exception:
                    pass

        tool_name, file_path, _ = normalize_tool_payload(payload)
        if is_write_tool(tool_name, file_path):
            advisories.extend(
                hook_audit_and_sensors(
                    root,
                    file_path,
                    run_audit=enabled.get("audit-write", True),
                    run_sensors=enabled.get("advisory-sensors", True),
                    sharding=sharding,
                )
            )
            if enabled.get("gate-readiness", True):
                gw = hook_gate_readiness(root, file_path, payload, from_disk=True)
                if gw:
                    advisories.append(f"[AI-DLC Lite advisory] {gw}")
            if enabled.get("code-checks", True):
                cw = hook_code_checks(root, file_path)
                if cw:
                    advisories.append(f"[{cw}]")
        if advisories:
            return format_and_exit(harness, event, advisory=" ".join(advisories))
        return format_and_exit(harness, event)

    if event in ("pre-compact", "subagent-stop", "session-end"):
        end_advisories: List[str] = []
        if event == "session-end" and enabled.get("usage-tracking", True):
            usage_ledger.fold_transcript(root, harness, payload)
            try:
                _, active_intent, _ = resolve_active_record(root)
                b = usage_ledger.check_budget_advisory(root, intent=active_intent)
                for adv in b.get("advisories", []):
                    end_advisories.append(f"[AI-DLC Lite resource advisory] {adv}.")
            except Exception:
                pass
        if enabled.get("checkpoint", True):
            hook_checkpoint(root, event, payload, sharding=sharding)
        if end_advisories:
            return format_and_exit(harness, event, advisory=" ".join(end_advisories))
        return format_and_exit(harness, event)

    return format_and_exit(harness, event)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="AI-DLC Lite universal hook runner")
    parser.add_argument(
        "--harness",
        default="auto",
        choices=sorted(VALID_HARNESSES),
        help="Target agent harness (default: auto)",
    )
    parser.add_argument(
        "--event",
        required=True,
        choices=sorted(VALID_EVENTS),
        help="Canonical lifecycle event",
    )
    args = parser.parse_args(argv)
    try:
        payload = read_stdin_json()
        return run(args.harness, args.event, payload)
    except Exception:
        # Fail open so hooks never trap or block the user on unexpected errors.
        emit_json({"decision": "allow"} if args.harness == "antigravity" and args.event == "pre-tool" else {})
        return 0


if __name__ == "__main__":
    sys.exit(main())
