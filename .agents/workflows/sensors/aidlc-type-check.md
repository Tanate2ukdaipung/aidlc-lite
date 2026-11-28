---
id: type-check
kind: advisory-checklist
default_severity: advisory
fire_on: pre-gate
description: Advisory check reminding the agent to run the project's static type-checker or compiler check before opening a Construction gate.
---

# Advisory Checklist — Type Check (`type-check`)

Before presenting the approval gate for code or build changes:

- [ ] Check whether the project uses a static type-checker or compiler (e.g., `tsc --noEmit`, `mypy`/`pyright`, `go vet`/`go build`, `cargo check`, `mvn compile`).
- [ ] Run the type-check / compile command on affected packages and resolve any introduced errors.
- [ ] Include the command run and its pass/fail summary in the gate message (or note if the language/project has no static type-checker).
