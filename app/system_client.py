"""
Host system metrics — load avg, memory, CPU temps.

Reads from /host/proc and /host/sys (bind-mounted from the Unraid host).
Falls back gracefully if any path is missing.
"""
import glob
import os
from pathlib import Path


HOST_PROC = Path("/host/proc")
HOST_SYS = Path("/host/sys")

# hwmon chips we care about for CPU temp. Common Intel/AMD chip names:
CPU_HWMON_NAMES = {"coretemp", "k10temp", "k8temp", "zenpower"}


def _read(path: Path) -> str | None:
    try:
        return path.read_text().strip()
    except OSError:
        return None


def _cpu_count() -> int:
    # os.cpu_count returns container's view, not host — scan /host/proc/cpuinfo
    txt = _read(HOST_PROC / "cpuinfo")
    if not txt:
        return os.cpu_count() or 1
    return sum(1 for line in txt.splitlines() if line.startswith("processor"))


def _loadavg() -> dict:
    txt = _read(HOST_PROC / "loadavg")
    if not txt:
        return {"error": True}
    parts = txt.split()
    cores = _cpu_count()
    try:
        l1, l5, l15 = float(parts[0]), float(parts[1]), float(parts[2])
    except (IndexError, ValueError):
        return {"error": True}
    # Normalize to percent of total capacity (load >= cores = 100%)
    return {
        "load_1": l1,
        "load_5": l5,
        "load_15": l15,
        "cores": cores,
        "load_pct_1": round(min(l1 / cores, 1.5) * 100, 1),
        "error": False,
    }


def _meminfo() -> dict:
    txt = _read(HOST_PROC / "meminfo")
    if not txt:
        return {"error": True}
    kv: dict[str, int] = {}
    for line in txt.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            v = v.strip().replace(" kB", "")
            try:
                kv[k.strip()] = int(v)
            except ValueError:
                pass
    total = kv.get("MemTotal", 0)
    available = kv.get("MemAvailable", 0)
    if total == 0:
        return {"error": True}
    used = total - available
    return {
        "total_gb":  round(total / 1048576, 1),     # kB → GiB
        "used_gb":   round(used / 1048576, 1),
        "used_pct":  round(used / total * 100, 1),
        "error": False,
    }


def _cpu_temp() -> dict:
    """Find the highest CPU-package temperature across all hwmon CPU chips."""
    best_c: float | None = None
    best_label = None
    for name_path in sorted(glob.glob(str(HOST_SYS / "class/hwmon/hwmon*/name"))):
        chip_name = _read(Path(name_path))
        if chip_name not in CPU_HWMON_NAMES:
            continue
        hwmon_dir = Path(name_path).parent
        for tmp_input in sorted(glob.glob(str(hwmon_dir / "temp*_input"))):
            raw = _read(Path(tmp_input))
            if raw is None:
                continue
            try:
                millic = int(raw)
            except ValueError:
                continue
            c = millic / 1000.0
            if best_c is None or c > best_c:
                best_c = c
                label_path = Path(tmp_input.replace("_input", "_label"))
                best_label = _read(label_path) or chip_name
    if best_c is None:
        return {"error": True}
    return {"temp_c": round(best_c, 1), "label": best_label or "cpu", "error": False}


def get_system_stats() -> dict:
    """Return combined host system snapshot."""
    return {
        "load":   _loadavg(),
        "memory": _meminfo(),
        "temp":   _cpu_temp(),
    }


def compute_system_state(stats: dict) -> str:
    """Map readings to a card state."""
    mem = stats.get("memory", {})
    load = stats.get("load", {})
    temp = stats.get("temp", {})

    # Critical: temp ≥ 85, load pct ≥ 100% sustained (5-min), mem > 95%
    if not temp.get("error") and temp.get("temp_c", 0) >= 85:
        return "critical"
    if not mem.get("error") and mem.get("used_pct", 0) >= 95:
        return "critical"
    if not load.get("error"):
        cores = load.get("cores", 1)
        if load.get("load_5", 0) >= cores:
            return "critical"

    # Warning: temp ≥ 70, load pct ≥ 80%, mem > 85%
    if not temp.get("error") and temp.get("temp_c", 0) >= 70:
        return "warning"
    if not mem.get("error") and mem.get("used_pct", 0) >= 85:
        return "warning"
    if not load.get("error"):
        cores = load.get("cores", 1)
        if load.get("load_5", 0) >= cores * 0.8:
            return "warning"
    return "nominal"
