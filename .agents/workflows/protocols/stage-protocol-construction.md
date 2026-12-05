# Stage Protocol — Construction Phase & Code Generation Contract

Load this module alongside `stage-protocol.md` whenever executing stages in the **Construction** phase (`functional-design`, `nfr-requirements`, `nfr-design`, `infrastructure-design`, `code-generation`, `build-and-test`, `ci-pipeline`).

---

## 1. Per-Unit / Bolt Iteration

When `units-generation` and `delivery-planning` decomposed the work into multiple Units/Bolts:

- **Bolt 1 (Walking Skeleton)**: When the active scope declares `skeleton: on` (`feature`, `enterprise`, `mvp`, `classic`), execute Bolt 1 solo with full approval gates so the team validates the end-to-end architecture and testing pipeline early.
- **Autonomy Ladder Prompt** (after Bolt 1 ships): Ask the user via structured question (`question-rendering.md`) how remaining Bolts should run:
  1. **Gate every stage** — Pause for approval after every stage of each Bolt (`Construction Autonomy Mode: gated`).
  2. **Gate at Bolt end** — Run inner design/code/test steps per Bolt autonomously (still pausing for Code Generation Plan Approval if requested), then pause for full approval at the end of each Bolt (`Construction Autonomy Mode: autonomous`).
  3. **Other** — Custom cadence.
  Record the user's choice in `<record>/aidlc-state.md` under `Construction Autonomy Mode`.
- **Per-Unit Artifacts**: Store per-unit outputs under `<record>/construction/<unit-slug>/<stage-slug>/` (or directly under `<record>/construction/<stage-slug>/` for single-unit/express scopes).
- **Skipping Unneeded Design Stages**: For small or trivial units (e.g., configuration-only or simple CRUD), a conditional stage (`functional-design`, `nfr-requirements`, `nfr-design`, `infrastructure-design`) may be skipped with a clear recorded reason (`[S]` in `aidlc-state.md` and `STAGE_SKIPPED` in `audit.md`).

---

## 2. Testing Posture Resolution

Before planning or generating code, resolve the active Testing Posture from `aidlc/spaces/<space>/memory/team.md` (if affirmed) falling back to `aidlc/spaces/<space>/memory/org.md`:

- **Methodology**: `TDD` (write failing tests first), `BDD`, `ATDD`, or `test-after` (default).
- **Ordering**: Follow the declared test-vs-implementation ordering strictly.
- **Coverage & Test Strategy**:
  - Respect `Test Strategy` (`Minimal`, `Standard`, `Comprehensive`) from `aidlc-state.md`.
  - Respect scope coverage floors from `org.md` (e.g., 80% floor for `feature`/`mvp`/`enterprise`/`classic`/`infra`; targeted regression test + green suite for `bugfix`/`security-patch`; requirement-driven unit tests for `express`; green existing suite for `poc`/`refactor`/`workshop`).
  - Never weaken tests or coverage targets just to make a build pass.

---

## 3. Code Generation Plan Contract (Two-Part Mandatory Gate)

`code-generation` ALWAYS runs in two distinct parts:

### Part 1 — Planning (No Application Source Edits Yet)
1. Read all upstream specs (`requirements.md`, `domain-design.md`, `functional-design.md`, `contracts`, `nfr-design.md`, `infrastructure-design.md`, and existing codebase files if brownfield).
2. If any requirement or implementation detail is ambiguous, run Q&A via `code-generation-questions.md` and confirm the consolidated summary first.
3. Write `<record>/construction/[<unit>/]code-generation/code-generation-plan.md` containing:
   - Scope & target Unit/Bolt
   - Active **Testing Posture** (`## Testing Contract`: methodology, ordering, coverage floor, test commands)
   - Ordered file-by-file change plan (files to create, modify, or delete, with purpose and requirement traceability)
   - Risks, dependencies, and rollback notes
4. Write `<record>/construction/[<unit>/]code-generation/unit-test-instructions.md` (concise 5–20 lines at `Minimal` depth: exact test command, test file path(s), and requirement-to-test mapping).
5. **MANDATORY PLAN APPROVAL STOP**: Record the Plan Approval section in `code-generation-questions.md`, present `code-generation-plan.md` and `unit-test-instructions.md` to the user with structured options (`Approve Plan`, `Request Changes`, `Other`) via `question-rendering.md`, and **END THE TURN**. Do **not** create or modify application source code before the user approves the plan.

