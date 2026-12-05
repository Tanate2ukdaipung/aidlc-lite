---
slug: units-generation
phase: inception
execution: ALWAYS
condition: Always executes when in scope. Produces the dependency DAG that Stage 2.9 Delivery Planning consumes for Bolt sequencing. In the compiled scope grid, 2.7 (Units Generation) and 2.9 (Delivery Planning) travel together — both EXECUTE or both SKIP per scope.
lead_agent: aidlc-architect-agent
support_agents:
  - aidlc-delivery-agent
mode: inline
summary_confirmation: required
reviewer: aidlc-architecture-reviewer-agent
review_artifact: unit-of-work
reviewer_max_iterations: 2
review_class: advisory
produces:
  - unit-of-work
  - unit-of-work-dependency
  - unit-of-work-story-map
  - traceability
consumes:
  - artifact: components
    required: true
  - artifact: decisions
    required: false
  - artifact: requirements
    required: true
  - artifact: stories
    required: false
  - artifact: mockups
    required: false
  - artifact: interaction-spec
    required: false
requires_stage:
  - domain-design
sensors:
  - required-sections
  - upstream-coverage
  - traceability
scopes:
  - enterprise
  - feature
  - mvp
  - classic
  - workshop
inputs: <record>/inception/domain-design/components.md, <record>/inception/requirements-analysis/requirements.md, <record>/inception/user-stories/stories.md (if produced)
outputs: unit-of-work.md, unit-of-work-dependency.md, unit-of-work-story-map.md, traceability.json (under this stage's record dir, engine-resolved)
---

# Units Generation

NOTE: **Stage 2.7 produces the dependency DAG (topology). Stage 2.9 Delivery Planning chooses the economic path through it (Bolt sequence).** 2.7 MUST NOT recommend an implementation order or identify a critical path — those are 2.9's economic-sequencing decisions. This stage describes what can depend on what; 2.9 decides what to ship first and why.

---

## Steps

### PART 1: Planning

### Step 1: Load Prior Context

- Read the component catalogue from `<record>/inception/domain-design/components.md` (the fenced `yaml` block plus the diagram, summary, and rationale)
- Read the Architecture Decision Records from `<record>/inception/domain-design/decisions.md` (if produced) — the boundary/ownership ADRs constrain how components may be grouped into units (a decision to keep two components separately deployable, for instance, forbids bundling them into one unit)
- Read `<record>/inception/requirements-analysis/requirements.md`
- Read `<record>/inception/user-stories/stories.md` (if produced)
- Read `<record>/inception/refined-mockups/mockups.md` and `interaction-spec.md` (if produced) — they list the screens, controls and commands the stories are reached through, and each one needs a Unit that builds it

### Step 2: Create Decomposition Plan with Questions

Create `<record>/inception/units-generation/units-generation-questions.md` with questions using [Answer]: tag format:
- Unit boundary strategy (by service, by feature, by domain, by deployment target)
- Unit granularity preference (coarse-grained vs. fine-grained)
- Dependency ordering preferences (strict topological only, or allow parallelism between independent units)
- Integration points and contracts between units (APIs, shared data, events)
- Deployment model (monolithic deploy, independent deploy, hybrid)

NOTE: Do NOT ask about implementation order priorities (value-first, risk-first, walking-skeleton-first). Those are economic-sequencing decisions that belong to Stage 2.9 Delivery Planning.

### Step 3: Collect and Analyze Answers

Collect answers following stage-protocol.md §3 question flow (offer interaction mode choice, collect answers, write back to file).
- MANDATORY ambiguity analysis: scan for vague language, contradictions, missing details
- Create follow-up questions if ANY ambiguity found
- Resolve all ambiguities before proceeding

### Step 4: Get Plan Approval

Present the decomposition plan to the user as a structured question:
- Summarize the approach: unit boundary strategy, estimated unit count, dependency structure, and the proposed kind per unit (service/spec/ui/packaging/library) so the human confirms the design-artifact scope each unit will carry into Construction
- Options: Approve Plan / Revise Plan

---

### PART 2: Generation

### Step 5: Execute Plan — Generate Unit Artifacts

Based on the approved plan, generate 4 artifacts in `<record>/inception/units-generation/` (the three Unit artifacts below plus `traceability.json`, whose contents are specified at the end of this step):

**unit-of-work.md:**
- Unit definitions (name, description, boundaries)
- A stable short ID `U{n}` for every Unit and its construction directory name `u{n}-{description}`. Include both in a table (`Unit ID` and `Directory`) so downstream tools can join story-map IDs to filesystem paths.
- Unit responsibilities (what each unit owns and delivers)
- Deployment model per unit (standalone, shared, embedded)
- Relative complexity estimate per unit (S/M/L/XL)
- Unit kind per unit: `service` | `spec` | `ui` | `packaging` | `library` (what the unit IS, which drives which construction design artifacts apply to it: a spec owes no scalability doc, a packaging unit no business-logic model). `service` = a deployed executable; `spec` = a contract/schema consumed in place; `ui` = a frontend surface; `packaging` = build/distribution artefacts; `library` = reusable code with no standalone runtime. Omit only if none genuinely fits; an untagged unit receives the full design-artifact matrix.
- Implementation notes and constraints per unit

When the walking skeleton is on for this scope, shape the first Unit in the
dependency order as the smallest working integrated slice, with enough real
implementation to exercise its integration path end to end. Do not make it only
an isolated design document or a layer that cannot run without later Units.
Respect genuine dependencies; resolve an incompatible decomposition with the
person before approving it. Economic priorities for the remaining work still
belong to Delivery Planning.

**unit-of-work-dependency.md:**
- Dependency DAG between units (directed edges: "A depends on B"). Must be cycle-free.
- Integration points between units (APIs, shared data, events)
- Parallel development opportunities (sets of units with no dependency between them — multiple valid topological orderings exist)
- A REQUIRED fenced `yaml` edge block (below) — the machine-readable mirror of the prose DAG. The downstream batch fan-out is computed from this block, not the prose, so it must be present, well-formed, and cycle-free. The `required-sections` sensor checks it at this stage's gate.

The fenced block lists every unit with its direct dependencies (the unit names it depends on) and, optionally, each unit's `kind`. Independent units carry `depends_on: []`. Author new Unit names as lowercase path-segment identifiers: a lowercase letter followed by lowercase letters, digits, or hyphens, with a maximum of 64 characters. The runtime also preserves safe legacy single-segment names beginning with a digit or containing uppercase letters, underscores, or dots; autonomous swarms map those names to deterministic internal Bolt slugs while retaining the original Unit identity in directives and audit records. Do not rename an in-flight legacy Unit merely to normalize its spelling. Name each unit exactly once; every name in a `depends_on` list must be a declared unit; no unit may depend on itself; the edges must be acyclic. Each `kind:`, when present, must be one of `service | spec | ui | packaging | library` (an invalid value fails the edge-block sensor at this gate); omit it to keep the unit on the full construction design-artifact matrix:

```yaml
units:
  - name: <unit-name>
    kind: service
    depends_on: []
  - name: <another-unit>
    kind: spec
    depends_on: [<unit-name>]
```

NOTE: This artifact describes topology only. It does NOT pick a single "recommended build order" or identify a critical path — those are economic decisions made in 2.9 (Delivery Planning) using this DAG as input.

**unit-of-work-story-map.md:**
- One row per upstream item. When `stories.md` is produced, key every row by `USx.y` and map it to its implementing Unit `U{n}` ID and directory name; otherwise key rows by `FR`. A requirement with sub-requirements (`FR1` beside `FR1.1`) is traced through its sub-requirements.
- Rows that span multiple units (cross-cutting concerns)
- When mockups were produced, every screen, control and command they show belongs to a Unit whose responsibilities in `unit-of-work.md` say it builds it. A screen no Unit's responsibilities name is a gap in the plan, not a detail for Functional Design to find.
- With `stories.md`, a story whose row names only `library`, `spec` or `packaging` Units also names the Unit that builds its screen, command or endpoint, or says how it is reached in a column headed `Reached through`: `existing: <where>` when the product already has the place, `interface` when its caller is a developer or another system.
- A story the person decides no Unit builds, because it is handled outside Construction (in Operation, say): write `none` in its Units cell and give its `traceability.json` row `Deferred` with the reason and where it is handled as the `target`. `N/A` does not settle it.
- A finished Unit keeps its built work as it is: give it no new story or criterion.
- Story implementation order within each unit
- Coverage verification: every enumerated ID assigned, every unit has rows

Create `<record>/inception/units-generation/traceability.json`. When
`stories.md` exists, enumerate every `USx.y`; otherwise enumerate every `FR`
(a requirement with sub-requirements is enumerated through its `FR{n}.{m}` IDs).
Each `OK` target is one Unit ID or construction directory that also appears on
the ID's row in `unit-of-work-story-map.md`. `Deferred` and `N/A` rows need a
non-empty `target` that gives the reason:

```json
{
  "stage": "units-generation",
  "upstream_ids": ["US1.1", "US1.2"],
  "coverage": [
    { "id": "US1.1", "status": "OK", "target": "U1" },
    { "id": "US1.2", "status": "GAP" }
  ]
}
```

### Step 6: Completion Handoff

Follow `.agents/workflows/protocols/stage-protocol.md` §1 & §4: mark `units-generation` as `[?]` in `<record>/aidlc-state.md`, append `STAGE_AWAITING_APPROVAL` to `<record>/audit.md`, and wait for user approval before marking `[x]` and advancing.

### Step 7: Present Completion & Request Approval

Use stage-protocol.md completion template with completion emoji: :wrench:
- Summary of units defined (with each unit's kind), dependencies mapped, stories assigned
- Review path: `<record>/inception/units-generation/`
- Structured approval question with options: Approve (continue to Construction phase) / Request Changes

## Sensors

This stage's outputs are markdown artefacts under `<record>/inception/units-generation/`.

Imports: `required-sections`, `upstream-coverage`, `traceability`.

Upstream targets: `components`, `decisions`, `requirements`, `stories`.

For `unit-of-work-dependency.md`, `required-sections` also requires a
well-formed, cycle-free fenced `yaml` edge block. `traceability` owns
`traceability.json`, derives the Unit set, and verifies every story maps to
its declared target Unit.

## Learn

Follow `.agents/workflows/protocols/stage-protocol.md` §13: maintain `<record>/<phase>/<stage>/memory.md`
under the four standard headings while working; after approval, review
`memory.md` for durable learnings, ask the user whether to save any to
`project.md` or `team.md`, and update the chosen memory file directly. The
memory file stays in the artefact directory, and the stage file remains
immutable.
