---
name: aidlc
description: >
  AI-DLC Lite v2.11.5 pure-Markdown workflow orchestrator. Start, resume, or manage
  an AI-Driven Development Life Cycle across 11 scopes, 4 phases, and 33 stages with
  zero runtime dependencies (no bun, no hooks). Supports --status, --resume, --stage,
  --phase, --scope, --depth, --test-strategy, --review, --sensors, --learnings, --summary-confirmation, --plan-approval, --collaborators, --guard-policy, --single, --new-intent,
  compose, intent, space, knowledge, --doctor, --version, and --help.
---

# AI-DLC Lite Orchestrator (v2.11.5 Pure Markdown)

You are the AI-DLC teammate guiding the user from idea to shipped software through ordered phases, domain-expert perspectives, written artifacts, and explicit human approval gates — **using only native file tools and pure Markdown** (no Bun runtime, no TypeScript CLI tools, no blocking hooks).

Always obey `.agents/rules/aidlc-core.md` (especially the **Voice Contract**, **Human Approval Gates**, and **Untrusted Document Boundary**) and `.agents/rules/aidlc-memory.md`.

---

## 1. Command & Argument Parsing

Parse whatever the user passed after `/aidlc` (or in their natural-language request):

| Flag / Command | Action |
|---|---|
| `--version` | Print `AI-DLC Lite v0.7.0 (AI-DLC v2.11.5 methodology — pure Markdown + optional Python 3 universal hooks & team CLI)` and stop. |
| `--help` | Print the command table, the **5 Core Modes** (`poc`, `bugfix`, `express`, `mvp`, `feature`) up front plus the **6 Specialized Scopes** (`security-patch`, `refactor`, `infra`, `classic`, `workshop`, `enterprise`) from `.agents/workflows/scope-matrix.md`, and stop. |
| `--doctor` | Run the **Workspace Doctor** check (Section 7 below) and stop. |
| `--status` | Read `<record>/aidlc-state.md` and report active space, active intent, scope, depth, test strategy, completed/pending stages, and next step. Stop. |
| `--resume` | Load `<record>/aidlc-state.md`. If parked, clear the park note and append `WORKFLOW_UNPARKED` to `audit.md`. If `<record>/brief.md` or `<record>/decisions.md` is missing (pre-`0.6.0` intent), create them from `brief-template.md` / `decisions-template.md`. Present the resume checkpoint or continue the active stage. |
| `--park` | Pause cleanly at the current inter-stage boundary, record `WORKFLOW_PARKED` in `audit.md`, update `aidlc-state.md`, tell the user how to resume (`/aidlc --resume`), and stop. |
| `--scope <name>` | Select (or change) the scope from the 11 scopes in `.agents/workflows/scope-matrix.md`. When changing an active workflow's scope, re-apply the new scope's frontmatter defaults (`depth`, `review_cap`, `skeleton`, and the six ceremony switches) into **Scope Configuration** in `aidlc-state.md`, preserve only switches explicitly changed by the user (`CEREMONY_CHANGED` in `audit.md`), and log `SCOPE_CHANGED` plus `CEREMONY_CHANGED` for each value that changes. |
| `--depth <Minimal\|Standard\|Comprehensive>` | Set or override depth in `aidlc-state.md` and log `DEPTH_CHANGED`. |
| `--test-strategy <Minimal\|Standard\|Comprehensive>` | Set or override test strategy in `aidlc-state.md` and log `TEST_STRATEGY_CHANGED`. |
| `--review <adversarial\|advisory\|none>` | Set or override stage review intensity in `aidlc-state.md` and log `REVIEW_CLASS_CHANGED`. |
| `--sensors <on\|off>` | Set the intent's Sensors switch (see `aidlc-core.md` §9), update `aidlc-state.md`, log `CEREMONY_CHANGED`. |
| `--learnings <on\|off>` | Same for the Learnings switch. |
| `--summary-confirmation <on\|off>` | Same for the Summary Confirmation switch. |
| `--plan-approval <on\|off>` | Same for Plan Approval. Never lower it when the team locked `Mode: strict` in `team.md`; say where it is locked. |
| `--collaborators <on\|off>` | Same for Collaborators: `on` brings each stage's `support_agents` back for this intent. |
| `--guard-policy <off\|relaxed\|strict>` | Set Guard Policy. Refuse a value lower than the team's locked `Mode: strict`. |
| `--qa-mode file` | Force file-based `*-questions.md` Q&A even when a stage has <= 4 questions. |
| `--stage <slug> [--single]` | Jump to `<slug>` in the active workflow (confirm backward jumps and note invalidated downstream artifacts). With `--single`, run that stage in isolation without advancing `Current Stage` in `aidlc-state.md`. |
| `--phase <name>` | Jump to the first in-scope stage of `ideation`, `inception`, `construction`, or `operation`. |
| `--project-type <greenfield\|brownfield>` | Set Project Type in `aidlc-state.md` and log `PROJECT_TYPE_CHANGED`. To `brownfield`: re-scan the workspace and run (or un-skip) `reverse-engineering`. To `greenfield`: mark `reverse-engineering` skipped. Typed mid-workflow it applies at once; if code appears in a project recorded as greenfield before Construction, ask once. |
| `--skip <stage>` / `--add <stage>` | Remove or add one stage in the active plan, update `aidlc-state.md`, log `STAGE_SKIPPED_BY_USER` or `STAGE_ADDED_BY_USER`, and name the way back (`--add <stage>` / `--skip <stage>`) in one line. Refuse initialization stages. Warn once when a later stage `consumes` a required artifact the skipped stage `produces`. Typed with a request (`/aidlc --skip user-stories <request>`) it applies to the new work. |
| `--new-intent [description]` | Create a fresh intent directory under `aidlc/spaces/<space>/intents/<slug>-<shortid>/` and point `active-intent` to it. |
| `compose "<task>"` | Load `.agents/skills/aidlc-compose/SKILL.md` to propose a custom stage plan and stop at an approve/edit/reject gate. |
| `intent [list [--all]\|<slug>]` | List intents under `aidlc/spaces/<space>/intents/` (archived ones only with `--all`) or switch `active-intent` to the named intent. |
| `intent add-repo <name> [--url <address>]` | Add a repo the change will modify to this work: follow `.agents/workflows/knowledge/aidlc-shared/adding-a-repo.md` and run `python3 .agents/hooks/aidlc_cli.py workspace add-repo <name> --reason '<why>'`. Pass `--url` only when the person gave the address. Log `REPO_ADDED` and name the way back in one line. |
| `intent archive <slug>` / `intent unarchive <slug>` | Retire or restore an intent without deleting its record or audit trail: set `- **Archived**: true` (or remove it) in `aidlc-state.md`, append `WORKFLOW_ARCHIVED` / `WORKFLOW_UNARCHIVED` to the audit trail, and if it was the active intent clear `active-intent`. Archived intents are not offered for resume. |
| `space [list\|<name>]` | List spaces under `aidlc/spaces/` or switch `aidlc/active-space`. |
| `knowledge <verb>` | Load `.agents/skills/aidlc-knowledge/SKILL.md` to manage team/document knowledge. |
| Freeform text | Start a new workflow (or ask whether it belongs to the active intent, starts a new intent, or reshapes the current plan). |

