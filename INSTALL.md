# Installing AI-DLC Lite From a GitHub Release

This guide shows how to install or upgrade **AI-DLC Lite** into any greenfield or brownfield project repository using the official GitHub Release bundle — either **by asking your AI coding agent directly** or **from your terminal**.

- **Releases page**: https://github.com/Tanate2ukdaipung/aidlc-lite/releases
- **Latest release**: [`v0.7.0`](https://github.com/Tanate2ukdaipung/aidlc-lite/releases/tag/v0.7.0)
- **Requirements**: `python3` (stdlib only — zero Bun, zero `pip`, zero `npm`)

> **Safe for existing (brownfield) repositories**: `install.py` never overwrites your existing `AGENTS.md`, `CLAUDE.md`, `.gitignore`, `.agents/hooks.json` user entries, hook `mode`, or `aidlc/` layered memory and intent records. It injects/updates only delimited `aidlc-lite managed` blocks.

---

## Option 1: Install Using Your AI Coding Agent (Recommended)

Open your target project repository in **Antigravity**, **Claude Code**, **OpenAI Codex**, **Cursor**, **GitHub Copilot**, **Kiro IDE / CLI**, or **OpenCode**, and paste the prompt below (replace `<your-harness>` with your agent name from the table underneath):

````markdown
Install AI-DLC Lite v0.7.0 into this project repository from the official GitHub Release:

1. Download the release bundle and checksum file into a temporary directory `/tmp/aidlc-lite-install`:
   - `https://github.com/Tanate2ukdaipung/aidlc-lite/releases/download/v0.7.0/aidlc-lite-v0.7.0.tar.gz`
   - `https://github.com/Tanate2ukdaipung/aidlc-lite/releases/download/v0.7.0/SHA256SUMS.txt`
2. Verify the archive checksum against `SHA256SUMS.txt` (`shasum -a 256 -c` on macOS or `sha256sum -c` on Linux). Stop if verification fails.
3. Extract `aidlc-lite-v0.7.0.tar.gz` into `/tmp/aidlc-lite-install` and run a dry run first to confirm no existing project files will be overwritten:
   `python3 /tmp/aidlc-lite-install/aidlc-lite-v0.7.0/install.py . --from-archive /tmp/aidlc-lite-install/aidlc-lite-v0.7.0.tar.gz --dry-run`
4. Run the real install for my harness (`<your-harness>`) in `advisory` mode with verification:
   `python3 /tmp/aidlc-lite-install/aidlc-lite-v0.7.0/install.py . --from-archive /tmp/aidlc-lite-install/aidlc-lite-v0.7.0.tar.gz --harness <your-harness> --mode advisory --verify`
5. Remove `/tmp/aidlc-lite-install`, show `git status --short`, and summarize what was installed (do not commit or push until I review).
````

### Supported `--harness` Values

| Agent / IDE | `--harness` flag | Notes |
|---|---|---|
| **Antigravity / Gemini CLI** | `antigravity` | Enabled by default via `.agents/hooks.json` |
| **Claude Code** | `claude` | **Required for `/aidlc` slash commands.** Merges hooks into `.claude/settings.json` and links `.agents/skills` into `.claude/skills` (copies where symlinks aren't available) |
| **OpenAI Codex** | `codex` | Installs `.codex/hooks.json` |
| **Cursor** | `cursor` | Safely merges into `.cursor/hooks.json` |
| **GitHub Copilot** | `copilot` | Installs `.github/hooks/aidlc.json` |
| **Kiro IDE** | `kiro-ide` | Installs `.kiro/hooks/aidlc-lite-*.json` |
| **Kiro CLI** | `kiro-cli` | Installs `.kiro/hooks/aidlc-lite.kiro.hook` |
| **OpenCode** | `opencode` | Installs `.opencode/plugin/aidlc-lite.ts` |
| **Multiple / All** | `antigravity claude cursor` or `all` | Pass one or more space-separated names |

> **Tip**: If your agent runs inside a restricted sandbox without outbound network access, either approve the download step when prompted, or download `aidlc-lite-v0.7.0.tar.gz` manually and tell your agent: *"Install AI-DLC Lite from `~/Downloads/aidlc-lite-v0.7.0.tar.gz` into this repo using `install.py --from-archive ... --verify`."*

---

## Option 2: Manual Terminal Install From GitHub Release

Run these commands from the root of your target project repository:

### Step 1 — Download the Release Bundle & Checksums
```bash
VERSION="v0.7.0"
TMP_DIR="$(mktemp -d)"

curl -fsSL "https://github.com/Tanate2ukdaipung/aidlc-lite/releases/download/${VERSION}/aidlc-lite-${VERSION}.tar.gz" \
  -o "${TMP_DIR}/aidlc-lite-${VERSION}.tar.gz"
curl -fsSL "https://github.com/Tanate2ukdaipung/aidlc-lite/releases/download/${VERSION}/SHA256SUMS.txt" \
  -o "${TMP_DIR}/SHA256SUMS.txt"
```

### Step 2 — Verify SHA-256 Checksum
```bash
# macOS:
(cd "${TMP_DIR}" && grep "aidlc-lite-${VERSION}.tar.gz" SHA256SUMS.txt | shasum -a 256 -c -)

# Linux:
# (cd "${TMP_DIR}" && grep "aidlc-lite-${VERSION}.tar.gz" SHA256SUMS.txt | sha256sum -c -)
```

### Step 3 — Extract & Install Into Your Repository
```bash
tar -xzf "${TMP_DIR}/aidlc-lite-${VERSION}.tar.gz" -C "${TMP_DIR}"

# Optional preview (modifies nothing):
python3 "${TMP_DIR}/aidlc-lite-${VERSION}/install.py" . --dry-run

# Install & verify (add `--harness claude cursor` etc. if needed; `--mode strict` for blocking guards):
python3 "${TMP_DIR}/aidlc-lite-${VERSION}/install.py" . \
  --harness antigravity \
  --mode advisory \
  --verify

rm -rf "${TMP_DIR}"
```

### Step 4 — Verify & Start Using in Your Agent
1. Open the repository in your AI coding agent.
2. Run `/aidlc --doctor` and `/aidlc --version` to confirm rules, skills, memory, hooks, and `.gitignore` are healthy.
3. Review `git status` and commit the installed AI-DLC Lite files to your repository.
4. Start your first workflow:
   - `/aidlc --scope express <describe a small feature>`
   - `/aidlc --scope bugfix <describe the bug>`
   - `/aidlc <describe a larger project>` (auto-detects scope)

---

## Option 3: Quick One-Liner (Pinned to Release Tag)

```bash
# Run from your target project root (or replace `.` with `/path/to/your-repo`):
AIDLC_REF="v0.7.0" curl -fsSL https://raw.githubusercontent.com/Tanate2ukdaipung/aidlc-lite/v0.7.0/install.sh \
  | bash -s -- . --harness antigravity --mode advisory --verify
```

---

## Upgrading or Uninstalling

### Upgrading to a Newer Release
Re-run `install.py` from the new release archive against your repository:
```bash
python3 /path/to/aidlc-lite-vX.Y.Z/install.py /path/to/your-repo --verify
```
- Refreshes `.agents/` (rules, skills, workflows, hooks, CLI) and updates managed blocks in `AGENTS.md` / `.gitignore`.
- **Preserves** your `aidlc/spaces/*/memory/*.md`, `knowledge/`, `codekb/`, `intents/`, custom `AGENTS.md` / `.gitignore` lines, and `.agents/hooks/config.json` `mode`.

### Clean Uninstall
```bash
python3 /path/to/aidlc-lite-v0.7.0/install.py /path/to/your-repo --uninstall
```
- Removes AI-DLC Lite files under `.agents/`, deregisters hooks from all harnesses, removes the AI-DLC skill links and unedited copies in `.claude/skills` (your own skills and edited copies stay), and strips only the delimited `aidlc-lite managed` blocks from `AGENTS.md`, `CLAUDE.md`, and `.gitignore`.
- **Intentionally keeps `aidlc/`** so your team memory, knowledge, and intent history are never lost.