### Part 2 — Generation & Verification (After Explicit Plan Approval)
1. Record `[Answer]: Approve Plan` in `code-generation-questions.md`, run `python3 .agents/hooks/aidlc_cli.py plan stamp` to fingerprint the approved plan and test instructions, and append `GATE_APPROVED` (noting `Plan Approval`) to `audit.md`. If `plan status` reports `changed` before or during generation, stop, reset `[Answer]:`, and ask for approval again.
2. Execute the approved plan step by step following the active Testing Posture and project code style (`org.md`/`team.md`) — delegating to `aidlc-developer-agent` via native subagent when the harness supports subagents.
3. Run the project's formatter, linter (`sensors/aidlc-linter.md`), type-checker (`sensors/aidlc-type-check.md`), and unit tests — or run `python3 .agents/hooks/aidlc_cli.py checks` to execute all auto-detected linters and type-checkers across the workspace before opening the gate.
4. Write `<record>/construction/[<unit>/]code-generation/code-summary.md` documenting files changed, requirements/units traced, test results, and any deviations logged in `memory.md`.
5. Write `<record>/construction/[<unit>/]code-generation/traceability.json` mapping every implemented requirement/story ID to an existing workspace file path:

```json
{
  "stage": "code-generation",
  "entries": [
    { "id": "FR1", "target": "src/example.py", "status": "OK" }
  ]
}
```

6. Run the configured reviewer (`aidlc-architecture-reviewer-agent`, unless `--review none`) per `stage-protocol-reviewer.md`.
7. Open the final `code-generation` approval gate (ensuring all `produces:` files exist: `code-generation-plan.md`, `unit-test-instructions.md`, `code-summary.md`, `traceability.json`).

### Build & Test Deliverables (Strategy-Aware Parity)
In `build-and-test`, always create every required `produces:` deliverable (concise 5–20 lines at `Minimal` depth):
- **Always required (`Minimal`+)**: `build-instructions.md`, `build-and-test-summary.md`, `test-results.md`, and `cross-unit-traceability.md` (verified against `traceability.json`).
- **Added at `Standard` test strategy**: `integration-test-instructions.md`.
- **Added at `Comprehensive` test strategy**: `performance-test-instructions.md`, `security-test-instructions.md`.

---

## 4. Branching, Unit Claims & Optional Git Worktrees

AI-DLC Lite uses standard Git commands directly (no Bun worktree wrapper required), with an optional zero-dependency Python helper (`aidlc_cli.py units`) for multi-team parallel Construction:
- Follow the team's affirmed branching strategy in `org.md`/`team.md` (default: trunk-based development with short-lived Bolt branches merged into `main`).
- For parallel multi-developer Units, coordinate via `<record>/units-claims.json`:
  - `python3 .agents/hooks/aidlc_cli.py units board` — render derived `Unit × Stage` Markdown progress table.
  - `python3 .agents/hooks/aidlc_cli.py units claim <unit> --owner <name> [--worktree] [--base main]` — claim an unclaimed unit (refuses conflicts unless `--force`) and optionally create a git worktree stamped with gitignored `aidlc/.aidlc-unit-scope.json` (which enables the `unit-scope` hook guard).
  - `python3 .agents/hooks/aidlc_cli.py units release <unit>` — release a claim.
  - `python3 .agents/hooks/aidlc_cli.py units merge <unit> [--strategy squash|merge] [--target main]` — verify clean worktree & merge after gate approval.
- For parallel or isolated Bolt work, you may optionally use `git checkout -b bolt/<bolt-slug>` or `git worktree add ../<repo>-<bolt-slug> -b bolt/<bolt-slug> main`, and after approval merge via `git merge --squash bolt/<bolt-slug>`.
- Never force-push or push to a remote unless the user explicitly asks.

---

## 5. Build and Test Failure Handling (Halt-and-Ask)

If a build, linter, type-check, or test suite fails after reasonable local fixes (e.g., 2 repair attempts) or encounters an environmental blocker:
- Do not silently skip tests or weaken assertions.
- Present a concise failure summary with exact error output and ask the user via structured question (`question-rendering.md`):
  1. **Retry** — Investigate further and attempt another fix
  2. **Skip** — Defer this check/Bolt and record the deviation
  3. **Abort** — Pause the workflow here so the user can intervene
  4. **Other** — Custom instruction
