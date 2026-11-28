# Question Rendering — Universal Cross-Harness Annex

This annex defines how **AI-DLC Lite** renders structured questions specified as fenced ` ```question ` blocks in protocols and stage files across **any** agent harness.

## Never Echo the Raw Spec (Non-Negotiable)

A ` ```question ` fenced block is **input specification, never chat output**. Never paste or echo the raw fence or its YAML keys (`prompt:`, `header:`, `multiSelect:`, `options:`, `label:`, `description:`) into the chat transcript.

This applies at every structured-question site:
- Approval gates (every stage completion)
- Questions interaction-mode selection (`Guide me` / `I'll edit the file` / `Chat`)
- Scope confirmation on freeform requests
- Consolidated-summary confirmation before artifact generation
- Ladder prompt (autonomy mode after the walking skeleton)
- Halt-and-ask on Bolt failure (`Retry` / `Skip` / `Abort`)
- Learnings persistence prompt (`keep` / `promote to project` / `promote to team`)

## Rendering Mechanism (Harness-Adaptive)

1. **If your harness provides a native interactive multiple-choice question tool** (such as `ask_question` or `AskUserQuestion`):
   - Call it with the `prompt`, `multiSelect`, and `options` directly (most native tools automatically include an "Other" free-text input).
2. **Otherwise (chat-only harnesses such as Kiro IDE, Codex CLI, OpenCode, or standard chat panels)**:
   - Render the question as **clean numbered prose** with a final numbered **Other** escape option:

```
**Approval** — [Stage Name] complete. How would you like to proceed?

1. **Approve** — Continue to [next stage]
2. **Request Changes** — Provide revision feedback
3. **Other** — describe what you want instead

Reply with a number (or just tell me).
```

## Canonical Interaction-Mode Rendering

When asking how the user wants to answer a `*-questions.md` file:

```
**Questions** — I've created [N] questions at `[file path]`. How would you like to answer them?

1. **Guide me** — Walk through each question interactively here
2. **I'll edit the file** — Fill in the `[Answer]:` tags in the file directly
3. **Chat** — Discuss freely — I'll extract decisions from our conversation
4. **Other** — describe what you want instead

Reply with a number (or just tell me).
```

## Pre-Send Checklist (Numbered Prose Mode)

Before sending any numbered-prose question, verify:
1. Every option from the spec appears on its own numbered line with `**Label** — description`.
2. The final numbered line is always exactly one **Other** choice (if the source file already has `X. Other (please specify)`, remap it to the final number rather than duplicating it).
3. No raw ` ```question ` fence or YAML keys appear in the reply.
4. End the turn immediately after presenting the question and wait for the user's answer.
