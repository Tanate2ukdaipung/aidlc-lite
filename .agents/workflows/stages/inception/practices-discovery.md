---
slug: practices-discovery
phase: inception
execution: CONDITIONAL
condition: Always rerun for freshness. Brownfield discovers from evidence + reverse-engineering artifacts. Greenfield prompts user via structured questions using org.md defaults.
lead_agent: aidlc-pipeline-deploy-agent
support_agents:
  - aidlc-quality-agent
  - aidlc-developer-agent
  - aidlc-devsecops-agent
mode: subagent
summary_confirmation: required
produces:
  - team-practices
  - discovered-rules
  - evidence
  - practices-discovery-timestamp
consumes:
  - artifact: code-structure
    required: false
    conditional_on: brownfield
  - artifact: technology-stack
    required: false
    conditional_on: brownfield
  - artifact: dependencies
    required: false
    conditional_on: brownfield
  - artifact: code-quality-assessment
    required: false
    conditional_on: brownfield
  - artifact: architecture
    required: false
    conditional_on: brownfield
  - artifact: business-overview
    required: false
    conditional_on: brownfield
requires_stage:
  - state-init
  - reverse-engineering
sensors:
  - required-sections
  - upstream-coverage
scopes:
  - enterprise
  - feature
  - mvp
  - infra
  - classic
  - workshop
inputs: <record>/aidlc-state.md + (brownfield) reverse-engineering evidence
outputs: "team-practices.md, discovered-rules.md, evidence.md, practices-discovery-timestamp.md, plus one contribution file per support agent. On affirmation, content is promoted to aidlc/spaces/<active-space>/memory/team.md and project.md."
---

# Practices Discovery

This stage discovers how the team works: way of working, walking-skeleton
stance, testing posture, deployment, and code style. It is a hub-and-spoke
ensemble. The pipeline-deploy lead drafts; quality, developer, and devsecops
inspect the draft independently; the human resolves the practice choices; and
the lead integrates the result.

At the affirmation gate, a deterministic tool promotes the affirmed content
into the active space's `memory/team.md` and `memory/project.md`. Human approval
is not committed until that promotion succeeds.

## Steps

### Step 1: Check Conditions

Read `<record>/aidlc-state.md` to determine project type and active space:

- **Brownfield:** use available reverse-engineering artifacts and workspace
  configuration as evidence.
- **Greenfield:** use
  `aidlc/spaces/<active-space>/memory/org.md` as the default-practice source.

If `aidlc/spaces/<active-space>/memory/team.md` already contains affirmed
content, use it as re-run context for either project type. Steps 2-8 run for
both project types.

Do not skip this stage based on project type. Skip it only when the active
scope's compiled plan marks `practices-discovery` as `SKIP`.

### Step 2: Lead Draft (Always)

Delegate the first turn to `aidlc-pipeline-deploy-agent`. The lead loads its own
persona and knowledge; pass paths, not pasted persona prose.

- **Brownfield:** inspect git history, CI/deployment configuration, and the
  available reverse-engineering artifact paths. Infer branching strategy,
  deployment cadence, environment topology, and visible team conventions.
- **Greenfield:** read the five matching sections from
  `aidlc/spaces/<active-space>/memory/org.md` and treat them as suggested
  defaults, not established team facts.
- **Re-run:** read matching non-empty sections in
  `aidlc/spaces/<active-space>/memory/team.md` as the current affirmed baseline.

The lead writes an initial version of all four declared artifacts under
`<record>/inception/practices-discovery/`. The timestamp artifact remains a
draft until final integration. Only the lead edits these declared artifacts.

### Step 3: Blind Support Review (Always)

Dispatch all three support agents as one parallel batch when the harness
supports parallel delegation. Every brief contains only the stage path, the
lead draft paths, and relevant evidence paths. No brief or context may contain
a sibling's contribution: the spokes are mutually blind.

1. **aidlc-quality-agent** - assess testing posture, coverage tooling, CI
   quality gates, test/code patterns, and gaps the interview must resolve.
2. **aidlc-developer-agent** - assess naming, layer boundaries, error handling,
   file organization, and code-style conventions.
3. **aidlc-devsecops-agent** - assess lint/format rules, SAST/DAST, secret and
   dependency scanning, and supply-chain controls.

Each support agent writes:

`<record>/inception/practices-discovery/contributions/<agent-slug>.md`

The first line must be `**Collaborator:** <agent-slug>`, followed by
`## Contribution` and `## Positions` as defined by
`stage-protocol-ensemble.md` §11. Collect all three files before the interview. Their presence and identity
markers are deterministic completion evidence checked by the engine.

### Step 4: Interview (Always)

Create
`<record>/inception/practices-discovery/practices-discovery-questions.md` and
present structured questions for the five `memory/team.md` sections: Way of
Working, Walking Skeleton, Testing Posture, Deployment, and Code Style.

- **Brownfield:** ask only what the lead draft and independent reviews could
  not establish. Evidence can suggest an answer, but team intent remains a
  human judgment.
- **Greenfield:** ask all five areas, using the matching `memory/org.md`
  sections as suggested answers.
- **Re-run:** show the matching `memory/team.md` content as the default.

The `memory/*.md` sections you draw the suggested answers from are written for
this framework's own resolution rules, so they carry vocabulary the person
answering has no reason to know. Two obligations follow, and they apply to the
question text as much as to the options:

