from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class SystemInfo:
    uptime_s: float
    loadavg_1m: float
    mem_total_kb: int
    mem_available_kb: int
    cpu_temp_c: float | None

    def as_dict(self) -> dict[str, Any]:
        return {
            "uptime_s": self.uptime_s,
            "loadavg_1m": self.loadavg_1m,
            "mem_total_kb": self.mem_total_kb,
            "mem_available_kb": self.mem_available_kb,
            "cpu_temp_c": self.cpu_temp_c,
        }


def system_info() -> SystemInfo:
    uptime_s = _read_uptime()
    loadavg_1m = _read_loadavg()
    mem_total, mem_available = _read_meminfo()
    cpu_temp = _read_cpu_temp()
    return SystemInfo(
        uptime_s=uptime_s,
        loadavg_1m=loadavg_1m,
        mem_total_kb=mem_total,
        mem_available_kb=mem_available,
        cpu_temp_c=cpu_temp,
    )


def _read_uptime() -> float:
    try:
        data = Path("/proc/uptime").read_text(encoding="utf-8").strip().split()
        return float(data[0])
    except (OSError, ValueError, IndexError):
        return 0.0


def _read_loadavg() -> float:
    try:
        data = Path("/proc/loadavg").read_text(encoding="utf-8").strip().split()
        return float(data[0])
    except (OSError, ValueError, IndexError):
        return 0.0


def _read_meminfo() -> tuple[int, int]:
    mem_total = 0
    mem_available = 0
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemTotal:"):
                mem_total = int(line.split()[1])
            elif line.startswith("MemAvailable:"):
                mem_available = int(line.split()[1])
    except (OSError, ValueError, IndexError):
        return 0, 0
    return mem_total, mem_available


def _read_cpu_temp() -> float | None:
    temp_path = Path("/sys/class/thermal/thermal_zone0/temp")
    if not temp_path.exists():
        return None
    try:
        raw = temp_path.read_text(encoding="utf-8").strip()
        return float(raw) / 1000.0
    except (OSError, ValueError):
        return None
