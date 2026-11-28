---
id: linter
kind: advisory-checklist
default_severity: advisory
fire_on: pre-gate
description: Advisory check reminding the agent to run the project's configured linter (if one exists) before opening a Construction gate.
---

# Advisory Checklist — Linter (`linter`)

Before presenting the approval gate for code or configuration changes:

- [ ] Check whether the project configures a linter/formatter (e.g., ESLint, Biome, Ruff, golangci-lint, markdownlint, yamllint, Terraform fmt/validate).
- [ ] If a linter is configured and available in the workspace, run it on modified files and fix any introduced issues.
- [ ] If no linter is configured or it cannot be run in this environment, note that transparently in the gate summary.
