"""
AI-DLC Lite — Zero-Dependency Host & Related-Host Resource Awareness (Python 3 stdlib only).

Inspects compute resources cleanly and fail-open:
  1. Local host (0-network, <100ms): CPU cores, 1-min load & load/core ratio,
     total/available/used RAM (macOS sysctl+vm_stat, Linux /proc/meminfo, safe fallback),
     workspace Disk usage (shutil.disk_usage), pressure level, and recommended parallel
     concurrency cap.
  2. Related / remote hosts (on-demand only, strictly read-only, non-interactive):
     - SSH targets (`--host <target>` or `resources.remote_hosts` in config.json) via
       `ssh -o BatchMode=yes -o ConnectTimeout=<sec>` running read-only CPU/RAM/Disk checks.
     - Infrastructure CLI tools (`--tool docker`, `--tool kubectl`) via read-only status commands.

Never blocks a workflow, never prompts for credentials, and always degrades cleanly.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


DEFAULT_RESOURCE_CONFIG: Dict[str, Any] = {
    "warn_ram_pct": 85.0,
    "warn_cpu_load_ratio": 1.5,
    "warn_disk_pct": 90.0,
    "max_brief_lines": 35,
    "max_decisions_rows": 60,
    "max_context_pack_chars": 12000,
    "remote_timeout_sec": 3,
    "budget_tokens": 0,
    "budget_usd": 0.0,
    "remote_hosts": [],
}

_REMOTE_PROBE_SCRIPT = (
    "echo OS=$(uname -s 2>/dev/null || echo unknown); "
    "echo CORES=$(nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo 0); "
    "echo LOAD=$(uptime 2>/dev/null || cat /proc/loadavg 2>/dev/null || echo ''); "
    "if command -v free >/dev/null 2>&1; then "
    "  free -m 2>/dev/null | awk '/^Mem:/{print \"MEM_MB=\"$2\",\"($7!=\"\"?$7:$4)}'; "
    "elif [ -r /proc/meminfo ]; then "
    "  awk '/^MemTotal:/{t=$2}/^MemAvailable:/{a=$2}END{if(t>0) printf \"MEM_MB=%d,%d\\n\",t/1024,a/1024}' /proc/meminfo; "
    "elif command -v sysctl >/dev/null 2>&1 && command -v vm_stat >/dev/null 2>&1; then "
    "  echo MEM_BYTES=$(sysctl -n hw.memsize 2>/dev/null || echo 0); "
    "  vm_stat 2>/dev/null | head -n 12 | tr '\\n' ';'; echo ''; "
    "fi; "
    "df -Pk . 2>/dev/null | tail -n 1 | awk '{print \"DISK_KB=\"$2\",\"$4\",\"$5}'"
)


def load_resource_config(root: Path) -> Dict[str, Any]:
    """Load merged `resources` thresholds from `.agents/hooks/config.json` (fail-open)."""
    merged = dict(DEFAULT_RESOURCE_CONFIG)
    cfg_path = root / ".agents" / "hooks" / "config.json"
    if cfg_path.is_file():
        try:
            raw = json.loads(cfg_path.read_text(encoding="utf-8"))
            res = raw.get("resources") if isinstance(raw, dict) else None
            if isinstance(res, dict):
                for key, default_val in DEFAULT_RESOURCE_CONFIG.items():
                    if key not in res:
                        continue
                    val = res[key]
                    if isinstance(default_val, list):
                        if isinstance(val, list):
                            merged[key] = [str(x).strip() for x in val if str(x).strip()]
                    elif isinstance(default_val, float):
                        try:
                            merged[key] = float(val)
                        except (TypeError, ValueError):
                            pass
                    elif isinstance(default_val, int):
                        try:
                            merged[key] = int(val)
                        except (TypeError, ValueError):
                            pass
        except Exception:
            pass
    return merged


def parse_proc_meminfo(text: str) -> Tuple[Optional[int], Optional[int]]:
    """Parse Linux `/proc/meminfo` -> `(total_mb, available_mb)`."""
    kv: Dict[str, int] = {}
    for line in text.splitlines():
        m = re.match(r"^([A-Za-z0-9_()]+):\s+(\d+)\s+kB", line.strip())
        if m:
            kv[m.group(1)] = int(m.group(2))
    total_kb = kv.get("MemTotal")
    if not total_kb or total_kb <= 0:
        return None, None
    avail_kb = kv.get("MemAvailable")
    if avail_kb is None:
        avail_kb = kv.get("MemFree", 0) + kv.get("Buffers", 0) + kv.get("Cached", 0)
    avail_kb = max(0, min(total_kb, avail_kb))
    return total_kb // 1024, avail_kb // 1024


def parse_macos_vm_stat(vm_stat_text: str, total_bytes: int) -> Tuple[Optional[int], Optional[int]]:
    """Parse macOS `vm_stat` output + `hw.memsize` -> `(total_mb, available_mb)`."""
    if total_bytes <= 0:
        return None, None
    page_size = 4096
    m_ps = re.search(r"page size of (\d+) bytes", vm_stat_text)
    if m_ps:
        page_size = int(m_ps.group(1))

    pages: Dict[str, int] = {}
    for line in vm_stat_text.splitlines():
        m = re.match(r"^\s*([^:]+):\s+(\d+)\.?", line)
        if m:
            pages[m.group(1).strip().lower()] = int(m.group(2))

    avail_pages = (
        pages.get("pages free", 0)
        + pages.get("pages inactive", 0)
        + pages.get("pages speculative", 0)
        + pages.get("pages purgeable", 0)
    )
    total_mb = total_bytes // (1024 * 1024)
    avail_mb = (avail_pages * page_size) // (1024 * 1024)
    avail_mb = max(0, min(total_mb, avail_mb))
    return total_mb, avail_mb


def _read_local_memory_mb() -> Tuple[Optional[int], Optional[int]]:
    try:
        meminfo = Path("/proc/meminfo")
        if meminfo.is_file():
            return parse_proc_meminfo(meminfo.read_text(encoding="utf-8", errors="ignore"))

        if sys.platform == "darwin":
            p_tot = subprocess.run(
                ["sysctl", "-n", "hw.memsize"],
                capture_output=True,
                text=True,
                timeout=1.5,
                stdin=subprocess.DEVNULL,
            )
            p_vm = subprocess.run(
                ["vm_stat"],
                capture_output=True,
                text=True,
                timeout=1.5,
                stdin=subprocess.DEVNULL,
            )
            if p_tot.returncode == 0 and p_vm.returncode == 0:
                total_bytes = int(p_tot.stdout.strip())
                return parse_macos_vm_stat(p_vm.stdout, total_bytes)
    except Exception:
        pass
    return None, None


def _read_local_load_1m() -> Optional[float]:
    try:
        if hasattr(os, "getloadavg"):
            return round(float(os.getloadavg()[0]), 2)
    except (OSError, AttributeError):
        pass
    try:
        loadavg = Path("/proc/loadavg")
        if loadavg.is_file():
            parts = loadavg.read_text(encoding="utf-8", errors="ignore").split()
            if parts:
                return round(float(parts[0]), 2)
    except Exception:
        pass
    return None


def _read_local_disk_gb(root: Path) -> Tuple[Optional[float], Optional[float], Optional[float]]:
    try:
        target = root if root.exists() else Path.cwd()
        du = shutil.disk_usage(target)
        if du.total <= 0:
            return None, None, None
        total_gb = round(du.total / (1024 ** 3), 1)
        free_gb = round(du.free / (1024 ** 3), 1)
        used_pct = round(((du.total - du.free) / du.total) * 100.0, 1)
        return total_gb, free_gb, used_pct
    except Exception:
        return None, None, None


def classify_pressure(
    *,
    cpu_cores: Optional[int],
    load_1m: Optional[float],
    ram_total_mb: Optional[int],
    ram_available_mb: Optional[int],
    disk_used_pct: Optional[float],
    cfg: Dict[str, Any],
) -> Dict[str, Any]:
    """Compute load ratio, RAM used %, pressure level, badges, advisories, and safe concurrency."""
    warn_ram = float(cfg.get("warn_ram_pct", 85.0))
    warn_cpu = float(cfg.get("warn_cpu_load_ratio", 1.5))
    warn_disk = float(cfg.get("warn_disk_pct", 90.0))

    load_ratio: Optional[float] = None
    if load_1m is not None and cpu_cores and cpu_cores > 0:
        load_ratio = round(load_1m / cpu_cores, 2)

    ram_used_pct: Optional[float] = None
    if ram_total_mb and ram_total_mb > 0 and ram_available_mb is not None:
        ram_used_pct = round(((ram_total_mb - ram_available_mb) / ram_total_mb) * 100.0, 1)

    badges: List[str] = []
    advisories: List[str] = []
    high_hits = 0

    if load_ratio is not None and load_ratio >= warn_cpu:
        badges.append("CPU!")
        advisories.append(
            f"CPU load elevated ({load_1m:.2f} across {cpu_cores} cores, ratio {load_ratio:.2f} >= {warn_cpu:.2f})"
        )
        if load_ratio >= warn_cpu * 1.5:
            high_hits += 1

    if ram_used_pct is not None and ram_used_pct >= warn_ram:
        badges.append("RAM!")
        advisories.append(
            f"RAM usage elevated ({ram_used_pct:.1f}% used, {ram_available_mb} MB available >= {warn_ram:.0f}% threshold)"
        )
        if ram_used_pct >= min(95.0, warn_ram + 7.0):
            high_hits += 1

    if disk_used_pct is not None and disk_used_pct >= warn_disk:
        badges.append("DISK!")
        advisories.append(
            f"Disk usage elevated ({disk_used_pct:.1f}% used >= {warn_disk:.0f}% threshold)"
        )
        if disk_used_pct >= min(96.0, warn_disk + 5.0):
            high_hits += 1

    if high_hits > 0 or len(badges) >= 2:
        pressure = "high"
    elif len(badges) == 1:
        pressure = "elevated"
    else:
        pressure = "ok"

    cores = cpu_cores if (cpu_cores and cpu_cores > 0) else 2
    rec = min(4, max(1, cores // 2))
    if ram_available_mb is not None:
        if ram_available_mb < 2048:
            rec = 1
        elif ram_available_mb < 4096:
            rec = min(rec, 2)
    if pressure == "high" or (load_ratio is not None and load_ratio >= warn_cpu):
        rec = 1
    elif pressure == "elevated":
        rec = min(rec, 2)

    return {
        "load_ratio": load_ratio,
        "ram_used_pct": ram_used_pct,
        "pressure": pressure,
        "badges": badges,
        "advisories": advisories,
        "recommended_concurrency": max(1, rec),
    }


def probe_local_resources(root: Path, cfg: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Probe the local host's CPU, RAM, and workspace Disk (0-network, fail-open)."""
    conf = cfg if cfg is not None else load_resource_config(root)
    cpu_cores = os.cpu_count() or 1
    load_1m = _read_local_load_1m()
    ram_total_mb, ram_available_mb = _read_local_memory_mb()
    disk_total_gb, disk_free_gb, disk_used_pct = _read_local_disk_gb(root)

    derived = classify_pressure(
        cpu_cores=cpu_cores,
        load_1m=load_1m,
        ram_total_mb=ram_total_mb,
        ram_available_mb=ram_available_mb,
        disk_used_pct=disk_used_pct,
        cfg=conf,
    )
    return {
        "target": "local",
        "kind": "local",
        "status": "ok",
        "platform": sys.platform,
        "cpu_cores": cpu_cores,
        "load_1m": load_1m,
        "load_ratio": derived["load_ratio"],
        "ram_total_mb": ram_total_mb,
        "ram_available_mb": ram_available_mb,
        "ram_used_pct": derived["ram_used_pct"],
        "disk_total_gb": disk_total_gb,
        "disk_free_gb": disk_free_gb,
        "disk_used_pct": disk_used_pct,
        "pressure": derived["pressure"],
        "badges": derived["badges"],
        "advisories": derived["advisories"],
        "recommended_concurrency": derived["recommended_concurrency"],
    }


