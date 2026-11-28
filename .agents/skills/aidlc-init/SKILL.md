---
name: aidlc-init
description: >
  Initialize an AI-DLC Lite workspace record (scaffold directories, detect greenfield/brownfield
  tech stack, and create aidlc-state.md + audit.md) without immediately starting ideation or inception.
---

# AI-DLC Lite — Workspace Initialization (`/aidlc-init`)

Run the three initialization stages (`0.1`–`0.3`) to set up the workspace and initial intent record:

1. Load `.agents/skills/aidlc/SKILL.md` §2 Step C.
2. Execute in order:
   - `.agents/workflows/stages/initialization/workspace-scaffold.md`
   - `.agents/workflows/stages/initialization/workspace-detection.md`
   - `.agents/workflows/stages/initialization/state-init.md`
3. Set `Lifecycle Phase: READY` and `Current Stage: workspace initialized — run /aidlc [scope] to start` in `<record>/aidlc-state.md`.
4. Summarize detected project type, tech stack, and created files, then stop.
