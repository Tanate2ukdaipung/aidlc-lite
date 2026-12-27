# Stage Protocol — Parallel Construction (Optional Subagent Fan-Out)

Load this module alongside `stage-protocol-construction.md` only when executing **multiple independent Units/Bolts in parallel** during Construction.

---

## 1. Eligibility for Parallel Execution

Parallel Construction is optional and only applies when ALL of the following hold:
1. `units-generation` and `delivery-planning` produced 2+ Units whose dependency DAG has an independent wave (no shared write files or unresolved upstream unit dependencies).
2. Bolt 1 (Walking Skeleton) has already been approved (when `skeleton: on`).
3. The user explicitly chooses parallel execution and your harness supports subagent delegation (or separate git worktrees).
4. Otherwise, execute Units sequentially one Bolt at a time — sequential execution is always safe and requires zero coordination overhead.

---

## 2. Executing a Parallel Wave

1. **Check host compute capacity & isolate each Unit's write scope**:
   - Run `python3 .agents/hooks/aidlc_cli.py resources` (plus `--host <target>` / `--tool docker|kubectl` if the wave builds on a related remote host or container runtime) and **cap parallel workers to `recommended_concurrency`** (run sequentially when local or target host CPU, RAM, or Disk pressure is `high`).
   - Assign each parallel Unit explicit non-overlapping directory/file ownership (or a dedicated `git worktree add`).
   - Pass each worker subagent: the `aidlc-developer-agent` persona, `context-pack` (or non-empty policy files + `brief.md` + `decisions.md`), that Unit's targeted design/contract specs, its Testing Posture, and its isolated output paths (`<record>/construction/<unit>/`).
2. **Plan Approval first**: Each Unit must still produce its `code-generation-plan.md` and receive user approval before modifying application source code (you may batch the plans of one wave into a single consolidated Plan Approval gate).
3. **Collect & integrate**:
   - Once all Units in the wave finish coding and unit tests, run an integrated `build-and-test` check across the combined workspace to catch cross-unit integration issues.
   - Surface any merge conflicts or cross-unit test failures directly to the user rather than guessing.
4. **Single Wave Approval Gate**: Present the combined wave summary, per-unit artifact paths, review findings, and integrated test results at a single approval gate, then update `aidlc-state.md` and `audit.md`.
