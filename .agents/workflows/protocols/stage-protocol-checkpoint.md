# Checkpoint Protocol Module

Load this module at a Unit checkpoint or the walking-skeleton checkpoint in Construction (and at a batch checkpoint when Units are built side by side).

## Construction Verification Command

The checkpoint runs one recorded, person-approved command, reused at every Unit and batch checkpoint. It is stored as `Construction Verification Command` in `aidlc-state.md` after the person approves it.

- **When none is recorded**, propose a real project check found in the workspace scan (`pytest`, `npm test`, `make check`, …). It must exercise the skeleton's integrated slice end to end, check completed Units' results, and run every test level the Testing Contract requires plus the coverage check.
- **Say what it will not run.** If a required level cannot run here (no container runtime, no running service), name the tests and why in the approval option, for example "Runs typecheck and unit tests. Does not run the integration tests: they need Docker, which is not installed." Never choose a narrower command to avoid a missing runtime without saying so, and never answer a gap with "CI runs them" when this plan skips CI Pipeline or the repo has no CI.
- The command is one nonblank line of at most 1024 characters with no control characters. Put multi-line checks in a script and record its invocation. Write it to `<record>/verification-command.txt` with the file tool, never through shell interpolation, and show the **complete** command in the question. Never auto-approve a command.
- **Request Changes** → propose another. Changing the command later needs the same fresh approval; Units already approved keep their approval.

## Verify, then ask

1. Run the recorded command. Record the result in `<record>/construction/[<unit>/]checkpoint-proof.md`: the full command, exit code, timestamp and the key output. A placeholder command, a claimed demonstration or a previous pass is not verification. A failed check halts.
2. If the Unit's reviewed code or documents changed after its review: under Guard Policy `strict` run one re-check review first; under `relaxed` or `off` accept the change, say it in one line, and keep the Unit's approval.
3. When a Unit's review did not finish, repair it first. If the person says to approve the Unit as it is, that is their approval, recorded in their words, unless the team locked `strict`.
4. Take the learnings step (`stage-protocol-learnings.md`) for the Unit's stages only if Learnings is `on`, and only about a correction the person made. Then ask as a separate question: "Verified with `<full command>` (exit 0). Approve this completed <unit>?" with **Approve** and **Request Changes**.
5. **Approve** records the Unit approved. Add any review findings the person asked to have fixed, make the fix, and say in one line what changed. **Request Changes** records their words and reopens the step they name for that Unit only; ask what should change first when they only picked the option.
6. "Approve it as it is" over a check that did **not** pass (every test green under a coverage threshold, say) approves in one step, recorded with their words and the failed run, and you say "Approved. <unit>'s check did not pass."

A skeleton checkpoint always needs a real human approval. An ordinary Unit needs one unless an explicit autonomy grant lets the verified Unit be approved automatically. Never use a checkpoint approval as approval of the whole Unit set.
