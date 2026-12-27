---
slug: reverse-engineering
phase: inception
execution: CONDITIONAL
condition: Execute when project is brownfield. On rerun the Step 1 guard checks store freshness (codekb-scope-diff) - verified-CURRENT stores may be reused by human choice, anything else rescans. Skip for greenfield projects.
lead_agent: aidlc-developer-agent
support_agents:
  - aidlc-architect-agent
mode: pipeline
produces:
  - business-overview
  - architecture
  - code-structure
  - api-documentation
  - component-inventory
  - technology-stack
  - dependencies
  - code-quality-assessment
  - reverse-engineering-timestamp
consumes: []
requires_stage:
  - state-init
sensors:
  - required-sections
  - upstream-coverage
scopes:
  - enterprise
  - feature
  - mvp
  - poc
  - bugfix
  - refactor
  - security-patch
  - classic
  - workshop
  - express
inputs: <record>/aidlc-state.md
outputs: "aidlc/spaces/<active-space>/codekb/<repo>/ (9 artifacts: business-overview.md, architecture.md, code-structure.md, api-documentation.md, component-inventory.md, technology-stack.md, dependencies.md, code-quality-assessment.md, reverse-engineering-timestamp.md)"
---

# Reverse Engineering

This stage runs `mode: pipeline` (stage-protocol-ensemble.md §5): a two-link chain in
which each link advances the work product directly. The developer lead (link
1) scans and returns structured results; the architect (link 2, the final
link) synthesizes those results and writes the 9 artifacts. The final link
leaving the `produces[]` artifacts complete is the pipeline contract — no
contribution files on pipeline stages. On resume, inspect existing handoff
files under `<record>/inception/reverse-engineering/` and resume from the first
missing link.

## Steps

### Step 1: Check Conditions

Read `<record>/aidlc-state.md` to confirm:
- Project type is brownfield

If the project is not brownfield, mark `reverse-engineering` as `[S]` with the
reason in `<record>/aidlc-state.md`, append `STAGE_SKIPPED` to `<record>/audit.md`,
and advance to the next in-scope stage.

#### Resolve the intent's repo set (multi-repo)

This stage runs **per repo** the intent touches:
1. For a single workspace-root repo, RE runs once against the workspace root
   and writes its 9 artifacts to `aidlc/spaces/<active-space>/codekb/<repo>/`
   (using the workspace directory name as `<repo>`).
2. For multi-repo workspaces, resolve the reuse or scan decision for each repo
   and write each repo's 9 artifacts under `aidlc/spaces/<active-space>/codekb/<repo>/`.

#### Rerun guard: check each existing store before scanning

The codekb is a space-level store shared across intents. A full rescan REPLACES
all 9 artifacts; a focused scan MERGES into the existing store so knowledge
accumulates across intents. For every repo, check whether
`aidlc/spaces/<active-space>/codekb/<repo>/` already exists and inspect its
`reverse-engineering-timestamp.md` (and `git log` / changed paths if in git):

- **No existing store**: Proceed directly to Step 2; no question needed.
- **Up-to-date store covering this intent's area**: Present the reuse question
  below so the user chooses Reuse, Full rescan, or Focused scan.
- **Stale store or coverage does not fit this intent's area**: Present the
  rescan question below (Full rescan vs Focused scan).

Reuse question (existing up-to-date store that fits the intent):

```question
prompt: "An up-to-date code knowledge base exists for <repo>. Reuse it, or rescan?"
header: "Code KB"
multiSelect: false
options:
  - label: "Reuse existing knowledge base"
    description: "Skip the scan; downstream stages read the current store as-is"
  - label: "Full rescan"
    description: "Rebuild the store covering the whole repo (replaces all 9 artifacts)"
  - label: "Focused scan"
    description: "Scan this intent's area and extend the store; preserve prior prose outside it"
```

Rescan question (stale store or uncovered area):

```question
prompt: "A code knowledge base exists for <repo> but may be out of date or missing this intent's area. A full rescan replaces it; a focused scan merges into it. How should the scan run?"
header: "Code KB"
multiSelect: false
options:
  - label: "Full rescan"
    description: "Rebuild the store covering the whole repo (replaces all 9 artifacts)"
  - label: "Focused scan"
    description: "Scan this intent's area and extend the store; preserve prior prose outside it"
```

