---
id: required-sections
kind: advisory-checklist
default_severity: advisory
fire_on: pre-gate
description: Advisory check ensuring each stage deliverable contains clear structure and all required H2 headings declared by the stage workflow.
---

# Advisory Checklist — Required Sections (`required-sections`)

Before presenting the stage's approval gate, review every produced Markdown deliverable:

- [ ] Document starts with a clear H1 title and includes all required H2 (`##`) sections specified by the active stage file.
- [ ] No placeholder stubs (`TBD`, `TODO`, `[fill in]`) remain unresolved without an explicit rationale or open-question note.
- [ ] Mermaid diagrams (if present) have valid syntax and a concise plain-text fallback.
- [ ] Markdown tables, links, and code fences are well-formed with no broken escaping.
