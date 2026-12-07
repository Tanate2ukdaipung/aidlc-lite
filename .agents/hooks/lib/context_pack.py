"""
AI-DLC Lite v0.6.0 — Compact Context Pack Builder (Python 3 stdlib only).

Bundles only non-empty layered memory rules (`org.md`, `team.md`, `project.md`,
active `phases/<phase>.md` — skipping unmodified comment/heading-only template
stubs) together with the active intent's rolling `<record>/brief.md` and
`<record>/decisions.md` so downstream stages avoid wasting input tokens on
empty boilerplate templates.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def strip_template_stub(text: str) -> str:
    """Return substantive Markdown content after removing comments, template intro quotes, and empty headings.

    Returns an empty string when a memory file is still an unmodified stub.
    """
    no_comments = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    lines = no_comments.splitlines()

    # Drop leading title + template doc blockquotes before first substantive body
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
                # A blank line ends the top template doc blockquote; later `>` lines are user rules.
                in_intro = False
            if current_body and current_body[-1] != "":
                current_body.append("")
            continue
        if s.startswith("# "):
            # Top-level file title
            continue
        if in_intro and s.startswith(">"):
            # Template instruction blockquote immediately under the file title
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
) -> Dict[str, Any]:
    """Assemble compact context digest skipping unmodified memory template stubs."""
    active_phase = (phase or "").strip().lower() or _detect_phase(record_dir)
    mem_dir = root / "aidlc" / "spaces" / space / "memory"
    warnings: List[str] = []
    if not mem_dir.is_dir():
        warnings.append(f"Space `{space}` memory directory not found: {mem_dir}")

    memory_candidates: List[tuple[str, Path]] = [
        ("Org Rules", mem_dir / "org.md"),
        ("Team Rules", mem_dir / "team.md"),
        ("Project Rules", mem_dir / "project.md"),
    ]
    if active_phase and active_phase in ("ideation", "inception", "construction", "operation"):
        memory_candidates.append((f"Phase Rules ({active_phase})", mem_dir / "phases" / f"{active_phase}.md"))

    included_files: List[str] = []
    skipped_stubs: List[str] = []
    sections: List[str] = [f"# AI-DLC Context Pack (space: `{space}`" + (f", phase: `{active_phase}`" if active_phase else "") + ")", ""]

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

    if skipped_stubs:
        sections.append(f"_Skipped unmodified template stub(s): {', '.join(skipped_stubs)}_")
    for w in warnings:
        sections.append(f"_Warning: {w}_")

    markdown = "\n".join(sections).strip() + "\n"
    return {
        "space": space,
        "phase": active_phase or None,
        "included_files": included_files,
        "skipped_stubs": skipped_stubs,
        "warnings": warnings,
        "char_count": len(markdown),
        "est_tokens": max(1, len(markdown) // 4),
        "markdown": markdown,
    }
