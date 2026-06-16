"""
Uptime monitor — pings every public *.nazarickhq.xyz URL and records latency + status.

Results cached for CACHE_TTL_SEC between checks so HTMX polls don't re-fan-out HTTP requests.
"""
import asyncio
import time
import httpx
from dataclasses import dataclass


CACHE_TTL_SEC = 30  # recheck targets at most every 30s
REQUEST_TIMEOUT_SEC = 5

# (display_label, url) — order controls render order.
# Don't include ops-dashboard itself — if it were down the widget wouldn't render at all,
# and a self-check during index render blocks the main request.
TARGETS: list[tuple[str, str]] = [
    ("npm",       "https://npm.nazarickhq.xyz"),
    ("n8n",       "https://n8n.nazarickhq.xyz"),
    ("grab",      "https://grab.nazarickhq.xyz"),
    ("jellyfin",  "https://jellyfin.nazarickhq.xyz"),
    ("cloud",     "https://cloud.nazarickhq.xyz"),
    ("photos",    "https://photos.nazarickhq.xyz"),
    ("vault",     "https://vault.nazarickhq.xyz"),
    ("qbit",      "https://qbit.nazarickhq.xyz"),
    ("certdrill", "https://certdrill.nazarickhq.xyz"),
    ("study",     "https://study.nazarickhq.xyz"),
]


@dataclass
class UptimeResult:
    label: str
    url: str
    status: str     # "up" | "down" | "slow" | "auth"
    code: int | None
    latency_ms: int | None
    error: str | None


_cache: dict = {"results": None, "fetched_at": 0.0}


def _classify(code: int | None, latency_ms: int | None, error: str | None) -> str:
    if error is not None or code is None:
        return "down"
    if code >= 500:
        return "down"
    if code in (401, 403):
        return "auth"  # server is up, just requires auth
    # Anything else (incl. 404, 405, 400) means the server responded → up
    if latency_ms is not None and latency_ms > 3000:
        return "slow"
    return "up"


async def _check_one(client: httpx.AsyncClient, label: str, url: str) -> UptimeResult:
    t0 = time.perf_counter()
    try:
        r = await client.head(url, timeout=REQUEST_TIMEOUT_SEC, follow_redirects=True)
        # Retry with GET when HEAD isn't implemented
        if r.status_code in (405, 501):
            r = await client.get(url, timeout=REQUEST_TIMEOUT_SEC, follow_redirects=True)
        latency = int((time.perf_counter() - t0) * 1000)
        return UptimeResult(label, url, _classify(r.status_code, latency, None), r.status_code, latency, None)
    except httpx.HTTPError as exc:
        # Connection-level failure — one more shot with GET before giving up
        try:
            r = await client.get(url, timeout=REQUEST_TIMEOUT_SEC, follow_redirects=True)
            latency = int((time.perf_counter() - t0) * 1000)
            return UptimeResult(label, url, _classify(r.status_code, latency, None), r.status_code, latency, None)
        except httpx.HTTPError as exc2:
            return UptimeResult(label, url, "down", None, None, type(exc2).__name__)


async def _fetch_all() -> list[UptimeResult]:
    async with httpx.AsyncClient(verify=True) as client:
        tasks = [_check_one(client, lbl, url) for lbl, url in TARGETS]
        return await asyncio.gather(*tasks)


async def get_uptime() -> dict:
    """Returns cached uptime snapshot; refreshes if older than CACHE_TTL_SEC."""
    now = time.time()
    if _cache["results"] and (now - _cache["fetched_at"]) < CACHE_TTL_SEC:
        return {"results": _cache["results"], "fetched_at": _cache["fetched_at"]}

    results = await _fetch_all()
    _cache["results"] = results
    _cache["fetched_at"] = now
    return {"results": results, "fetched_at": now}


def compute_uptime_state(results: list[UptimeResult]) -> tuple[str, int, int]:
    """Returns (card_state, up_count, total)."""
    if not results:
        return "nominal", 0, 0
    total = len(results)
    up = sum(1 for r in results if r.status in ("up", "slow", "auth"))
    down = total - up
    if down >= 2:
        return "critical", up, total
    if down == 1:
        return "warning", up, total
    return "nominal", up, total