- **Ask in their words, not the section's.** A section's phrasing is an input to
  your question, never the question itself. "Walking Skeleton" is the name of a
  practice; "Should we build a thin end-to-end slice first?" is a question
  someone can answer. Drop the framework's process nouns from what you present.
- **Gloss a term of art the first time it appears, in the question itself.** A
  practice with a name the user may not share gets a single clause defining it,
  in the question line rather than tucked inside one option, so the definition is
  read before the choice is made. For the Walking Skeleton area, ask it as
  **"Build a thin end-to-end slice first? A walking skeleton is a minimal
  version that runs the whole way through, built first to prove the pieces
  connect before the real features go in."** and offer the yes/no choice
  beneath it. Later mentions need no gloss.

Log interview decisions and answers in `<record>/audit.md` (`DECISION_RECORDED`
and `QUESTION_ANSWERED`) following the standard non-gate question flow.

### Step 5: Lead Integration

Delegate a final integration turn to `aidlc-pipeline-deploy-agent`. Pass the
lead draft paths, all three contribution paths, and the completed interview
file. The lead alone updates the four declared artifacts:

1. **team-practices.md** - five sections matching `memory/team.md`
   (`## Way of Working`, `## Walking Skeleton`, `## Testing Posture`,
   `## Deployment`, `## Code Style`), in team voice. `## Testing Posture`
   MUST include:
   - `- **Methodology**: tdd | bdd | atdd | test-after | custom`
   - `- **Ordering**: <the affirmed ordering in one explicit sentence>`

   Use `custom` whenever the answer mixes cadences (for example, BDD scenarios
   before implementation with lower-level unit tests after implementation).
   Keep coverage, tooling, test-type, and scope notes as additional bullets;
   they do not replace the two structured fields.
2. **discovered-rules.md** - `## Mandated` rules in `ALWAYS ...` form and
   `## Forbidden` rules in `NEVER ...` form, only for human-stated hard
   constraints.
3. **evidence.md** - what each participant inspected or inferred, the
   interview decisions, and any unresolved uncertainty.
4. **practices-discovery-timestamp.md** - one line:
   `Discovered: <ISO-8601 timestamp> at commit <hash>`.

After integration, append a `PRACTICES_DISCOVERED` event to `<record>/audit.md`
noting the scanned sources and drafts (`team-practices.md`, `discovered-rules.md`).

### Step 6: Learnings + Affirmation Gate

1. Open the gate: mark `practices-discovery` as `[?]` in `<record>/aidlc-state.md`
   and append `STAGE_AWAITING_APPROVAL` to `<record>/audit.md`.
2. Present `team-practices.md` and `discovered-rules.md` with two options:
   **Approve** (promote to active memory, then continue to the next stage) and
   **Request Changes**. Name the actual next stage from `<record>/aidlc-state.md`
   (or `Complete workflow` if none remains).
3. STOP and wait for the human response.
4. On **Request Changes**, mark `[R]` in `aidlc-state.md`, append `STAGE_REVISING`
   with user feedback to `audit.md`, revise the drafts, and re-present the gate.
5. On **Approve**, proceed to Step 7 before marking the stage `[x]`.

### Step 7: Promote (On Approve Only)

Update active-space memory directly using native file tools:

1. Read both approved drafts (`team-practices.md` and `discovered-rules.md`) and
   `aidlc/spaces/<active-space>/memory/{org,team,project}.md`.
2. Check for any contradiction against `org.md`; if found, pause and ask the
   user before writing.
3. Update `aidlc/spaces/<active-space>/memory/project.md` (`## Mandated` and
   `## Forbidden` sections) and replace the five matching sections in
   `aidlc/spaces/<active-space>/memory/team.md`.
4. Record `Practices Affirmed Timestamp` in `<record>/aidlc-state.md` and append
   `PRACTICES_AFFIRMED` to `<record>/audit.md`.

### Step 8: Commit Approval

1. Mark `practices-discovery` as `[x]` in `<record>/aidlc-state.md`, update
   `Completed` count and `Next Stage`, and append `GATE_APPROVED` and
   `STAGE_COMPLETED` to `<record>/audit.md`.
2. Run the §13 learnings check if `memory.md` holds additional durable lessons.

Use the `.agents/workflows/protocols/stage-protocol.md` completion template:
- summarize all four artifacts, contribution notes, and both promotion targets;
- use `<record>/inception/practices-discovery/` as the review path;
- name the next in-scope stage from `<record>/aidlc-state.md`.

## Sensors

This stage's declared outputs are markdown artifacts under
`<record>/inception/practices-discovery/`.

Imports: `required-sections`, `upstream-coverage`.

Upstream targets: `code-structure`, `technology-stack`, `dependencies`, `code-quality-assessment`, `architecture`, `business-overview`.

Brownfield upstream targets are conditional; inputs absent in a greenfield
workspace do not count as missing coverage.

## Learn

Follow `.agents/workflows/protocols/stage-protocol.md` §13: maintain `<record>/<phase>/<stage>/memory.md`
under the four standard headings while working; after approval, review
`memory.md` for durable learnings, ask the user whether to save any to
`project.md` or `team.md`, and update the chosen memory file directly. The
memory file stays in the artefact directory, and the stage file remains
immutable.
