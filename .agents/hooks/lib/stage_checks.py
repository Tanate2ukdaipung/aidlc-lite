"""
AI-DLC Lite v0.6.0 — 0-Token Deterministic Stage Checks (Python 3 stdlib only).

Runs fast, read-only pre-gate checks on a stage's produced artifacts without
spending LLM tokens on mechanical checklists:
  1. `produces:` existence & non-empty verification (respecting Test Strategy)
  2. Unfilled placeholders (blank `[Answer]:`, `TBD`, `TODO`, `{{...}}`)
  3. Broken relative Markdown links
  4. `traceability.json` target-path validation
  5. Unconfirmed `assumed` decision count from `<record>/decisions.md`
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from . import host_resources


def _parse_frontmatter(path: Path) -> Tuple[Optional[str], List[str]]:
    """Extract `(phase, produces_list)` from a stage Markdown file's YAML frontmatter."""
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return None, []
    m = re.match(r"---\r?\n(.*?)\r?\n---", text, re.DOTALL)
    if not m:
        return None, []
    fm = m.group(1)

    phase_m = re.search(r"^phase:\s*([A-Za-z0-9_-]+)\s*$", fm, re.MULTILINE)
    phase = phase_m.group(1).strip() if phase_m else path.parent.name

    produces: List[str] = []
    in_produces = False
    for line in fm.splitlines():
        if re.match(r"^produces:\s*$", line):
            in_produces = True
            continue
        if in_produces:
            item_m = re.match(r"^\s+-\s+(.+?)\s*$", line)
            if item_m:
                val = item_m.group(1).strip().strip("\"'")
                if val:
                    produces.append(val)
            elif line.strip() and not line.startswith(" "):
                in_produces = False
    return phase, produces


def parse_stage_produces(stage_file: Path) -> List[str]:
    """Return declared `produces:` stems from a stage file's YAML frontmatter."""
    _, produces = _parse_frontmatter(stage_file)
    return produces


def find_stage_file(root: Path, stage_slug: str) -> Optional[Path]:
    stages_root = root / ".agents" / "workflows" / "stages"
    if not stages_root.is_dir():
        return None
    for candidate in sorted(stages_root.glob(f"*/{stage_slug}.md")):
        if candidate.is_file():
            return candidate
    return None


def _read_state_field(record_dir: Path, key: str) -> str:
    st = record_dir / "aidlc-state.md"
    if not st.is_file():
        return ""
    text = st.read_text(encoding="utf-8", errors="ignore")
    m = re.search(rf"(?mi)^\s*[-*]\s*\*\*{re.escape(key)}\*\*\s*:\s*(.+)$", text)
    return m.group(1).strip().strip("`") if m else ""


def _rel_label(path: Path, base: Path) -> str:
    try:
        return str(path.relative_to(base))
    except ValueError:
        return path.name


def _mask_fenced_code_lines(text: str) -> List[str]:
    """Return lines with CommonMark fenced code blocks (backticks & tildes, nested or unclosed) blanked out.

    Preserves exact 1-based line numbers for all lines outside fenced blocks.
    """
    out: List[str] = []
    open_char: Optional[str] = None
    open_len = 0
    for line in text.splitlines():
        m = re.match(r"^[ ]{0,3}(`{3,}|~{3,})(.*)$", line)
        if open_char is None:
            if m:
                fence = m.group(1)
                info = m.group(2)
                # CommonMark: backtick fence info string cannot contain backticks
                if fence[0] == "`" and "`" in info:
                    out.append(line)
                    continue
                open_char = fence[0]
                open_len = len(fence)
                out.append("")
                continue
            out.append(line)
        else:
            # Closing fence: same char, length >= open_len, only optional trailing spaces
            close_m = re.match(rf"^[ ]{{0,3}}{re.escape(open_char)}{{{open_len},}}[ \t]*$", line)
            if close_m:
                open_char = None
                open_len = 0
            out.append("")
    return out


def _strip_inline_code(text: str) -> str:
    return re.sub(r"`[^`\n]+`", "", text)


