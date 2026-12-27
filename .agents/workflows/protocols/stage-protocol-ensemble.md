# Stage Protocol — Multi-Agent Ensemble Topologies

Load this module alongside `stage-protocol.md` for stages whose frontmatter declares `mode: subagent`, `mode: pipeline`, or `mode: mob` (e.g., `reverse-engineering`, `practices-discovery`, `user-stories`, `code-generation`).

---

## 1. Supported Topologies

| Mode | Pattern | Ownership |
|---|---|---|
| `subagent` | Lead specialist executes the stage in an isolated context (or dedicated pass) and returns a structured summary. | `lead_agent` owns all `produces[]` artifacts. |
| `pipeline` | Ordered sequence of specialists (e.g., `reverse-engineering`: Developer scans codebase → Architect synthesizes architecture & component relationships). Each link reads the previous link's handoff artifact. | Final link / `lead_agent` owns the published artifacts. |
| `mob` | Lead agent collaborates with listed `support_agents` (e.g., `user-stories`: Product lead + Design + Quality + Architect) to challenge blind spots, surface edge cases, and align before drafting the final artifact. | `lead_agent` resolves objections and owns the final `produces[]` artifacts. |

---

## 2. Cross-Harness Execution Rules

- **Preferred — harnesses with native subagent delegation** (Antigravity `invoke_subagent`, Claude Code `Agent`/`Task`, Kiro `subagent`, Codex subagents):
  - **Always delegate** `mode: subagent`, `pipeline`, and `mob` specialist passes to native subagents rather than collapsing them inline.
  - Pass a **resource-lean brief**: (a) the persona file path (`.agents/workflows/agents/<agent>.md`), (b) `aidlc_cli.py context-pack` output (or only non-empty policy files + `brief.md` + `decisions.md`), (c) **only the specific knowledge file(s)** needed for this stage (never blanket-read whole knowledge directories), (d) the stage file and targeted upstream `consumes` paths, and (e) exact output file paths.
  - **Model-tier & concurrency discipline**: Prefer a fast/lightweight model for mechanical tasks (codebase inventory scans, test command runners) and keep full reasoning for requirements, design, contracts, code generation, and reviews. Cap parallel subagent fan-out to `recommended_concurrency` from `aidlc_cli.py resources` (drop to `1` when host CPU/RAM/Disk pressure is `high`).
  - Agents never invoke other agents directly — only the main conductor coordinates delegation.
- **Fallback — single-agent harnesses without a subagent tool**:
  - Execute each specialist pass cleanly in sequence, explicitly reading that agent's persona file and recording its perspective before moving to the next link or synthesizing the final artifact.

---

## 3. Contribution & Objection Triage (`mob` and `pipeline`)

For every multi-agent stage, keep a clear written record of specialist input:
- Capture key perspectives, risks, and disagreements in `<record>/<phase>/<stage>/memory.md` (`## Interpretations`, `## Tradeoffs`) or in a dedicated handoff note.
- **Objection triage**:
  - **Resolved**: Lead incorporates the feedback into the artifact.
  - **Maintained dissent**: If a specialist raises a material risk that the lead chooses not to adopt, document both positions briefly and surface the tradeoff directly to the user at the approval gate so the human makes the final call.
- Append a concise `ENSEMBLE_COMPLETED` (or `SUBAGENT_RETURNED`) entry to `audit.md` naming the participating personas.

---

## 4. Subagent Return Summary Format

When a delegated subagent finishes its pass, it should return a concise structured summary:

```markdown
## Subagent Summary: [Stage Name] ([Agent Name])

### Artifacts Written / Updated
- `<path>` — <brief description>

### Key Decisions & Tradeoffs
- ...

### Open Risks / Maintained Dissent
- None (or bullet list)

### Advisory Checklist Status
- <checklist>: pass / notes
```

---

## 5. Reviewer Repair Rule

When a reviewer pass (`stage-protocol-reviewer.md`) raises findings on a multi-agent stage's artifact, the **`lead_agent`** owns the repair so the deliverable stays internally consistent. Only re-engage support agents if a finding fundamentally alters their domain boundary.
