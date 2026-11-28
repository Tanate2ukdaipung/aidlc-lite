---
name: aidlc-express
description: >
  Start an AI-DLC Lite workflow using the express scope (10 stages, Minimal depth):
  fast path for small, clear features with requirement-driven unit tests.
---

# AI-DLC Lite — Express Scope (`/aidlc-express`)

Shortcut for `/aidlc --scope express <request>`:
1. Load `.agents/skills/aidlc/SKILL.md` and `.agents/workflows/scopes/aidlc-express.md`.
2. Run the workflow with scope `express` (Minimal depth, `skeleton: off`, 10 stages per `.agents/workflows/scope-matrix.md`).
