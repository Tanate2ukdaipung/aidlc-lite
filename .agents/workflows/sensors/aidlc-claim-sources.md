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
