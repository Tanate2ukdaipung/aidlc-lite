---
id: upstream-coverage
kind: advisory-checklist
default_severity: advisory
fire_on: pre-gate
description: Advisory check verifying that key decisions, constraints, and requirements from upstream consumed artifacts are carried forward without silent drops.
---

# Advisory Checklist — Upstream Coverage (`upstream-coverage`)

Before presenting the stage's approval gate, compare the stage's `produces` deliverables against its `consumes` upstream artifacts:

- [ ] Every in-scope requirement, constraint, or user decision from upstream artifacts is accounted for in this stage's output.
- [ ] Any intentional scope reduction, deferral, or deviation from upstream decisions is explicitly documented in both the deliverable and `<record>/<phase>/<stage>/memory.md` (`## Deviations`).
- [ ] No contradiction exists between this artifact and approved upstream artifacts (or any discovered conflict is surfaced to the user at the gate).
- [ ] When the stage consumes optional artifacts (for example `mockups` and `interaction-spec` at `units-generation`), they were read if they exist, and anything they require is covered.
