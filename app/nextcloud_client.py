"""
Nextcloud storage — queries the OCS user provisioning API for quota / used space.

Docs: https://docs.nextcloud.com/server/latest/admin_manual/configuration_user/instruction_set_for_users.html
Endpoint: GET /ocs/v2.php/cloud/users/{user}  (HTTP Basic auth)
"""
import os
import httpx


NC_URL = os.getenv("NEXTCLOUD_URL", "http://192.168.3.150:8088")
NC_USER = os.getenv("NEXTCLOUD_USER", "")
NC_PASS = os.getenv("NEXTCLOUD_PASS", "")
TIMEOUT = 5.0


def get_nextcloud_status() -> dict:
    if not NC_USER:
        return {"error": True, "reason": "no_credentials"}

    try:
        r = httpx.get(
            f"{NC_URL}/ocs/v2.php/cloud/users/{NC_USER}",
            headers={"OCS-APIRequest": "true", "Accept": "application/json"},
            auth=(NC_USER, NC_PASS),
            timeout=TIMEOUT,
        )
    except httpx.HTTPError:
        return {"error": True, "reason": "unreachable"}

    if r.status_code != 200:
        return {"error": True, "reason": f"http_{r.status_code}"}

    try:
        data = r.json().get("ocs", {}).get("data", {})
    except ValueError:
        return {"error": True, "reason": "bad_json"}

    quota = data.get("quota", {})
    used = quota.get("used", 0)
    free = quota.get("free", 0)
    total = quota.get("total", 0)

    # Nextcloud returns free = -3 if quota is unlimited; total then = 0 or -3
    unlimited = total <= 0 or free == -3

    if unlimited:
        return {
            "unlimited": True,
            "used_bytes": used,
            "used_gb":    round(used / 1073741824, 1),
            "used_pct":   None,
            "error": False,
        }

    used_pct = round((used / total) * 100, 1) if total else 0
    return {
        "unlimited":  False,
        "used_bytes": used,
        "used_gb":    round(used / 1073741824, 1),
        "total_gb":   round(total / 1073741824, 1),
        "used_pct":   used_pct,
        "error": False,
    }


def compute_nextcloud_state(snap: dict) -> str:
    if snap.get("error"):
        return "warning" if snap.get("reason") == "no_credentials" else "critical"
    pct = snap.get("used_pct")
    if pct is None:
        return "nominal"
    if pct >= 95:
        return "critical"
    if pct >= 85:
        return "warning"
    return "nominal"
