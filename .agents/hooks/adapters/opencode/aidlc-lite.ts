// AI-DLC Lite v0.2.0 — OpenCode plugin adapter
// Thin shim forwarding OpenCode lifecycle events to .agents/hooks/aidlc_hook.py (Python 3 stdlib, zero Bun).

import { spawnSync } from "node:child_process";

function runAidlcHook(event: string, payload: Record<string, unknown>) {
  try {
    const res = spawnSync(
      "python3",
      [".agents/hooks/aidlc_hook.py", "--harness", "opencode", "--event", event],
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
