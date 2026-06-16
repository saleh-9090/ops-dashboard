"""Render the live dashboard HTML with mock data for static preview."""
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "app" / "templates"
STATIC = ROOT / "app" / "static"
ICONS = STATIC / "icons"
OUT = ROOT / "docs" / "dashboard-preview.html"

env = Environment(
    loader=FileSystemLoader(str(TEMPLATES)),
    autoescape=select_autoescape(["html"]),
)
env.cache = None


def load_icon(slug):
    if slug is None:
        return None
    p = ICONS / f"{slug}.mono.svg"
    return p.read_text(encoding="utf-8") if p.exists() else None


# ---- mock link groups ----
LINK_GROUPS = [
    ("Infrastructure", [
        ("NPM",     "https://npm.nazarickhq.xyz",     "nginx-proxy-manager", "running"),
        ("n8n",     "https://n8n.nazarickhq.xyz",     "n8n",                 "running"),
        ("Pi-hole", "http://100.121.223.61/admin",    "pi-hole",             "running"),
    ]),
    ("Media", [
        ("Jellyfin", "https://jellyfin.nazarickhq.xyz", "jellyfin",    "running"),
        ("qBit",     "https://qbit.nazarickhq.xyz",     "qbittorrent", "running"),
        ("Grab",     "https://grab.nazarickhq.xyz",     None,          "running"),
    ]),
    ("Personal", [
        ("Cloud",     "https://cloud.nazarickhq.xyz",    "nextcloud",   "running"),
        ("Photos",    "https://photos.nazarickhq.xyz",   "immich",      "running"),
        ("Vault",     "https://vault.nazarickhq.xyz",    "vaultwarden", "running"),
        ("CertDrill", "https://certdrill.nazarickhq.xyz", None,         "stopped"),
    ]),
]


link_groups = []
for name, rows in LINK_GROUPS:
    tiles = []
    for label, url, slug, status in rows:
        tiles.append({
            "label": label,
            "url": url,
            "status": status,
            "icon_svg": load_icon(slug),
            "letter": label[0] if slug is None else None,
        })
    link_groups.append({"group_name": name, "tiles": tiles})


ctx = {
    "greeting": "Afternoon watch.",
    # Docker
    "docker_state": "nominal",
    "docker_running": 22,
    "docker_total": 23,
    "docker_stopped": 1,
    "link_groups": link_groups,
    # Unraid
    "unraid_state": "nominal",
    "unraid_array_ok": True,
    # Pihole
    "pihole_state": "nominal",
    "pihole_blocking": True,
    # n8n
    "n8n_state": "nominal",
    "n8n_active": 4,
    # Exam
    "exam_state": "nominal",
    # CertDrill
    "certdrill_state": "nominal",
    "certdrill_last": "2h ago",
}


rendered_index = env.get_template("index.html").render(**ctx)

# Inline the CSS + replace /static/ URLs + stub HTMX so widgets don't vanish
css = (STATIC / "style.css").read_text(encoding="utf-8")

# Wrap rendered index into a standalone page
# We need to grab its <body> content from the base template render — easier: render base with content block substituted.
# Instead just replace the external CSS link with inline style + strip hx-* attrs (keep the UI static).

# Read base.html and replace block content with rendered index
base_html = (TEMPLATES / "base.html").read_text(encoding="utf-8")

# The full render: pass through Jinja with the inherited block
full = env.get_template("index.html").render(**ctx)

# Use a minimal shell since we already rendered the full thing via inheritance
page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Dashboard Preview — NazarickHQ</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Kalam:wght@700&family=JetBrains+Mono:wght@400;600;700&display=swap" rel="stylesheet">
<style>
{css}

/* preview-only: stubs for widgets that normally load via HTMX */
.widget-content[hx-get]:empty::after {{
  content: 'loading…';
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--text-muted);
  padding: 8px 4px;
  display: block;
}}
</style>
<script>
  function openDockerDrawer() {{
    document.getElementById('docker-drawer').classList.add('drawer--open');
    document.getElementById('drawer-backdrop').classList.add('drawer-backdrop--open');
    document.body.classList.add('drawer-locked');
  }}
  function closeDockerDrawer() {{
    document.getElementById('docker-drawer').classList.remove('drawer--open');
    document.getElementById('drawer-backdrop').classList.remove('drawer-backdrop--open');
    document.body.classList.remove('drawer-locked');
  }}
  document.addEventListener('keydown', e => {{ if (e.key === 'Escape') closeDockerDrawer(); }});
</script>
</head>
<body>
  <div class="noise-overlay" aria-hidden="true"></div>
  <nav class="navbar">
    <div class="logo">
      <svg viewBox="297 369 180 259" width="22" height="32" xmlns="http://www.w3.org/2000/svg">
        <path fill="#0D1F3F" d="M297.467 433.718C313.29 443.046 331.451 453.141 346.194 463.835C360.437 474.167 374.656 485.846 388.541 496.762L388.478 542.2C369.92 527.474 350.844 513.48 332.215 498.85C331.724 529.424 332.33 560.839 332.101 591.554C321.323 585.522 308.057 576.618 297.412 569.845C297.636 524.747 296.82 478.597 297.467 433.718Z"/>
        <path fill="#931122" d="M441.913 455.106L477.006 433.184C477.175 478.714 476.659 524.611 477.17 570.078C468.086 576.351 458.906 582.484 449.633 588.473C430.476 574.221 407.295 555.346 388.478 542.2L388.541 496.762C406.455 509.941 423.831 524.083 441.826 537.115C442.662 510.74 442.02 481.686 441.913 455.106Z"/>
        <path fill="#0D1F3F" d="M359.986 532.673C369.4 539.851 378.908 546.905 388.507 553.833C405.79 567.176 423.151 580.417 440.59 593.556C435.498 597.756 393.07 626.899 388.607 628.062C379.387 622.889 368.505 615.325 359.521 609.418C359.429 583.835 359.584 558.252 359.986 532.673Z"/>
        <path fill="#931122" d="M388.507 553.833C405.79 567.176 423.151 580.417 440.59 593.556C435.498 597.756 393.07 626.899 388.607 628.062C387.869 604.601 388.511 577.571 388.507 553.833Z"/>
        <path fill="#0D1F3F" d="M388.57 369.65C388.429 387.579 388.884 406.281 388.42 424.031L344.819 449.346C328.936 440.719 313.39 431.653 297.519 423.048C297.438 410.826 297.419 398.604 297.461 386.381C302.135 388.235 323.919 400.597 329.993 403.791L330.06 418.904L339.508 421.555L356.923 411.465L356.921 392.564C366.924 385.116 378.297 376.552 388.57 369.65Z"/>
        <path fill="#931122" d="M388.57 369.65C398.329 376.423 408.799 384.978 418.387 392.261L418.417 411.264C424.297 414.973 429.456 417.936 435.556 421.282L444.573 417.795L444.506 403.4C454.749 397.778 467.17 391.271 477.051 385.229C477.087 396.785 476.72 411.523 477.283 422.824L432.476 449.604C417.748 441.161 403.157 432.37 388.42 424.031C388.884 406.281 388.429 387.579 388.57 369.65Z"/>
      </svg>
      <span class="wordmark">Nazarick<span class="wordmark-accent">HQ</span></span>
    </div>
  </nav>
  <h1 class="tomb-tagline">The Tomb Never Sleeps</h1>
  <main class="main-content">
{full}
  </main>
</body>
</html>
"""

OUT.write_text(page, encoding="utf-8")
print(f"Wrote {OUT}")
