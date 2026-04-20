import os
import re

EMHTTP_PATH = os.getenv("EMHTTP_PATH", "/emhttp")

_SECTION_RE = re.compile(r'^\["(.+)"\]$')


def _parse_ini(path: str) -> dict:
    """
    Parse Unraid-style ini files.
    Handles both flat key=value (var.ini) and ["section"] headers (disks.ini).
    Returns {"_flat": {...}} for flat files, {"section_name": {...}, ...} for sectioned.
    """
    result = {}
    current = "_flat"
    result[current] = {}

    with open(path) as f:
        for line in f:
            line = line.strip()
            m = _SECTION_RE.match(line)
            if m:
                current = m.group(1)
                result[current] = {}
            elif "=" in line:
                key, _, value = line.partition("=")
                result[current][key] = value.strip('"')

    return result


def _parse_disk_temp(raw):
    """Return int temp or None for standby/missing."""
    try:
        return int(raw)
    except (ValueError, TypeError):
        return None


def _parse_size_kb(raw):
    """Parse KB string to GB float, or None."""
    try:
        return round(int(raw) / (1024 * 1024), 1)
    except (ValueError, TypeError):
        return None


def _calc_pct(used_raw, total_raw):
    """Calculate used percentage from KB strings."""
    try:
        used = int(used_raw)
        total = int(total_raw)
        return round(used / total * 100, 1) if total else None
    except (ValueError, TypeError):
        return None


def get_unraid_stats() -> dict:
    """
    Parse /emhttp/var.ini and /emhttp/disks.ini.

    Returns:
        {
            "array_state": str,
            "num_disks": int,
            "resync_active": bool,
            "resync_pct": float | None,
            "parity_disks": [...],
            "data_disks": [...],
            "cache_disks": [...],
            "error": False,
        }
        Each disk: {"name": str, "temp": int|None, "status": str}
        On failure: {"error": True}
    """
    var_path = os.path.join(EMHTTP_PATH, "var.ini")
    disks_path = os.path.join(EMHTTP_PATH, "disks.ini")

    try:
        var = _parse_ini(var_path).get("_flat", {})
        disks_data = _parse_ini(disks_path)

        parity_disks = []
        data_disks = []
        cache_disks = []

        for section, fields in disks_data.items():
            if section == "_flat":
                continue
            disk = {
                "name": fields.get("name", section),
                "temp": _parse_disk_temp(fields.get("temp")),
                "status": fields.get("status", "UNKNOWN"),
                "size_gb": _parse_size_kb(fields.get("fsSize")),
                "used_gb": _parse_size_kb(fields.get("fsUsed")),
                "used_pct": _calc_pct(fields.get("fsUsed"), fields.get("fsSize")),
            }
            sl = section.lower()
            if sl.startswith("parity"):
                parity_disks.append(disk)
            elif sl.startswith("disk"):
                data_disks.append(disk)
            elif sl.startswith("cache"):
                cache_disks.append(disk)

        resync_active = var.get("mdResync", "0") != "0"
        resync_pct = None
        if resync_active:
            try:
                pos = int(var.get("mdResyncPos", "0"))
                size = int(var.get("mdResyncSize", "0"))
                resync_pct = round(pos / size * 100, 1) if size else 0.0
            except (ValueError, ZeroDivisionError):
                resync_pct = 0.0

        return {
            "array_state": var.get("mdState", "UNKNOWN"),
            "num_disks": int(var.get("mdNumDisks", 0)),
            "resync_active": resync_active,
            "resync_pct": resync_pct,
            "parity_disks": parity_disks,
            "data_disks": data_disks,
            "cache_disks": cache_disks,
            "error": False,
        }
    except Exception:
        return {"error": True}
