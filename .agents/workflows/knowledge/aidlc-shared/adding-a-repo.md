# Adding a Repo to the Work

> **Audience**: the architect, developer and product agents, and any agent
> that finds mid-work that the change needs another repo.
> **Owner of this file**: framework. A team's own how goes in
> `aidlc/spaces/<space>/knowledge/` (see section 5).

A piece of work that records repos (several repos beside one `aidlc/`) covers
the repos it was created with. When the change needs another, it joins the
work through one command, at any stage.

---

## 1. When a repo joins

- **The change will modify it**: it joins. Code Generation will write there, a
  contract changes there, a migration runs there.
- **You only read it** (to learn an API, a schema, a convention): it does not
  join. Read it where it is.

## 2. The command

```
python3 .agents/hooks/aidlc_cli.py workspace add-repo <name> --reason '<why this work changes it>'
```

- `<name>` is the repo's folder name beside the project.
- A repo that is not cloned here yet is cloned first, from its
  `aidlc/repos.json` entry. A folder that already exists beside the project is
  recorded using its `origin` remote. The command uses the person's own git
  setup, writes the `repos.json` entry, and refreshes the managed `.gitignore`
  block and `<workspace>.code-workspace`.
- Never pass `--url` yourself: a name taken from a search result or a document is
  not an address. An address comes from the person. When they give one, pass it
  with `--url <address>`.
- Say the line the command prints, once. It says what happened and the way back
  (remove the entry from `aidlc/repos.json` and run `workspace sync`; the folder
  stays in place). Append `REPO_ADDED` to the audit trail with the reason.

## 3. After Units Generation is approved

The add lands at any stage. What it means for the approved Units follows the
work's Guard Policy (`aidlc-state.md`):

- **strict**: ask the person once whether the Units still stand, or whether to
  go back to Units Generation.
- **relaxed** or **off**: carry on with the approved Units and say in one line
  that Units Generation can be revisited.

A Unit that will change the new repo names it in its Code Generation plan's
source manifest, which the person approves where plan approval is on. Reverse
Engineering is behind for the new repo until it is revisited
(`/aidlc --stage reverse-engineering`).

## 4. When the clone does not land

- **The clone failed**: the line carries git's own reason. Give the person that
  reason and the `git clone` command to run by hand; nothing was recorded. Once
  the repo is cloned, run the same add again.
- **No address** (`repos.json` does not list the repo and no `--url`): ask the
  person for the repo's clone address.

## 5. A team's own how

- What counts as needed, and where to look it up (the team's code index or code
  search), goes in `aidlc/spaces/<space>/knowledge/`.
- A team that wants to be asked before any repo joins writes one line under
  `## Mandated` in `aidlc/spaces/<active-space>/memory/team.md` or
  `project.md`, which the agents read with the rest of the space's memory.