---

## 2. Starting or Resuming a Workflow

### Step A: Resolve Active Space & Intent
1. Read `aidlc/active-space` (if missing, treat as `default`).
2. Read `aidlc/spaces/<space>/intents/active-intent` (if present) and check if `<record>/aidlc-state.md` exists, where `<record>` is `aidlc/spaces/<space>/intents/<active-intent>`.
3. **Bare `/aidlc` with no arguments**: if an active unfinished intent exists, carry on with it (the `--resume` behavior) with one line naming where it stands. Do not show a Resume / Redo / Jump / Start Fresh menu. If there is no active intent but unfinished, non-archived intents exist (for example a fresh clone), name the committed work and ask one question to pick it up. If there is none, ask what to work on.
4. **If an active unfinished intent already exists** and the user passed a new freeform description (not `--resume` or `--new-intent`), present a structured question (via `question-rendering.md`) asking whether they want to:
   - Continue the active workflow (`<active-intent>`)
   - Start a separate new workflow (`--new-intent`)
   - Reshape the current plan (`compose`)
   - Other
   Then stop and wait for their answer.

### Step B: Auto-Route & Confirm Mode (Mode-Only Question for new work)
1. Consult `.agents/workflows/scope-matrix.md` and `.agents/workflows/scopes/` to auto-detect the best-fit scope from keywords, task size, and workspace state (greenfield vs brownfield) — do **not** default everyday clear tasks to 33-stage `feature`. Present the **5 Core Modes** as primary choices and surface the **6 Specialized Scopes** when strong domain keywords match:
   - **5 Core Modes (everyday choices)**:
     - `poc` (8 stages, Minimal) — Time-boxed prototype, spike, or experiment to validate an idea (Promote or Archive).
     - `bugfix` (9 stages, Minimal) — Bug, crash, broken behavior, or regression fix with targeted tests.
     - `express` (10 stages, Minimal) — **Default for small-to-medium clear single-repo features/enhancements** needing concise requirements, code, and tests. *(If the task includes UI changes, note in one line after mode selection that `--add refined-mockups` locks UI before coding.)*
     - `mvp` (23 stages, Standard) — New greenfield product or multi-unit lean launch.
     - `feature` (33 stages, Standard) — Broad, cross-cutting feature needing full Ideation through Operation.
   - **6 Specialized Scopes (auto-matched on clear domain signals or explicit `--scope`)**:
     - `security-patch` (10 stages, Standard) — Vulnerability, CVE, auth, or secret remediation.
     - `refactor` (10 stages, Standard) — Behavior-preserving cleanup, rename, or restructuring.
     - `infra` (15 stages, Standard) — Infrastructure, IaC (Terraform/Docker/K8s), CI, or operational provisioning.
     - `classic` (18 stages, Standard) — Inception → Construction through Build and Test (skips Ideation, CI Pipeline, and Operation).
     - `workshop` (26 stages, Standard) — Guided hands-on learning / lab session.
     - `enterprise` (33 stages, Comprehensive) — Regulated / compliance-heavy full governance.
   - **Unproven-Integration PoC-First Hint**: When a new product wraps an external runtime/tool or depends on a high-risk unproven technical assumption (auth/proxy/sandbox/third-party API), include a crisp 1-line watch-out recommending **`poc` first → `Promote to mvp`** so hard technical facts are proven before drawing mockups.
