# Ops Dashboard — Personal Infrastructure & Study Dashboard

> Read this at the start of every ops-dashboard session.
> Also read `D:/claude/WORKSPACE.md` for machine setup and cross-project context.

---

## What We're Building

A personal self-hosted ops dashboard to replace Homepage and Homarr. Live status and control panel for the Unraid server — Docker containers, Pihole, disk health, n8n, plus a study section for SEC+ and CertDrill.

**URL:** `dash.nazarickhq.xyz`

---

## Design System

### Aesthetic
Modern dark SaaS + glassmorphism. Indie feel, clean edges, spacious. Inspired by raycast.com.

### Background
- Color: `#080B14` (deep navy-black)
- Texture: Subtle noise overlay (low opacity SVG or CSS noise filter) — no grid patterns

### Cards / Widgets
- Floating glassmorphism cards
- Fill: `rgba(255, 255, 255, 0.04)`
- Border: `1px solid rgba(255, 255, 255, 0.08)`
- Shadow: `0 8px 32px rgba(0, 0, 0, 0.4)` + subtle accent color glow underneath
- Border radius: generous (12–16px)

### Color Palette
| Token | Value | Usage |
|---|---|---|
| `--bg` | `#080B14` | Page background |
| `--surface` | `rgba(255,255,255,0.04)` | Card fill |
| `--border` | `rgba(255,255,255,0.08)` | Card borders |
| `--text-primary` | `#F1F5F9` | Main text |
| `--text-secondary` | `#64748B` | Labels, secondary info |
| `--accent` | `#FF6363` | Highlights, hover states, active indicators |
| `--green` | `#22C55E` | Running / healthy status |
| `--red` | `#DC2626` | Stopped / error status |
| `--amber` | `#F59E0B` | Warning / expiring |

### Typography
| Role | Font | Source |
|---|---|---|
| Widget titles, section headers | Kalam | Google Fonts |
| All data, numbers, labels, body text | JetBrains Mono | Google Fonts |

### Spacing
Generous. Cards never touch. Grid has breathing room. Large padding inside cards.

---

## Stack

| Component | Choice | Reason |
|---|---|---|
| Backend | FastAPI (Python 3.12) | Lab standard — matches certdrill and news-reader |
| Frontend | Jinja2 + HTMX | No JS framework for a personal tool. HTMX handles live polling per widget. |
| CSS | Dark theme, minimal | Personal tool — clean grid layout, no framework required |
| Database | None | Stateless — reads from external sources only |
| Docker access | docker-socket-proxy (Tecnativa) | Never mount raw socket into a public-facing container |
| Deployment | Docker Compose on Unraid | Socket proxy + dashboard as a compose stack |

---

## Architecture

```
Internet → Cloudflare Access (email OTP auth) → Cloudflare Tunnel
→ Nginx Proxy Manager (dash.nazarickhq.xyz, wildcard cert *.nazarickhq.xyz)
→ ops-dashboard container (FastAPI, port 8010)
    ├── docker-socket-proxy (TCP, whitelisted: list/start/stop only)
    ├── Pihole v6 REST API (http://<pihole-ip>/api)
    ├── /var/local/emhttp/ (Unraid array info, mounted read-only)
    ├── n8n REST API (http://<n8n-ip>:5678/api/v1)
    └── certdrill output volume (exam-summary.md, mounted read-only)
```

---

## Data Sources

| Source | How | Auth | Notes |
|---|---|---|---|
| Docker containers | docker-socket-proxy over TCP | None (internal network) | Whitelist: CONTAINERS=1, POST=1 (start/stop only) |
| Pihole v6 | REST API `/api/stats/summary` | API token in `.env` | v6 has proper REST API — verify endpoint before building |
| Unraid array | Parse `var.ini` + `disks.ini` | None (filesystem read) | Mount `/var/local/emhttp/` read-only |
| n8n | REST API `/api/v1/executions` | API key header in `.env` | Limit to last 5 executions — payloads can be large |
| CertDrill weak topics | Read `exam-summary.md` | None (filesystem read) | Mount certdrill output volume read-only — requires certdrill deployed to Unraid first |
| SEC+ exam date | Hardcoded env var | None | `EXAM_DATE=2026-04-29` |

