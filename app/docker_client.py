import docker
import os
from datetime import datetime, timezone


DOCKER_HOST = os.getenv("DOCKER_HOST", "tcp://docker-socket-proxy:2375")

PROTECTED_CONTAINERS = {
    "pihole-v6-unbound",
    "Nginx-Proxy-Manager-Official",
    "Unraid-Cloudflared-Tunnel",
    "ops-dashboard",
}

EXCLUDED_CONTAINERS = {
    "homarr",
    "homepage",
    "OpenClaw",
    "jellyfin",
    "sonarr",
    "radarr",
    "jellyseerr",
    "prowlarr",
}


def _parse_uptime(started_at: str) -> str:
    """Convert ISO 8601 StartedAt timestamp to human-readable uptime string."""
    try:
        # Docker timestamps look like: 2026-04-06T12:34:56.789012345Z
        # Trim nanoseconds to microseconds for fromisoformat compatibility
        ts = started_at[:26] + "Z" if len(started_at) > 26 else started_at
        ts = ts.replace("Z", "+00:00")
        start = datetime.fromisoformat(ts)
        delta = datetime.now(timezone.utc) - start
        total_seconds = int(delta.total_seconds())
        if total_seconds < 0:
            return "just now"
        days = total_seconds // 86400
        hours = (total_seconds % 86400) // 3600
        minutes = (total_seconds % 3600) // 60
        if days > 0:
            return f"{days}d {hours}h"
        if hours > 0:
            return f"{hours}h {minutes}m"
        return f"{minutes}m"
    except Exception:
        return "unknown"


def get_containers() -> dict:
    """
    Fetch all Docker containers via docker-socket-proxy.

    Returns:
        {"containers": [...], "error": False}  on success
        {"containers": [], "error": True}       on failure
    """
    try:
        client = docker.DockerClient(base_url=DOCKER_HOST)
        raw = client.containers.list(all=True)
        containers = []
        for c in raw:
            state = c.attrs.get("State", {})
            raw_state = c.status  # "running", "exited", "created", etc.

            if raw_state == "running":
                started_at = state.get("StartedAt", "")
                uptime = _parse_uptime(started_at)
            else:
                uptime = "stopped"

            # Normalise status label
            if raw_state == "running":
                status = "running"
            elif raw_state in ("exited", "stopped"):
                status = "stopped"
            else:
                status = raw_state

            name = c.name.lstrip("/")

            if name in EXCLUDED_CONTAINERS:
                continue

            containers.append(
                {
                    "name": name,
                    "status": status,
                    "uptime": uptime,
                    "state": raw_state,
                }
            )

        # Sort: protected+running first, then running, then stopped
        def sort_key(c):
            is_stopped = 0 if c["status"] == "running" else 1
            is_protected = 0 if c["name"] in PROTECTED_CONTAINERS else 1
            return (is_stopped, is_protected, c["name"].lower())

        containers.sort(key=sort_key)
        return {"containers": containers, "error": False}

    except docker.errors.DockerException as exc:
        return {"containers": [], "error": True}


def start_container(name: str) -> dict:
    """Start a container by name."""
    try:
        client = docker.DockerClient(base_url=DOCKER_HOST)
        container = client.containers.get(name)
        container.start()
        return {"ok": True}
    except docker.errors.NotFound:
        return {"ok": False, "error": f"Container '{name}' not found"}
    except docker.errors.DockerException as exc:
        return {"ok": False, "error": str(exc)}


def stop_container(name: str) -> dict:
    """Stop a container by name. Refuses to stop ops-dashboard."""
    if name == "ops-dashboard":
        return {"ok": False, "error": "Cannot stop ops-dashboard itself"}
    try:
        client = docker.DockerClient(base_url=DOCKER_HOST)
        container = client.containers.get(name)
        container.stop(timeout=10)
        return {"ok": True}
    except docker.errors.NotFound:
        return {"ok": False, "error": f"Container '{name}' not found"}
    except docker.errors.DockerException as exc:
        return {"ok": False, "error": str(exc)}
