# Summary Protocol Module

Load this module when the active stage asks questions **and** `aidlc-state.md` shows **Summary Confirmation: on**. When it is `off`, generate directly from the recorded answers: no summary question, no confirmation entry.

## Consolidated summary before generation

1. After every question is answered and contradictions are resolved, present a consolidated summary of all answers as **unordered bullets, never a numbered list**. The person confirms what they can read: the bullets sit in the question itself or right above it in the same message, never only in a file.
2. Add a **Consolidated Summary Confirmation** entry to `<slug>-questions.md` with the prompt "Does this all look correct before I generate the artifact?", the two options **Looks correct** and **Request changes** (no letter or number prefixes), and a blank `[Answer]:`.
3. Ask it as a structured question (`question-rendering.md`) and END THE TURN. Fill the tag only after the person replies, storing exactly `[Answer]: Looks correct` or `[Answer]: Request changes`. Strip any option letter, chat number, punctuation or description before writing.
4. **Request changes**: if their reply already says what to change, those words are the feedback; otherwise ask "What should change?" and stop. Append a `## Requested Changes Feedback` section with their words, update the affected answers, reset the confirmation `[Answer]:` to blank, and show the summary again. Each later cycle appends another feedback section in order.
5. Generate only after the person chooses **Looks correct**. Append `DECISION_RECORDED` and `QUESTION_ANSWERED` to the audit trail.

## Later rounds and edits

- A later round of questions in a file whose summary was already confirmed (a revision, or a step reopened after approval) adds new `## Q<n>` sections numbered on from the last one. Rewrite the one summary so it covers every answer, old and new, blank its `[Answer]:` and confirm again. Never add a second summary section.
- If the stage has an `Assumption Confirmation` section, replace its body when follow-up questions are converted; do not add a duplicate heading. A blank-delimited `---` divider before that section does not void the confirmation.
- Follow-up questions change confirmed content, so confirm the summary again before re-saving artifacts or requesting review.
