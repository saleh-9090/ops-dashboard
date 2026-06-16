from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.requests import Request
from fastapi.responses import HTMLResponse
from datetime import datetime
import uvicorn

from app.docker_client import get_containers, start_container, stop_container, PROTECTED_CONTAINERS
from app.container_urls import CONTAINER_URLS
from app.pihole_client import get_pihole_stats, get_pihole_blocking_status, set_pihole_blocking
from app.unraid_client import get_unraid_stats
from app.n8n_client import get_n8n_stats
from app.study_client import get_countdown, get_weak_topics
from app.quick_links import LINK_GROUPS, build_group_data
from app.uptime_client import get_uptime, compute_uptime_state, TARGETS as UPTIME_TARGETS, _cache as uptime_cache
from app.system_client import get_system_stats, compute_system_state
from app.ssl_client import get_cert_status, compute_ssl_state
from app.docker_updates import get_image_freshness, compute_updates_state
from app.ollama_client import get_ollama_status, compute_ollama_state
from app.qbit_client import get_qbit_status, compute_qbit_state
from app.nextcloud_client import get_nextcloud_status, compute_nextcloud_state

app = FastAPI()
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")
templates.env.cache = None  # Jinja2 3.1.5+ bug fix on Python 3.14


def get_greeting() -> str:
    hour = datetime.now().hour
    if hour < 6:
        return "The tomb never sleeps."
    if hour < 12:
        return "Morning operations."
    if hour < 18:
        return "Afternoon watch."
    return "Night shift."


def compute_docker_state(containers: list, error: bool) -> tuple[str, int, int, int]:
    """Returns (state, running_count, total_count, stopped_count)."""
    if error:
        return "critical", 0, 0, 0
    running = sum(1 for c in containers if c["status"] == "running")
    total = len(containers)
    stopped = total - running
    # Check if any protected container is stopped
    protected_stopped = any(
        c["name"] in PROTECTED_CONTAINERS and c["status"] != "running"
        for c in containers
    )
    if protected_stopped or stopped >= 3:
        return "critical", running, total, stopped
    if stopped >= 1:
        return "warning", running, total, stopped
    return "nominal", running, total, stopped


def compute_unraid_state(stats: dict) -> tuple[str, bool]:
    """Returns (state, array_ok)."""
    if stats.get("error"):
        return "critical", False
    array_ok = stats.get("array_state") == "STARTED"
    if not array_ok:
        return "critical", False
    # Check disk statuses and temps
    all_disks = stats.get("parity_disks", []) + stats.get("data_disks", []) + stats.get("cache_disks", [])
    for disk in all_disks:
        if disk.get("status") != "DISK_OK":
            return "critical", array_ok
        if disk.get("temp") is not None and disk["temp"] > 55:
            return "critical", array_ok
    # Warning checks
    if stats.get("resync_active"):
        return "warning", array_ok
    for disk in all_disks:
        if disk.get("temp") is not None and disk["temp"] > 45:
            return "warning", array_ok
    return "nominal", array_ok


def compute_pihole_state(stats: dict, blocking: bool, blocking_error: bool) -> str:
    if stats.get("error"):
        return "critical"
    if not blocking:
        return "warning"
    return "nominal"


def compute_n8n_state(stats: dict) -> tuple[str, int]:
    """Returns (state, active_count)."""
    if stats.get("error"):
        return "critical", 0
    active = stats.get("active_count", 0)
    has_fail = any(ex.get("status") == "error" for ex in stats.get("executions", []))
    if has_fail:
        return "warning", active
    return "nominal", active


def compute_exam_state(countdown: dict) -> str:
    if countdown.get("error"):
        return "nominal"
    if countdown.get("exam_passed"):
        return "nominal"
    days = countdown.get("days_remaining", 999)
    if days <= 7:
        return "critical"
    if days <= 14:
        return "warning"
    return "nominal"


