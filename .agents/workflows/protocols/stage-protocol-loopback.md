# Loop-back Protocol Module

Load this module on every Code Generation and Build and Test step. It refines `stage-protocol-construction.md` §5.

## Build and Test failure loop-back (3.6 → 3.5)

When Build and Test diagnoses a failure whose **root cause lies in the generated code or an approach chosen at code generation** (not in the test/build scaffolding), the workflow may return to Code Generation and repair it instead of dead-ending at the gate.

- The person's **Retry with fix** answer at the failure question authorizes the jump. Under an explicit autonomy grant the loop-back runs without asking, but fresh Plan Approval stays a human stop.
- **Which Units go back**: only the Unit(s) the diagnosis names. Every other Unit keeps its finished work, reviews, plan approval and checkpoint approval and is not re-run or asked about again. A cause that spans every Unit, or cannot be pinned to one, reopens Code Generation for every Unit. Stages before Code Generation keep their work.
- **Loop-Back Log**: append `### Loop-back N — <ISO timestamp>` (Diagnosis, Root-cause stage, Planned fix, Estimated impact) to `test-results.md` under `## Loop-Back Log`, and a matching Deviations entry to the stage diary. The count of entries is the bound: **at most 3 per intent**. Only entries this protocol writes count; a jump the person asked for does not. The log is append-only; never "Redo" Build and Test, which would erase it.
- **Reopen**: set the named Units' Code Generation back to `[R]` in `aidlc-state.md`, append `STAGE_JUMPED` (and a unit-tagged `GATE_REJECTED` per reopened Unit) to the audit trail, and reset each reopened Unit's Plan Approval `[Answer]:` to blank.
- **Plan approval on replay**: the repaired plan needs the person's approval again before any generation (`aidlc_cli.py plan stamp` after approval). "Retry with fix" authorizes the jump, not plan content the person has not reviewed.
- Apply the planned fix **only** to the named Units, keep untouched work as it is, re-run the reviewer for each reopened Unit, then let Build and Test run again with a fresh Step 9. The failed Build and Test gate was never presented, so its learnings step waits for the passing run.
- When the bound is reached, stop and ask the person (Retry, Skip, Abort, Other) as in §5.