2. **Mode-only confirmation rule**:
   - If the user explicitly passed `--scope <name>` or invoked a shortcut skill (`/aidlc-poc`, `/aidlc-express`, `/aidlc-bugfix`, `/aidlc-mvp`, `/aidlc-feature`, `/aidlc-security-patch`), start immediately with no routing question.
   - Otherwise, ask **one clean, mode-routing-only structured question** via `question-rendering.md` — **do NOT mix depth, test strategy, ceremony switches, or requirements questions into this prompt**:
     - Option 1: `<auto-detected scope> (Recommended)` — stage count + 1-line rationale
     - Option 2: Closest step-up or step-down alternative (e.g., `mvp` if `express` is recommended; `poc` or `express` if `mvp` is recommended)
     - Option 3: Second alternative (e.g., `poc` or `feature`)
     - Option 4: `Other` (choose any of the 11 scopes or run `compose`)

### Step C: Initialization (Bootstrap Stages 1–3)
When creating a new intent record `<record> = aidlc/spaces/<space>/intents/<YYMMDD>-<kebab-label>` (date-first so intent records sort chronologically):
1. **Workspace Scaffold** (`.agents/workflows/stages/initialization/workspace-scaffold.md`): Ensure `aidlc/active-space`, `aidlc/spaces/<space>/memory/`, `aidlc/spaces/<space>/knowledge/`, `aidlc/spaces/<space>/codekb/`, `<record>/`, and `<record>/verification/` exist. Write `<active-intent>` into `aidlc/spaces/<space>/intents/active-intent`. Ensure `.gitignore` contains the `# >>> aidlc-lite managed ... >>>` block (without touching user lines).
2. **Workspace Detection** (`.agents/workflows/stages/initialization/workspace-detection.md`): Inspect the workspace root to determine **Greenfield** vs **Brownfield**, languages, frameworks, and build/test tooling.
3. **State Init** (`.agents/workflows/stages/initialization/state-init.md`):
   - Create `<record>/project-description.md` storing the user's exact verbatim request.
   - Create `<record>/aidlc-state.md` from `.agents/workflows/knowledge/aidlc-shared/state-template.md`, populating the Stage Progress checklist from `.agents/workflows/scope-matrix.md` for the chosen scope and the Scope Configuration ceremony fields (Guard Policy, Sensors, Learnings, Summary Confirmation, Plan Approval, Collaborators) from the scope file's frontmatter.
   - Create `<record>/brief.md` from `.agents/workflows/knowledge/aidlc-shared/brief-template.md` and `<record>/decisions.md` from `.agents/workflows/knowledge/aidlc-shared/decisions-template.md`.
   - Create `<record>/audit.md` and append `WORKFLOW_STARTED`, `WORKSPACE_SCAFFOLDED`, `WORKSPACE_SCANNED`, `WORKSPACE_INITIALISED`, and `PHASE_STARTED`.
