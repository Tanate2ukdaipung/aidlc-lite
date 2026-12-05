---
id: claim-sources
kind: advisory-checklist
default_severity: advisory
fire_on: pre-gate
description: Advisory check ensuring quantitative or external claims in deliverables cite a concrete source or are explicitly marked as assumptions.
---

# Advisory Checklist — Claim Sources (`claim-sources`)

Before presenting the stage's approval gate, review the deliverable artifact(s) for factual claims (market sizes, benchmarks, SLAs, regulatory thresholds, latency/cost numbers, competitor facts):

- [ ] Every concrete metric, statistic, or external fact either cites a verifiable source (user input, upstream artifact, codebase file, or documented reference) OR is explicitly labeled as an `[Assumption]` / `[Estimate]`.
- [ ] Unverified guesses are never presented as established facts.
- [ ] Any assumptions that materially affect scope, cost, or architecture are listed clearly so the user can confirm or correct them at the gate.
- [ ] At `intent-capture`: when the initial description carries a pasted document (any `<document>` or `</document>` marker), deliverables do not cite `[desc]`; request and document claims cite a confirmed `[Q<n>]` answer instead.
- [ ] A `[scope]` tag grounds a claim only in an Initial Scope Signal `## Assumption Confirmation` the person accepted, recorded as their answer, never in the file's own answer line. With no such question on record, say nothing about acceptance.
- [ ] Contract headings (`Sources`, `Q<n>`, `Assumption Confirmation`, `Assumptions & Open Questions`, `Initial Scope Signal`) are matched as headings, not as body text.
- [ ] Run the check when the deliverables go to review and again when the gate opens; if the person's assumption list changed after they accepted it, report that.
