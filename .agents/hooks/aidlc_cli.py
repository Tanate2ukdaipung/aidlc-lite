#!/usr/bin/env python3
"""
AI-DLC Lite v0.7.0 — Unified Zero-Bun Team-Scale Utility CLI (Python 3 stdlib).

Subcommands:
  audit        replay | count                     (#1 Per-clone audit shards)
  check        <stage> [--json]                   (0-token pre-gate stage checks)
  checks       [--file PATH] [--json]             (#2 Auto-detected linters & type-checks)
  context-pack [--phase PHASE] [--json]           (Compact non-empty memory + brief + decisions)
  workspace    sync | add-repo | doctor           (#3 Multi-repo workspace sync)
  docs         onboard | sync | list | show |     (#4 Zero-dep DocumentKB)
               associate | dissociate | summarize
  plan         stamp | status | show              (Code plan fingerprint guard)
  units        board | claim | release | merge    (#5 Multi-team unit claims & worktrees)
  usage        [--by-phase] [--json]              (#7 Session activity & token/cost telemetry)
  statusline                                      (#7 1-line compact status bar)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, List, Optional, Tuple

_HOOKS_DIR = str(Path(__file__).resolve().parent)
if _HOOKS_DIR not in sys.path:
    sys.path.insert(0, _HOOKS_DIR)

from lib import (  # noqa: E402
    audit_store,
    code_checks,
    context_pack,
    documentkb,
    host_resources,
    plan_fingerprint,
    stage_checks,
    unit_board,
    usage_ledger,
    workspace_sync,
)


def resolve_root(root_arg: Optional[str]) -> Path:
    if root_arg:
        return Path(root_arg).expanduser().resolve()
    cwd = Path(os.getcwd()).resolve()
    for cur in (cwd, *cwd.parents):
        if (cur / ".agents").is_dir() or (cur / "aidlc").is_dir():
            return cur
    return Path(__file__).resolve().parents[2]


def resolve_space_and_record(
    root: Path,
    space_arg: Optional[str],
    intent_arg: Optional[str],
) -> Tuple[str, Optional[str], Optional[Path]]:
    space = (space_arg or "").strip()
    if not space:
        sp_file = root / "aidlc" / "active-space"
        if sp_file.is_file():
            space = sp_file.read_text(encoding="utf-8").strip().splitlines()[0].strip() if sp_file.read_text(encoding="utf-8").strip() else ""
        space = space or "default"

    intent = (intent_arg or "").strip()
    if not intent:
        intent_file = root / "aidlc" / "spaces" / space / "intents" / "active-intent"
        if intent_file.is_file():
            raw = intent_file.read_text(encoding="utf-8").strip()
            intent = raw.splitlines()[0].strip() if raw else ""

    if not intent:
        return space, None, None
    rec = root / "aidlc" / "spaces" / space / "intents" / intent
    return space, intent, (rec if rec.is_dir() else None)


def _require_record(root: Path, args: argparse.Namespace) -> Path:
    space, intent, rec = resolve_space_and_record(root, args.space, args.intent)
    if not rec:
        raise SystemExit(
            f"No active intent record found in space `{space}`"
            + (f" (intent `{intent}` does not exist)." if intent else " (no active-intent file).")
        )
    return rec


def _print_json(obj: Any) -> None:
    print(json.dumps(obj, indent=2))


# ---------------------------------------------------------------------------
# Subcommand Handlers
# ---------------------------------------------------------------------------


def cmd_audit(root: Path, args: argparse.Namespace) -> int:
    rec = _require_record(root, args)
    events = audit_store.read_merged_events(rec)
    if args.audit_verb == "count":
        summary = audit_store.summarize_events(events)
        if args.json:
            _print_json(summary)
        else:
            print(f"Total audit events: {summary['total_events']} (files: {len(summary['shards'])})")
            for ev, cnt in sorted(summary["by_event"].items()):
                print(f"  - {ev}: {cnt}")
        return 0

    # replay
    if args.json:
        shown = events[-args.limit :] if (args.limit and args.limit > 0) else events
        _print_json(shown)
    else:
        print(audit_store.format_replay(events, limit=args.limit))
    return 0


def cmd_checks(root: Path, args: argparse.Namespace) -> int:
    if args.file:
        target = Path(args.file)
        if not target.is_absolute():
            target = (root / target).resolve()
        results = code_checks.run_file_checks(root, target, timeout=15.0)
    else:
        results = code_checks.run_project_checks(root, timeout=30.0)

    if args.json:
        _print_json({"results": results})
    else:
        if not results:
            print("No configured linters or type-checkers detected in this workspace.")
            return 0
        for r in results:
            label = f"{r['tool']}" + (f" ({r['file']})" if r.get("file") else "")
            print(f"[{r['status'].upper():7s}] {label}")
            if r.get("output"):
                for line in r["output"].splitlines():
                    print(f"          {line}")

    has_fail = any(r.get("status") in {"fail", "timeout"} for r in results)
    return 1 if has_fail else 0


def cmd_workspace(root: Path, args: argparse.Namespace) -> int:
    space, _, _ = resolve_space_and_record(root, args.space, args.intent)
    if args.ws_verb == "sync":
        res = workspace_sync.sync_workspace(root)
        if args.json:
            _print_json(res)
        else:
            if res.get("mode") == "single-repo":
                print(res["message"])
                return 0
            if res.get("error"):
                print(f"Error: {res['error']}", file=sys.stderr)
                return 1
            for a in res.get("actions", []):
                print(f"  - {a['repo']}: [{a['status']}] {a['detail']}")
            print(f"Managed .gitignore: {res.get('gitignore')}")
            print(f"Code workspace    : {res.get('code_workspace')}")
        return 0 if res.get("ok") else 1

    if args.ws_verb == "add-repo":
        res = workspace_sync.add_repo(root, args.name, url=args.url, branch=args.branch, reason=args.reason)
        if args.json:
            _print_json(res)
        elif res.get("error"):
            print(f"Error: {res['error']}", file=sys.stderr)
        else:
            for a in res.get("actions", []):
                print(f"  - {a['repo']}: [{a['status']}] {a['detail']}")
            verb = "Added" if res["added"] else "Already listed:"
            print(f"{verb} {res['repo']}. Way back: {res['undo']}")
        return 0 if res.get("ok") else 1

    # doctor
    report = workspace_sync.workspace_doctor(root, space=space)
    if args.json:
        _print_json(report)
    else:
        print(workspace_sync.format_doctor_report(report))
    return 0 if report.get("ok") else 1


def cmd_docs(root: Path, args: argparse.Namespace) -> int:
    space, _, _ = resolve_space_and_record(root, args.space, args.intent)
    verb = args.docs_verb
    try:
        if verb == "onboard":
            res = documentkb.onboard(root, space, rel_path=args.path)
            if args.json:
                _print_json(res)
            else:
                if not res["processed"]:
                    print(f"No files found under aidlc/spaces/{space}/knowledge/documents/.")
                for p in res["processed"]:
                    note = f" ({p['extraction_note']})" if p.get("extraction_note") else ""
                    print(f"  - [{p['action']}] {p['id']} <- {p['source_path']}{note}")
            return 0

        if verb == "sync":
            res = documentkb.sync(root, space)
            if args.json:
                _print_json(res)
            else:
                print(
                    f"Synced DocumentKB (space={space}): "
                    f"{len(res['processed'])} scanned, {len(res['tombstoned'])} tombstoned, "
                    f"{res['total_catalog_entries']} total entries."
                )
            return 0

        if verb == "list":
            docs = documentkb.list_docs(root, space, intent=args.filter_intent)
            if args.json:
                _print_json(docs)
            else:
                if not docs:
                    print(f"DocumentKB is empty for space `{space}`.")
                    return 0
                print("| ID | Source | Format | Status | Extraction | Intents | Summary |")
                print("|---|---|---|---|---|---|---|")
                for d in docs:
                    intents = ", ".join(d.get("intents") or []) or "-"
                    summary = "yes" if d.get("has_summary") else "-"
                    print(
                        f"| `{d['id']}` | `{d['source_path']}` | {d['format']} | "
                        f"{d['status']} | {d['extraction_status']} | {intents} | {summary} |"
                    )
            return 0

        if verb == "show":
            print(documentkb.show_doc(root, space, args.doc_id), end="")
            return 0

        if verb == "associate":
            meta = documentkb.associate(root, space, args.doc_id, intent=args.target_intent)
            if args.json:
                _print_json(meta)
            else:
                print(f"Associated `{meta['id']}` with intents: {', '.join(meta['intents'])}")
            return 0

        if verb == "dissociate":
            meta = documentkb.dissociate(root, space, args.doc_id, intent=args.target_intent)
            if args.json:
                _print_json(meta)
            else:
                print(f"Updated `{meta['id']}` intents: {', '.join(meta['intents']) or '(none)'}")
            return 0

        if verb == "summarize":
            meta = documentkb.summarize(
                root,
                space,
                args.doc_id,
                Path(args.text_file),
                args.source_revision,
            )
            if args.json:
                _print_json(meta)
            else:
                print(f"Saved summary for `{meta['id']}` (source_revision={meta['summary_source_revision']}).")
            return 0
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


def cmd_units(root: Path, args: argparse.Namespace) -> int:
    rec = _require_record(root, args)
    verb = args.units_verb
    try:
        if verb == "board":
            print(unit_board.board(root, rec))
            return 0

        if verb == "claim":
            wt_dir = Path(args.worktree_dir) if args.worktree_dir else None
            entry = unit_board.claim(
                root,
                rec,
                args.unit,
                args.owner,
                worktree=args.worktree,
                base=args.base,
                force=args.force,
                worktree_dir=wt_dir,
            )
            if args.json:
                _print_json(entry)
            else:
                wt_info = f" (worktree: {entry['worktree_path']})" if entry.get("worktree_path") else ""
                print(f"Claimed `{entry['unit']}` for `{entry['owner']}` on branch `{entry['branch']}`{wt_info}.")
            return 0

        if verb == "release":
            entry = unit_board.release(root, rec, args.unit, remove_worktree=args.remove_worktree)
            if args.json:
                _print_json(entry)
            else:
                print(f"Released `{entry['unit']}`.")
            return 0

        if verb == "merge":
            entry = unit_board.merge_unit(
                root,
                rec,
                args.unit,
                strategy=args.strategy,
                target=args.target,
            )
            if args.json:
                _print_json(entry)
            else:
                print(
                    f"Merged `{entry['unit']}` (`{entry['branch']}`) into `{entry['merged_into']}` "
                    f"using `{entry['strategy']}`."
                )
            return 0
    except (ValueError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


def _plan_dirs(rec: Path, unit: Optional[str]) -> List[Path]:
    base = rec / "construction"
    if unit:
        base = base / unit
    return sorted(p.parent for p in base.rglob(plan_fingerprint.PLAN_FILE))


def cmd_plan(root: Path, args: argparse.Namespace) -> int:
    rec = _require_record(root, args)
    dirs = _plan_dirs(rec, args.unit)
    if not dirs:
        print("No code-generation-plan.md found.")
        return 1
    worst = 0
    for d in dirs:
        rel = d.relative_to(rec).as_posix()
        if args.plan_verb == "stamp":
            print(f"{rel}: stamped {plan_fingerprint.stamp(d)[:12]}")
        elif args.plan_verb == "status":
            state = plan_fingerprint.status(d)
            print(f"{rel}: {state}")
            worst = 1 if state == "changed" else worst
        else:
            print(f"{rel}: {plan_fingerprint.compute(d)}")
    return worst


def cmd_check(root: Path, args: argparse.Namespace) -> int:
    rec = _require_record(root, args)
    result = stage_checks.check_stage(root, rec, args.stage)
    if args.json:
        _print_json(result)
    else:
        print(stage_checks.format_check_report(result))
    return 0 if result["ok"] else 1


def cmd_context_pack(root: Path, args: argparse.Namespace) -> int:
    space, _, rec = resolve_space_and_record(root, args.space, args.intent)
    pack = context_pack.build_context_pack(
        root,
        space=space,
        record_dir=rec,
        phase=args.phase,
        full=bool(getattr(args, "full", False)),
        include_host=not bool(getattr(args, "no_host", False)),
    )
    if args.json:
        _print_json(pack)
    else:
        print(pack["markdown"], end="")
    return 0


def cmd_resources(root: Path, args: argparse.Namespace) -> int:
    report = host_resources.collect_resources(
        root,
        hosts=getattr(args, "host", None) or [],
        include_config_hosts=bool(getattr(args, "hosts_from_config", False)),
        tools=getattr(args, "tool", None) or [],
        timeout=getattr(args, "timeout", None),
    )
    if args.json:
        _print_json(report)
    else:
        print(host_resources.format_resources_report(report))
    return 0


def cmd_usage(root: Path, args: argparse.Namespace) -> int:
    _, _, rec = resolve_space_and_record(root, args.space, args.intent)
    filter_intent = None
    if not getattr(args, "all_intents", False):
        filter_intent = getattr(args, "usage_intent", None) or args.intent
    if getattr(args, "by_phase", False):
        by_phase = usage_ledger.summarize_usage_by_phase(root, record_dir=rec, intent=filter_intent)
        if args.json:
            _print_json(by_phase)
        else:
            print(usage_ledger.format_phase_usage_report(by_phase))
        return 0
    summary = usage_ledger.summarize_usage(root, record_dir=rec, intent=filter_intent)
    if args.json:
        _print_json(summary)
    else:
        print(usage_ledger.format_usage_report(summary))
    return 0


def cmd_statusline(root: Path, _args: argparse.Namespace) -> int:
    print(usage_ledger.render_statusline(root))
    return 0


# ---------------------------------------------------------------------------
# Argument Parser
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="aidlc_cli.py",
        description="AI-DLC Lite v0.7.0 — Unified Zero-Bun Team-Scale Utility CLI",
    )
    parser.add_argument("--root", help="Workspace root override (auto-detected by default)")
    parser.add_argument("--space", help="Space override (defaults to aidlc/active-space or `default`)")
    parser.add_argument("--intent", help="Intent override (defaults to active-intent)")

    sub = parser.add_subparsers(dest="command", required=True)

    # audit
    p_audit = sub.add_parser("audit", help="Merged chronological reader for per-clone audit shards")
    sub_audit = p_audit.add_subparsers(dest="audit_verb", required=True)
    p_rep = sub_audit.add_parser("replay", help="Display chronological timeline across legacy audit.md + shards")
    p_rep.add_argument("--limit", type=int, default=0, help="Show only the last N events")
    p_rep.add_argument("--json", action="store_true")
    p_cnt = sub_audit.add_parser("count", help="Count merged audit events by type")
    p_cnt.add_argument("--json", action="store_true")

    # check (0-token stage pre-gate checks)
    p_sc = sub.add_parser("check", help="Run 0-token deterministic pre-gate checks for a stage")
    p_sc.add_argument("stage", help="Stage slug (e.g. requirements-analysis, code-generation)")
    p_sc.add_argument("--json", action="store_true")

    # checks
    p_chk = sub.add_parser("checks", help="Run auto-detected linters and type-checkers")
    p_chk.add_argument("--file", help="Check a single file instead of the whole project")
    p_chk.add_argument("--json", action="store_true")

    # context-pack
    p_cp = sub.add_parser("context-pack", help="Bundle non-empty memory rules + brief.md + decisions.md + local host resources")
    p_cp.add_argument("--phase", default=None, help="Optional phase override (ideation/inception/construction/operation)")
    p_cp.add_argument("--full", action="store_true", help="Include all org.md sections verbatim without phase filtering")
    p_cp.add_argument("--no-host", action="store_true", help="Omit the local host CPU/RAM/Disk snapshot")
    p_cp.add_argument("--json", action="store_true")

    # resources
    p_res = sub.add_parser("resources", help="Inspect local host and optional remote SSH/tool CPU, RAM, and Disk capacity")
    p_res.add_argument("--host", action="append", default=[], help="SSH target host to probe read-only (repeatable)")
    p_res.add_argument("--hosts-from-config", action="store_true", help="Also probe `resources.remote_hosts` from config.json")
    p_res.add_argument("--tool", action="append", choices=("docker", "kubectl"), default=[], help="Related infra CLI tool to probe read-only (repeatable)")
    p_res.add_argument("--timeout", type=int, default=None, help="Timeout in seconds for remote/tool probes (default from config.json)")
    p_res.add_argument("--json", action="store_true")

    # workspace
    p_ws = sub.add_parser("workspace", help="Multi-repo workspace sync & doctor (aidlc/repos.json)")
    sub_ws = p_ws.add_subparsers(dest="ws_verb", required=True)
    p_ws_sync = sub_ws.add_parser("sync", help="Clone missing sibling repos, sync .gitignore, write .code-workspace")
    p_ws_sync.add_argument("--json", action="store_true")
    p_ws_add = sub_ws.add_parser("add-repo", help="Add one sibling repo to aidlc/repos.json, clone it, and sync")
    p_ws_add.add_argument("name", help="Repo folder name beside the project")
    p_ws_add.add_argument("--url", default="", help="Clone address given by the person (never from search results)")
    p_ws_add.add_argument("--branch", default="")
    p_ws_add.add_argument("--reason", default="", help="Why this work changes the repo")
    p_ws_add.add_argument("--json", action="store_true")
    p_ws_doc = sub_ws.add_parser("doctor", help="Check multi-repo checkout health, .gitignore, and CodeKB status")
    p_ws_doc.add_argument("--json", action="store_true")

    # docs
    p_docs = sub.add_parser("docs", help="Zero-dependency DocumentKB (MD/TXT/DOCX stdlib + optional pdftotext)")
    sub_docs = p_docs.add_subparsers(dest="docs_verb", required=True)
    p_do = sub_docs.add_parser("onboard", help="Index one file or all files under knowledge/documents/")
    p_do.add_argument("path", nargs="?", help="Optional file path relative to documents/ or repo root")
    p_do.add_argument("--json", action="store_true")
    p_ds = sub_docs.add_parser("sync", help="Reconcile edits/deletions (tombstones) and rebuild index.json")
    p_ds.add_argument("--json", action="store_true")
    p_dl = sub_docs.add_parser("list", help="List DocumentKB catalog entries")
    p_dl.add_argument("--intent", dest="filter_intent", help="Filter by associated intent slug")
    p_dl.add_argument("--json", action="store_true")
    p_dw = sub_docs.add_parser("show", help="Print extracted Markdown with UNTRUSTED DATA boundary")
    p_dw.add_argument("doc_id", help="Document ID from `docs list`")
    p_da = sub_docs.add_parser("associate", help="Associate document with an intent (or `*` space-wide)")
    p_da.add_argument("doc_id")
    p_da.add_argument("--intent", dest="target_intent", help="Intent slug (omit for space-wide `*`)")
    p_da.add_argument("--json", action="store_true")
    p_dd = sub_docs.add_parser("dissociate", help="Remove intent association(s) from document")
    p_dd.add_argument("doc_id")
    p_dd.add_argument("--intent", dest="target_intent", help="Specific intent slug (omit to clear all)")
    p_dd.add_argument("--json", action="store_true")
    p_dm = sub_docs.add_parser("summarize", help="Attach LLM summary verified against source SHA-256")
    p_dm.add_argument("doc_id")
    p_dm.add_argument("--text-file", required=True, help="Path to summary Markdown file")
    p_dm.add_argument("--source-revision", required=True, help="Expected SHA-256 hash of source document")
    p_dm.add_argument("--json", action="store_true")

    # units
    p_plan = sub.add_parser("plan", help="Code plan fingerprint: stamp at approval, detect changes after")
    sub_plan = p_plan.add_subparsers(dest="plan_verb", required=True)
    for verb, text in (("stamp", "Record the approved plan's fingerprint"),
                       ("status", "Report ok / changed / unstamped (exit 1 when changed)"),
                       ("show", "Print the current fingerprint")):
        pv = sub_plan.add_parser(verb, help=text)
        pv.add_argument("--unit", default=None, help="Limit to one Unit directory")

    p_units = sub.add_parser("units", help="Multi-team Construction unit claims, board & worktrees")
    sub_units = p_units.add_subparsers(dest="units_verb", required=True)
    sub_units.add_parser("board", help="Render derived Unit x Stage Markdown progress table")
    p_uc = sub_units.add_parser("claim", help="Claim a Construction unit (optionally creating a git worktree)")
    p_uc.add_argument("unit")
    p_uc.add_argument("--owner", required=True)
    p_uc.add_argument("--worktree", action="store_true")
    p_uc.add_argument("--base", default="main")
    p_uc.add_argument("--force", action="store_true")
    p_uc.add_argument("--worktree-dir", help="Optional custom worktree directory path")
    p_uc.add_argument("--json", action="store_true")
    p_ur = sub_units.add_parser("release", help="Release a unit claim")
    p_ur.add_argument("unit")
    p_ur.add_argument("--remove-worktree", action="store_true")
    p_ur.add_argument("--json", action="store_true")
    p_um = sub_units.add_parser("merge", help="Verify clean worktree & merge unit branch into target")
    p_um.add_argument("unit")
    p_um.add_argument("--strategy", choices=("squash", "merge"), default="squash")
    p_um.add_argument("--target", default="main")
    p_um.add_argument("--json", action="store_true")

    # usage
    p_use = sub.add_parser("usage", help="Session activity & optional token/cost rollup")
    p_use.add_argument("--by-phase", action="store_true", help="Break down Planning (ideation+inception) vs Building (construction)")
    p_use.add_argument("--intent", dest="usage_intent", default=None, help="Filter token/cost telemetry to a specific intent slug")
    p_use.add_argument("--all-intents", action="store_true", help="Aggregate telemetry across all intents in the workspace")
    p_use.add_argument("--json", action="store_true")

    # statusline
    sub.add_parser("statusline", help="Print compact 1-line AI-DLC status bar")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = resolve_root(args.root)

    dispatch = {
        "audit": cmd_audit,
        "check": cmd_check,
        "checks": cmd_checks,
        "context-pack": cmd_context_pack,
        "resources": cmd_resources,
        "workspace": cmd_workspace,
        "docs": cmd_docs,
        "units": cmd_units,
        "plan": cmd_plan,
        "usage": cmd_usage,
        "statusline": cmd_statusline,
    }
    return dispatch[args.command](root, args)


if __name__ == "__main__":
    sys.exit(main())
