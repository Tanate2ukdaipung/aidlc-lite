"""
AI-DLC Lite — Compact Context Pack Builder (Python 3 stdlib only).

Bundles only non-empty layered memory rules (`org.md`, `team.md`, `project.md`,
active `phases/<phase>.md` — skipping unmodified comment/heading-only template
stubs) together with the active intent's rolling `<record>/brief.md`,
`<record>/decisions.md`, a compact local host resource line, and soft budget /
context-size advisories so downstream stages minimize input tokens.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from . import host_resources, usage_ledger

# Known standard org.md H2 headings filtered by active phase unless `--full` is set.
# Any custom user heading is ALWAYS kept.
_ORG_KNOWN_PHASE_HEADINGS: Set[str] = {
    "way of working",
    "walking skeleton",
    "testing posture",
    "deployment",
    "code style",
    "forbidden",
    "mandated",
    "corrections",
}

_ORG_PHASE_ALLOWLIST: Dict[str, Set[str]] = {
    "ideation": {"way of working", "forbidden", "mandated", "corrections"},
    "inception": {"way of working", "testing posture", "forbidden", "mandated", "corrections"},
    "construction": {"way of working", "walking skeleton", "testing posture", "code style", "forbidden", "mandated", "corrections"},
    "operation": {"way of working", "deployment", "forbidden", "mandated", "corrections"},
}


def strip_template_stub(text: str) -> str:
    """Return substantive Markdown content after removing comments, template intro quotes, and empty headings.

    Returns an empty string when a memory file is still an unmodified stub.
    """
    no_comments = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    lines = no_comments.splitlines()

    kept_sections: List[Tuple[str, List[str]]] = []
    current_heading = ""
    current_body: List[str] = []

    def _flush() -> None:
        body_clean = [b for b in current_body if b.strip()]
        if body_clean:
            kept_sections.append((current_heading, body_clean))

    in_intro = True
    saw_intro_quote = False
    for raw in lines:
        s = raw.strip()
        if not s:
            if saw_intro_quote:
                in_intro = False
            if current_body and current_body[-1] != "":
                current_body.append("")
            continue
        if s.startswith("# "):
            continue
        if in_intro and s.startswith(">"):
            saw_intro_quote = True
            continue
        if s.startswith("## "):
            in_intro = False
            _flush()
            current_heading = s
            current_body = []
            continue
        in_intro = False
        current_body.append(raw.rstrip())

    _flush()
    if not kept_sections:
        return ""

    out: List[str] = []
    for heading, body in kept_sections:
        if heading:
            out.append(heading)
        out.extend(body)
        out.append("")
    return "\n".join(out).strip()


def _condense_long_bullets(body_lines: List[str], *, max_line_chars: int = 360) -> Tuple[List[str], bool]:
    """Condense very long single-line policy bullets to their lead sentence (preserving short rules)."""
    out: List[str] = []
    condensed = False
    for line in body_lines:
        if len(line) > max_line_chars and line.lstrip().startswith(("-", "*")):
            condensed = True
            # Keep up to the first sentence terminator after char 120, or hard-slice cleanly
            m = re.search(r"[.!?](?:\s|$)", line[120:max_line_chars])
            if m:
                cut = 120 + m.end()
                out.append(line[:cut].rstrip() + " _(full text in org.md; use `--full`)_")
            else:
                out.append(line[: max_line_chars - 30].rstrip() + "... _(see org.md; use `--full`)_")
        else:
            out.append(line)
    return out, condensed


def filter_org_for_phase(substantive: str, active_phase: str) -> Tuple[str, List[str], bool]:
    """Filter standard `org.md` sections to the active phase and condense oversized boilerplate bullets.

    Returns `(filtered_text, omitted_headings, condensed_bullets)`.
    """
    allow = _ORG_PHASE_ALLOWLIST.get(active_phase)
    sections: List[Tuple[str, List[str]]] = []
    cur_h = ""
    cur_b: List[str] = []
    for line in substantive.splitlines():
        if line.startswith("## "):
            if cur_h or cur_b:
                sections.append((cur_h, cur_b))
            cur_h = line
            cur_b = []
        else:
            cur_b.append(line)
    if cur_h or cur_b:
        sections.append((cur_h, cur_b))

    kept: List[str] = []
    omitted: List[str] = []
    condensed_any = False

    for heading, body in sections:
        key = heading[3:].strip().lower() if heading.startswith("## ") else ""
        if allow and key in _ORG_KNOWN_PHASE_HEADINGS and key not in allow:
            omitted.append(heading[3:].strip())
            continue
        if key == "mandated":
            body, c = _condense_long_bullets(body)
            condensed_any = condensed_any or c
        if heading:
            kept.append(heading)
        kept.extend(body)
        if not kept or kept[-1] != "":
            kept.append("")

    return "\n".join(kept).strip(), omitted, condensed_any


def _detect_phase(record_dir: Optional[Path]) -> str:
    if not record_dir:
        return ""
    st = record_dir / "aidlc-state.md"
    if not st.is_file():
        return ""
    text = st.read_text(encoding="utf-8", errors="ignore")
    for key in ("Lifecycle Phase", "Current Phase"):
        m = re.search(rf"(?mi)^\s*[-*]\s*\*\*{re.escape(key)}\*\*\s*:\s*(.+)$", text)
        if m:
            return m.group(1).strip().strip("`").lower()
    return ""


def build_context_pack(
    root: Path,
    space: str = "default",
    record_dir: Optional[Path] = None,
    phase: Optional[str] = None,
    *,
    full: bool = False,
    include_host: bool = True,
) -> Dict[str, Any]:
    """Assemble compact context digest skipping unmodified memory template stubs."""
    active_phase = (phase or "").strip().lower() or _detect_phase(record_dir)
    cfg = host_resources.load_resource_config(root)
    mem_dir = root / "aidlc" / "spaces" / space / "memory"
    warnings: List[str] = []
    omitted_org_sections: List[str] = []
    if not mem_dir.is_dir():
        warnings.append(f"Space `{space}` memory directory not found: {mem_dir}")

    memory_candidates: List[Tuple[str, Path]] = [
        ("Org Rules", mem_dir / "org.md"),
        ("Team Rules", mem_dir / "team.md"),
        ("Project Rules", mem_dir / "project.md"),
    ]
    if active_phase and active_phase in ("ideation", "inception", "construction", "operation"):
        memory_candidates.append((f"Phase Rules ({active_phase})", mem_dir / "phases" / f"{active_phase}.md"))

    included_files: List[str] = []
    skipped_stubs: List[str] = []
    sections: List[str] = [
        f"# AI-DLC Context Pack (space: `{space}`" + (f", phase: `{active_phase}`" if active_phase else "") + ")",
        "",
    ]

    def _rel(p: Path, fallback: str) -> str:
        try:
            return str(p.relative_to(root))
        except ValueError:
            return fallback

    for label, path in memory_candidates:
        rel = _rel(path, str(path))
        if not path.is_file():
            continue
        raw = path.read_text(encoding="utf-8", errors="ignore")
        substantive = strip_template_stub(raw)
        if not substantive:
            skipped_stubs.append(rel)
            continue
        if label == "Org Rules" and not full:
            substantive, omitted_org_sections, _ = filter_org_for_phase(substantive, active_phase)
            if not substantive:
                skipped_stubs.append(rel)
                continue
        included_files.append(rel)
        sections.extend([f"## {label} (`{rel}`)", "", substantive, ""])

    if record_dir and record_dir.is_dir():
        for label, fname in (("Intent Brief", "brief.md"), ("Decision Ledger", "decisions.md")):
            p = record_dir / fname
            if not p.is_file():
                continue
            rel = _rel(p, fname)
            body = p.read_text(encoding="utf-8", errors="ignore").strip()
            if not body:
                skipped_stubs.append(rel)
                continue
            included_files.append(rel)
            sections.extend([f"## {label} (`{rel}`)", "", body, ""])

    host_snapshot: Optional[Dict[str, Any]] = None
    if include_host:
        try:
            host_snapshot = host_resources.probe_local_resources(root, cfg=cfg)
            sections.extend(["## Host Resources", "", host_resources.format_compact_host_line(host_snapshot), ""])
            for adv in host_snapshot.get("advisories", []):
                warnings.append(adv)
        except Exception:
            pass

    # Soft intent budget advisory (opt-in when budget_tokens or budget_usd > 0)
    intent_name = record_dir.name if (record_dir and record_dir.is_dir()) else None
    try:
        budget = usage_ledger.check_budget_advisory(root, intent=intent_name, cfg=cfg)
        for adv in budget.get("advisories", []):
            warnings.append(adv)
    except Exception:
        pass

    if omitted_org_sections:
        sections.append(
            f"_Filtered phase-irrelevant org sections ({', '.join(omitted_org_sections)}); pass `--full` to include all._"
        )
    if skipped_stubs:
        sections.append(f"_Skipped unmodified template stub(s): {', '.join(skipped_stubs)}_")

    pre_markdown = "\n".join(sections).strip() + "\n"
    max_chars = int(cfg.get("max_context_pack_chars", 12000))
    if max_chars > 0 and len(pre_markdown) > max_chars:
        warnings.append(
            f"Context pack size ({len(pre_markdown)} chars / ~{max(1, len(pre_markdown) // 4)} est. tokens) "
            f"exceeds soft budget ({max_chars} chars); trim brief.md/decisions.md or redundant memory rules."
        )

    for w in warnings:
        sections.append(f"_Advisory: {w}_")

    markdown = "\n".join(sections).strip() + "\n"
    return {
        "space": space,
        "phase": active_phase or None,
        "full": full,
        "included_files": included_files,
        "skipped_stubs": skipped_stubs,
        "omitted_org_sections": omitted_org_sections,
        "host_resources": host_snapshot,
        "warnings": warnings,
        "char_count": len(markdown),
        "est_tokens": max(1, len(markdown) // 4),
        "markdown": markdown,
    }
