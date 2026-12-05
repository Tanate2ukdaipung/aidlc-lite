# Collaborators Protocol Module

Load this module when `aidlc-state.md` shows **Collaborators: on** and the stage lists `support_agents` with a `mode` other than `inline`. When Collaborators is `off`, the stage runs with its lead agent only.

## Who writes what

- Each support agent writes its own **contribution file** at `<record>/<phase>/<stage>/contributions/<agent-slug>.md` (per-Unit stages: under the Unit's stage directory). One file per agent, so parallel work never conflicts. Its first line names the agent and the draft it reviewed.
- The **lead** integrates contributions into the stage's `produces` artifacts and owns their final state. Contribution files are part of the stage's permanent record: dissent stays on disk.
- `pipeline`: the chain writes the artifacts in sequence and the lead records each hand-off in the stage diary.

## `mob` rounds

1. **Round 1**: each support agent reviews the lead's draft independently and writes its contribution. The lead integrates.
2. **Triage** unresolved objections:
   - **Judgment calls** (scope, risk appetite, priority): ask the person mid-stage as a structured question, written to the stage's questions file with a blank `[Answer]:` before presenting.
   - **Knowledge disputes** (an expert can settle it): round 2 — re-dispatch each objecting agent with the revised draft and the others' positions, to confirm or maintain. Two rounds at most.
3. Maintained dissent is quoted verbatim in the completion summary at the gate. Under autonomous Construction it is recorded in the artifact and the audit trail and surfaces at the final-batch gate instead of halting.
