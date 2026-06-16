"""
Docker image freshness — flags containers whose image is older than threshold days.

Uses the Docker socket proxy (requires IMAGES=1). Strategy:
  - For every running container, look up its image.
  - Image `Created` timestamp → days old.
  - >= STALE_DAYS → flagged as possibly needing update.

This is a lightweight proxy for "new image available" — it doesn't query registries,
just tells you which of your containers are running builds more than N days old.
"""
import os
from datetime import datetime, timezone

import docker


DOCKER_HOST = os.getenv("DOCKER_HOST", "tcp://docker-socket-proxy:2375")
STALE_DAYS = 30   # containers whose image was built longer ago than this are flagged
VERY_STALE_DAYS = 90

# Don't bother flagging these — custom images built locally will always look "old" even when current.
SKIP_IMAGES = {"ops-dashboard-ops-dashboard", "albedo", "certdrill", "grab", "study-notes"}


def _parse_created(created: str) -> datetime | None:
    """Parse Docker's RFC3339 timestamp (sometimes with nanoseconds)."""
    try:
        ts = created[:26]
        if "Z" in ts:
            ts = ts.replace("Z", "+00:00")
        elif "+" not in ts and "-" not in ts[10:]:
            ts = ts + "+00:00"
        return datetime.fromisoformat(ts)
    except (ValueError, AttributeError):
        return None


def get_image_freshness() -> dict:
    """Return list of containers with image-age annotations."""
    try:
        client = docker.DockerClient(base_url=DOCKER_HOST)
        containers = client.containers.list()
    except docker.errors.DockerException:
        return {"results": [], "error": True}

    now = datetime.now(timezone.utc)
    rows = []
    for c in containers:
        img_attrs = c.image.attrs
        image_name = (c.image.tags[0] if c.image.tags else img_attrs.get("RepoDigests", ["?"])[0])
        # Strip digest suffix to keep it short
        if "@" in image_name:
            image_name = image_name.split("@")[0]
        created = _parse_created(img_attrs.get("Created", ""))
        if created is None:
            rows.append({
                "container": c.name.lstrip("/"),
                "image": image_name,
                "age_days": None,
                "status": "unknown",
            })
            continue
        age_days = int((now - created).total_seconds() // 86400)
        # Skip locally-built images — their "created" matches build time, always stale-looking
        is_local = any(skip in image_name for skip in SKIP_IMAGES) or image_name.startswith("ops-dashboard")
        if is_local:
            status = "local"
        elif age_days >= VERY_STALE_DAYS:
            status = "very_stale"
        elif age_days >= STALE_DAYS:
            status = "stale"
        else:
            status = "fresh"
        rows.append({
            "container": c.name.lstrip("/"),
            "image":     image_name,
            "age_days":  age_days,
            "status":    status,
        })
    # Sort: worst first
    order = {"very_stale": 0, "stale": 1, "unknown": 2, "fresh": 3, "local": 4}
    rows.sort(key=lambda r: (order.get(r["status"], 5), -(r["age_days"] or 0)))
    return {"results": rows, "error": False}


def compute_updates_state(snapshot: dict) -> tuple[str, int]:
    """Return (card_state, count_of_non_fresh_non_local)."""
    results = snapshot.get("results", [])
    if snapshot.get("error"):
        return "nominal", 0
    stale_count = sum(1 for r in results if r["status"] in ("stale", "very_stale"))
    very_stale_count = sum(1 for r in results if r["status"] == "very_stale")
    if very_stale_count >= 3:
        return "critical", stale_count
    if stale_count >= 3:
        return "warning", stale_count
    return "nominal", stale_count
