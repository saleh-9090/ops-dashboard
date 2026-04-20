import httpx
import os

PIHOLE_URL = os.getenv("PIHOLE_URL", "http://192.168.3.151/api")
PIHOLE_TOKEN = os.getenv("PIHOLE_TOKEN", "")


def _headers() -> dict:
    if PIHOLE_TOKEN:
        return {"X-FTL-SID": PIHOLE_TOKEN}
    return {}


def _get_auth_sid() -> str | None:
    """
    Authenticate with Pi-hole v6 and return a session SID.
    PIHOLE_TOKEN is treated as the admin/app password.
    """
    try:
        url = f"{PIHOLE_URL}/auth"
        payload = {"password": PIHOLE_TOKEN if PIHOLE_TOKEN else ""}
        with httpx.Client(timeout=5.0) as client:
            resp = client.post(url, json=payload)
            if resp.status_code == 200:
                data = resp.json()
                session = data.get("session", {})
                if session.get("valid"):
                    return session.get("sid")
    except Exception:
        pass
    return None


def get_pihole_stats() -> dict:
    """
    Fetch stats from Pi-hole v6 API.

    Returns:
        {
            "total": int,
            "blocked": int,
            "percent_blocked": float,
            "clients": int,
            "domains_blocked": int,
            "error": False,
        }
        On failure: {"error": True}
    """
    try:
        url = f"{PIHOLE_URL}/stats/summary"
        with httpx.Client(timeout=5.0) as client:
            resp = client.get(url, headers=_headers())
            resp.raise_for_status()
            data = resp.json()

        queries = data.get("queries", {})
        clients = data.get("clients", {})
        gravity = data.get("gravity", {})

        return {
            "total": queries.get("total", 0),
            "blocked": queries.get("blocked", 0),
            "percent_blocked": round(float(queries.get("percent_blocked", 0.0)), 1),
            "clients": clients.get("active", 0),
            "domains_blocked": gravity.get("domains_being_blocked", 0),
            "error": False,
        }
    except Exception:
        return {"error": True}


def get_pihole_blocking_status() -> dict:
    """
    Fetch current blocking status from Pi-hole v6 API.

    Returns:
        {"blocking": bool, "error": False}
        On failure: {"error": True}
    """
    try:
        url = f"{PIHOLE_URL}/dns/blocking"
        with httpx.Client(timeout=5.0) as client:
            resp = client.get(url, headers=_headers())
            resp.raise_for_status()
            data = resp.json()
        return {"blocking": data.get("blocking", True), "error": False}
    except Exception:
        return {"error": True}


def set_pihole_blocking(enabled: bool) -> dict:
    """
    Enable or disable Pi-hole blocking via v6 API.
    Uses a fresh authenticated session SID for write operations.

    Returns:
        {"ok": True} or {"ok": False, "error": str}
    """
    try:
        url = f"{PIHOLE_URL}/dns/blocking"
        sid = _get_auth_sid()
        headers = {"X-FTL-SID": sid} if sid else {}
        with httpx.Client(timeout=5.0) as client:
            resp = client.post(url, json={"blocking": enabled}, headers=headers)
            resp.raise_for_status()
        return {"ok": True}
    except httpx.HTTPStatusError as exc:
        return {"ok": False, "error": f"HTTP {exc.response.status_code}"}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
