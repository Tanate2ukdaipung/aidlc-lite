# Stage Protocol — Independent Reviewer Pass

Load this module alongside `stage-protocol.md` whenever a stage declares a `reviewer:` in its frontmatter and the active `--review` mode is not `none`.

---

## 1. Review Classes

| Review Class | Behavior |
|---|---|
| `adversarial` | Rigorous challenge pass: actively hunt for flaws, missing edge cases, security/reliability holes, contradictions with upstream specs, and untestable requirements. Critical/Major findings must be fixed or explicitly accepted by the user before approval. |
| `advisory` | Constructive quality review: identify gaps, ambiguities, and improvement opportunities; fix clear issues and present remaining suggestions cleanly at the gate. |
| `none` | Skip the reviewer pass completely (configured via `/aidlc --review none`). |

If the user has not set a `--review` override, use the `review_class` declared in the stage's frontmatter (default: `advisory`).

---

## 2. Executing the Review Pass

1. **Load the reviewer persona**:
   - Product/UX stages (`intent-capture`, `rough-mockups`, `requirements-analysis`, `user-stories`, `refined-mockups`): `.agents/workflows/agents/aidlc-product-lead-agent.md` + `.agents/workflows/knowledge/aidlc-product-lead-agent/reviewing.md`.
   - Architecture/Construction stages (`domain-design`, `units-generation`, `contract-design`, `functional-design`, `nfr-requirements`, `nfr-design`, `infrastructure-design`, `code-generation`): `.agents/workflows/agents/aidlc-architecture-reviewer-agent.md` + `.agents/workflows/knowledge/aidlc-architecture-reviewer-agent/reviewing.md`.
2. **Delegate to a fresh reviewer subagent when available**:
   - **Preferred (harnesses with native subagents — Antigravity `invoke_subagent`, Claude `Agent`, Kiro `subagent`, Codex subagents)**: Launch an isolated read-only reviewer subagent passing the reviewer persona path, `reviewing.md`, `aidlc_cli.py context-pack` output (or `<record>/brief.md` + `<record>/decisions.md` + non-empty policy files), primary upstream `consumes` requirements (`FR`/`US`), and the stage's `produces` artifact(s). Do **not** instruct the reviewer to blanket-load entire knowledge directories. Keep full reasoning for review passes.
   - **Fallback (single-agent harnesses without subagent tools)**: Perform a dedicated, critical review pass strictly adopting the reviewer's perspective (never rubber-stamp your own draft).
   - **Audit `[ASSUMED]` decisions**: Explicitly review every row marked `assumed` in `<record>/decisions.md` and flag any high-impact or irreversible assumption that should have been confirmed with the user.
3. **Write `<record>/<phase>/<stage>/review.md`** with structured findings:
   - **Verdict**: `PASS`, `PASS WITH ADVISORIES`, or `REVISIONS RECOMMENDED`
   - **Findings table**: ID (`REV-01`, …), Severity (`Critical`, `Major`, `Minor`, `Advisory`), Location/Section, Issue, Concrete Recommendation.
4. **Append `REVIEW_COMPLETED`** to `<record>/audit.md` summarizing verdict and finding counts.

---

## 3. Repair Loop (Max Iterations)

- Default `reviewer_max_iterations`: **2** (from stage frontmatter).
- For any `Critical` or `Major` finding:
  1. The `lead_agent` updates the deliverable artifact to resolve the finding.
  2. Re-run the reviewer pass to verify resolution and update `review.md` (`Resolved` vs `Unresolved`).
  3. After reaching `reviewer_max_iterations` (or if the lead legitimately disagrees with a finding), **stop iterating** and surface every remaining `Unresolved` finding transparently at the human approval gate with both positions so the user can approve with accepted risk or request changes.