def parse_remote_probe_output(
    target: str,
    stdout: str,
    cfg: Dict[str, Any],
) -> Dict[str, Any]:
    """Parse key=value stdout from `_REMOTE_PROBE_SCRIPT` into a normalized host snapshot."""
    os_name = "unknown"
    cpu_cores: Optional[int] = None
    load_1m: Optional[float] = None
    ram_total_mb: Optional[int] = None
    ram_available_mb: Optional[int] = None
    disk_total_gb: Optional[float] = None
    disk_free_gb: Optional[float] = None
    disk_used_pct: Optional[float] = None
    mem_bytes: Optional[int] = None
    vm_stat_inline = ""

    for raw_line in stdout.splitlines():
        line = raw_line.strip()
        if line.startswith("OS="):
            os_name = line.split("=", 1)[1].strip() or "unknown"
        elif line.startswith("CORES="):
            try:
                c = int(line.split("=", 1)[1].strip())
                if c > 0:
                    cpu_cores = c
            except ValueError:
                pass
        elif line.startswith("LOAD="):
            rest = line.split("=", 1)[1].strip()
            m_up = re.search(r"load averages?:\s*([0-9]+(?:\.[0-9]+)?)", rest)
            if m_up:
                load_1m = round(float(m_up.group(1)), 2)
            else:
                m_la = re.match(r"^([0-9]+(?:\.[0-9]+)?)\s+", rest)
                if m_la:
                    load_1m = round(float(m_la.group(1)), 2)
        elif line.startswith("MEM_MB="):
            parts = line.split("=", 1)[1].split(",")
            if len(parts) >= 2:
                try:
                    t = int(parts[0].strip())
                    a = int(parts[1].strip())
                    if t > 0:
                        ram_total_mb = t
                        ram_available_mb = max(0, min(t, a))
                except ValueError:
                    pass
        elif line.startswith("MEM_BYTES="):
            try:
                mem_bytes = int(line.split("=", 1)[1].strip())
            except ValueError:
                pass
        elif "page size of" in line and ";" in line:
            vm_stat_inline = line.replace(";", "\n")
        elif line.startswith("DISK_KB="):
            parts = line.split("=", 1)[1].split(",")
            if len(parts) >= 3:
                try:
                    t_kb = int(parts[0].strip())
                    a_kb = int(parts[1].strip())
                    pct_s = parts[2].strip().rstrip("%")
                    if t_kb > 0:
                        disk_total_gb = round(t_kb / (1024 * 1024), 1)
                        disk_free_gb = round(a_kb / (1024 * 1024), 1)
                        disk_used_pct = float(pct_s) if pct_s.replace(".", "", 1).isdigit() else round(((t_kb - a_kb) / t_kb) * 100.0, 1)
                except ValueError:
                    pass

    if ram_total_mb is None and mem_bytes and vm_stat_inline:
        ram_total_mb, ram_available_mb = parse_macos_vm_stat(vm_stat_inline, mem_bytes)

    derived = classify_pressure(
        cpu_cores=cpu_cores,
        load_1m=load_1m,
        ram_total_mb=ram_total_mb,
        ram_available_mb=ram_available_mb,
        disk_used_pct=disk_used_pct,
        cfg=cfg,
    )
    return {
        "target": target,
        "kind": "ssh",
        "status": "ok",
        "platform": os_name,
        "cpu_cores": cpu_cores,
        "load_1m": load_1m,
        "load_ratio": derived["load_ratio"],
        "ram_total_mb": ram_total_mb,
        "ram_available_mb": ram_available_mb,
        "ram_used_pct": derived["ram_used_pct"],
        "disk_total_gb": disk_total_gb,
        "disk_free_gb": disk_free_gb,
        "disk_used_pct": disk_used_pct,
        "pressure": derived["pressure"],
        "badges": derived["badges"],
        "advisories": derived["advisories"],
        "recommended_concurrency": derived["recommended_concurrency"],
    }


