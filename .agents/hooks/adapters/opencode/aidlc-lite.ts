// AI-DLC Lite v0.4.1 — OpenCode plugin adapter
// Thin shim forwarding OpenCode lifecycle events to .agents/hooks/aidlc_hook.py (Python 3 stdlib, zero Bun).

import { spawnSync } from "node:child_process";
import { existsSync, realpathSync } from "node:fs";
import os from "node:os";
import path from "node:path";

function safeRealpath(p: string): string {
  try {
    return realpathSync(p);
  } catch {
    return path.resolve(p);
  }
}

function stopBoundaries(): Set<string> {
  const raw = [
    os.tmpdir(),
    os.homedir(),
    "/tmp",
    "/var/tmp",
    "/private/tmp",
  ].filter(Boolean);
  const out = new Set<string>();
  for (const p of raw) {
    out.add(path.resolve(p));
    out.add(safeRealpath(p));
  }
  return out;
}

function findHookScript(startDir: string): string | null {
  const stops = stopBoundaries();
  let cur = safeRealpath(startDir);
  while (true) {
    if (stops.has(cur)) {
      return null;
    }
    const candidate = path.join(cur, ".agents", "hooks", "aidlc_hook.py");
    if (existsSync(candidate)) {
      return candidate;
    }
    const parent = path.dirname(cur);
    if (parent === cur || stops.has(parent)) {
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
    const input = JSON.stringify(payload);
    for (const py of ["python3", "python"]) {
      const res = spawnSync(
        py,
        [scriptPath, "--harness", "opencode", "--event", event],
        {
          input,
          encoding: "utf-8",
          timeout: 10_000,
        }
      );
      if (res.error || res.status === 9009 || res.status === 127 || res.status === 126) {
        continue;
      }
      const stdout = (res.stdout || "").trim();
      let parsed: Record<string, unknown> = {};
      if (stdout) {
        try {
          parsed = JSON.parse(stdout);
        } catch {
          // Never swallow a strict exit code 2 due to stray warnings on stdout.
          parsed = {};
        }
      }
      const status = res.status === 2 ? 2 : 0;
      return { status, data: parsed };
    }
    return { status: 0, data: {} };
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
        throw new Error(String(data?.reason || "Blocked by AI-DLC Lite strict hook."));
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