---

## Widgets

### Infrastructure row
| Widget | Data | Source | Poll interval |
|---|---|---|---|
| Docker containers | Name, status (running/stopped), uptime, start/stop button | docker-socket-proxy | 10s |
| Unraid array | Disk temps, array status, parity check status + last run date | var.ini + disks.ini | 60s |

### Network & Automation row
| Widget | Data | Source | Poll interval |
|---|---|---|---|
| Pihole | Queries today, blocked count, % blocked, pause/resume toggle | Pihole v6 API | 30s |
| n8n | Active workflow count, last 5 executions (status + time), failed count | n8n API | 30s |

### Study row
| Widget | Data | Source | Poll interval |
|---|---|---|---|
| SEC+ countdown | Days remaining to April 20 2026, progress bar | Computed from date | On load |
| CertDrill weak topics | Topics < 70% accuracy, last drill date | exam-summary.md | 60s |

---

## Control Actions

| Action | Container/Service | Safety |
|---|---|---|
| Start container | Any stopped container | Button disabled during request (HTMX hx-disable) |
| Stop container | Any running container | Confirm dialog required for protected containers |
| Pause Pihole | pihole-v6-unbound | Shows current state before toggle |
| Resume Pihole | pihole-v6-unbound | Same |

### Protected containers (confirm dialog before stop)
- pihole-v6-unbound
- Nginx-Proxy-Manager
- Unraid-Cloudflared-Tunnel
- ops-dashboard (itself — also should prevent self-stop)

---

## Containers to Monitor

| Container | Purpose | Notes |
|---|---|---|
| n8n | Automation workflows | Show last execution status |
| postgresql16 | Shared DB | Up/down only |
| pihole-v6-unbound | DNS + ad blocking | Full stats widget |
| Nginx-Proxy-Manager | Reverse proxy + SSL | Up/down — protected |
| Unraid-Cloudflared-Tunnel | Cloudflare tunnel | Up/down — protected |
| nextcloud | File storage | Up/down |
| whatsapp-csv-service | Father's custom app | Up/down |
| ollama | Local LLM (offline) | Start/stop — currently exited |
| open-webui | UI for ollama (offline) | Start/stop — currently exited |
| ops-dashboard | This dashboard | Show but prevent self-stop |

### Containers being removed from server (do NOT include in dashboard)
- homarr
- homepage
- Jellyfin, Sonarr, Radarr, Jellyseerr, Prowlarr
- OpenClaw

---

## Security

| Risk | Mitigation | SEC+ concept |
|---|---|---|
| Docker socket = root access | docker-socket-proxy — whitelist only list/start/stop | Least privilege (Domain 1) |
| Public dashboard with control actions | Cloudflare Access Zero Trust — email OTP required | Zero Trust (Domain 1) |
| Pihole token + n8n API key | .env file, never committed, Docker env vars | Secrets management (Domain 4) |
| CSRF on control actions | HTMX + Cloudflare Access adds auth layer | Session management (Domain 1) |
| Dashboard stops itself | Prevent stop action on own container ID | Availability (CIA triad) |
| Service unavailable | Each widget handles its own error state — no page crash | Availability (CIA triad) |

---

## Deployment

### docker-compose.yml
```yaml
version: "3.8"

services:
  docker-socket-proxy:
    image: tecnativa/docker-socket-proxy
    container_name: docker-socket-proxy
    environment:
      - CONTAINERS=1
      - POST=1
      - ALLOW_START=1
      - ALLOW_STOP=1
      - ALLOW_RESTARTS=1
      - IMAGES=0
      - VOLUMES=0
      - NETWORKS=0
      - EXEC=0
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock:ro
    restart: unless-stopped

  ops-dashboard:
    build: .
    container_name: ops-dashboard
    ports:
      - "8010:8010"
    env_file: .env
    volumes:
      - /var/local/emhttp:/emhttp:ro
      - /mnt/user/appdata/certdrill/output:/certdrill-output:ro
    depends_on:
      - docker-socket-proxy
    restart: unless-stopped
```

