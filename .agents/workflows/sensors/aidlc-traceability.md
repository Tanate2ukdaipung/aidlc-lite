---
id: traceability
kind: advisory-checklist
default_severity: advisory
fire_on: pre-gate
description: Advisory check verifying clear traceability IDs linking requirements, user stories, domain units, designs, code, and tests.
---

# Advisory Checklist — Traceability (`traceability`)

Before presenting the stage's approval gate, verify bidirectional traceability across lifecycle artifacts:

- [ ] Requirements / stories / units / NFRs carry stable, consistent identifiers (e.g., `REQ-001`, `US-001`, `NFR-001`, `UNIT-01`).
- [ ] Each item in this stage's deliverable maps back to its parent upstream ID(s) with no orphan deliverables and no silently dropped requirements.
- [ ] In Construction (`code-generation`, `build-and-test`), tests and implemented components clearly trace back to their target requirements/units.
- [ ] Coverage table (`traceability.json`): every upstream ID has a row. A requirement whose sub-requirements are upstream too (`FR1` beside `FR1.1`) is traced through them and needs no row of its own.
- [ ] Each row's `status` is `OK`, `GAP`, `Deferred` or `N/A`. `OK`, `Deferred` and `N/A` rows have a non-empty `target`; for `Deferred` and `N/A` the target is the reason. No `GAP` row remains unless surfaced to the person at the gate.
- [ ] At `units-generation`: a story whose row names only `library`, `spec` or `packaging` Units also names the `ui` or `service` Unit that exposes it, or says how it is reached in a `Reached through` column. A criterion handed to another Unit counts as built only when that Unit builds it. A mockup screen no Unit builds is reported as a Major finding.
- [ ] Run the check again when the gate opens, on the tables as they are then, not as they were when the review started.
