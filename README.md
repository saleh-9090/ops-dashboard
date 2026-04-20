# Ops Dashboard

A self-hosted infrastructure monitoring and control dashboard built to replace commercial homelab tools (Homepage, Homarr). Provides real-time visibility into Docker containers, DNS filtering, NAS array health, and workflow automation from a single pane of glass -- secured end-to-end with a Zero Trust architecture that exposes zero public ports.

**Live at:** `ops.nazarickhq.xyz` (behind Cloudflare Access)

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-latest-009688)
![HTMX](https://img.shields.io/badge/HTMX-live%20polling-purple)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)
![License](https://img.shields.io/badge/License-MIT-green)

---

## Security Architecture

Security is the core design constraint, not an afterthought. Every layer enforces least privilege and defense in depth.

```
                        ┌──────────────────────────────────┐
                        │         Cloudflare Edge          │
                        │  ┌────────────────────────────┐  │
  Internet ──────────►  │  │  Cloudflare Access (ZT)    │  │
                        │  │  Email OTP authentication   │  │
                        │  └────────────┬───────────────┘  │
                        │               │                  │
                        │  ┌────────────▼───────────────┐  │
                        │  │  Cloudflare Tunnel          │  │
                        │  │  No open inbound ports      │  │
                        │  └────────────┬───────────────┘  │
                        └───────────────┼──────────────────┘
                                        │ Outbound-only tunnel
                        ┌───────────────▼──────────────────┐
                        │  Nginx Proxy Manager             │
                        │  Wildcard SSL (*.nazarickhq.xyz) │
                        │  TLS termination + routing       │
                        └───────────────┬──────────────────┘
                                        │
                        ┌───────────────▼──────────────────┐
                        │  Ops Dashboard (FastAPI :8010)   │
                        │  ┌────────────────────────────┐  │
                        │  │ Docker Socket Proxy        │  │
                        │  │ (Tecnativa)                │  │
                        │  │ Whitelisted: list, start,  │  │
                        │  │ stop ONLY                  │  │
                        │  │ Blocked: exec, volumes,    │  │
                        │  │ networks, images, builds   │  │
                        │  └────────────────────────────┘  │
                        └──────────────────────────────────┘
```

| Threat | Mitigation | Principle |
|---|---|---|
| Docker socket = root-equivalent access | Tecnativa docker-socket-proxy with granular allowlist (containers: read/start/stop only; exec, volumes, networks, images all denied) | Least privilege |
| Dashboard exposed to the internet | Cloudflare Access Zero Trust -- email OTP, policy-based allow list | Zero Trust / identity-aware proxy |
| Open inbound ports on the host | Cloudflare Tunnel -- outbound-only connection, no firewall rules needed | Reduced attack surface |
| API keys and tokens in plaintext | `.env` file excluded from VCS, injected via Docker environment variables | Secrets management |
| CSRF on container control actions | Cloudflare Access session layer + HTMX request headers | Session integrity |
| Dashboard stops its own container | Self-stop explicitly blocked in application logic | Availability (CIA triad) |
| Single widget failure cascades | Each widget fetches independently with isolated error handling -- one failure never crashes the page | Fault isolation |

---

## What It Monitors

| Widget | Data Source | Capabilities | Poll Interval |
|---|---|---|---|
| **Docker Containers** | Docker Engine API via socket proxy | Status, uptime, start/stop controls, deep-links to container web UIs | 10s |
| **Unraid Array** | `/var/local/emhttp/var.ini` + `disks.ini` (read-only mount) | Array state, per-disk temps, parity/data/cache health, parity sync progress | 60s |
| **Pi-hole DNS** | Pi-hole v6 REST API | Queries today, blocked count, block percentage, pause/resume toggle | 30s |
| **n8n Workflows** | n8n REST API | Active workflow count, last 5 execution statuses with timestamps | 30s |
| **Cert Exam Countdown** | Computed from env var | Days remaining, progress bar | On load |
| **CertDrill Weak Topics** | `exam-summary.md` (read-only volume mount) | Topics below accuracy threshold, severity badges | 60s |

**Container controls** include safety rails: protected containers (Pi-hole, Nginx Proxy Manager, Cloudflare Tunnel, the dashboard itself) require confirmation before stopping, and the dashboard prevents stopping its own container entirely.

---

## Tech Stack

| Layer | Technology | Rationale |
|---|---|---|
| **Backend** | Python 3.12 + FastAPI | Async HTTP, native Docker SDK, minimal footprint |
| **Frontend** | Jinja2 templates + HTMX | Server-rendered HTML with live polling -- no JavaScript framework, no build step, no client-side state management |
| **Styling** | Custom CSS (glassmorphism dark theme) | Purpose-built dark UI with dynamic card states (nominal/warning/critical) driven by backend health checks |
| **Container Runtime** | Docker Compose | Two-service stack: socket proxy + dashboard |
| **Docker Access** | Tecnativa docker-socket-proxy | TCP proxy with granular API endpoint filtering |
| **Auth** | Cloudflare Access (Zero Trust) | Identity-aware proxy -- no auth code in the application |
| **Networking** | Cloudflare Tunnel + Nginx Proxy Manager | Outbound-only tunnel with wildcard TLS termination |
| **Reverse Proxy** | Nginx Proxy Manager | Wildcard SSL certificate, per-service routing |

### Why HTMX

Each widget is an independent HTMX fragment that polls its own endpoint at a tuned interval. The server returns ready-to-render HTML partials -- no JSON serialization/deserialization, no frontend state synchronization, no WebSocket complexity. A widget failure returns an error-state HTML fragment rather than breaking the entire page.

```
HTMX polling loop (per widget):
  Browser ──GET /api/widgets/containers──► FastAPI
  Browser ◄──rendered HTML partial────────  FastAPI
  (swap innerHTML, repeat every 10s)
```

---

## Project Structure

```
ops-dashboard/
├── app/
│   ├── main.py                 # FastAPI routes + health state computation
│   ├── docker_client.py        # Docker SDK wrapper via socket proxy
│   ├── pihole_client.py        # Pi-hole v6 REST API client
│   ├── unraid_client.py        # Unraid ini parser (var.ini + disks.ini)
│   ├── n8n_client.py           # n8n execution/workflow API client
│   ├── study_client.py         # Exam countdown + CertDrill parser
│   ├── container_urls.py       # Container name → public URL mapping
│   ├── static/
│   │   ├── style.css           # Glassmorphism theme + responsive grid
│   │   └── favicon.svg
│   └── templates/
│       ├── base.html           # Layout shell (navbar, grid, fonts)
│       ├── index.html          # Widget grid with HTMX polling attributes
│       └── widgets/
│           ├── containers.html
│           ├── pihole.html
│           ├── unraid.html
│           ├── n8n.html
│           ├── study_countdown.html
│           └── study_certdrill.html
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── .env.example
```

---

## Deployment

### Prerequisites

- Docker and Docker Compose on the host (tested on Unraid 6.x)
- Cloudflare Tunnel configured for the domain
- Nginx Proxy Manager with wildcard SSL certificate

### Quick Start

```bash
# Clone and configure
git clone <repo-url> && cd ops-dashboard
cp .env.example .env
# Edit .env with your Pi-hole URL/token, n8n API key, exam date

# Deploy
docker compose up -d
```

### docker-compose.yml

```yaml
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
      - IMAGES=0          # Denied
      - VOLUMES=0         # Denied
      - NETWORKS=0        # Denied
      - EXEC=0            # Denied
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock:ro
    restart: unless-stopped

  ops-dashboard:
    build: .
    container_name: ops-dashboard
    ports:
      - "8010:8010"
    env_file: .env
    environment:
      - DOCKER_HOST=tcp://docker-socket-proxy:2375
    volumes:
      - /var/local/emhttp:/emhttp:ro      # Unraid array stats
      - /path/to/certdrill/output:/certdrill-output:ro
    depends_on:
      - docker-socket-proxy
    restart: unless-stopped
```

### Environment Variables

```
PIHOLE_URL=http://<pihole-ip>/api
PIHOLE_TOKEN=<pihole-api-token>
N8N_URL=http://<n8n-ip>:5678
N8N_API_KEY=<n8n-api-key>
EXAM_DATE=2026-04-29
```

---

## Design Decisions

- **Stateless** -- no database. All data is fetched live from external sources on each poll cycle. The dashboard is disposable and rebuildable in seconds.
- **Widget isolation** -- every widget has its own API endpoint, polling interval, and error boundary. A Pi-hole outage does not affect Docker container visibility.
- **Dynamic card states** -- cards shift between `nominal`, `warning`, and `critical` visual states based on computed health logic (e.g., protected container down = critical, recent n8n failure = warning).
- **Read-only mounts** -- Unraid system files and CertDrill output are mounted read-only. The dashboard observes but cannot modify host state outside of Docker container lifecycle operations.
- **No auth in the application** -- authentication is fully offloaded to Cloudflare Access. The application trusts the network layer, reducing code surface and eliminating credential storage.
