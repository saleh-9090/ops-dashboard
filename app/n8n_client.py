import httpx
import os
from datetime import datetime, timezone

N8N_URL = os.getenv("N8N_URL", "http://localhost:5678")
N8N_API_KEY = os.getenv("N8N_API_KEY", "")


def _headers() -> dict:
    return {"X-N8N-API-KEY": N8N_API_KEY}


def _fmt_time(iso: str | None) -> str | None:
    """Format ISO timestamp to human-readable. Returns None if input is None."""
    if not iso:
        return None
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        now = datetime.now(timezone.utc)
        delta = now - dt
        total_seconds = int(delta.total_seconds())
        minutes = total_seconds // 60
        if minutes < 1:
            return "just now"
        if minutes < 60:
            return f"{minutes}m ago"
        hours = total_seconds // 3600
        if hours < 48:
            return f"{hours}h ago"
        return f"{delta.days}d ago"
    except Exception:
        return iso


def get_n8n_stats() -> dict:
    """
    Fetch n8n workflow count and last 5 executions.

    Returns:
        {
            "active_count": int,
            "executions": [
                {
                    "id": str,
                    "workflow_name": str,
                    "status": str,       # success | error | running | waiting
                    "finished_at": str,  # human-readable or None if still running
                }
            ],
            "error": False,
        }
        On failure: {"error": True}
    """
    if not N8N_API_KEY:
        return {"error": True}

    try:
        with httpx.Client(timeout=5.0) as client:
            # All workflows — for name lookup and active count
            wf_resp = client.get(
                f"{N8N_URL}/api/v1/workflows",
                params={"limit": 100},
                headers=_headers(),
            )
            wf_resp.raise_for_status()
            workflows = wf_resp.json().get("data", [])
            active_count = sum(1 for wf in workflows if wf.get("active"))
            wf_names = {str(wf["id"]): wf["name"] for wf in workflows}

            # Last 5 executions — strip payload data to keep response small
            ex_resp = client.get(
                f"{N8N_URL}/api/v1/executions",
                params={"limit": 5, "includeData": "false"},
                headers=_headers(),
            )
            ex_resp.raise_for_status()
            raw_executions = ex_resp.json().get("data", [])

        executions = []
        for ex in raw_executions:
            wf_id = str(ex.get("workflowId", ""))
            executions.append({
                "id": str(ex.get("id", "")),
                "workflow_name": wf_names.get(wf_id, "Unknown"),
                "status": ex.get("status", "unknown"),
                "finished_at": _fmt_time(ex.get("stoppedAt")),
            })

        return {
            "active_count": active_count,
            "executions": executions,
            "error": False,
        }
    except Exception:
        return {"error": True}
