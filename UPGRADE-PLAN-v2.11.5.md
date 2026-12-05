# Upgrade plan: AI-DLC Lite 0.4.1 (v2.7.0) → 0.5.0 (v2.11.5)

Status: Phase 1 (diff) complete. No Lite files changed yet. Draft, untracked.

Method: upstream `v2.7.0` and `v2.11.5` tarballs were diffed against each other
(`core/`), so only real upstream changes are listed, not Lite's own adaptations.
Stage count is unchanged: 33 stages, same slugs, same 4 phases + initialization.

## 1. What changed upstream (core/, 2.7.0 → 2.11.5)

| Area | Result |
|---|---|
| Stages | 33 of 33 files changed. Heavy: code-generation (475 lines), reverse-engineering (245), delivery-planning (178), requirements-analysis (173), build-and-test (162), practices-discovery (113), intent-capture (111). Light (<30): most Ideation and Operation stages |
| Protocols | 9 new modules: checkpoint, collaborators, learnings, loopback, reviewer-repair, reviewer-unit, sensors, summary, wave. Core `stage-protocol.md` rewritten (956 lines changed), plus swarm, construction, reviewer |
| Scopes | All 11 changed. New frontmatter: `guard_policy`, `sensors`, `learnings`, `summary_confirmation`, `plan_approval`, `collaborators`, and `existing_code` on bugfix, refactor and security-patch. Classic rewritten. Infra now runs code-generation and build-and-test |
| Sensors | claim-sources (+98), traceability (+75), required-sections (+30), upstream-coverage (+18) |
| Agents | composer-agent rewritten (+366). Small edits to product-lead, architecture-reviewer, delivery, developer, pipeline-deploy |
| Knowledge | New `adding-a-repo.md` and product `corner-checklist.md`. Updated audit-format, worktree-info-schema (engine-specific), composing, reviewing, testing guides |
| Memory / templates | `org.md` +80 lines, new `onboarding-harness.md` |

## 2. Per-scope default settings (new upstream baseline)

| Scope | guard | sensors | learnings | summary-confirm | plan-approval | collaborators |
|---|---|---|---|---|---|---|
| express | off | off | off | off | off | off |
| bugfix | off | on | off | off | on | off |
| poc | off | on | on | on | off | off |
| classic | off | on | on | off | on | off |
| feature, mvp, infra, refactor, security-patch, workshop | off | on | on | on | on | off |
| enterprise | strict | on | on | on | on | on |

## 3. Recommended: apply (ordered)

### A. Scope ceremony model — low effort
- Add the six settings to every `.agents/workflows/scopes/aidlc-*.md` frontmatter, using the table above.
- Add the matching prose (guard-policy paragraph, override flags).
- Add `--sensors`, `--learnings`, `--summary-confirmation`, `--collaborators`, `--plan-approval`, `--project-type` to `.agents/skills/aidlc/`.
- Map to Lite hooks: `plan_approval` ↔ the `plan-approval-guard` hook, `guard_policy` ↔ hook `mode` (`off` ≈ advisory, `strict` stays strict), `sensors` ↔ `advisory-sensors`, `summary_confirmation` ↔ the summary protocol.
- Make `hooks/config.json` read per-scope overrides, or document the mapping only.

### B. Classic and infra redefinition — medium effort
- Classic becomes 18 stages: Initialization, all Inception, Construction through Build and Test, with CI Pipeline and all Operation skipped. Only 8 stages are unconditional.
- Today Lite's classic is 26 stages. The old shape survives as `workshop`, which is already 26.
- Infra gains code-generation and build-and-test (15 stages). Its Terraform/CDK is written under plan approval.
- Update `scope-matrix.md` columns and `scopes/aidlc-classic.md`, `aidlc-infra.md`, `aidlc-workshop.md`.
- Update the stage counts in `AGENTS.md`, `README.md` and `conductor.md`.
- Caveat: upstream's scope grid is compiled into the engine. The Markdown only has prose "Membership" text, so I still need to reconstruct per-stage ✓/— for classic and infra from the prose and the stage frontmatter.

### C. New protocol modules, ported as short Markdown — medium effort
Port these, dropping the `bun ... .ts` command lines:
- **summary** (consolidated confirmation, gated by the summary setting)
- **learnings** (ritual only after a user correction, gated by the learnings setting)
- **collaborators** (contribution files per support agent; off by default)
- **loopback** (Build and Test failure returns to code-generation)
- **checkpoint** and **reviewer-unit** (verified Unit checkpoints; include the "approve a Unit whose check failed, recorded with the failure" rule)

Skip **wave** and **reviewer-repair** (engine-driven).