### .env (never commit)
```
DOCKER_HOST=tcp://docker-socket-proxy:2375
PIHOLE_URL=http://<pihole-ip>/api
PIHOLE_TOKEN=<pihole-api-token>
N8N_URL=http://<n8n-ip>:5678
N8N_API_KEY=<n8n-api-key>
EXAM_DATE=2026-04-29
```

### Nginx Proxy Manager entry
- Domain: `dash.nazarickhq.xyz`
- Scheme: `http`
- Forward hostname: Unraid IP or `ops-dashboard`
- Forward port: `8010`
- SSL: wildcard cert `*.nazarickhq.xyz`
- Websocket support: off

### Cloudflare Access policy
- Application: `dash.nazarickhq.xyz`
- Policy: Allow — Saleh's email only
- Auth: One-time PIN to email

---

## Build Phases

### Phase 1 — Shell + Docker widget (Day 1)
- FastAPI app skeleton with `/health` endpoint
- Jinja2 base template (dark theme, 3-row grid layout)
- Docker container list widget — name, status, uptime (read-only first)
- Connect to docker-socket-proxy via Docker Python SDK
- Dockerfile + docker-compose.yml
- Deploy to Unraid, verify accessible at port 8010

### Phase 2 — Controls + Pihole (Day 2)
- Start/stop buttons on Docker widget (HTMX hx-post)
- Protected container confirm dialogs
- Pihole stats widget (queries, blocked, %)
- Pihole pause/resume toggle
- Error handling: each widget shows "Unreachable" on failure

### Phase 3 — Unraid + n8n (Day 3)
- Unraid array widget (parse var.ini + disks.ini)
- n8n widget (active count, last 5 executions)
- All widgets fully error-handled

### Phase 4 — Study section + go live (Day 4)
- SEC+ countdown widget (days remaining + progress bar)
- CertDrill weak topics widget (reads exam-summary.md)
- Cloudflare Access policy configured
- NPM proxy host entry created
- Full test from public URL

---

## Before Starting — Verify These First

1. **Pihole v6 API** — from Unraid terminal: `curl http://<pihole-ip>/api/stats/summary` — confirm endpoint and auth method
2. **n8n API** — `curl http://<n8n-ip>:5678/api/v1/executions -H "X-N8N-API-KEY: <key>"` — confirm response shape
3. **var.ini format** — `cat /var/local/emhttp/var.ini` and `cat /var/local/emhttp/disks.ini` — save copies for offline parsing
4. **Certdrill on Unraid** — study widgets require certdrill deployed to Unraid first (lab BRIEF Phase 3.7)
5. **Port 8010 free** — confirm nothing else on Unraid is using 8010

---

## Port
`8010` — chosen to avoid conflict with news-reader (8003) and certdrill (8004)

---

## Current Status

- [x] Plan finalized
- [x] Container list confirmed from live server
- [x] Plan reviewed by Opus agent
- [x] Design system defined (dark navy, glassmorphism, Kalam + JetBrains Mono, crimson accent)
- [x] NazarickHQ brand established — logo direction chosen (geometric N + crown, navy/crimson)
- [x] Logo preview HTML created — N mark extracted from AI-generated SVG, used in navbar
- [x] Pre-build verification (Pihole API confirmed no-auth, n8n API confirmed, var.ini/disks.ini format confirmed, port 8010 free)
- [x] Phase 1 — Shell + Docker widget (deployed to Unraid 2026-04-07, live at 192.168.3.150:8010)
- [x] Phase 2 — Controls + Pihole (deployed to Unraid 2026-04-07)
- [x] Phase 3 — Unraid + n8n (deployed to Unraid 2026-04-07)
- [x] Phase 4 — Study section + go live (deployed 2026-04-08, live at 192.168.3.150:8010)
- [x] Phase 5 — Design overhaul (complete — see build log 2026-04-08)
- [x] Phase 6 — Polish pass (complete — see build log 2026-04-08 polish)
- [x] Phase 7 — Quick-links refactor (3 grouped link widgets + small Docker status + right-drawer controls, 2026-04-24)
- [x] Phase 8 — Observability batch (uptime monitor, SYSTEM load/mem/temp, SSL cert expiry, Docker image updates, Ollama, qBit downloads, Nextcloud storage, 2026-04-24)
- [x] Tower nav button → `tower.nazarickhq.xyz`
- [x] Tagline spacing equalized (24/24)
- [x] SEC+ countdown swapped to AWS SAA (June 11, 2026) — env-driven via EXAM_LABEL/EXAM_DATE/STUDY_START
- [x] CertDrill widget removed from grid (stale post-SEC+ pass; code still present)
- [x] PWA install — manifest + service worker, installable to phone home screen

