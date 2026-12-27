"""
AI-DLC Lite v0.4.0 — Opt-In Token / Cost Telemetry & Statusline (#7).

Observe-only, fail-open, incremental transcript reader:
  - Reads `transcriptPath` / `transcript_path` from hook stdin payloads when
    exposed by the harness (Antigravity, Claude Code, Cursor).
  - Tracks byte offsets in gitignored `aidlc/.aidlc-usage-offsets.json` so
    each hook call parses ONLY newly appended JSONL lines (<5ms).
  - Appends normalized rows to gitignored `aidlc/.aidlc-usage.jsonl` using
    editable pricing from `.agents/hooks/model-rates.json`.
  - Degrades cleanly on harnesses that do not expose transcript paths.
"""

from __future__ import annotations

import datetime as _dt
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from . import audit_store, host_resources

LEDGER_REL = Path("aidlc") / ".aidlc-usage.jsonl"
OFFSETS_REL = Path("aidlc") / ".aidlc-usage-offsets.json"
DEFAULT_RATE = {"input_per_1m": 3.0, "output_per_1m": 15.0, "cache_read_per_1m": 0.3}


def utc_now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_rates(root: Path) -> Dict[str, Dict[str, float]]:
    candidates = (
        root / ".agents" / "hooks" / "model-rates.json",
        Path(__file__).resolve().parents[1] / "model-rates.json",
    )
    for path in candidates:
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                rates = data.get("rates") if isinstance(data, dict) else None
                if isinstance(rates, dict):
                    return rates
            except Exception:
                pass
    return {"default": dict(DEFAULT_RATE)}


def match_rate(model: str, rates: Dict[str, Dict[str, float]]) -> Dict[str, float]:
    ml = (model or "").lower()
    best_key = ""
    for key in rates:
        if key == "default":
            continue
        kl = key.lower()
        if kl in ml and len(kl) > len(best_key):
            best_key = key
    if best_key:
        return rates[best_key]
    return rates.get("default", DEFAULT_RATE)


def estimate_usd(
    model: str,
    input_tokens: int,
    output_tokens: int,
    cache_read_tokens: int,
    rates: Dict[str, Dict[str, float]],
) -> float:
    r = match_rate(model, rates)
    usd = (
        (input_tokens / 1_000_000.0) * float(r.get("input_per_1m", 3.0))
        + (output_tokens / 1_000_000.0) * float(r.get("output_per_1m", 15.0))
        + (cache_read_tokens / 1_000_000.0) * float(r.get("cache_read_per_1m", 0.3))
    )
    return round(usd, 6)


def _as_int(val: Any) -> int:
    try:
        n = int(val)
        return n if n > 0 else 0
    except (TypeError, ValueError):
        return 0


def _extract_usage_from_obj(obj: Any) -> Optional[Tuple[str, int, int, int]]:
    """Extract `(model, input_tokens, output_tokens, cache_read_tokens)` from a JSONL record."""
    if not isinstance(obj, dict):
        return None

    model = ""
    for key in ("model", "modelVersion", "model_name"):
        if isinstance(obj.get(key), str) and obj[key].strip():
            model = obj[key].strip()
            break

    # Check nested message/response containers (Claude Code, Gemini, OpenAI schemas)
    usage_candidates: List[Dict[str, Any]] = []
    containers = [obj]
    for sub in ("message", "response", "data", "result", "metadata"):
        nested = obj.get(sub)
        if isinstance(nested, dict):
            containers.append(nested)
            if not model:
                for key in ("model", "modelVersion", "model_name"):
                    if isinstance(nested.get(key), str) and nested[key].strip():
                        model = nested[key].strip()
                        break

    for c in containers:
        for ukey in ("usage", "usageMetadata", "token_usage", "tokens"):
            u = c.get(ukey)
            if isinstance(u, dict):
                usage_candidates.append(u)

    for u in usage_candidates:
        inp = _as_int(
            u.get("input_tokens")
            or u.get("promptTokenCount")
            or u.get("prompt_tokens")
            or u.get("input")
        )
        out = _as_int(
            u.get("output_tokens")
            or u.get("candidatesTokenCount")
            or u.get("completion_tokens")
            or u.get("output")
        )
        cache = _as_int(
            u.get("cache_read_input_tokens")
            or u.get("cachedContentTokenCount")
            or u.get("cached_tokens")
            or u.get("cache_read")
        )
        if inp > 0 or out > 0 or cache > 0:
            return (model or "unknown", inp, out, cache)

    return None


