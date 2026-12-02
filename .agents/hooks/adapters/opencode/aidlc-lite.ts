// AI-DLC Lite v0.4.1 — OpenCode plugin adapter
// Thin shim forwarding OpenCode lifecycle events to .agents/hooks/aidlc_hook.py (Python 3 stdlib, zero Bun).

import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import path from "node:path";

function findHookScript(startDir: string): string | null {
  let cur = path.resolve(startDir);
  while (true) {
    const candidate = path.join(cur, ".agents", "hooks", "aidlc_hook.py");
    if (existsSync(candidate)) {
      return candidate;
    }
    const parent = path.dirname(cur);
    if (parent === cur) {
      return null;
    }
    cur = parent;
  }
}

function runAidlcHook(event: string, payload: Record<string, unknown>) {
  try {
    const startDir = String(payload.cwd || process.cwd());
    const scriptPath = findHookScript(startDir);
    if (!scriptPath) {
      // Fail open when hook script is not found so tools are never blocked.
      return { status: 0, data: {} };
    }
    const res = spawnSync(
      "python3",
      [scriptPath, "--harness", "opencode", "--event", event],
      {
        input: JSON.stringify(payload),
        encoding: "utf-8",
        timeout: 10_000,
      }
    );
    const stdout = (res.stdout || "").trim();
    const parsed = stdout ? JSON.parse(stdout) : {};
    return { status: res.status ?? 0, data: parsed };
  } catch {
    return { status: 0, data: {} };
  }
}

export const AidlcLitePlugin = async ({ directory }: { directory?: string }) => {
  let sessionStarted = false;
  const base = { cwd: directory || process.cwd() };

  return {
    "chat.message": async () => {
      if (!sessionStarted) {
        sessionStarted = true;
        runAidlcHook("session-start", { ...base, source: "startup" });
      }
    },
    "tool.execute.before": async (input: { tool?: string; args?: Record<string, unknown> }) => {
      const { status, data } = runAidlcHook("pre-tool", {
        ...base,
        tool: input?.tool || "",
        args: input?.args || {},
      });
      if (status === 2 || data?.decision === "block") {
        throw new Error(data?.reason || "Blocked by AI-DLC Lite strict hook.");
      }
    },
    "tool.execute.after": async (input: { tool?: string; args?: Record<string, unknown> }) => {
      const toolName = String(input?.tool || "").toLowerCase();
      if (toolName === "task" || toolName === "subagent") {
        runAidlcHook("subagent-stop", { ...base, agent_name: input?.args?.subagent_type || "subagent" });
        return;
      }
      runAidlcHook("post-tool", {
        ...base,
        tool: input?.tool || "",
        args: input?.args || {},
      });
    },
    "experimental.session.compacting": async () => {
      runAidlcHook("pre-compact", base);
    },
    event: async ({ event }: { event?: { type?: string } }) => {
      if (event?.type === "session.idle") {
        runAidlcHook("session-end", { ...base, reason: "session_idle" });
      }
    },
  };
};

export default AidlcLitePlugin;