After resolving every repository decision:
- If every repo is reused on an ordinary workflow run, mark
  `reverse-engineering` as `[S] (codekb reuse: human chose reuse)` in
  `<record>/aidlc-state.md`, append `STAGE_SKIPPED` to `<record>/audit.md`, and
  advance to the next stage.
- If every repo is reused on a `--single` run, return the reused-repositories
  summary and stop without touching the main workflow state.
- If any repo needs scanning, proceed to Steps 2–3 for those repos only and
  leave reused stores unchanged.
  The reuse rows exempt those repos while scanned repos still require both
  links. On an isolated run, add `--single` to every link receipt command below.

### Step 2: Developer Code Scan

Delegate to Task tool with aidlc-developer-agent:
- subagent_type="aidlc-developer-agent"
- The agent persona and knowledge are loaded automatically. Do NOT manually inject the persona.
- Include workspace state from aidlc-state.md as context

The conductor owns the store/reuse decision but does NOT inspect application
source, enumerate the repo, or precompute the file list before this dispatch.
That duplicates the developer link. Give the developer the repo root, the
intent, the chosen breadth, the active Minimal/Standard/Comprehensive depth,
and the exact handoff path below; the developer discovers the source surface.

Brief the developer with the scan breadth chosen at the Step 1 guard (full
rescan = the whole repo; focused scan = the intent's area, named explicitly in
the brief) and require the scan results' Scan Coverage section (re-artifacts.md
template) to list what was actually analyzed deeply vs skimmed. Include the
repo's snapshot `paths`; the deeply analyzed result MUST stay within that set.

For each repo selected for scanning, the developer scans `<repo>`'s codebase
(the sibling dir `<workspace>/<repo>/`; for a single-repo intent this is the
whole codebase) — using targeted search/line-range reads (avoiding bulk dumps of
generated/vendor/large files) and respecting local host CPU/RAM/Disk limits from
`aidlc_cli.py context-pack` / `resources` — for:
- All packages, modules, and their purposes
- Build systems, configuration, and dependency relationships
- External and internal APIs (endpoints, contracts, methods)
- Frameworks, libraries, and their versions
- Test directories, test frameworks, coverage configuration
- Code quality indicators (linting, CI/CD, documentation)
- Technical debt signals

Developer writes the structured scan results following the Developer Code Scan
Template in `.agents/workflows/knowledge/aidlc-developer-agent/re-artifacts.md`:

- Unrecorded project-root repo:
  `<record>/inception/reverse-engineering/developer-scan.md`
- Registered repo (including an exactly-one repo set):
  `<record>/inception/reverse-engineering/developer-scan-<repo>.md`

This file is the durable pipeline handoff. Verify the handoff file exists and
contains `## Developer Code Scan Results`, `### Scan Coverage`, and
`## Handoff Summary`, and note link 1 completion in `<record>/audit.md` before
starting Step 3.

### Step 3: Architect Synthesis

Adopt (or delegate to) `.agents/workflows/agents/aidlc-architect-agent.md`,
passing the developer scan handoff path and workspace state from `aidlc-state.md`.

Architect synthesizes scan results into a complete 9-artifact candidate:
1. **business-overview.md** — Business domain, purpose, key functionality
2. **architecture.md** — System architecture, patterns, component relationships (with Mermaid diagrams). MUST include Interaction Diagrams section depicting how business transactions are implemented across components (sequence or flow diagrams).
3. **code-structure.md** — Package/module organization, file classification, code patterns
4. **api-documentation.md** — External and internal API surfaces, endpoints, contracts
5. **component-inventory.md** — Complete component list with responsibilities and dependencies
6. **technology-stack.md** — Languages, frameworks, libraries with versions
7. **dependencies.md** — External dependencies, internal cross-package dependencies
8. **code-quality-assessment.md** — Test coverage, linting, CI/CD, documentation quality, tech debt
9. **reverse-engineering-timestamp.md** - Records when reverse engineering was performed (date, commit hash if available) and MUST end with the structured `## Scope of Analysis` block from the re-artifacts.md template. Fill it from the developer's Scan Coverage and, for a focused merge, the existing store according to the rules below - it records what is ACTUALLY verified deeply, not what was aspired to. This is the freshness/staleness marker the Step 1 rerun guard reads.