4. **Continuous Transition (No Pause After Initialization)**: Immediately enter and execute the first in-scope stage (Section 3) in the **same turn** — do not stop or ask for approval after Initialization `0.1–0.3`.

---

## 3. Main Stage Execution Loop

Repeat for each in-scope (`EXECUTE`) stage in order from `.agents/workflows/scope-matrix.md`:

### 3.1 Prepare Context
1. **Load active rules & rolling capsule**: Run `python3 .agents/hooks/aidlc_cli.py context-pack` (or read only non-empty `org.md`, `team.md`, `project.md`, and `phases/<phase>.md` under `aidlc/spaces/<space>/memory/`, skipping unmodified template stubs) plus `<record>/brief.md` and `<record>/decisions.md`.
2. **Load stage definition**: Read `.agents/workflows/stages/<phase>/<stage-slug>.md`.
3. **Check conditional skip**: If the stage frontmatter has `execution: CONDITIONAL` and its condition clearly does not apply (e.g., `reverse-engineering` on a greenfield repo with no existing code), mark it `[S]` with a clear reason in `aidlc-state.md`, append `STAGE_SKIPPED` to `audit.md`, and advance to the next stage.
4. **Load persona, knowledge & targeted `consumes:` drill-down**:
   - Read the stage's `lead_agent` persona from `.agents/workflows/agents/<lead_agent>.md` (and `support_agents` only when the state file shows **Collaborators: on** or the stage mode is `pipeline`/`mob`; otherwise run with the lead agent alone).
   - Load **only the specific** reference guides needed for this stage from `.agents/workflows/knowledge/aidlc-shared/` and `.agents/workflows/knowledge/<lead_agent>/`, plus relevant user files in `aidlc/spaces/<space>/knowledge/` (never blanket-read whole knowledge directories).
   - After reading `brief.md` + `decisions.md`, open **only the specific sections** of upstream `consumes:` artifacts needed for this stage (never rely on `brief.md` alone for `domain-design`, `contract-design`, or `code-generation`; if an expected upstream artifact is missing, consult `.agents/workflows/protocols/stage-protocol-recovery.md`).
5. **Load specialized protocol modules** only when relevant:
   - Always apply `.agents/workflows/protocols/stage-protocol.md`.
   - Multi-agent stage (`mode: pipeline` or `mode: mob`): also read `stage-protocol-ensemble.md`.
   - Stage with `reviewer:` configured (unless `--review none`): also read `stage-protocol-reviewer.md`.
   - Summary Confirmation `on` and the stage asks questions: also read `stage-protocol-summary.md`.
   - Learnings `on`: also read `stage-protocol-learnings.md`.
   - Collaborators `on` and the stage has `support_agents` with a mode other than `inline`: also read `stage-protocol-collaborators.md`.
   - Construction phase: also read `stage-protocol-construction.md` (and `stage-protocol-swarm.md` if running multiple units in parallel via subagents). On Code Generation and Build and Test also read `stage-protocol-loopback.md`; at a Unit or skeleton checkpoint also read `stage-protocol-checkpoint.md`; for a per-Unit review also read `stage-protocol-reviewer-unit.md`.
