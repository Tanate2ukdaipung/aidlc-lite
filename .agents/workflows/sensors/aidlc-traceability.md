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
