"""Small, dependency-free system snapshot for the new tab's system widget.

Everything is read from ``/proc`` and ``/etc/os-release`` on Linux and falls
back to the standard library elsewhere, so the widget keeps working even if a
file is missing.  The data is injected into the new tab page as a URL fragment
parameter (see ``BrowserWindow._default_tab_url``).
"""

from __future__ import annotations

import os
import platform
import re
import socket
import time
from pathlib import Path


def _read_text(path: str) -> str:
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _os_name() -> str:
    for line in _read_text("/etc/os-release").splitlines():
        if line.startswith("PRETTY_NAME="):
            value = line.split("=", 1)[1].strip().strip('"')
            if value:
                return value
    return f"{platform.system()} {platform.release()}"


def _cpu_model() -> str:
    for line in _read_text("/proc/cpuinfo").splitlines():
        if line.lower().startswith("model name"):
            model = line.split(":", 1)[1].strip()
            model = model.replace("(R)", "").replace("(TM)", "")
            model = re.sub(r"\s+", " ", model)
            return model
    return platform.processor() or "Unknown CPU"


def _memory_gb() -> tuple[float, float]:
    """(used_gb, total_gb) from /proc/meminfo."""
    values: dict[str, int] = {}
    for line in _read_text("/proc/meminfo").splitlines():
        if ":" not in line:
            continue
        key, rest = line.split(":", 1)
        parts = rest.strip().split()
        if parts and parts[0].isdigit():
            values[key] = int(parts[0])  # kB
    total = values.get("MemTotal", 0) / 1024 / 1024
    available = values.get("MemAvailable", values.get("MemFree", 0)) / 1024 / 1024
    used = max(0.0, total - available)
    return round(used, 1), round(total, 1)


def _uptime_seconds() -> int:
    text = _read_text("/proc/uptime").strip().split()
    if not text:
        return 0
    try:
        return int(float(text[0]))
    except ValueError:
        return 0


def _desktop_session() -> str:
    desktop = os.environ.get("XDG_CURRENT_DESKTOP") or os.environ.get("DESKTOP_SESSION") or ""
    session = os.environ.get("XDG_SESSION_TYPE") or ""
    desktop = desktop.split(":")[0].strip()
    if desktop and session:
        return f"{desktop} · {session.capitalize()}"
    return desktop or session.capitalize() or "Desktop"


def collect() -> dict:
    """Return a JSON-friendly snapshot of the machine."""
    used, total = _memory_gb()
    return {
        "os": _os_name(),
        "desktop": _desktop_session(),
        "kernel": platform.release(),
        "cpu": _cpu_model(),
        "cpu_threads": os.cpu_count() or 0,
        "memory_used": used,
        "memory_total": total,
        "uptime_seconds": _uptime_seconds(),
        "generated_at": int(time.time()),
        "arch": platform.machine() or "unknown",
        "host": socket.gethostname(),
    }