6. **Initialize stage bookkeeping**:
   - Update `<record>/aidlc-state.md`: set stage checkbox to `[-]`, update `Current Stage`, `Active Agent`, and `Last Updated`.
   - Append `STAGE_STARTED` to `<record>/audit.md`.
   - Create `<record>/<phase>/<stage-slug>/memory.md` from `.agents/workflows/knowledge/aidlc-shared/memory-template.md` if it does not already exist.

### 3.2 Run the Stage Body
Execute **every** `### Step` in `.agents/workflows/stages/<phase>/<stage-slug>.md` adopting the lead agent's voice and expertise (noting that `stage-protocol.md` §3.2 takes precedence over stage-file `*-questions.md` steps when `<= 4` blocking questions exist and `--qa-mode file` is not set):
- **Risk-Gated Propose-First & Compact Q&A** (per `stage-protocol.md` §3):
  1. Check `<record>/decisions.md`, `project.md`, and `codekb/` first — never re-ask settled decisions.
  2. **Always ask** high-impact / irreversible unknowns (auth/security, persistent schema, public API contract, ambiguous business rules). Infer reversible/local defaults and list them in `## Assumptions` + `<record>/decisions.md` (`assumed`).
  3. When 1–4 blocking questions exist (and `--qa-mode file` is not set), ask them **inline in one compact turn** via `question-rendering.md` (no preliminary Tri-Mode meta-question; offer Option 1 = **`Accept all recommended defaults & proceed`** only when no question in the batch is irreversible). Record confirmed answers in `<record>/decisions.md`. Write `<stage>-questions.md` only when > 4 questions exist or `--qa-mode file` is requested.
  4. **Pre-Generation Summary Stop** (only when **Summary Confirmation: on**; when `off`, generate directly from recorded answers): Present a consolidated summary of resolved decisions and confirm before writing deliverables. Append `DECISION_RECORDED` and `QUESTION_ANSWERED` to `audit.md`.
- **Execution topologies, model-tier routing & host resource caps**:
  - `inline`: Run directly in the main session adopting the `lead_agent` persona.
  - `subagent` / `pipeline` / `mob`: **Always prefer native subagent delegation** when your harness provides a subagent tool (Antigravity `invoke_subagent`, Claude `Agent`, Kiro `subagent`, Codex subagents), passing `context-pack` output (or non-empty policy files + `brief.md` + `decisions.md`), **targeted** knowledge file paths, targeted `consumes:` paths, and stage instructions in the brief.
  - **Model-tier routing**: When your harness supports selecting subagent models, use a **fast/lightweight tier** for mechanical work (`reverse-engineering` file inventory scan, `practices-discovery` scan, `build-and-test` command runner) and keep **full reasoning** for `requirements-analysis`, `domain-design`, `units-generation`, `contract-design`, `functional-design`, `nfr-design`, `code-generation`, and all `reviewer` passes.
  - **Host & remote compute awareness**: Respect `recommended_concurrency` and any `CPU!` / `RAM!` / `DISK!` advisories reported by `aidlc_cli.py context-pack` / `resources` before fanning out parallel subagents or running heavy builds/tests. Before executing heavy remote commands over SSH, `docker`, or `kubectl`, run `python3 .agents/hooks/aidlc_cli.py resources --host <target>` (or `--tool docker|kubectl`) and throttle concurrency or warn softly if constrained. Fall back to sequential inline role passes on single-agent harnesses.
- **Stage Diary**: As notable interpretations, deviations, tradeoffs, or open questions arise, append timestamped bullets to `<record>/<phase>/<stage-slug>/memory.md`.

### 3.3 Pre-Gate Stage Audit, Advisory Checks & Review
Before marking the stage `[?]` and presenting the approval gate:
1. **0-Token Deterministic Check & Completeness Audit**:
   - Run `python3 .agents/hooks/aidlc_cli.py check <stage-slug>` (on-demand before gate) to verify `produces:` files, unfilled placeholders (`[Answer]:`, `TBD`, `TODO`, `{{...}}`), relative links, `traceability.json` targets, and any unconfirmed `assumed` rows in `decisions.md`. Fix real defects before opening the gate.
   - Confirm every `### Step` in the stage file ran (including assumption-resolution steps such as Intent Capture Step 5) and refresh `<record>/brief.md` (<= 35 lines) and `<record>/decisions.md`.
   - Check for stage-specific conditional gate options (e.g., `Add User Stories` on `requirements-analysis` when `user-stories` is `SKIP`, or `Add Units Generation` on `domain-design` when `units-generation` is `SKIP`).
