"""
Ollama status — loaded models + VRAM footprint via the native Ollama API.
"""
import os
import httpx


OLLAMA_URL = os.getenv("OLLAMA_URL", "http://192.168.3.150:11434")
TIMEOUT = 3.0


def get_ollama_status() -> dict:
    """Return {version, models: [{name, size_gb, until}], error}."""
    try:
        with httpx.Client(base_url=OLLAMA_URL, timeout=TIMEOUT) as client:
            version = client.get("/api/version").json().get("version", "?")
            ps_raw = client.get("/api/ps").json().get("models", [])
    except (httpx.HTTPError, ValueError):
        return {"version": None, "models": [], "error": True}

    models = []
    for m in ps_raw:
        # size_vram is bytes (VRAM), size is bytes (total incl. RAM)
        vram_bytes = m.get("size_vram") or m.get("size") or 0
        models.append({
            "name":     m.get("name", "?"),
            "size_gb":  round(vram_bytes / 1073741824, 1),
            "until":    (m.get("expires_at") or "")[:19].replace("T", " "),
        })

    return {"version": version, "models": models, "error": False}


def compute_ollama_state(snap: dict) -> str:
    if snap.get("error"):
        return "critical"
    return "nominal"
