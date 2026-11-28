---
name: aidlc-bugfix
description: >
  Start an AI-DLC Lite workflow using the bugfix scope (9 stages, Minimal depth):
  root-cause analysis, targeted fix, regression test, and deployment verification.
---

# AI-DLC Lite — Bugfix Scope (`/aidlc-bugfix`)

Shortcut for `/aidlc --scope bugfix <request>`:
1. Load `.agents/skills/aidlc/SKILL.md` and `.agents/workflows/scopes/aidlc-bugfix.md`.
2. Run the workflow with scope `bugfix` (Minimal depth, `skeleton: off`, 9 stages per `.agents/workflows/scope-matrix.md`).