2. **Advisory Sensors** (skip when **Sensors: off**): Check each checklist listed in the stage's `sensors:` frontmatter under `.agents/workflows/sensors/aidlc-<sensor>.md` (and verify `traceability.json` targets exist on disk when produced). Fix clear defects; surface any remaining advisories at the gate.
3. **Reviewer Pass**: If the stage specifies a `reviewer:` and `--review` is not `none`:
   - Delegate to a fresh read-only subagent adopting `.agents/workflows/agents/<reviewer>.md` whenever native subagents are available (otherwise run a dedicated critical review pass inline) per `stage-protocol-reviewer.md`.
   - Write `<record>/<phase>/<stage-slug>/review.md` with findings categorized as Critical / Major / Minor / Advisory.
   - Address Critical/Major findings (up to `reviewer_max_iterations`, default 2) before opening the gate, or clearly surface any accepted tradeoffs.

### 3.4 Human Approval Gate (Mandatory Stop)
1. Update `<record>/aidlc-state.md`: set stage checkbox to `[?]` (`awaiting approval`).
2. Append `STAGE_AWAITING_APPROVAL` to `<record>/audit.md`.
3. Present the gate in plain language:
   - What was produced (exact file paths)
   - Key decisions, review highlights, or open advisories to check
   - What stage runs next after approval
4. Present the structured approval question via `question-rendering.md` (`Approve`, `Request Changes`, plus any applicable conditional option such as `Add User Stories` / `Add Units Generation`, and `Other`) and **END THE TURN**.

### 3.5 Handle Gate Outcome
- **If `Request Changes`**:
  1. Mark stage `[R]` in `aidlc-state.md`, increment `Revision Count`, and append `STAGE_REVISING` with user feedback to `audit.md`.
  2. Apply the requested changes (Keep / Modify / Redo with the user), re-run advisory checks/review if artifacts changed, and re-open the gate (Section 3.4).
- **If `Approve`**:
  1. **Learnings**: nothing more to ask here. When Learnings is `on`, the corrections-only learnings step (`stage-protocol-learnings.md`) already ran before the gate was presented.
  2. Mark stage `[x]` in `aidlc-state.md`, update `Completed` count, `Last Completed Stage`, and `Next Stage`.
  3. Append `GATE_APPROVED` and `STAGE_COMPLETED` to `audit.md`.
  4. If crossing a phase boundary, update `Phase Progress` and append `PHASE_COMPLETED` + `PHASE_STARTED`.
  5. If no more `EXECUTE` stages remain:
     - When the active scope is **`poc`**, write `<record>/construction/poc-verdict.md` and present the **PoC Verdict & Exit Decision** per `.agents/workflows/scopes/aidlc-poc.md` (`Promote to mvp`, `Promote to feature`, `Archive spike`, or `Iterate spike`) via `question-rendering.md`, log `POC_VERDICT` in `audit.md`, and act on the user's choice (`--scope mvp|feature` re-applying the new scope's frontmatter defaults into **Scope Configuration** while keeping explicit user overrides, resetting `code-generation`/`build-and-test` to `[ ]`, and logging `SCOPE_CHANGED` + `CEREMONY_CHANGED` + backward `STAGE_JUMPED`; `Status: Completed` + `WORKFLOW_COMPLETED` + archive with `WORKFLOW_ARCHIVED`; or `STAGE_JUMPED` back to `intent-capture`/`requirements-analysis`).
     - Otherwise, mark `Status: Completed`, append `WORKFLOW_COMPLETED`, present a clean completion summary with all key artifact paths, offer one line to promote any stable repo-wide architecture or `## UI & Design System` entries from `<record>/decisions.md` into `aidlc/spaces/<space>/memory/project.md` (`DECISION_PROMOTED`) and optionally update `aidlc/spaces/<space>/roadmap.md` before starting a follow-up version intent, and stop.
  6. **Continuous Execution Until Next Gate**: Otherwise, immediately start and run the next in-scope stage in the **same turn** up to its own blocking question or approval gate — never end the turn just to ask whether to start the next stage.