### D. Approval semantics → `aidlc-core.md` — low-medium effort
- An approval is taken once: "fix X and go on" approves after the fix.
- Replies are read in the person's own words, and every recorded answer keeps what they wrote.
- An approved plan or test instruction that changes before the build re-asks.
- Plan approval off means one line naming the plan, then build.
- Lite's Python hook can add a cheap plan fingerprint (sha256 of the plan file) stored in `aidlc-state.md`.

### E. Construction behavior → `stage-protocol-construction.md`, `unit_board.py` — medium effort
- Finished Units stay done across scope change, jump, redo or checkpoint toggle.
- Redo of one Unit's step leaves the others alone.
- Bolt branches and worktrees are named per intent.
- Your files stay yours: don't touch existing README, LICENSE or config unless asked or required, and name them in the plan.
- Each Unit's test command is recorded runnable from the project root.
- Per-Unit notes live in `construction/<unit>/<stage>/memory.md`.
- Skip git-pull and worktree edge fixes that depend on engine internals.

### F. Inception quality — low-medium effort
- Add `corner-checklist.md` and wire it into requirements-analysis and functional-design.
- Add `adding-a-repo.md` plus a repo-add step. This pairs with Lite's `workspace_sync.py`.
- Refined Mockups now runs for UI projects on classic and workshop, derived from the stories.
- Units Generation reads the refined mockups. Its review reports a story no Unit exposes, or a mockup screen no Unit builds, as a Major finding.
- Strengthen the sensors: claim-sources (document-input rule: `[desc]` not allowed when a document is pasted), traceability (JSON coverage table, non-empty targets, the `library/spec/packaging` hand-off rule), required-sections.
- Knowledge onboarding: HTML pages stored as text, and inception reads team documents first with a single confirm question. Lite's `documentkb.py` already covers docx/pdf, so add only HTML extraction.

### G. Command surface — low effort
- `--project-type greenfield|brownfield`, with `existing_code: true` on bugfix, refactor and security-patch.
- `--skip` / `--add <stage>`.
- `intent archive|unarchive` (state-file flag).
- A bare `/aidlc` resumes in-progress work with no menu.
- `intent add-repo` and `add-checkout`.
- A scope switch applies in place.
- Jumps from `/aidlc --stage` or `--phase` start the stage in one step.

### H. Composer agent — low-medium effort
- Port the composer-agent rewrite (+366 lines): "Approve and save as scope", a tailored plan keeps its name, a plan keeps Reverse Engineering on existing code, and custom plans start from classic with guard `off`.
- Skip the `scope save` engine command and use the Markdown equivalent.

### I. Hygiene fixes — low effort
- A blank line before the next `##` when appending under a heading.
- A summary confirmation survives a `---` divider before the Assumption section.
- Clearer review-findings row errors (cell count and expected column order).
- Apply these to Lite's hook and rule text.

### J. Optional: commit attestation — medium effort
`attest resolve` / `attest anchor` maps a commit range to reviewed Units (`verified`, `drifted`, `unattested`, and others). A Python port in `lib/` is feasible. I'd defer it to 0.6.0.

## 4. Skip

- Native binary, `aidlc update/use/config`, release attestation and checksums, Bun CVE (2.11.3), Windows installer.
- Plugin system, Kiro/Codex/Copilot/Cursor/opencode native adapter work (Lite keeps its own 8 adapters).
- Engine-only items: `engine worktree` verbs, `aidlc doctor --json`, hook trust prompts.
- AIDA PR-review maintainer workflow.
- Compiled stage-graph and scope-grid.

## 5. Follow-up checks

- **Kiro:** upstream `kiro-ide` is now one `.kiro/` tree serving Kiro IDE 1.1.70+ and Kiro CLI 2.24.1+. Verify Lite's Kiro adapter (`enable.py`) against that layout.
- **Hook defaults:** decide whether Lite's `mode: advisory` default maps to upstream guard `off`. Express/poc/bugfix could ship with plan-approval hook off.
- **Drift tests:** `.agents/hooks/tests/test_hooks.py` and `test_release_bundle.py` pin version strings and stage counts. They need updating with the scope changes.

## 6. Proposed order and size

| Step | Items | Effort |
|---|---|---|
| 1 | A, I (settings + hygiene) | small |
| 2 | B (classic/infra + matrix) | medium |
| 3 | D, G (approvals + commands) | medium |
| 4 | F, H (inception quality + composer) | medium |
| 5 | C, E (protocol modules + construction) | large |
| 6 | Release 0.5.0: version "v2.7.0" → "v2.11.5" in AGENTS.md, README, INSTALL, scope-matrix, hooks config. Update CHANGELOG. Rebuild `dist/` with `scripts/build_release.py`. Run tests | small |

Suggested branch: `feat/upstream-2.11.5`. Run a `@code-auditor` pass before merge.