def _unavailable_entry(target: str, kind: str, reason: str) -> Dict[str, Any]:
    return {
        "target": target,
        "kind": kind,
        "status": "unavailable",
        "pressure": "unknown",
        "badges": [],
        "advisories": [f"{target}: unavailable ({reason})"],
        "recommended_concurrency": 1,
    }


def probe_ssh_host(
    target: str,
    *,
    timeout: int = 3,
    cfg: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Run a strictly read-only, non-interactive SSH resource probe (fail-open)."""
    conf = cfg if cfg is not None else dict(DEFAULT_RESOURCE_CONFIG)
    clean_target = target.strip()
    if not clean_target or clean_target.startswith("-"):
        return _unavailable_entry(target or "(empty)", "ssh", "invalid SSH target")

    ssh_bin = shutil.which("ssh")
    if not ssh_bin:
        return _unavailable_entry(clean_target, "ssh", "`ssh` binary not found")

    t = max(1, int(timeout))
    cmd = [
        ssh_bin,
        "-o",
        "BatchMode=yes",
        "-o",
        f"ConnectTimeout={t}",
        clean_target,
        _REMOTE_PROBE_SCRIPT,
    ]
    try:
        res = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=t + 2,
            stdin=subprocess.DEVNULL,
        )
        if res.returncode != 0:
            err = (res.stderr or res.stdout or f"exit {res.returncode}").strip().splitlines()[0][:120]
            return _unavailable_entry(clean_target, "ssh", err)
        return parse_remote_probe_output(clean_target, res.stdout, conf)
    except subprocess.TimeoutExpired:
        return _unavailable_entry(clean_target, "ssh", f"timed out after {t}s")
    except Exception as exc:
        return _unavailable_entry(clean_target, "ssh", str(exc)[:120])


def probe_tool_resources(
    tool: str,
    *,
    timeout: int = 3,
    cfg: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Run a strictly read-only resource check for `docker` or `kubectl` (fail-open)."""
    conf = cfg if cfg is not None else dict(DEFAULT_RESOURCE_CONFIG)
    tool_l = tool.strip().lower()
    t = max(1, int(timeout))

    if tool_l == "docker":
        docker_bin = shutil.which("docker")
        if not docker_bin:
            return _unavailable_entry("docker", "docker", "`docker` binary not found")
        try:
            info = subprocess.run(
                [docker_bin, "info", "--format", "{{.NCPU}} {{.MemTotal}} {{.ContainersRunning}}"],
                capture_output=True,
                text=True,
                timeout=t + 1,
                stdin=subprocess.DEVNULL,
            )
            if info.returncode != 0:
                err = (info.stderr or f"exit {info.returncode}").strip().splitlines()[0][:120]
                return _unavailable_entry("docker", "docker", err)
            parts = info.stdout.strip().split()
            ncpu = int(parts[0]) if len(parts) >= 1 and parts[0].isdigit() else None
            mem_mb = (int(parts[1]) // (1024 * 1024)) if len(parts) >= 2 and parts[1].isdigit() else None
            running = int(parts[2]) if len(parts) >= 3 and parts[2].isdigit() else 0

            disk_lines: List[str] = []
            df_res = subprocess.run(
                [docker_bin, "system", "df", "--format", "{{.Type}}: {{.Size}} (reclaimable {{.Reclaimable}})"],
                capture_output=True,
                text=True,
                timeout=t + 1,
                stdin=subprocess.DEVNULL,
            )
            if df_res.returncode == 0:
                disk_lines = [ln.strip() for ln in df_res.stdout.splitlines() if ln.strip()][:4]

            return {
                "target": "docker",
                "kind": "docker",
                "status": "ok",
                "cpu_cores": ncpu,
                "ram_total_mb": mem_mb,
                "containers_running": running,
                "disk_summary": disk_lines,
                "pressure": "ok",
                "badges": [],
                "advisories": [],
                "recommended_concurrency": min(4, max(1, (ncpu or 2) // 2)),
            }
        except subprocess.TimeoutExpired:
            return _unavailable_entry("docker", "docker", f"timed out after {t}s")
        except Exception as exc:
            return _unavailable_entry("docker", "docker", str(exc)[:120])

    if tool_l == "kubectl":
        k_bin = shutil.which("kubectl")
        if not k_bin:
            return _unavailable_entry("kubectl", "kubectl", "`kubectl` binary not found")
        try:
            res = subprocess.run(
                [k_bin, "top", "nodes", "--no-headers"],
                capture_output=True,
                text=True,
                timeout=t + 2,
                stdin=subprocess.DEVNULL,
            )
            if res.returncode != 0:
                err = (res.stderr or f"exit {res.returncode}").strip().splitlines()[0][:120]
                return _unavailable_entry("kubectl", "kubectl", err)
            warn_ram = float(conf.get("warn_ram_pct", 85.0))
            nodes: List[Dict[str, Any]] = []
            badges: List[str] = []
            advisories: List[str] = []
            for raw_ln in res.stdout.splitlines():
                cols = raw_ln.split()
                if len(cols) < 5:
                    continue
                node_name, cpu_raw, cpu_pct_s, mem_raw, mem_pct_s = cols[:5]
                cpu_pct = int(cpu_pct_s.rstrip("%")) if cpu_pct_s.rstrip("%").isdigit() else None
                mem_pct = int(mem_pct_s.rstrip("%")) if mem_pct_s.rstrip("%").isdigit() else None
                nodes.append(
                    {
                        "name": node_name,
                        "cpu": cpu_raw,
                        "cpu_pct": cpu_pct,
                        "memory": mem_raw,
                        "memory_pct": mem_pct,
                    }
                )
                if cpu_pct is not None and cpu_pct >= 85:
                    if "CPU!" not in badges:
                        badges.append("CPU!")
                    advisories.append(f"k8s node `{node_name}` CPU at {cpu_pct}%")
                if mem_pct is not None and mem_pct >= warn_ram:
                    if "RAM!" not in badges:
                        badges.append("RAM!")
                    advisories.append(f"k8s node `{node_name}` RAM at {mem_pct}%")
            pressure = "high" if len(badges) >= 2 else ("elevated" if badges else "ok")
            return {
                "target": "kubectl",
                "kind": "kubectl",
                "status": "ok",
                "nodes": nodes,
                "pressure": pressure,
                "badges": badges,
                "advisories": advisories,
                "recommended_concurrency": 1 if pressure != "ok" else 2,
            }
        except subprocess.TimeoutExpired:
            return _unavailable_entry("kubectl", "kubectl", f"timed out after {t}s")
        except Exception as exc:
            return _unavailable_entry("kubectl", "kubectl", str(exc)[:120])

    return _unavailable_entry(tool or "(empty)", "tool", f"unsupported tool `{tool}` (expected docker or kubectl)")


def collect_resources(
    root: Path,
    *,
    hosts: Optional[List[str]] = None,
    include_config_hosts: bool = False,
    tools: Optional[List[str]] = None,
    timeout: Optional[int] = None,
) -> Dict[str, Any]:
    """Collect local host snapshot plus any explicitly requested remote host / tool snapshots."""
    cfg = load_resource_config(root)
    t = int(timeout) if timeout is not None else int(cfg.get("remote_timeout_sec", 3))
    local = probe_local_resources(root, cfg=cfg)

    targets: List[str] = []
    if include_config_hosts:
        for h in cfg.get("remote_hosts", []):
            if h not in targets:
                targets.append(h)
    for h in hosts or []:
        hs = h.strip()
        if hs and hs not in targets:
            targets.append(hs)

    remotes = [probe_ssh_host(h, timeout=t, cfg=cfg) for h in targets]
    tool_reports = [probe_tool_resources(tl, timeout=t, cfg=cfg) for tl in (tools or []) if tl.strip()]

    all_advisories = list(local.get("advisories", []))
    for item in remotes + tool_reports:
        all_advisories.extend(item.get("advisories", []))

    return {
        "local": local,
        "remotes": remotes,
        "tools": tool_reports,
        "thresholds": {
            "warn_ram_pct": cfg["warn_ram_pct"],
            "warn_cpu_load_ratio": cfg["warn_cpu_load_ratio"],
            "warn_disk_pct": cfg["warn_disk_pct"],
            "remote_timeout_sec": t,
        },
        "advisories": all_advisories,
    }


def _fmt_mb(mb: Optional[int]) -> str:
    if mb is None:
        return "?"
    if mb >= 1024:
        return f"{mb / 1024.0:.1f} GB"
    return f"{mb} MB"


def format_compact_host_line(local: Dict[str, Any]) -> str:
    """One-line local host summary suitable for `context-pack`."""
    cores = local.get("cpu_cores") or "?"
    load_s = f"{local['load_1m']:.2f}" if local.get("load_1m") is not None else "?"
    ram_s = (
        f"{_fmt_mb(local.get('ram_available_mb'))}/{_fmt_mb(local.get('ram_total_mb'))} free ({local['ram_used_pct']:.0f}% used)"
        if local.get("ram_total_mb") is not None and local.get("ram_used_pct") is not None
        else "unknown"
    )
    disk_s = (
        f"{local['disk_free_gb']:.1f}/{local['disk_total_gb']:.1f} GB free ({local['disk_used_pct']:.0f}% used)"
        if local.get("disk_total_gb") is not None and local.get("disk_used_pct") is not None
        else "unknown"
    )
    line = (
        f"Local host: {cores} CPU (load {load_s}) | RAM {ram_s} | Disk {disk_s} | "
        f"max parallel: {local.get('recommended_concurrency', 1)} | status: {local.get('pressure', 'ok')}"
    )
    advisories = local.get("advisories") or []
    if advisories:
        line += "\nAdvisory: " + "; ".join(advisories)
    return line


def statusline_pressure_badges(local: Dict[str, Any]) -> str:
    """Return compact badge string (e.g. `RAM! DISK!`) only when pressure is elevated/high."""
    badges = local.get("badges") or []
    return " ".join(badges)


def format_resources_report(report: Dict[str, Any]) -> str:
    """Render human-readable Markdown summary for `aidlc_cli.py resources`."""
    local = report["local"]
    lines = ["## AI-DLC Lite Host & Related-Host Resources", ""]
    lines.append(f"- {format_compact_host_line(local)}")

    for rem in report.get("remotes", []):
        if rem.get("status") != "ok":
            lines.append(f"- SSH `{rem['target']}`: unavailable ({'; '.join(rem.get('advisories', []))})")
            continue
        cores = rem.get("cpu_cores") or "?"
        load_s = f"{rem['load_1m']:.2f}" if rem.get("load_1m") is not None else "?"
        ram_s = (
            f"{_fmt_mb(rem.get('ram_available_mb'))}/{_fmt_mb(rem.get('ram_total_mb'))} free ({rem['ram_used_pct']:.0f}% used)"
            if rem.get("ram_total_mb") is not None and rem.get("ram_used_pct") is not None
            else "unknown"
        )
        disk_s = (
            f"{rem['disk_free_gb']:.1f}/{rem['disk_total_gb']:.1f} GB free ({rem['disk_used_pct']:.0f}% used)"
            if rem.get("disk_total_gb") is not None and rem.get("disk_used_pct") is not None
            else "unknown"
        )
        lines.append(
            f"- SSH `{rem['target']}` ({rem.get('platform', '?')}): {cores} CPU (load {load_s}) | "
            f"RAM {ram_s} | Disk {disk_s} | max parallel: {rem.get('recommended_concurrency', 1)} | status: {rem.get('pressure', 'ok')}"
        )

    for tr in report.get("tools", []):
        if tr.get("status") != "ok":
            lines.append(f"- Tool `{tr['target']}`: unavailable ({'; '.join(tr.get('advisories', []))})")
        elif tr["kind"] == "docker":
            lines.append(
                f"- Tool `docker`: {tr.get('cpu_cores') or '?'} CPU | RAM {_fmt_mb(tr.get('ram_total_mb'))} | "
                f"running containers: {tr.get('containers_running', 0)}"
            )
            for ds in tr.get("disk_summary", []):
                lines.append(f"  - {ds}")
        elif tr["kind"] == "kubectl":
            lines.append(
                f"- Tool `kubectl`: {len(tr.get('nodes', []))} node(s) | status: {tr.get('pressure', 'ok')}"
            )
            for n in tr.get("nodes", [])[:10]:
                lines.append(
                    f"  - `{n['name']}`: CPU {n['cpu']} ({n.get('cpu_pct', '?')}%) | RAM {n['memory']} ({n.get('memory_pct', '?')}%)"
                )

    if report.get("advisories"):
        lines.extend(["", "### Advisories"])
        for adv in report["advisories"]:
            lines.append(f"- {adv}")

    return "\n".join(lines)