## Context for future work

> Full Opus design spec: `D:/claude/lab/ops-dashboard/docs/design-review-phase5.md`
> Final implementation spec: `D:/claude/lab/ops-dashboard/docs/phase5-final-implementation.md`
> Future plans assessment: `D:/claude/lab/ops-dashboard/docs/future-plans-assessment.md`
> Container URL map: `D:/claude/lab/ops-dashboard/app/container_urls.py`
> Quick-links config: `D:/claude/lab/ops-dashboard/app/quick_links.py`
> Icon set: `D:/claude/lab/ops-dashboard/app/static/icons/*.mono.svg` (dashboard-icons monochromed)

**Pending (need manual step before coding):**
- **Jellyfin now-playing widget** — create API key at `jellyfin.nazarickhq.xyz` → Admin → API Keys → set `JELLYFIN_API_KEY` in inner `.env`, then widget boilerplate can go in
- **Immich storage widget** — same flow at `photos.nazarickhq.xyz` → Account Settings → API Keys → `IMMICH_API_KEY`
- **Background change** (Saleh mentioned wanting to revisit)
- From `docs/future-plans-assessment.md`: equal-split middle row (deferred — content-fit argument still stands)

---

## Build Log

### 2026-04-24 — Quick-links refactor + observability batch + PWA

Big day — two batches shipped end-to-end to `ops.nazarickhq.xyz`.

**Batch A — quick-links refactor:**
- Removed the big Docker container list widget (too noisy; user wanted at-a-glance + drill-down)
- Added small `DOCKER` status widget showing "X/Y" running + click-to-open right-side drawer with the full container list + start/stop controls (reuses `widgets/containers.html`)
- Added 3 grouped link widgets — Infrastructure (NPM, n8n, pi-hole), Media (jellyfin, qBit, grab), Personal (cloud, photos, vault, certdrill)
- Icons: pulled from `homarr-labs/dashboard-icons`, stripped of brand colors (monochromed to `currentColor`) via `scripts/monochrome_icons.py`. Light slate default → crimson on hover. Stored at `app/static/icons/*.mono.svg`
- qBit tile was returning "Unauthorized" when clicked from ops-dashboard (qBit CSRF rejects foreign Referers) — added `rel="noreferrer"` to all link tiles, now works
- Removed `jellyfin` from `EXCLUDED_CONTAINERS` in `docker_client.py` — was hidden for old big-list noise reasons, now needs to be visible so its tile ungreys

**Batch B — observability:**
- **Uptime monitor** (`widgets/uptime.html` + `uptime_client.py`) — async httpx HEAD (with GET fallback on 405/501) to every public `*.nazarickhq.xyz`, 30s cache, classifies up/slow/auth/down. Self-check removed (would block the index render for 12s waiting on its own response)
- **SYSTEM widget** — load/memory/temp tiles. Reads host `/host/proc/loadavg`, `/host/proc/meminfo`, `/host/sys/class/hwmon/*/temp*_input`. Mounted via compose `/proc:/host/proc:ro` + `/sys:/host/sys:ro`
- **SSL CERTS widget** — parses `openssl x509 -enddate` for every cert in NPM's letsencrypt dir. Added `openssl` to Dockerfile. Must mount parent `letsencrypt/` dir (not just `live/`) because Let's Encrypt uses symlinks to `archive/`
- **IMAGE UPDATES widget** — age-based staleness: >30d stale, >90d very_stale. Requires socket-proxy `IMAGES=1`. Skips locally-built images (ops-dashboard, grab, certdrill, etc.)
- **OLLAMA widget** — native Ollama API via host gateway `192.168.3.150:11434`; shows loaded models + VRAM, or "no models loaded"
- **DOWNLOADS widget (qBit)** — WebUI API with SID cookie, top 8 active torrents with progress bar/ETA, totals in footer
- **NEXTCLOUD widget** — OCS user provisioning API for quota/usage; graceful "set credentials" message if `.env` missing
- **Scrollable lists** — 280px max-height + crimson themed scrollbars on updates/ssl/qbit/drawer lists so tall lists don't blow out row heights