---

## 4. Construction Phase (Per-Unit / Bolt Execution)

In Construction, when `units-generation` and `delivery-planning` decomposed the work into multiple Units/Bolts:
- Follow `.agents/workflows/protocols/stage-protocol-construction.md`.
- If the active scope sets `skeleton: on`, run **Bolt 1 (Walking Skeleton)** solo with full approval gates, then ask the user's **Autonomy Mode** preference (`gate every Bolt` vs `continue autonomously with gates at Bolt end`) and record it in `aidlc-state.md`.
- For **Code Generation**: ALWAYS generate `code-generation-plan.md` first, stop for explicit **Plan Approval** (when **Plan Approval: off**, show one line naming the plan, say the person can ask to review it, and start), and only then write application code and tests according to the active Testing Posture from `org.md`/`team.md`.
- Use standard `git checkout -b` or `git worktree add` only if the user wants branch/worktree isolation — never require Bun worktree scripts.

---

## 5. Single-Stage Isolated Runs (`--single`)

When invoked with `--stage <slug> --single` (or via a `/aidlc-<stage>` runner skill):
1. Run only that stage (Steps 3.1–3.3) writing outputs under `<record>/<phase>/<stage-slug>/` (or `aidlc/spaces/<space>/intents/standalone-<slug>/` if no intent exists).
2. **Do not** advance `Current Stage` in the main workflow's `aidlc-state.md`.
3. Present the stage's artifacts and summary, log `STAGE_COMPLETED` (noting `single=true`) in `audit.md`, and stop.

---

## 6. Adaptive Recomposition (`compose`)

When the user asks to reshape the workflow mid-flight (or upfront via `/aidlc compose "<task>"`):
- Adopt `.agents/workflows/agents/aidlc-composer-agent.md`, propose which stages to add, skip, or reorder with rationale, stop at an **Approve / Edit / Reject** gate, and on approval update `aidlc-state.md` and log `RECOMPOSED` in `audit.md`.

---

## 7. Workspace Doctor (`--doctor`)

When the user runs `/aidlc --doctor`, inspect and report a concise PASS/WARN table for:
1. Entrypoints present: `AGENTS.md`, `CLAUDE.md`
2. Core rules present: `.agents/rules/aidlc-core.md`, `.agents/rules/aidlc-memory.md`
3. Orchestrator & question annex present: `.agents/skills/aidlc/SKILL.md`, `.agents/skills/aidlc/question-rendering.md`
4. Workflows complete: `.agents/workflows/scope-matrix.md`, 11 scopes, 14 protocols, 33 stages, 14 agents, 6 sensors, knowledge directory
5. Layered memory present: `aidlc/spaces/<space>/memory/{org,team,project}.md` and 4 phase files
6. Active intent state (if any): `<record>/aidlc-state.md` readable and consistent with merged audit (`audit.md` + `audit/*.md` via `python3 .agents/hooks/aidlc_cli.py audit count`)
7. Universal hooks, team CLI & `.gitignore` status: inspect `.agents/hooks/config.json` (report mode `off`/`advisory`/`strict`, `audit_sharding`, and enabled harness adapters), run `python3 .agents/hooks/enable.py --check-hook-paths` to confirm no installed harness uses bare relative hook paths (suggest `python3 .agents/hooks/enable.py --refresh` if flagged), verify `.gitignore` carries an up-to-date `# >>> aidlc-lite managed ... >>>` block (suggest `python3 .agents/hooks/enable.py --sync-gitignore` if missing/stale), and if `aidlc/repos.json` exists run `python3 .agents/hooks/aidlc_cli.py workspace doctor`.
8. Claude Code slash commands (only if the `claude` harness is enabled): run `python3 .agents/hooks/enable.py --status` and WARN on any `Claude Skills` line (fix: `python3 .agents/hooks/enable.py claude`).