def _check_markdown_file(
    md_path: Path,
    record_dir: Path,
    root: Path,
) -> Tuple[List[str], List[str]]:
    errors: List[str] = []
    warnings: List[str] = []
    try:
        raw = md_path.read_text(encoding="utf-8", errors="ignore")
    except OSError as exc:
        return [f"Could not read {md_path.name}: {exc}"], []

    rel_label = _rel_label(md_path, record_dir)
    if not raw.strip():
        return [f"Empty artifact: {rel_label}"], []

    masked_lines = _mask_fenced_code_lines(raw)
    is_questions = md_path.name.endswith("-questions.md")

    # 1. Placeholders (exact 1-based line numbers preserved)
    for lineno, line in enumerate(masked_lines, start=1):
        no_code = _strip_inline_code(line)
        if re.match(r"^\s*\[Answer\]:\s*$", no_code):
            msg = f"{rel_label}:{lineno} has blank `[Answer]:` placeholder"
            if is_questions:
                errors.append(msg)
            else:
                warnings.append(msg)
        unnegated = re.sub(
            r"\b(?:no|zero|without)\s+(?:tbd|todo)s?(?:\s*(?:/|\bor\b|\bnor\b)\s*(?:tbd|todo)s?)*\b",
            "",
            no_code,
            flags=re.IGNORECASE,
        )
        if re.search(r"\b(?:TBD|TODO)\b", unnegated):
            errors.append(f"{rel_label}:{lineno} contains unresolved TBD/TODO marker")
        if re.search(r"\{\{[^{}\n]+\}\}", no_code):
            errors.append(f"{rel_label}:{lineno} contains unresolved template token `{{{{...}}}}`")

    # 2. Broken relative Markdown links
    for lineno, line in enumerate(masked_lines, start=1):
        no_code = _strip_inline_code(line)
        for m in re.finditer(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", no_code):
            target = m.group(1).strip()
            if (
                not target
                or target.startswith("#")
                or re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", target)
                or "<" in target
                or "*" in target
            ):
                continue
            target_path = target.split("#", 1)[0].split("?", 1)[0]
            if not target_path:
                continue
            candidates = (
                md_path.parent / target_path,
                record_dir / target_path,
                root / target_path,
            )
            if not any(c.exists() for c in candidates):
                errors.append(f"{rel_label}:{lineno} broken relative link `{target}`")

    return errors, warnings


def _check_traceability_json(trace_path: Path, root: Path, record_dir: Path) -> List[str]:
    errors: List[str] = []
    try:
        data = json.loads(trace_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"Invalid JSON in {trace_path.name}: {exc}"]

    rel_paths: List[str] = []

    def _walk(obj: Any) -> None:
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k in ("path", "file", "file_path", "target", "artifact") and isinstance(v, str) and v.strip():
                    rel_paths.append(v.strip())
                elif k in ("files", "paths", "targets", "artifacts") and isinstance(v, list):
                    for item in v:
                        if isinstance(item, str) and item.strip():
                            rel_paths.append(item.strip())
                        else:
                            _walk(item)
                else:
                    _walk(v)
        elif isinstance(obj, list):
            for item in obj:
                _walk(item)

    _walk(data)
    for rel in rel_paths:
        if rel.startswith("http://") or rel.startswith("https://") or "<" in rel:
            continue
        if not ((root / rel).exists() or (record_dir / rel).exists() or (trace_path.parent / rel).exists()):
            errors.append(f"{trace_path.name}: referenced target does not exist `{rel}`")
    return errors


def _read_assumed_decisions(record_dir: Path) -> List[str]:
    dec = record_dir / "decisions.md"
    if not dec.is_file():
        return []
    assumed: List[str] = []
    for line in dec.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = line.strip()
        if not s.startswith("|") or s.startswith("|---") or s.lower().startswith("| id"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) >= 5 and cells[4].lower() == "assumed":
            assumed.append(f"{cells[0]} ({cells[1]}): {cells[2]}")
    return assumed


PRODUCES_FILENAME_OVERRIDES: Dict[str, str] = {
    "traceability": "traceability.json",
    "build-test-results": "test-results.md",
}

BUILD_AND_TEST_STRATEGY_EXCLUDES: Dict[str, set[str]] = {
    "minimal": {
        "integration-test-instructions",
        "performance-test-instructions",
        "security-test-instructions",
    },
    "standard": {
        "performance-test-instructions",
        "security-test-instructions",
    },
    "comprehensive": set(),
}


def produces_to_filename(stem: str) -> str:
    if stem in PRODUCES_FILENAME_OVERRIDES:
        return PRODUCES_FILENAME_OVERRIDES[stem]
    if "." in stem:
        return stem
    return f"{stem}.md"


def _should_skip_produce_by_test_strategy(stage_slug: str, prod: str, test_strategy: str) -> bool:
    if stage_slug != "build-and-test":
        return False
    ts = test_strategy.strip().lower()
    excluded = BUILD_AND_TEST_STRATEGY_EXCLUDES.get(ts, set())
    return prod in excluded or Path(prod).stem in excluded


def check_stage(root: Path, record_dir: Path, stage_slug: str) -> Dict[str, Any]:
    """Run deterministic 0-token checks for `stage_slug` under `record_dir`."""
    errors: List[str] = []
    warnings: List[str] = []
    checked_files: List[str] = []

    stage_file = find_stage_file(root, stage_slug)
    phase: Optional[str] = None
    produces: List[str] = []
    if stage_file:
        phase, produces = _parse_frontmatter(stage_file)
    else:
        errors.append(f"Unknown stage `{stage_slug}`: definition not found under .agents/workflows/stages/*/{stage_slug}.md")

    test_strategy = _read_state_field(record_dir, "Test Strategy")
    space_dir = record_dir.parent.parent  # aidlc/spaces/<space>

    # 1. Verify declared `produces:` entries exist
    candidate_md_files: List[Path] = []
    candidate_trace_files: List[Path] = []
    stage_dir = (record_dir / phase / stage_slug) if phase else (record_dir / stage_slug)

    if stage_slug == "reverse-engineering" and produces:
        codekb_root = space_dir / "codekb"
        repo_dirs = [d for d in sorted(codekb_root.iterdir()) if d.is_dir()] if codekb_root.is_dir() else []
        if not repo_dirs:
            errors.append(f"Missing CodeKB directory under `{codekb_root.relative_to(root)}` ({len(produces)} required artifacts)")
        else:
            for rdir in repo_dirs:
                for prod in produces:
                    fname = produces_to_filename(prod)
                    p = rdir / fname
                    if not p.is_file():
                        errors.append(f"Missing required artifact `codekb/{rdir.name}/{fname}`")
                    elif p.suffix.lower() == ".md":
                        candidate_md_files.append(p)
    else:
        for prod in produces:
            if _should_skip_produce_by_test_strategy(stage_slug, prod, test_strategy):
                continue
            fname = produces_to_filename(prod)
            is_optional_questions = prod.endswith("-questions") and prod != "code-generation-questions"

            direct = stage_dir / fname
            rel_rec = record_dir / fname
            unit_matches: List[Path] = []
            if phase == "construction" and (record_dir / "construction").is_dir():
                unit_matches = [p for p in sorted((record_dir / "construction").glob(f"*/{stage_slug}/{fname}")) if p.is_file()]

            found_list: List[Path] = []
            if direct.is_file():
                found_list.append(direct)
            if rel_rec.is_file() and rel_rec != direct:
                found_list.append(rel_rec)
            for um in unit_matches:
                if um not in found_list:
                    found_list.append(um)

            if not found_list:
                if not is_optional_questions:
                    errors.append(f"Missing required artifact `{fname}`")
                continue

            for found in found_list:
                if found.suffix.lower() == ".md":
                    candidate_md_files.append(found)
                elif found.name == "traceability.json":
                    candidate_trace_files.append(found)

    # Also scan any Markdown/traceability files inside <record>/<phase>/<stage_slug>/
    if phase:
        stage_dir = record_dir / phase / stage_slug
        if stage_dir.is_dir():
            for p in sorted(stage_dir.rglob("*")):
                if not p.is_file() or p.name == "memory.md":
                    continue
                if p.suffix.lower() == ".md" and p not in candidate_md_files:
                    candidate_md_files.append(p)
                elif p.name == "traceability.json" and p not in candidate_trace_files:
                    candidate_trace_files.append(p)

    # 2. Check Markdown files for placeholders and broken links
    seen: set[Path] = set()
    for md_path in candidate_md_files:
        resolved = md_path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        checked_files.append(_rel_label(md_path, record_dir))
        e, w = _check_markdown_file(md_path, record_dir, root)
        errors.extend(e)
        warnings.extend(w)

    # 3. Validate traceability.json targets
    for tp in candidate_trace_files:
        checked_files.append(_rel_label(tp, record_dir))
        errors.extend(_check_traceability_json(tp, root, record_dir))

    # 4. Surface unconfirmed `assumed` decisions from decisions.md
    assumed = _read_assumed_decisions(record_dir)
    if assumed:
        warnings.append(f"{len(assumed)} unconfirmed [ASSUMED] decision(s) in decisions.md to review at gate")

    # 5. 0-Token Mockup Parity Check (when intent has approved mockups)
    mockup_files = _find_intent_mockups(record_dir)
    if mockup_files and stage_slug in ("code-generation", "build-and-test"):
        m_err, m_warn = _check_mockup_parity(record_dir, stage_slug, mockup_files)
        errors.extend(m_err)
        warnings.extend(m_warn)

    # 6. Rolling context-capsule hygiene advisories (non-blocking)
    warnings.extend(_check_context_capsule_hygiene(root, record_dir))

    return {
        "ok": len(errors) == 0,
        "stage": stage_slug,
        "phase": phase or "unknown",
        "checked_files": checked_files,
        "errors": errors,
        "warnings": warnings,
        "assumed_decisions": assumed,
    }


def _check_context_capsule_hygiene(root: Path, record_dir: Path) -> List[str]:
    """Warn softly when brief.md or decisions.md grows past configured context-diet caps."""
    warnings: List[str] = []
    cfg = host_resources.load_resource_config(root)
    max_brief = int(cfg.get("max_brief_lines", 35))
    max_dec = int(cfg.get("max_decisions_rows", 60))

    brief_path = record_dir / "brief.md"
    if max_brief > 0 and brief_path.is_file():
        try:
            line_count = len(brief_path.read_text(encoding="utf-8", errors="ignore").splitlines())
            if line_count > max_brief:
                warnings.append(
                    f"brief.md has {line_count} lines (soft cap {max_brief}); condense rolling brief to keep context lean"
                )
        except OSError:
            pass

    dec_path = record_dir / "decisions.md"
    if max_dec > 0 and dec_path.is_file():
        try:
            rows = 0
            for line in dec_path.read_text(encoding="utf-8", errors="ignore").splitlines():
                s = line.strip()
                if s.startswith("|") and not s.startswith("|---") and not s.lower().startswith("| id"):
                    rows += 1
            if rows > max_dec:
                warnings.append(
                    f"decisions.md has {rows} rows (soft cap {max_dec}); archive superseded decisions or promote durable rules to project.md"
                )
        except OSError:
            pass
    return warnings


_MOCKUP_EXTENSIONS = {".md", ".html", ".htm", ".png", ".jpg", ".jpeg", ".webp", ".svg"}
_NON_UI_DIAGRAM_STEMS = ("interaction-diagram", "system-interaction", "api-flow")


def _find_intent_mockups(record_dir: Path) -> List[str]:
    """Return relative paths of approved mockup artifacts under the active intent."""
    found: List[str] = []
    for sub in ("inception/refined-mockups", "ideation/rough-mockups"):
        d = record_dir / sub
        if d.is_dir():
            for p in sorted(d.rglob("*")):
                if not p.is_file() or p.suffix.lower() not in _MOCKUP_EXTENSIONS:
                    continue
                if p.name == "memory.md" or p.name.endswith("-questions.md") or p.name == "review.md":
                    continue
                if sub == "ideation/rough-mockups" and any(tok in p.stem.lower() for tok in _NON_UI_DIAGRAM_STEMS):
                    continue
                rel = _rel_label(p, record_dir)
                if rel not in found:
                    found.append(rel)
    for p in sorted(record_dir.rglob("*mockup*")):
        if not p.is_file() or p.suffix.lower() not in _MOCKUP_EXTENSIONS:
            continue
        if p.name == "memory.md" or p.name.endswith("-questions.md") or p.name == "review.md":
            continue
        rel = _rel_label(p, record_dir)
        if rel not in found:
            found.append(rel)
    return found


def _is_md_separator_row(line: str) -> bool:
    s = line.strip()
    return bool(re.fullmatch(r"\|[\s:\-\|]+", s)) and "-" in s


def _split_md_table_row(line: str) -> List[str]:
    inner = line.strip()
    if inner.startswith("|"):
        inner = inner[1:]
    if inner.endswith("|") and not inner.endswith(r"\|"):
        inner = inner[:-1]
    return [cell.replace(r"\|", "|").strip() for cell in re.split(r"(?<!\\)\|", inner)]


def _normalize_parity_status(raw_cell: str) -> Tuple[str, str]:
    """Return (leading_status_token_upper, stripped_text) from a parity Status cell."""
    cleaned = re.sub(r"[*_`~\[\]]+", "", raw_cell).strip()
    cleaned = re.sub(r"^[^A-Za-z0-9]+", "", cleaned).strip()
    m = re.match(r"^([A-Za-z]+)", cleaned)
    token = m.group(1).upper() if m else ""
    return token, cleaned


def _check_mockup_parity(
    record_dir: Path,
    stage_slug: str,
    mockup_files: List[str],
) -> Tuple[List[str], List[str]]:
    errors: List[str] = []
    warnings: List[str] = []
    label = ", ".join(mockup_files[:3])
    if stage_slug == "code-generation":
        plans = sorted((record_dir / "construction").rglob("code-generation-plan.md")) if (record_dir / "construction").is_dir() else []
        for plan in plans:
            text = plan.read_text(encoding="utf-8", errors="ignore")
            if "mockup" not in text.lower():
                warnings.append(
                    f"{_rel_label(plan, record_dir)}: intent has approved mockup(s) ({label}) — "
                    "add a Mockup Element Checklist before writing UI code"
                )
        return errors, warnings

    # build-and-test: require `## Mockup Parity` table(s) in build-and-test-summary.md outside code fences,
    # with at least one data row and every row's Status in the strict allowlist (PASS / DEVIATION).
    summaries = sorted((record_dir / "construction").rglob("build-and-test-summary.md")) if (record_dir / "construction").is_dir() else []
    for summary in summaries:
        rel = _rel_label(summary, record_dir)
        raw_text = summary.read_text(encoding="utf-8", errors="ignore")
        masked_text = "\n".join(_mask_fenced_code_lines(raw_text))
        # Strip HTML comments before locating sections so commented-out headings/tables cannot satisfy parity
        masked_text = re.sub(r"<!--.*?-->", "", masked_text, flags=re.DOTALL)
        sections = list(re.finditer(r"(?mi)^##\s+Mockup Parity\b(.*?)(?=^##\s+|\Z)", masked_text, re.DOTALL))
        if not sections:
            errors.append(
                f"{rel}: missing `## Mockup Parity` verification table (intent has approved mockup(s): {label})"
            )
            continue

        data_rows = 0
        for sec in sections:
            body = sec.group(1)
            # Split into contiguous pipe-table blocks so each table's header/status column is parsed accurately
            table_blocks: List[List[str]] = []
            cur_block: List[str] = []
            for line in body.splitlines():
                s = line.strip()
                if s.startswith("|"):
                    cur_block.append(s)
                else:
                    if cur_block:
                        table_blocks.append(cur_block)
                        cur_block = []
            if cur_block:
                table_blocks.append(cur_block)

            last_status_col = -1
            for block in table_blocks:
                status_col = last_status_col
                for row_idx, row_line in enumerate(block):
                    if _is_md_separator_row(row_line):
                        continue
                    cells = _split_md_table_row(row_line)
                    if len(cells) < 2:
                        continue
                    # Treat only the first row of a table block as its header when immediately followed by a separator
                    if row_idx == 0 and row_idx + 1 < len(block) and _is_md_separator_row(block[row_idx + 1]):
                        status_col = -1
                        for idx, hcell in enumerate(cells):
                            if hcell.strip().lower() == "status":
                                status_col = idx
                                break
                        if status_col < 0:
                            for idx, hcell in enumerate(cells):
                                if "status" in hcell.lower():
                                    status_col = idx
                                    break
                        last_status_col = status_col
                        continue
                    data_rows += 1
                    raw_status = (
                        cells[status_col]
                        if (status_col >= 0 and status_col < len(cells))
                        else (cells[-1] if status_col < 0 else "")
                    )
                    token, cleaned = _normalize_parity_status(raw_status)
                    cleaned_unnegated = re.sub(
                        r"\b(?:no|zero|without)\s+(?:fail|failed|drift|drifted|mismatch)(?:es|s)?\b",
                        "",
                        cleaned,
                        flags=re.IGNORECASE,
                    )
                    has_bad_kw = bool(
                        re.search(
                            r"\b(?:FAIL|FAILED|DRIFT|DRIFTED|MISMATCH|NOT\s+VERIFIED|UNVERIFIED)\b",
                            cleaned_unnegated,
                            re.IGNORECASE,
                        )
                    )
                    if token not in ("PASS", "DEVIATION") or has_bad_kw:
                        shown = raw_status if raw_status else "(empty)"
                        errors.append(
                            f"{rel}: Mockup Parity failed for `{cells[0]}` (status: {shown}; expected PASS or DEVIATION)"
                        )
        if data_rows == 0:
            errors.append(f"{rel}: `## Mockup Parity` section has no verified table rows")
    return errors, warnings


def format_check_report(result: Dict[str, Any]) -> str:
    status = "OK" if result["ok"] else "FAILED"
    lines = [
        f"Stage check `{result['stage']}` ({result['phase']}): {status} "
        f"[{len(result['checked_files'])} file(s), {len(result['errors'])} error(s), {len(result['warnings'])} warning(s)]"
    ]
    for e in result["errors"]:
        lines.append(f"  [ERROR] {e}")
    for w in result["warnings"]:
        lines.append(f"  [WARN]  {w}")
    for a in result["assumed_decisions"]:
        lines.append(f"  [ASSUMED] {a}")
    return "\n".join(lines)
