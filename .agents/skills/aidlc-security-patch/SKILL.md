---
name: aidlc-security-patch
description: >
  Start an AI-DLC Lite workflow using the security-patch scope (10 stages, Standard depth):
  focused vulnerability assessment, remediation, regression verification, and safe rollout.
---

# AI-DLC Lite — Security Patch Scope (`/aidlc-security-patch`)

Shortcut for `/aidlc --scope security-patch <request>`:
1. Load `.agents/skills/aidlc/SKILL.md` and `.agents/workflows/scopes/aidlc-security-patch.md`.
2. Run the workflow with scope `security-patch` (Standard depth, `skeleton: off`, 10 stages per `.agents/workflows/scope-matrix.md`).