def compute_certdrill_state(certdrill: dict) -> tuple[str, str | None]:
    """Returns (state, last_updated)."""
    if certdrill.get("error"):
        return "nominal", None
    last = certdrill.get("last_updated")
    topics = certdrill.get("topics", [])
    has_crit = any(t.get("accuracy", 100) == 0 for t in topics)
    has_weak = any(0 < t.get("accuracy", 100) < 40 for t in topics)
    if has_crit:
        return "critical", last
    if has_weak:
        return "warning", last
    return "nominal", last


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    # Fetch all widget data for state computation
    docker_result = get_containers()
    docker_containers = docker_result.get("containers", [])
    docker_state, docker_running, docker_total, docker_stopped = compute_docker_state(
        docker_containers, docker_result.get("error", False)
    )
    container_status = {c["name"]: c["status"] for c in docker_containers}
    link_groups = [
        build_group_data(name, tiles, container_status, CONTAINER_URLS)
        for name, tiles in LINK_GROUPS
    ]

    unraid_stats = get_unraid_stats()
    unraid_state, unraid_array_ok = compute_unraid_state(unraid_stats)

    pihole_stats = get_pihole_stats()
    blocking_status = get_pihole_blocking_status() if not pihole_stats.get("error") else {"error": True}
    pihole_blocking = blocking_status.get("blocking", True)
    pihole_state = compute_pihole_state(pihole_stats, pihole_blocking, blocking_status.get("error", False))

    n8n_stats = get_n8n_stats()
    n8n_state, n8n_active = compute_n8n_state(n8n_stats)

    countdown = get_countdown()
    exam_state = compute_exam_state(countdown)

    certdrill = get_weak_topics()
    certdrill_state, certdrill_last = compute_certdrill_state(certdrill)

    # Uptime: read cached snapshot only — don't trigger a refresh during page render.
    # HTMX polls /api/widgets/uptime which will do the real fetch after page loads.
    cached_results = uptime_cache.get("results") or []
    if cached_results:
        uptime_state, uptime_up, uptime_total = compute_uptime_state(cached_results)
    else:
        uptime_state, uptime_up, uptime_total = "nominal", 0, len(UPTIME_TARGETS)

    sys_stats = get_system_stats()
    sys_state = compute_system_state(sys_stats)

    ssl_snapshot = get_cert_status()
    ssl_state = compute_ssl_state(ssl_snapshot)

    updates_snapshot = get_image_freshness()
    updates_state, updates_stale = compute_updates_state(updates_snapshot)

    ollama_snapshot = get_ollama_status()
    ollama_state = compute_ollama_state(ollama_snapshot)

    qbit_snapshot = get_qbit_status()
    qbit_state = compute_qbit_state(qbit_snapshot)

    nextcloud_snapshot = get_nextcloud_status()
    nextcloud_state = compute_nextcloud_state(nextcloud_snapshot)

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "greeting": get_greeting(),
            # Docker
            "docker_state": docker_state,
            "docker_running": docker_running,
            "docker_total": docker_total,
            "docker_stopped": docker_stopped,
            "link_groups": link_groups,
            # Unraid
            "unraid_state": unraid_state,
            "unraid_array_ok": unraid_array_ok,
            # Pihole
            "pihole_state": pihole_state,
            "pihole_blocking": pihole_blocking,
            # n8n
            "n8n_state": n8n_state,
            "n8n_active": n8n_active,
            # Exam
            "exam_state": exam_state,
            # CertDrill
            "certdrill_state": certdrill_state,
            "certdrill_last": certdrill_last,
            # Uptime
            "uptime_state": uptime_state,
            "uptime_up": uptime_up,
            "uptime_total": uptime_total,
            # System (host)
            "sys_state": sys_state,
            # SSL
            "ssl_state": ssl_state,
            # Docker image updates
            "updates_state": updates_state,
            "updates_stale": updates_stale,
            # Ollama
            "ollama_state": ollama_state,
            # qBit
            "qbit_state": qbit_state,
            # Nextcloud
            "nextcloud_state": nextcloud_state,
        },
    )


@app.get("/api/widgets/uptime", response_class=HTMLResponse)
async def widget_uptime(request: Request):
    snapshot = await get_uptime()
    return templates.TemplateResponse(
        request, "widgets/uptime.html", {"results": snapshot["results"]}
    )


@app.get("/api/widgets/system", response_class=HTMLResponse)
async def widget_system(request: Request):
    return templates.TemplateResponse(
        request, "widgets/system.html", {"stats": get_system_stats()}
    )


@app.get("/api/widgets/ssl", response_class=HTMLResponse)
async def widget_ssl(request: Request):
    snap = get_cert_status()
    return templates.TemplateResponse(
        request, "widgets/ssl.html", {"results": snap["results"], "error": snap.get("error", False)}
    )


@app.get("/api/widgets/updates", response_class=HTMLResponse)
async def widget_updates(request: Request):
    snap = get_image_freshness()
    return templates.TemplateResponse(
        request, "widgets/updates.html", {"results": snap["results"], "error": snap.get("error", False)}
    )


