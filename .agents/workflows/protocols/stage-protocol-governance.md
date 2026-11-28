# Stage Protocol — Phase Boundary Governance

Load this module alongside `stage-protocol.md` whenever the last in-scope stage of a phase completes and the workflow transitions to the next phase (`Initialization → Ideation → Inception → Construction → Operation`).

---

## Phase Boundary Verification Checklist

Before starting the first stage of the next phase:

1. **Completeness check**: Verify every in-scope (`EXECUTE`) stage in the outgoing phase is marked `[x]` (completed) or `[S]` (explicitly skipped with reason) in `<record>/aidlc-state.md`.
2. **Traceability sanity check**:
   - *Ideation → Inception*: Intent, scope boundaries, and feasibility constraints are clear and approved.
   - *Inception → Construction*: Requirements, units, contracts (if in scope), and delivery plan are consistent with no unresolved blocking contradictions.
   - *Construction → Operation*: Code builds cleanly, active testing posture & regression tests pass, and deployment prerequisites are documented.
3. **Update state & audit**:
   - Mark the outgoing phase `Verified` and the incoming phase `Active` under `## Phase Progress` in `<record>/aidlc-state.md`.
   - Append `PHASE_VERIFIED`, `PHASE_COMPLETED`, and `PHASE_STARTED` blocks to `<record>/audit.md`.
4. **Surface any gaps**: If a critical gap is spotted at the boundary, pause and flag it to the user before entering the next phase.
