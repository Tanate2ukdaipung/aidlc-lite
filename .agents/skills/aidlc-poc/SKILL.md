---
name: aidlc-poc
description: >
  Start an AI-DLC Lite workflow using the poc scope (8 stages, Minimal depth, ultra-light
  ceremony): rapid time-boxed prototype or technical spike with hypothesis, success criteria,
  runnable demo/smoke test, and a Promote-or-Archive exit decision.
---

# AI-DLC Lite — PoC Mode (`/aidlc-poc`)

Shortcut for `/aidlc --scope poc <idea or hypothesis to prove>`:
1. Load `.agents/skills/aidlc/SKILL.md` and `.agents/workflows/scopes/aidlc-poc.md`.
2. Run the workflow with scope `poc` (Minimal depth, `skeleton: off`, `review_cap: none`, ultra-light ceremony: `guard_policy`, `sensors`, `learnings`, `summary_confirmation`, `plan_approval`, and `collaborators` all `off`, 8 stages per `.agents/workflows/scope-matrix.md`).
3. Keep `intent-capture` focused on the **PoC Brief** (core question/hypothesis, pass/fail success criteria, throwaway boundaries, and optional time-box), build the fastest runnable proof in `code-generation` and `build-and-test`, and finish with the **PoC Exit Decision** (**Promote to `mvp`**, **Promote to `feature`**, **Archive spike**, or **Iterate spike**).
