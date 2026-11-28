# Stage Protocol — Error Recovery & Change Handling

Load this module alongside `stage-protocol.md` when encountering missing upstream artifacts, broken assumptions, corrupted/missing state, or mid-workflow change requests and backward jumps.

---

## 6. Error Recovery

### 6.1 Missing Upstream Artifact (`consumes`)
When a stage expects an upstream artifact that does not exist:
- **Expected absence** (the producing stage was `SKIP` by scope design or conditionally skipped): proceed normally using the available upstream context and note the absence briefly in `memory.md` if relevant.
- **Unexpected absence** (an in-scope prerequisite is missing or empty): STOP and surface the gap to the user with plain options via `question-rendering.md`:
  1. **Run the missing prerequisite stage first** (`--stage <upstream-slug>`)
  2. **Proceed without it** (document the gap and assumptions in `memory.md`)
  3. **Other**

### 6.2 State / Audit Recovery
If `<record>/aidlc-state.md` is missing or out of sync with the files on disk:
1. Inspect existing stage directories under `<record>/<phase>/<stage>/` and `<record>/audit.md`.
2. Propose a reconciled state summary to the user and ask for confirmation before updating `aidlc-state.md`.
3. Log a `RECOVERY_PERFORMED` note in `audit.md`.

### 6.3 Interrupted Session Recovery
If a prior session stopped mid-stage (checkbox is `[-]` or `[R]`):
1. Read `<record>/aidlc-state.md`, `<record>/<phase>/<stage>/memory.md`, and any partial artifacts already written.
2. Summarize what is already on disk and ask the user whether to **Resume where it left off**, **Redo this stage from scratch**, or **Jump to another stage**.

---

## 7. Change Handling & Backward Jumps

### 7.1 Scope / Requirement Changes Mid-Workflow
When the user asks to change requirements, architecture, or scope after downstream stages have already completed:
1. Identify the earliest stage affected by the change (the **jump target**).
2. List every completed downstream stage/artifact that may be invalidated by re-running that target stage.
3. Ask the user to confirm the backward jump via `question-rendering.md`:
   - **Jump back to `<target>` and re-evaluate invalidated downstream stages**
   - **Apply as an incremental change in the current stage** (log deviation in `memory.md`)
   - **Reshape the remaining plan with `/aidlc compose`**
   - **Other**
4. On confirmation:
   - Reset the target stage to `[-]` (and mark affected downstream stages `[ ]` pending re-verification) in `aidlc-state.md`.
   - Append `STAGE_JUMPED` to `audit.md` noting direction (`backward`), source stage, target stage, and affected downstream artifacts.
   - Preserve prior artifact history (revise in place or archive if redoing from scratch) and never silently delete user files without asking.

### 7.2 Forward Jumps
If the user explicitly asks to jump forward (`--stage <slug>` or `--phase <name>`):
- List the intermediate `EXECUTE` stages that will be skipped, ask the user to confirm, mark skipped stages `[S] (skipped by forward jump)` in `aidlc-state.md`, append `STAGE_SKIPPED` and `STAGE_JUMPED` to `audit.md`, and begin the target stage.