**Small wins:**
- **Tower button** in navbar right zone → `https://tower.nazarickhq.xyz/`
- **Tagline spacing** equalized to `padding: 24px 0 12px`
- **AWS SAA countdown** replacing SEC+; env-driven via `EXAM_LABEL`, `EXAM_DATE`, `STUDY_START`
- **CertDrill widget** removed from grid (kept route + template for later)
- **PWA install** — `manifest.webmanifest` + `sw.js` + meta tags; installable via Safari Share → Add to Home Screen or Chrome ⋮ → Install app

**Deploy mechanics:**
- Previously confused `/mnt/user/appdata/ops-dashboard/` vs `/mnt/user/appdata/ops-dashboard/ops-dashboard/` — the nested path is the real deploy dir. The inner `.env` is what compose reads, NOT the stale outer one. Noted in memory.
- Image is baked (no live bind mount on the running container despite compose declaring one) so every change requires `docker-compose up -d --build` from the deploy dir. Socket proxy also recreated this session (IMAGES=1 change).
- New compose mounts: `/proc:/host/proc:ro`, `/sys:/host/sys:ro`, `/mnt/user/appdata/Nginx-Proxy-Manager-Official/letsencrypt:/ssl-certs:ro`
- Added deps: `openssl` CLI in Dockerfile

---

### 2026-04-15 — NPM domain wiring (ops-dashboard side)

Alongside grab's Phase 3b deploy, rolled out a batched NPM setup for every web-UI container and updated `container_urls.py` to the public HTTPS domains. Rebuilt ops-dashboard so its container widget links now open via Cloudflare Tunnel → NPM:

- `ops-dashboard` → `https://ops.nazarickhq.xyz`
- `n8n` → `https://n8n.nazarickhq.xyz`
- `grab` → `https://grab.nazarickhq.xyz`
- `jellyfin` → `https://jellyfin.nazarickhq.xyz`
- `nextcloud-app` → `https://cloud.nazarickhq.xyz`
- `immich_server` → `https://photos.nazarickhq.xyz`
- `certdrill` → `https://certdrill.nazarickhq.xyz`
- `Nginx-Proxy-Manager-Official` → `https://npm.nazarickhq.xyz`
- `qbittorrent` → `https://qbit.nazarickhq.xyz`
- `vaultwarden` → `https://vault.nazarickhq.xyz`
- `pihole-v6-unbound` → LAN/Tailscale only (http://100.121.223.61/admin) by choice — no public exposure

Also fixed Nextcloud's "untrusted domain" 400 by adding `cloud.nazarickhq.xyz` to `trusted_domains` + setting `overwrite.cli.url` / `overwriteprotocol=https` / `overwritehost=cloud.nazarickhq.xyz` via `occ`.

Architecture confirmed: `*.nazarickhq.xyz` → Cloudflared Tunnel (remotely managed, wildcard) → NPM on 192.168.3.150:443 → container. No Cloudflare Access layer — per-app auth only, same pattern as the pre-existing `vault.nazarickhq.xyz`.

### 2026-04-08 — Phase 6 polish pass

Additional polish and features built on top of Phase 5:

**Glassmorphism fix:**
- Root cause: `backdrop-filter: blur()` on a flat solid background blurs nothing — frosted effect was invisible
- Fix: added 3 large radial gradient blobs to `body` background (crimson top-left, navy bottom-right, mid-tone center) so blur has texture to smear
- Noise overlay: 0.05 → 0.15 opacity (now perceptible)
- Card surface: 4% → 7% white; border: 8% → 13% white; blur: 8px → 16px
- Glow-nominal: replaced black-on-black shadow with stronger drop shadow + inset 1px top highlight (simulates glass edge catching light)

**Container links:**
- Created `app/container_urls.py` — Python dict mapping container name → URL (Phase 2: swap Tailscale IPs for NPM domains)
- Running containers with a URL: `.container-middle--linked` class + `data-url` attribute; delegated JS click handler opens in new tab
- Stopped containers: no link, no pointer cursor
- Active links: ops-dashboard (8010), n8n (5678). Others cleared until NPM configured.

**Hover polish:**
- `.container-middle` transition: 0.15s → 0.3s ease
- Added `transform: translateY(-2px)` bob-out lift on hover

**Grid reorder:**
- Row 1: Drill Status ×2 + Exam ×1 (study section first)
- Row 2: Pihole ×1 + n8n ×2
- Row 3: Docker ×2 + Vault ×1

**Other fixes this session:**
- "The Tomb Never Sleeps" tagline: moved below navbar in base.html, 28px Kalam gradient
- Navbar logo centered
- SEC+ countdown: EXAM label inside widget, date in Kalam white, card flex-column for true vertical centering
- Docker row hover: `.container-middle` wrapper excludes dot + button from highlight, rounded, smooth
- Exam widget: `display:flex; flex-direction:column` + `flex:1` on widget-content — truly vertically centered

### 2026-04-06 — Plan finalized

Decided to build a personal ops dashboard to replace Homepage and Homarr. Plan finalized via:
1. Live Docker container list pulled from Unraid (100.121.223.61)
2. Container map confirmed — 10 containers to monitor, 5 media stack containers + homarr + homepage + OpenClaw to remove
3. Full plan drafted, reviewed by Opus agent
4. Security gaps identified: Docker socket proxy required, Cloudflare Access for auth

**Key decisions from Opus review:**
- docker-socket-proxy mandatory (raw socket mount too dangerous for public-facing container)
- Cloudflare Access for auth (zero code, already have tunnel, Zero Trust model)
- Python 3.12-slim in Docker (not 3.14 — wheel compatibility)
- HTMX polling per widget (10–60s intervals depending on widget)
- Each widget handles its own error state independently

### 2026-04-07 — Phase 1 complete + deployed

Built full Phase 1 and deployed to Unraid:
- FastAPI + Jinja2 + HTMX app skeleton
- Docker widget polling every 10s — shows all containers with status + uptime
- N mark extracted from AI-generated SVG, placed in navbar alongside wordmark
- Deployed to `/mnt/user/appdata/ops-dashboard/ops-dashboard/` on Unraid
- docker-compose stack: docker-socket-proxy + ops-dashboard
- **Bug fixed:** `DOCKER_HOST` in .env was being picked up by docker-compose itself — moved to `environment:` block in compose file instead

**Live at:** `http://192.168.3.150:8010`

### 2026-04-07 — Phase 2 complete + deployed

Built Phase 2 and deployed to Unraid:
- Start/stop buttons on Docker widget with HTMX hx-post
- Protected container confirm dialogs (pihole, NPM, cloudflared, ops-dashboard)
- ops-dashboard stop button disabled (prevents self-stop)
- Pihole stats widget: queries today, blocked count, % blocked, active clients, blocklist size
- Pihole pause/resume toggle
- All widgets independently error-handled ("Unreachable" on failure)
- **Bug fixed:** SCP nested `app/app/` — files landed in wrong directory, fixed with `cp -r app/app/. app/ && rm -rf app/app`
- **Volume mount added:** `./app:/app/app` + uvicorn `--reload` — future deploys are SCP only, no rebuild

**Deployed via:** `docker-compose up -d --build`

### 2026-04-07 — Phase 3 complete + deployed

Built Phase 3 and deployed to Unraid:
- Unraid array widget: parses `/emhttp/var.ini` + `/emhttp/disks.ini`, shows array state, parity/data/cache disks with temps and status, parity sync progress bar
- n8n widget: active workflow count + last 5 executions with status dots and relative timestamps
- Layout reorganized into 2 rows: Docker+Unraid (infrastructure), Pihole+n8n (network & automation)
- **Bug fixed:** `disks.ini` uses non-standard `["section"]` syntax — configparser fails silently. Replaced with custom `_parse_ini()` using regex for section headers
- **Bug fixed:** n8n `workflowData.name` not returned with `includeData=false` — fixed by fetching all workflows first and building a `workflowId → name` lookup map
- **Cleanup:** removed excluded containers (homarr, homepage, OpenClaw, jellyfin, sonarr, radarr, jellyseerr, prowlarr) from Docker widget; removed redundant status badge (dot already shows status)

**Next:** Phase 4 — SEC+ countdown widget, CertDrill weak topics widget, Cloudflare Access, NPM proxy → go live at dash.nazarickhq.xyz
**Blocker:** CertDrill must be deployed to Unraid before weak topics widget works

### 2026-04-08 — Phase 5 design overhaul complete

Full Phase 5 redesign implemented via two Opus orchestrator agents + multiple polish passes:

**Phase 5A–E (first Opus pass):**
- New 3-column CSS grid with named areas (docker×2, n8n×2, certdrill×2, exam×1, unraid×1, pihole×1)
- Dynamic card states: `card--nominal/warning/critical` with borders + glows driven by server state
- Typography overhaul: Inter body, Kalam hero numbers, JetBrains Mono data values
- Docker widget: flex rows, aggregate counter in header, `.btn-power` 28px circles with inline confirm
- Pihole toggle: fixed auth (Pi-hole v6 requires session SID via POST `/api/auth` for writes)
- SEC+ countdown: 88px Kalam hero, centered fill layout
- CertDrill: topic accuracy bars with badge grid (CRIT/WEAK/LOW), empty span placeholder for alignment
- HTMX shimmer, content swap transitions, brand empty states, crimson accent line at page top

**Phase 5F (second Opus pass — final implementation spec):**
- n8n widget: table → flex rows (`.n8n-exec-list` / `.n8n-exec-row`)
- Unraid: PARITY/DATA/CACHE badges on disk groups, all inline styles removed
- CertDrill: `badge-weak` class replaces inline `opacity: 0.8`
- Noise overlay: 0.035 → 0.05 opacity; row hover: 0.04 → 0.06
- Utility classes added: `.text-amber`, `.text-right`, `.text-italic`, `.text-dim`, `.mb-8`, `.mb-12`, `.ml-6`
- Tablet breakpoint: 1100px collapses to 2-column

**Polish pass (manual):**
- "The Tomb Never Sleeps" tagline: 28px Kalam gradient (white→crimson), between navbar and grid in base.html
- Navbar logo: centered horizontally
- SEC+ EXAM label moved inside countdown widget, above the hero number (22px Kalam)
- Exam date: Kalam 19px white (not muted mono)
- Docker row hover: `.container-middle` wrapper — highlight excludes status dot + power button, 6px border-radius, 0.15s transition
- Exam widget: `display:flex; flex-direction:column` on card + `flex:1` on widget-content → truly vertically centered

**Deployment note:** App code is baked into Docker image (no /app volume mount). Every code change requires `docker-compose up -d --build`.

### 2026-04-06 — Design system + NazarickHQ brand

Defined full design system and personal brand identity:
- Design: dark navy (#080B14) + glassmorphism cards + subtle noise texture + crimson (#DC2626) accent
- Inspired by raycast.com — modern dark SaaS + indie feel + spacious layout
- Typography: Kalam (headers) + JetBrains Mono (data/body)
- Brand name: NazarickHQ (from Overlord anime — Great Tomb of Nazarick)
- Logo direction: geometric N mark with 3-point crown, navy left / crimson right split
- Logo preview HTML created at `logo-preview.html` — loads Kalam + JetBrains Mono from Google Fonts
- N mark SVG geometry is incorrect — needs to be rebuilt from scratch next session
- Personal site (nazarickhq.xyz) planned with same design system — parked until dashboard ships
