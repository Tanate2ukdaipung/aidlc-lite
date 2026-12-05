# Stage Definition Schema — AI-DLC Lite (v2.11.5)

Every stage workflow file lives at `.agents/workflows/stages/<phase>/<slug>.md` and follows a consistent YAML frontmatter + Markdown body contract.

## Frontmatter Fields

```yaml
---
slug: requirements-analysis          # Kebab-case stage identifier
phase: inception                     # initialization | ideation | inception | construction | operation
execution: ALWAYS                    # ALWAYS | CONDITIONAL
condition: "..."                     # Human-readable applicability rule
lead_agent: aidlc-product-agent      # Primary persona in .agents/workflows/agents/
support_agents: []                   # Additional personas for mob/pipeline stages
mode: inline                         # inline | subagent | pipeline | mob
summary_confirmation: required       # required | optional (pre-generation summary stop)
reviewer: aidlc-product-lead-agent   # Optional independent reviewer persona
review_artifact: requirements        # Primary artifact reviewed
reviewer_max_iterations: 2           # Max review-fix loops before escalating to human
review_class: advisory               # advisory | adversarial
produces:                            # Logical output artifact names
  - requirements
  - requirements-analysis-questions
consumes:                            # Upstream artifacts read as input
  - artifact: intent-statement
    required: false
requires_stage:                      # Upstream stages that normally precede this stage
  - approval-handoff
sensors:                             # Advisory checklists in .agents/workflows/sensors/
  - required-sections
  - upstream-coverage
scopes:                              # Scopes that include this stage
  - enterprise
  - feature
inputs: "..."                        # Plain-language summary of inputs
outputs: "..."                       # Plain-language summary of outputs
---
```

## Artifact Path Convention

Stage files never hardcode workspace roots. All paths resolve relative to the active intent record:
- **Record root (`<record>`)**: `aidlc/spaces/<active-space>/intents/<intent-slug>/`
- **Stage deliverables**: `<record>/<phase>/<slug>/<artifact>.md` (or `<record>/construction/<unit>/<slug>/` for multi-unit Construction)
- **Stage diary**: `<record>/<phase>/<slug>/memory.md`
- **CodeKB (brownfield RE)**: `aidlc/spaces/<active-space>/codekb/<repo>/`
- **Layered memory rules**: `aidlc/spaces/<active-space>/memory/{org,team,project}.md` and `phases/<phase>.md`

## Body Sections

Every stage file contains:
1. `# <Stage Name>`
2. `## Steps` — Ordered instructions for context loading, discovery/Q&A, artifact creation, validation, and completion.
3. `## Learn` (optional) — Stage-specific guidance on what observations belong in `memory.md`.
