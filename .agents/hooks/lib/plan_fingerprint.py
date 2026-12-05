"""Plan fingerprint: detect a code plan that changed after the person approved it.

The fingerprint is the SHA-256 of ``code-generation-plan.md`` plus
``unit-test-instructions.md`` (when present) in one code-generation directory.
It is stamped into ``code-generation-questions.md`` as a ``Plan Fingerprint:``
line when the person answers ``Approve Plan``. Questions files without a stamp
(approved before this feature) stay approved.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Optional

PLAN_FILE = "code-generation-plan.md"
TESTS_FILE = "unit-test-instructions.md"
QUESTIONS_FILE = "code-generation-questions.md"
_STAMP_RE = re.compile(r"^Plan Fingerprint:\s*([0-9a-f]{64})\s*$", re.MULTILINE)


def compute(directory: Path) -> Optional[str]:
    """Return the fingerprint for a code-generation directory, or None without a plan."""
    plan = directory / PLAN_FILE
    if not plan.is_file():
        return None
    digest = hashlib.sha256()
    for name in (PLAN_FILE, TESTS_FILE):
        part = directory / name
        if part.is_file():
            digest.update(name.encode("utf-8") + b"\0")
            digest.update(part.read_bytes().replace(b"\r\n", b"\n") + b"\0")
    return digest.hexdigest()


def read_stamp(questions_path: Path) -> Optional[str]:
    """Return the stamped fingerprint in a questions file, if any."""
    try:
        match = _STAMP_RE.search(questions_path.read_text(encoding="utf-8"))
    except OSError:
        return None
    return match.group(1) if match else None


def stamp(directory: Path) -> str:
    """Write or replace the ``Plan Fingerprint:`` line; return the fingerprint."""
    value = compute(directory)
    if value is None:
        raise FileNotFoundError(f"{PLAN_FILE} not found in {directory}")
    questions = directory / QUESTIONS_FILE
    text = questions.read_text(encoding="utf-8") if questions.is_file() else ""
    line = f"Plan Fingerprint: {value}"
    if _STAMP_RE.search(text):
        text = _STAMP_RE.sub(line, text, count=1)
    else:
        text = text.rstrip("\n") + ("\n\n" if text else "") + line + "\n"
    questions.write_text(text, encoding="utf-8")
    return value


def status(directory: Path) -> str:
    """Return ``changed``, ``ok`` or ``unstamped`` for an approved plan directory."""
    stamped = read_stamp(directory / QUESTIONS_FILE)
    if stamped is None:
        return "unstamped"
    return "ok" if stamped == compute(directory) else "changed"
