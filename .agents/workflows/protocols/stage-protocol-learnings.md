# Learnings Protocol Module

Load this module when `aidlc-state.md` shows **Learnings: on**. When it is `off`, keep no stage diary and take no learnings step.

## Stage diary

Append timestamped bullets to the stage's `memory.md` as you work (`<record>/<phase>/<stage>/memory.md`, or `<record>/construction/<unit>/<stage>/memory.md` for a per-Unit stage) under **Interpretations**, **Deviations**, **Tradeoffs** and **Open questions**. The diary is the stage's record and stays in the artifact directory. None of it is offered to the person.

## The step (between the completion message and the approval gate)

Ask something in two cases only:

1. **The person corrected you in this stage, and it would apply next time**: they asked for changes at the gate, or corrected what you did or assumed, and the correction is a way of working (a convention, a rule for this project or team). A one-off fix (a typo, a wrong name, one value) is not offered, and neither is an answer to a check's own question.
2. **The person asked you to keep something** ("next time, use the shared fixtures", "from now on …"): keep it with no question, for the project unless they named the team, and say in one line what you kept and where.

For case 1, ask one structured question per correction: "You asked me to <their change>. Keep that for next time?" with **Yes, for this project**, **Yes, for the team**, **No**. Otherwise ask nothing: no "Anything to add?" and no question about your diary. Go from the completion message straight to the gate.

## Persisting

- A kept correction is appended as a practice line under the fitting heading in `aidlc/spaces/<space>/memory/project.md` (default) or `team.md`. There is no separate learnings file.
- Compare it with `org.md` first and flag any conflict. Never write to `org.md`.
- Stage files under `.agents/workflows/stages/` are never edited by this step.
- Append `LEARNING_PERSISTED` (kept) or `LEARNING_CHECKED` (asked, declined) to the audit trail.

Per-Unit stages without a gate keep their diary and defer the step to the stage's final gate. A `--single` run keeps no diary and runs no learnings step.