def _load_offsets(path: Path) -> Dict[str, int]:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return {str(k): int(v) for k, v in data.items() if isinstance(v, (int, float))}
    except Exception:
        pass
    return {}


def _save_offsets(path: Path, offsets: Dict[str, int]) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(offsets, indent=2) + "\n", encoding="utf-8")
    except Exception:
        pass


def _as_float(val: Any) -> float:
    try:
        v = float(val)
        return v if v > 0 else 0.0
    except (TypeError, ValueError):
        return 0.0


def _active_context(root: Path) -> Tuple[str, str, str, str]:
    """Return `(space, intent, active_phase, current_stage)` from the active non-archived intent."""
    space = "default"
    sp_file = root / "aidlc" / "active-space"
    if sp_file.is_file():
        val = sp_file.read_text(encoding="utf-8", errors="ignore").strip()
        if val:
            space = val.splitlines()[0].strip()
    intent_file = root / "aidlc" / "spaces" / space / "intents" / "active-intent"
    if not intent_file.is_file():
        return space, "", "", ""
    raw_intent = intent_file.read_text(encoding="utf-8", errors="ignore").strip()
    if not raw_intent:
        return space, "", "", ""
    intent = raw_intent.splitlines()[0].strip()
    state_path = root / "aidlc" / "spaces" / space / "intents" / intent / "aidlc-state.md"
    if not state_path.is_file():
        return space, intent, "", ""
    parsed = _parse_state_brief(state_path)
    fields = parsed["fields"]
    if fields.get("Archived", "").strip().lower() == "true":
        return space, "", "", ""
    phase = (fields.get("Lifecycle Phase") or fields.get("Current Phase") or "").strip().lower()
    return space, intent, phase, fields.get("Current Stage", "").strip()


def _active_phase_and_stage(root: Path) -> Tuple[str, str]:
    """Return `(active_phase, current_stage)` from the active non-archived intent."""
    _, _, phase, stage = _active_context(root)
    return phase, stage


def fold_transcript(root: Path, harness: str, payload: Dict[str, Any]) -> int:
    """Incrementally parse newly appended JSONL lines from `transcriptPath`. Fail-open."""
    try:
        raw_tp = payload.get("transcriptPath") or payload.get("transcript_path")
        if not raw_tp or not isinstance(raw_tp, str):
            return 0
        tp = Path(raw_tp)
        if not tp.is_file():
            return 0

        key = str(tp.resolve())
        offsets_path = root / OFFSETS_REL
        offsets = _load_offsets(offsets_path)
        prev_offset = offsets.get(key, 0)
        file_size = tp.stat().st_size

        if file_size < prev_offset:
            prev_offset = 0
        if file_size == prev_offset:
            return 0

        with tp.open("rb") as fh:
            fh.seek(prev_offset)
            chunk = fh.read()

        # Only consume complete newline-terminated lines so partial writes are never lost
        last_nl = chunk.rfind(b"\n")
        if last_nl == -1:
            return 0
        complete_bytes = chunk[: last_nl + 1]
        new_offset = prev_offset + len(complete_bytes)

        rates = load_rates(root)
        cur_space, cur_intent, cur_phase, cur_stage = _active_context(root)
        rows: List[str] = []
        now = utc_now_iso()
        for raw_line in complete_bytes.decode("utf-8", errors="ignore").splitlines():
            line = raw_line.strip()
            if not line or not line.startswith("{"):
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            extracted = _extract_usage_from_obj(obj)
            if not extracted:
                continue
            model, inp, out, cache = extracted
            usd = estimate_usd(model, inp, out, cache, rates)
            row = {
                "timestamp": now,
                "harness": harness,
                "space": cur_space or "default",
                "intent": cur_intent or "untagged",
                "model": model,
                "phase": cur_phase or "untagged",
                "stage": cur_stage or "untagged",
                "input_tokens": inp,
                "output_tokens": out,
                "cache_read_tokens": cache,
                "estimated_usd": usd,
            }
            rows.append(json.dumps(row))

        if rows:
            ledger_path = root / LEDGER_REL
            ledger_path.parent.mkdir(parents=True, exist_ok=True)
            with ledger_path.open("a", encoding="utf-8") as fh:
                fh.write("\n".join(rows) + "\n")

        offsets[key] = new_offset
        _save_offsets(offsets_path, offsets)
        return len(rows)
    except Exception:
        return 0


