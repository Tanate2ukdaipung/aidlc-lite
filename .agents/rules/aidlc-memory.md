---
name: aidlc-memory
description: Active AI-DLC layered memory and policy rules (org → team → project → phase). Read and apply in order on every AI-DLC workflow.
trigger: always_on
---

# AI-DLC Lite — Active Layered Memory

AI-DLC Lite resolves policy through a strict-additive five-layer chain:

```
org → team → project → phase → stage
```

Narrower layers add project- or team-specific specialization and **must not contradict** broader policy layers. When persisting a new learning into `team.md` or `project.md`, compare it against `org.md` first and surface any conflict to the user before writing.

## Active Policy Files

Resolve `<space>` from `aidlc/active-space` (default: `default`), then read and apply these files in order:

1. **Organization defaults**: `aidlc/spaces/<space>/memory/org.md`
2. **Team practices**: `aidlc/spaces/<space>/memory/team.md`
3. **Project rules**: `aidlc/spaces/<space>/memory/project.md`
4. **Active phase policy** (load the file matching the current phase):
   - Ideation: `aidlc/spaces/<space>/memory/phases/ideation.md`
   - Inception: `aidlc/spaces/<space>/memory/phases/inception.md`
   - Construction: `aidlc/spaces/<space>/memory/phases/construction.md`
   - Operation: `aidlc/spaces/<space>/memory/phases/operation.md`

## Team Knowledge (Targeted, On-Demand)

When acting as a specific persona (e.g., `aidlc-architect-agent`), load **only the specific knowledge files needed for the current stage or task** — never blanket-read entire knowledge directories:
1. `.agents/workflows/knowledge/aidlc-shared/<referenced-file>.md` (only when referenced — e.g., `audit-format.md` only when checking an event schema)
2. `.agents/workflows/knowledge/<agent-name>/<stage-guide>.md` (only the guide matching the active stage)
3. `aidlc/spaces/<space>/knowledge/aidlc-shared/` (relevant user-maintained files, if present)
4. `aidlc/spaces/<space>/knowledge/<agent-name>/` (relevant user-maintained files, if present)
