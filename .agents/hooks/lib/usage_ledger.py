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

from . import audit_store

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
                "model": model,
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


def summarize_usage(root: Path, record_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Aggregate token/cost ledger plus optional merged audit event statistics."""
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
            model = str(row.get("model") or "unknown")
            inp = _as_int(row.get("input_tokens"))
            out = _as_int(row.get("output_tokens"))
            cache = _as_int(row.get("cache_read_tokens"))
            usd = float(row.get("estimated_usd") or 0.0)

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

    return {
        "has_telemetry": entries > 0,
        "entries": entries,
        "input_tokens": total_in,
        "output_tokens": total_out,
        "cache_read_tokens": total_cache,
        "total_tokens": total_in + total_out + total_cache,
        "estimated_usd": round(total_usd, 4),
        "by_model": by_model,
        "audit": audit_summary,
    }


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

    lines.append("### Token & Cost Telemetry")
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
    for key in ("Scope", "Current Stage", "Current Phase", "Status", "Archived"):
        m = re.search(rf"(?mi)^\s*[-*]\s*\*\*{re.escape(key)}\*\*\s*:\s*(.+)$", text)
        if m:
            fields[key] = m.group(1).strip().strip("`")
    done = len(re.findall(r"(?m)^\s*-\s*\[[xS]\]\s+", text))
    total = len(re.findall(r"(?m)^\s*-\s*\[[ x\-?RS]\]\s+", text))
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

    usage = summarize_usage(root)
    if usage["has_telemetry"]:
        parts.append(f"{_format_tok(usage['total_tokens'])} tok (~${usage['estimated_usd']:.2f})")

    return " | ".join(parts)
