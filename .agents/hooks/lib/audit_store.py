"""
AI-DLC Lite v0.4.0 — Per-Clone Audit Shards & Merged Chronological Reader (#1).

Writes append-only audit events to machine-local shards
(`<record>/audit/<host>-<clone>.md`) when sharding is enabled so concurrent
teammates on the same intent never merge-conflict on a single `audit.md`.

Backward-compatible: `read_merged_events(record_dir)` reads BOTH legacy
`<record>/audit.md` and all `<record>/audit/*.md` shards, merging and sorting
them chronologically by Timestamp.
"""

from __future__ import annotations

import datetime as _dt
import os
import re
import secrets
import socket
from pathlib import Path
from typing import Any, Dict, List, Optional

CLONE_ID_REL = Path("aidlc") / ".aidlc-clone-id"
CLONE_ID_RE = re.compile(r"^[0-9a-fA-F]{4,32}$")
HEADING_EVENT_RE = re.compile(
    r"^#{2,3}\s+(\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}:\d{2}[^\s]*)\s*(?:[-—|:]\s*)(.+)$"
)


def utc_now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sanitized_hostname() -> str:
    try:
        raw = socket.gethostname().split(".")[0].lower()
    except Exception:
        raw = "local"
    cleaned = re.sub(r"[^a-z0-9-]+", "-", raw).strip("-")
    return (cleaned[:24] or "local")


def get_or_mint_clone_id(root: Path) -> str:
    """Return the machine-local 8-char hex clone ID from `aidlc/.aidlc-clone-id`."""
    override = os.environ.get("AIDLC_CLONE_ID", "").strip()
    if override and CLONE_ID_RE.match(override):
        return override.lower()

    token_path = root / CLONE_ID_REL
    try:
        if token_path.is_file():
            existing = token_path.read_text(encoding="utf-8").strip()
            if CLONE_ID_RE.match(existing):
                return existing.lower()
    except Exception:
        pass

    minted = secrets.token_hex(4)
    try:
        token_path.parent.mkdir(parents=True, exist_ok=True)
        token_path.write_text(minted + "\n", encoding="utf-8")
    except Exception:
        pass
    return minted


def shard_path(root: Path, record_dir: Path, *, sharding: bool = True) -> Path:
    """Resolve the active audit file path (per-clone shard or legacy single file)."""
    if not sharding:
        return record_dir / "audit.md"
    host = sanitized_hostname()
    clone = get_or_mint_clone_id(root)
    return record_dir / "audit" / f"{host}-{clone}.md"


def append_event(
    root: Path,
    record_dir: Path,
    event: str,
    extra_fields: Dict[str, str],
    *,
    sharding: bool = True,
    timestamp: Optional[str] = None,
) -> Path:
    """Append a structured audit event block to the active shard or `audit.md`."""
    target = shard_path(root, record_dir, sharding=sharding)
    target.parent.mkdir(parents=True, exist_ok=True)
    ts = timestamp or utc_now_iso()
    lines = ["---", f"Timestamp: {ts}", f"Event: {event}"]
    for k, v in extra_fields.items():
        if v is not None and str(v) != "":
            lines.append(f"{k}: {v}")
    block = "\n".join(lines) + "\n\n"
    with target.open("a", encoding="utf-8") as fh:
        fh.write(block)
    return target


def parse_audit_file(path: Path, source_label: str) -> List[Dict[str, Any]]:
    """Parse structured `---`-delimited (or legacy Markdown heading) audit entries."""
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return []

    events: List[Dict[str, Any]] = []
    # Split on horizontal rule lines (`---` alone on a line)
    raw_blocks = re.split(r"(?m)^---\s*$", text)
    seq = 0
    for block in raw_blocks:
        stripped = block.strip()
        if not stripped:
            continue

        fields: Dict[str, str] = {}
        timestamp = ""
        event_name = ""

        for line in stripped.splitlines():
            line_s = line.strip()
            if not line_s:
                continue
            hm = HEADING_EVENT_RE.match(line_s)
            if hm and not timestamp:
                timestamp = hm.group(1).strip()
                event_name = hm.group(2).strip()
                continue
            if ":" in line_s and not line_s.startswith("#"):
                k, v = line_s.split(":", 1)
                key = k.strip().lstrip("-* ").strip("*` ")
                val = v.strip()
                kl = key.lower()
                if kl == "timestamp" and not timestamp:
                    timestamp = val
                elif kl == "event" and not event_name:
                    event_name = val
                elif key:
                    fields[key] = val

        if not timestamp and not event_name:
            continue

        events.append(
            {
                "timestamp": timestamp,
                "event": event_name or "EVENT",
                "fields": fields,
                "source": source_label,
                "seq": seq,
            }
        )
        seq += 1

    return events


def read_merged_events(record_dir: Path) -> List[Dict[str, Any]]:
    """Read legacy `audit.md` + all `audit/*.md` shards and sort chronologically."""
    merged: List[Dict[str, Any]] = []

    legacy = record_dir / "audit.md"
    if legacy.is_file():
        merged.extend(parse_audit_file(legacy, "audit.md"))

    shards_dir = record_dir / "audit"
    if shards_dir.is_dir():
        for shard in sorted(shards_dir.glob("*.md")):
            merged.extend(parse_audit_file(shard, f"audit/{shard.name}"))

    # Sort chronologically; entries without timestamps stay in original order at the end
    merged.sort(key=lambda e: (e["timestamp"] or "9999-99-99T99:99:99Z", e["source"], e["seq"]))
    return merged


def summarize_events(events: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compute counts and timeline summary across merged audit events."""
    by_event: Dict[str, int] = {}
    shards = sorted({e["source"] for e in events})
    timestamps = [e["timestamp"] for e in events if e["timestamp"]]
    for e in events:
        name = e["event"]
        by_event[name] = by_event.get(name, 0) + 1

    return {
        "total_events": len(events),
        "by_event": by_event,
        "gates_approved": by_event.get("GATE_APPROVED", 0),
        "revisions": by_event.get("STAGE_REVISING", 0),
        "artifacts_modified": by_event.get("ARTIFACT_MODIFIED", 0),
        "stages_completed": by_event.get("STAGE_COMPLETED", 0),
        "shards": shards,
        "first_timestamp": timestamps[0] if timestamps else None,
        "last_timestamp": timestamps[-1] if timestamps else None,
    }


def format_replay(events: List[Dict[str, Any]], *, limit: Optional[int] = None) -> str:
    """Format merged events as a concise Markdown chronological timeline."""
    if not events:
        return "No audit events recorded for this intent yet."

    shown = events[-limit:] if (limit and limit > 0) else events
    lines = [
        "| Timestamp | Event | Details | Source |",
        "|---|---|---|---|",
    ]
    for e in shown:
        ts = e["timestamp"] or "-"
        ev = e["event"]
        details = "; ".join(f"{k}={v}" for k, v in list(e["fields"].items())[:4]) or "-"
        details = details.replace("|", "\\|")
        src = e["source"]
        lines.append(f"| `{ts}` | `{ev}` | {details} | `{src}` |")
    return "\n".join(lines)