def _row_matches_intent(row: Dict[str, Any], intent: Optional[str]) -> bool:
    if not intent:
        return True
    return str(row.get("intent") or "").strip() == intent.strip()


def evaluate_budget(
    total_tokens: int,
    estimated_usd: float,
    cfg: Dict[str, Any],
    *,
    scope_label: str = "workspace",
) -> Dict[str, Any]:
    """Evaluate configured opt-in soft token/USD budgets and return non-blocking advisories."""
    budget_tokens = int(cfg.get("budget_tokens", 0) or 0)
    budget_usd = float(cfg.get("budget_usd", 0.0) or 0.0)
    advisories: List[str] = []
    exceeded = False

    if budget_tokens > 0 and total_tokens >= budget_tokens:
        exceeded = True
        advisories.append(
            f"Soft token budget reached for {scope_label}: {_format_tok(total_tokens)} / {_format_tok(budget_tokens)} tokens"
        )
    if budget_usd > 0.0 and estimated_usd >= budget_usd:
        exceeded = True
        advisories.append(
            f"Soft cost budget reached for {scope_label}: ~${estimated_usd:.4f} / ${budget_usd:.2f}"
        )

    return {
        "budget_tokens": budget_tokens,
        "budget_usd": budget_usd,
        "exceeded": exceeded,
        "advisories": advisories,
    }


