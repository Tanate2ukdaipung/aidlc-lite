---
slug: state-init
phase: initialization
execution: ALWAYS
condition: Creates full populated state file and determines routing — auto-proceeds
lead_agent: orchestrator
support_agents: []
mode: inline
produces: []
consumes: []
requires_stage:
  - workspace-detection
sensors: []
scopes:
  - enterprise
  - feature
  - mvp
  - poc
  - bugfix
  - refactor
  - infra
  - security-patch
  - classic
  - workshop
  - express
inputs: workspace classification from workspace-detection, scope from orchestrator
outputs: <record>/aidlc-state.md (full populated version, engine-resolved)
---

# State Initialization

Runs deterministically inside `aidlc-utility init`. Kept as reference for state-file contract.

## Steps

### Step 1: Update State

1. Update `<record>/aidlc-state.md`: set `Current Stage` to `initializing state`
2. Mark state-init as `[-]` in progress

### Step 2: Create Full State File

Read the state contract from `.agents/workflows/knowledge/aidlc-shared/state-template.md`.
Overwrite `<record>/aidlc-state.md` with the full populated version derived
from `.agents/workflows/scope-matrix.md`:
- Project description: persist the exact verbatim text in
  `<record>/project-description.md`; write a safe single-line preview to the
  state `Project` field
- Project type (greenfield/brownfield from workspace-detection)
- Workspace state (languages, frameworks, build system from workspace-detection)
- Start date — current UTC ISO 8601 timestamp (`YYYY-MM-DDTHH:MM:SSZ`)
- Scope configuration (stages to execute/skip per `.agents/workflows/scope-matrix.md`)
- Full stage progress checkboxes (all stages, with INITIALIZATION stages marked [x] for workspace-scaffold, workspace-detection)
- Mark state-init as `[-]` in progress
- Total Stages: count EXECUTE stages only (not SKIP) from `.agents/workflows/scope-matrix.md`.
- Completed: set to number of completed INITIALIZATION stages (typically 3)
- In Progress: set to first post-initialization stage name
- Active Agent: set to lead agent of the first post-initialization stage (from `.agents/workflows/scope-matrix.md`)

### Step 3: Determine Routing

Based on project type:
- **Brownfield** → First post-initialization stage: reverse-engineering (Inception)
- **Greenfield** → First post-initialization stage: requirements-analysis (Inception), skip reverse-engineering

Update aidlc-state.md with the routing decision:
- Set `Stages to Execute` and `Stages to Skip` based on scope + project type
- Mark reverse-engineering as SKIP for greenfield projects

### Step 4: Finalize State

**If invoked from `--init`:**
- Set Lifecycle Phase to READY
- Set Current Stage to `workspace initialized — run /aidlc [scope] to start`
- Do NOT continue to the Ideation phase

**If invoked from workflow start:**
- Set Lifecycle Phase to the first post-initialization phase (IDEATION or INCEPTION depending on scope)
- Set Current Stage to the first post-initialization stage

### Step 5: Update State and Audit

1. Mark state-init as `[x]` completed in `<record>/aidlc-state.md`
2. Append WORKSPACE_INITIALISED event to `<record>/audit.md` with project type and tech stack summary

### Step 6: Auto-Proceed

This stage has NO approval gate — it auto-proceeds to the first post-initialization stage (or stops if invoked from --init).

## Sensors

This stage writes `<record>/aidlc-state.md` directly as a structured manifest,
not the kind of free-form artefact the markdown-shape checklists target — so the
frontmatter `sensors:` list is empty.

Imports: none.

A future state-shape check should be a dedicated manifest imported here.

## Learn

Follow stage-protocol.md §13 by maintaining
`<record>/<phase>/<stage>/memory.md` under the four standard headings; the
memory file stays in the artefact directory and the stage file remains
immutable. This auto-proceeding bootstrap stage (`gate: false`) has no
approval gate, so skip surfacing and persisting learnings and the mandatory
"Anything to add for next time?" question; the gate-bound ritual begins with
the first post-initialization stage.