Choose the write behavior recorded in Step 1:

- **Focused scan with an existing store (any verdict except NO_STORE):** before
  synthesis, read the existing 9 artifacts and the store's Scope of Analysis
  block. Update or extend sections that cover the newly analyzed area and
  preserve prior sections outside it; do not rebuild the artifacts solely from
  this run's focused results.
  - **CURRENT:** set `analyzed.paths` and `analyzed.components` to the union of
    the store and this run. A CURRENT `kind: full` store stays `kind: full` and
    keeps `./` in `analyzed.paths`; otherwise use `kind: partial` and never put
    `./` in a partial block.
  - **STALE / UNVERIFIED:** set `analyzed.paths` and `analyzed.components` from
    this run only. Preserve the prior prose, but demote the store's prior
    `analyzed.paths` into `shallow.paths` alongside the existing and newly
    reported shallow paths because that deep coverage could not be re-verified.
  - **UNKNOWN_SCOPE:** the legacy store has no usable prior scope block to
    union. Merge its prose best-effort, but record only this run in the new
    block.
- **Full rescan:** wholesale replace all 9 artifacts and build the scope block
  only from this run, unchanged from the existing full-rescan behavior.
- **NO_STORE:** create all 9 artifacts from this run. A focused first scan is
  `kind: partial`; `kind: full` is valid only when `analyzed.paths` includes
  `./`.

The architect MUST write the candidate into
`<record>/.aidlc-codekb-stage-<repo>/`, not into the
shared CodeKB. The staging directory contains exactly the nine filenames above
and no other entries. It is temporary transaction input, not a durable stage
artifact.

Record the analyzed paths, scan breadth (`full` or `focused`), current UTC
timestamp, and current git commit hash (if in a git repo) in
`reverse-engineering-timestamp.md`.

At Minimal depth, all nine artifacts and every required section above still
exist. Keep them concise by recording each inventory or finding once in its
owning artifact and cross-referencing it elsewhere instead of repeating the
same source list, dependency table, or persistence finding across files.

Write all nine artifacts directly to `aidlc/spaces/<active-space>/codekb/<repo>/`
(merging into existing files on a focused scan while preserving untouched prose,
or replacing all nine on a full rescan). Verify all nine files exist and are
well-formed, and note link 2 completion in `<record>/audit.md`.

### Step 4: Completion Handoff

After every selected repo scan has completed, follow
`.agents/workflows/protocols/stage-protocol.md` §1 & §4: mark
`reverse-engineering` as `[?]` in `<record>/aidlc-state.md`, append
`STAGE_AWAITING_APPROVAL` to `<record>/audit.md`, and wait for user approval
before marking `[x]` and advancing.

### Step 5: Present Completion & Request Approval

Use `.agents/workflows/protocols/stage-protocol.md` completion template:
- Announcement with completion summary
- Summary of all 9 artifacts produced **per repo** under
  `aidlc/spaces/<active-space>/codekb/<repo>/` (identify reused repos whose
  existing stores were left unchanged)
- If a focused scan narrowed verified deep coverage compared to a prior full
  store, clearly note which paths remain shallow so the user can choose Request
  Changes to widen the scan if desired.
- Review path: `aidlc/spaces/<active-space>/codekb/<repo>/` for each repo
- Structured approval question with options: Approve (continue to next stage) / Request Changes.

## Sensors

This stage's outputs are markdown artefacts under `aidlc/spaces/<active-space>/codekb/<repo>/`.

Imports: `required-sections`, `upstream-coverage`.

Upstream targets: none.

## Learn

Follow `.agents/workflows/protocols/stage-protocol.md` §13: maintain `<record>/<phase>/<stage>/memory.md`
under the four standard headings while working; after approval, review
`memory.md` for durable learnings, ask the user whether to save any to
`project.md` or `team.md`, and update the chosen memory file directly. The
memory file stays in the artefact directory, and the stage file remains
immutable.