def check_budget_advisory(
    root: Path,
    *,
    intent: Optional[str] = None,
    cfg: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Convenience helper to evaluate soft budget status for an intent (or workspace)."""
    conf = cfg if cfg is not None else host_resources.load_resource_config(root)
    if int(conf.get("budget_tokens", 0) or 0) <= 0 and float(conf.get("budget_usd", 0.0) or 0.0) <= 0.0:
        return {"budget_tokens": 0, "budget_usd": 0.0, "exceeded": False, "advisories": []}
    summary = summarize_usage(root, intent=intent, cfg=conf)
    return summary["budget"]


def summarize_usage(
    root: Path,
    record_dir: Optional[Path] = None,
    *,
    intent: Optional[str] = None,
    cfg: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Aggregate token/cost ledger (optionally filtered to `intent`) plus merged audit stats."""
    conf = cfg if cfg is not None else host_resources.load_resource_config(root)
    ledger_path = root / LEDGER_REL
    by_model: Dict[str, Dict[str, Any]] = {}
    total_in = 0
    total_out = 0
    total_cache = 0
    total_usd = 0.0
    entries = 0

    if ledger_path.is_file():
        for raw in ledger_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            raw_s = raw.strip()
            if not raw_s:
                continue
            try:
                row = json.loads(raw_s)
            except Exception:
                continue
            if not isinstance(row, dict):
                continue
            if not _row_matches_intent(row, intent):
                continue
            model = str(row.get("model") or "unknown")
            inp = _as_int(row.get("input_tokens"))
            out = _as_int(row.get("output_tokens"))
            cache = _as_int(row.get("cache_read_tokens"))
            usd = _as_float(row.get("estimated_usd"))

            bucket = by_model.setdefault(
                model,
                {
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "cache_read_tokens": 0,
                    "estimated_usd": 0.0,
                    "calls": 0,
                },
            )
            bucket["input_tokens"] += inp
            bucket["output_tokens"] += out
            bucket["cache_read_tokens"] += cache
            bucket["estimated_usd"] = round(bucket["estimated_usd"] + usd, 6)
            bucket["calls"] += 1

            total_in += inp
            total_out += out
            total_cache += cache
            total_usd += usd
            entries += 1

    audit_summary = None
    if record_dir and record_dir.is_dir():
        audit_summary = audit_store.summarize_events(audit_store.read_merged_events(record_dir))

    total_tokens = total_in + total_out + total_cache
    est_usd = round(total_usd, 4)
    scope_label = f"intent `{intent}`" if intent else "workspace"
    budget = evaluate_budget(total_tokens, est_usd, conf, scope_label=scope_label)

    return {
        "intent": intent,
        "has_telemetry": entries > 0,
        "entries": entries,
        "input_tokens": total_in,
        "output_tokens": total_out,
        "cache_read_tokens": total_cache,
        "total_tokens": total_tokens,
        "estimated_usd": est_usd,
        "by_model": by_model,
        "budget": budget,
        "advisories": list(budget["advisories"]),
        "audit": audit_summary,
    }


def summarize_usage_by_phase(
    root: Path,
    record_dir: Optional[Path] = None,
    *,
    intent: Optional[str] = None,
) -> Dict[str, Any]:
    """Break down token usage into Planning (ideation+inception) vs Building (construction) vs Operation.

    Uses exact transcript rows when available; otherwise falls back cleanly to an
    artifact-size proxy (`chars // 4` of generated Markdown per phase) clearly labeled.
    """
    ledger_path = root / LEDGER_REL
    by_phase: Dict[str, Dict[str, Any]] = {}
    entries = 0

    if ledger_path.is_file():
        for raw in ledger_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            raw_s = raw.strip()
            if not raw_s:
                continue
            try:
                row = json.loads(raw_s)
            except Exception:
                continue
            if not isinstance(row, dict):
                continue
            if not _row_matches_intent(row, intent):
                continue
            phase = str(row.get("phase") or "untagged").strip().lower() or "untagged"
            inp = _as_int(row.get("input_tokens"))
            out = _as_int(row.get("output_tokens"))
            cache = _as_int(row.get("cache_read_tokens"))
            usd = _as_float(row.get("estimated_usd"))
            b = by_phase.setdefault(
                phase,
                {"calls": 0, "input_tokens": 0, "output_tokens": 0, "cache_read_tokens": 0, "total_tokens": 0, "estimated_usd": 0.0},
            )
            b["calls"] += 1
            b["input_tokens"] += inp
            b["output_tokens"] += out
            b["cache_read_tokens"] += cache
            b["total_tokens"] += inp + out + cache
            b["estimated_usd"] = round(b["estimated_usd"] + usd, 6)
            entries += 1

    if entries > 0:
        source = "transcript"
        note = "exact token usage from harness transcript telemetry"
    else:
        source = "artifact_proxy"
        note = "estimated from artifacts (chars/4); transcript telemetry unavailable"
        if record_dir and record_dir.is_dir():
            for phase in ("ideation", "inception", "construction", "operation"):
                pdir = record_dir / phase
                if not pdir.is_dir():
                    continue
                chars = 0
                files = 0
                for md in pdir.rglob("*.md"):
                    if md.is_file():
                        try:
                            chars += len(md.read_text(encoding="utf-8", errors="ignore"))
                            files += 1
                        except OSError:
                            pass
                if files > 0:
                    est = max(1, chars // 4)
                    by_phase[phase] = {
                        "calls": files,
                        "input_tokens": 0,
                        "output_tokens": est,
                        "cache_read_tokens": 0,
                        "total_tokens": est,
                        "estimated_usd": 0.0,
                    }

    planning = sum(by_phase.get(p, {}).get("total_tokens", 0) for p in ("ideation", "inception"))
    building = by_phase.get("construction", {}).get("total_tokens", 0)
    operation = by_phase.get("operation", {}).get("total_tokens", 0)
    untagged = by_phase.get("untagged", {}).get("total_tokens", 0)
    grand_total = sum(b.get("total_tokens", 0) for b in by_phase.values())
    other = max(0, grand_total - planning - building - operation - untagged)

    def _pct(val: int) -> float:
        return round((val / grand_total) * 100.0, 1) if grand_total > 0 else 0.0

    return {
        "source": source,
        "has_telemetry": entries > 0,
        "note": note,
        "total_tokens": grand_total,
        "planning_tokens": planning,
        "planning_pct": _pct(planning),
        "building_tokens": building,
        "building_pct": _pct(building),
        "operation_tokens": operation,
        "operation_pct": _pct(operation),
        "other_tokens": other,
        "other_pct": _pct(other),
        "untagged_tokens": untagged,
        "by_phase": by_phase,
    }


def format_phase_usage_report(data: Dict[str, Any]) -> str:
    lines = [
        "## AI-DLC Lite Planning vs. Building Token Breakdown",
        f"_Source: {data['note']}_",
        "",
    ]
    if data["total_tokens"] == 0:
        lines.append("No phase telemetry or phase artifacts recorded yet.")
        return "\n".join(lines)

    lines.extend(
        [
            f"- **Planning (ideation + inception)**: {_format_tok(data['planning_tokens'])} tok ({data['planning_pct']}%)",
            f"- **Building (construction)**: {_format_tok(data['building_tokens'])} tok ({data['building_pct']}%)",
        ]
    )
    if data["operation_tokens"] > 0:
        lines.append(f"- **Operation**: {_format_tok(data['operation_tokens'])} tok ({data['operation_pct']}%)")
    if data.get("other_tokens", 0) > 0:
        lines.append(f"- **Other (init/custom)**: {_format_tok(data['other_tokens'])} tok ({data.get('other_pct', 0.0)}%)")
    if data["untagged_tokens"] > 0:
        lines.append(f"- **Untagged**: {_format_tok(data['untagged_tokens'])} tok")
    lines.extend(["", "| Phase | Entries/Files | Total Tokens | Est. USD |", "|---|---|---|---|"])
    for phase, b in sorted(data["by_phase"].items()):
        usd_s = f"${b['estimated_usd']:.4f}" if data["has_telemetry"] else "n/a"
        lines.append(f"| `{phase}` | {b['calls']} | {_format_tok(b['total_tokens'])} | {usd_s} |")
    return "\n".join(lines)


def _format_tok(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.2f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}k"
    return str(n)


def format_usage_report(summary: Dict[str, Any]) -> str:
    lines: List[str] = ["## AI-DLC Lite Session Activity & Cost Summary", ""]

    audit = summary.get("audit")
    if audit:
        lines.extend(
            [
                "### Workflow Activity (Merged Audit)",
                f"- **Total events**: {audit['total_events']} (across {len(audit['shards'])} audit file(s))",
                f"- **Stages completed**: {audit['stages_completed']} | **Gates approved**: {audit['gates_approved']} | **Revisions**: {audit['revisions']} | **Artifacts modified**: {audit['artifacts_modified']}",
                "",
            ]
        )

    lines.append(
        f"### Token & Cost Telemetry ({'intent: `' + summary['intent'] + '`' if summary.get('intent') else 'workspace'})"
    )
    if not summary.get("has_telemetry"):
        lines.append(
            "No token telemetry recorded on this harness yet. "
            "(Telemetry is captured automatically when the harness passes `transcriptPath` to hooks.)"
        )
        return "\n".join(lines)

    lines.extend(
        [
            f"- **Total tokens**: {_format_tok(summary['total_tokens'])} "
            f"(in: {_format_tok(summary['input_tokens'])}, out: {_format_tok(summary['output_tokens'])}, cache: {_format_tok(summary['cache_read_tokens'])})",
            f"- **Estimated cost**: ~${summary['estimated_usd']:.4f} (rates from `.agents/hooks/model-rates.json`)",
        ]
    )
    for adv in summary.get("advisories") or []:
        lines.append(f"- **Advisory**: {adv}")
    lines.extend(
        [
            "",
            "| Model | Calls | Input | Output | Cache Read | Est. USD |",
            "|---|---|---|---|---|---|",
        ]
    )
    for model, b in sorted(summary["by_model"].items()):
        lines.append(
            f"| `{model}` | {b['calls']} | {_format_tok(b['input_tokens'])} | "
            f"{_format_tok(b['output_tokens'])} | {_format_tok(b['cache_read_tokens'])} | "
            f"${b['estimated_usd']:.4f} |"
        )
    return "\n".join(lines)


def _read_hook_mode(root: Path) -> str:
    cfg = root / ".agents" / "hooks" / "config.json"
    if cfg.is_file():
        try:
            return str(json.loads(cfg.read_text(encoding="utf-8")).get("mode", "advisory"))
        except Exception:
            pass
    return "advisory"


def _parse_state_brief(state_path: Path) -> Dict[str, Any]:
    text = state_path.read_text(encoding="utf-8", errors="ignore")
    fields: Dict[str, str] = {}
    for key in ("Scope", "Current Stage", "Lifecycle Phase", "Current Phase", "Status", "Archived"):
        m = re.search(rf"(?mi)^\s*[-*]\s*\*\*{re.escape(key)}\*\*\s*:\s*(.+)$", text)
        if m:
            fields[key] = m.group(1).strip().strip("`")
    done = len(re.findall(r"(?m)^\s*-\s*\[x\]\s+", text))
    total = len(re.findall(r"(?m)^\s*-\s*\[[ x\-?R]\]\s+", text))
    return {"fields": fields, "done": done, "total": total}


def render_statusline(root: Path) -> str:
    """Render a compact 1-line status bar for terminals / prompts."""
    mode = _read_hook_mode(root)
    space = "default"
    sp_file = root / "aidlc" / "active-space"
    if sp_file.is_file():
        val = sp_file.read_text(encoding="utf-8").strip()
        if val:
            space = val

    intent_file = root / "aidlc" / "spaces" / space / "intents" / "active-intent"
    if not intent_file.is_file():
        return f"[AI-DLC] idle | {mode}"

    intent = intent_file.read_text(encoding="utf-8").strip()
    if not intent:
        return f"[AI-DLC] idle | {mode}"

    state_path = root / "aidlc" / "spaces" / space / "intents" / intent / "aidlc-state.md"
    scope = "?"
    stage = "?"
    progress = ""
    if state_path.is_file():
        parsed = _parse_state_brief(state_path)
        if parsed["fields"].get("Archived", "").strip().lower() == "true":
            return f"[AI-DLC] idle | {mode}"
        scope = parsed["fields"].get("Scope", "?")
        stage = parsed["fields"].get("Current Stage", "?")
        if parsed["total"] > 0:
            progress = f" ({parsed['done']}/{parsed['total']})"

    parts = [f"[AI-DLC] {intent}", scope, f"{stage}{progress}", mode]

    cfg = host_resources.load_resource_config(root)
    usage = summarize_usage(root, intent=intent, cfg=cfg)
    if not usage["has_telemetry"]:
        # Fallback to workspace-wide totals for legacy pre-intent-tagged rows
        usage = summarize_usage(root, cfg=cfg)
    if usage["has_telemetry"]:
        parts.append(f"{_format_tok(usage['total_tokens'])} tok (~${usage['estimated_usd']:.2f})")

    badges: List[str] = []
    if usage.get("budget", {}).get("exceeded"):
        badges.append("BUDGET!")
    try:
        local_res = host_resources.probe_local_resources(root, cfg=cfg)
        host_badges = host_resources.statusline_pressure_badges(local_res)
        if host_badges:
            badges.append(host_badges)
    except Exception:
        pass
    if badges:
        parts.append(" ".join(badges))

    return " | ".join(parts)