@app.get("/api/widgets/ollama", response_class=HTMLResponse)
async def widget_ollama(request: Request):
    snap = get_ollama_status()
    return templates.TemplateResponse(
        request, "widgets/ollama.html",
        {"models": snap["models"], "version": snap["version"], "error": snap.get("error", False)},
    )


@app.get("/api/widgets/qbit", response_class=HTMLResponse)
async def widget_qbit(request: Request):
    snap = get_qbit_status()
    return templates.TemplateResponse(
        request, "widgets/qbit.html",
        {"active": snap["active"], "totals": snap["totals"],
         "error": snap.get("error", False), "reason": snap.get("reason", "")},
    )


@app.get("/api/widgets/nextcloud", response_class=HTMLResponse)
async def widget_nextcloud(request: Request):
    snap = get_nextcloud_status()
    return templates.TemplateResponse(
        request, "widgets/nextcloud.html",
        {"stats": snap, "error": snap.get("error", False), "reason": snap.get("reason", "")},
    )


@app.get("/api/widgets/containers", response_class=HTMLResponse)
async def widget_containers(request: Request):
    result = get_containers()
    return templates.TemplateResponse(
        request,
        "widgets/containers.html",
        {
            "containers": result.get("containers", []),
            "docker_error": result.get("error", False),
            "protected_containers": PROTECTED_CONTAINERS,
            "container_urls": CONTAINER_URLS,
        },
    )


@app.post("/api/containers/{name}/start", response_class=HTMLResponse)
async def container_start(request: Request, name: str):
    start_container(name)
    result = get_containers()
    return templates.TemplateResponse(
        request,
        "widgets/containers.html",
        {
            "containers": result.get("containers", []),
            "docker_error": result.get("error", False),
            "protected_containers": PROTECTED_CONTAINERS,
            "container_urls": CONTAINER_URLS,
        },
    )


@app.post("/api/containers/{name}/stop", response_class=HTMLResponse)
async def container_stop(request: Request, name: str):
    stop_container(name)
    result = get_containers()
    return templates.TemplateResponse(
        request,
        "widgets/containers.html",
        {
            "containers": result.get("containers", []),
            "docker_error": result.get("error", False),
            "protected_containers": PROTECTED_CONTAINERS,
            "container_urls": CONTAINER_URLS,
        },
    )


@app.get("/api/widgets/pihole", response_class=HTMLResponse)
async def widget_pihole(request: Request):
    stats = get_pihole_stats()
    blocking_status = get_pihole_blocking_status() if not stats.get("error") else {"error": True}
    return templates.TemplateResponse(
        request,
        "widgets/pihole.html",
        {
            "stats": stats,
            "blocking": blocking_status.get("blocking", True),
            "blocking_error": blocking_status.get("error", False),
        },
    )


@app.get("/api/widgets/unraid", response_class=HTMLResponse)
async def widget_unraid(request: Request):
    stats = get_unraid_stats()
    return templates.TemplateResponse(request, "widgets/unraid.html", {"stats": stats})


@app.get("/api/widgets/n8n", response_class=HTMLResponse)
async def widget_n8n(request: Request):
    stats = get_n8n_stats()
    return templates.TemplateResponse(request, "widgets/n8n.html", {"stats": stats})


@app.get("/api/widgets/study_countdown", response_class=HTMLResponse)
async def widget_study_countdown(request: Request):
    countdown = get_countdown()
    return templates.TemplateResponse(request, "widgets/study_countdown.html", {"countdown": countdown})


@app.get("/api/widgets/study_certdrill", response_class=HTMLResponse)
async def widget_study_certdrill(request: Request):
    certdrill = get_weak_topics()
    return templates.TemplateResponse(request, "widgets/study_certdrill.html", {"certdrill": certdrill})


@app.post("/api/pihole/blocking", response_class=HTMLResponse)
async def pihole_blocking(request: Request, enabled: bool):
    set_pihole_blocking(enabled)
    stats = get_pihole_stats()
    blocking_status = get_pihole_blocking_status() if not stats.get("error") else {"error": True}
    return templates.TemplateResponse(
        request,
        "widgets/pihole.html",
        {
            "stats": stats,
            "blocking": blocking_status.get("blocking", True),
            "blocking_error": blocking_status.get("error", False),
        },
    )
