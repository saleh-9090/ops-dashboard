"""
Read-only qBittorrent WebUI client — lists active downloads for the widget.
"""
import os
import threading
import httpx


QBIT_URL = os.getenv("QBIT_URL", "http://192.168.3.150:8085")
QBIT_USER = os.getenv("QBIT_USER", "")
QBIT_PASS = os.getenv("QBIT_PASS", "")
TIMEOUT = 5.0

# Module-level session state — login once, reuse cookie
_sid: str | None = None
_lock = threading.Lock()
_client = httpx.Client(timeout=TIMEOUT)


def _login() -> bool:
    global _sid
    if not QBIT_USER or not QBIT_PASS:
        return False
    try:
        r = _client.post(
            f"{QBIT_URL}/api/v2/auth/login",
            data={"username": QBIT_USER, "password": QBIT_PASS},
            headers={"Referer": QBIT_URL},
        )
        if r.status_code != 200 or r.text.strip() != "Ok.":
            return False
        _sid = r.cookies.get("SID")
        return _sid is not None
    except httpx.HTTPError:
        return False


def _get(path: str, params: dict | None = None) -> httpx.Response | None:
    global _sid
    with _lock:
        if _sid is None and not _login():
            return None
        try:
            r = _client.get(
                f"{QBIT_URL}{path}",
                params=params,
                cookies={"SID": _sid} if _sid else {},
                headers={"Referer": QBIT_URL},
            )
            if r.status_code == 403 and _login():
                r = _client.get(
                    f"{QBIT_URL}{path}",
                    params=params,
                    cookies={"SID": _sid},
                    headers={"Referer": QBIT_URL},
                )
            return r
        except httpx.HTTPError:
            return None


def _fmt_speed(bps: int) -> str:
    if bps < 1024:      return f"{bps} B/s"
    if bps < 1048576:   return f"{bps // 1024} KB/s"
    if bps < 1073741824: return f"{bps // 1048576} MB/s"
    return f"{bps / 1073741824:.1f} GB/s"


def _fmt_eta(seconds: int) -> str:
    # qBit returns 8640000 for "infinity"
    if seconds >= 8640000 or seconds < 0:
        return "—"
    if seconds < 60:
        return f"{seconds}s"
    if seconds < 3600:
        return f"{seconds // 60}m"
    if seconds < 86400:
        return f"{seconds // 3600}h"
    return f"{seconds // 86400}d"


def get_qbit_status() -> dict:
    """Return {active: [...], totals: {down, up, queued, running}, error}."""
    if not QBIT_USER:
        return {"active": [], "totals": None, "error": True, "reason": "no_credentials"}

    r_all = _get("/api/v2/torrents/info")
    if r_all is None or r_all.status_code != 200:
        return {"active": [], "totals": None, "error": True, "reason": "unreachable"}

    try:
        torrents = r_all.json()
    except ValueError:
        return {"active": [], "totals": None, "error": True, "reason": "bad_json"}

    # Filter states that are actively downloading
    active_states = {"downloading", "metaDL", "forcedDL", "stalledDL", "checkingDL"}
    active = [t for t in torrents if t.get("state") in active_states]
    # Sort by progress desc (almost-done first)
    active.sort(key=lambda t: -t.get("progress", 0))

    rows = []
    for t in active[:8]:
        progress = t.get("progress", 0) * 100
        rows.append({
            "name":     t.get("name", "?"),
            "progress": round(progress, 1),
            "dlspeed":  _fmt_speed(t.get("dlspeed", 0)),
            "eta":      _fmt_eta(t.get("eta", 0)),
            "state":    t.get("state", ""),
        })

    # Totals across all torrents
    total_down = sum(t.get("dlspeed", 0) for t in torrents)
    total_up   = sum(t.get("upspeed", 0) for t in torrents)
    totals = {
        "total":     len(torrents),
        "active":    len(active),
        "dl_speed":  _fmt_speed(total_down),
        "ul_speed":  _fmt_speed(total_up),
    }

    return {"active": rows, "totals": totals, "error": False}


def compute_qbit_state(snap: dict) -> str:
    if snap.get("error"):
        return "warning" if snap.get("reason") == "no_credentials" else "critical"
    return "nominal"
