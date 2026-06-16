"""
Quick-links widget config — 3 grouped link widgets on the dashboard.
Each entry: (container_name, display_label, icon_slug_or_None).
icon_slug resolves to app/static/icons/<slug>.mono.svg — None renders a Kalam-letter placeholder.
"""
from pathlib import Path

ICONS_DIR = Path(__file__).parent / "static" / "icons"

LINK_GROUPS: list[tuple[str, list[tuple[str, str, str | None]]]] = [
    ("Infrastructure", [
        ("Nginx-Proxy-Manager-Official", "NPM",     "nginx-proxy-manager"),
        ("n8n",                          "n8n",     "n8n"),
        ("pihole-v6-unbound",            "Pi-hole", "pi-hole"),
    ]),
    ("Media", [
        ("jellyfin",                     "Jellyfin", "jellyfin"),
        ("qbittorrent",                  "qBit",     "qbittorrent"),
        ("grab",                         "Grab",     None),
    ]),
    ("Personal", [
        ("nextcloud-app",                "Cloud",    "nextcloud"),
        ("immich_server",                "Photos",   "immich"),
        ("vaultwarden",                  "Vault",    "vaultwarden"),
        ("certdrill",                    "CertDrill", None),
    ]),
]


def load_icon(slug: str | None) -> str | None:
    """Return inline SVG markup for a slug, or None if no icon."""
    if slug is None:
        return None
    path = ICONS_DIR / f"{slug}.mono.svg"
    if not path.exists():
        return None
    return path.read_text(encoding="utf-8")


def build_group_data(
    group_name: str,
    tiles: list[tuple[str, str, str | None]],
    container_status: dict[str, str],
    container_urls: dict[str, str],
) -> dict:
    """Return the render payload for one group widget."""
    rendered = []
    for container_name, label, icon_slug in tiles:
        rendered.append({
            "label": label,
            "url": container_urls.get(container_name, ""),
            "status": container_status.get(container_name, "unknown"),
            "icon_svg": load_icon(icon_slug),
            "letter": label[0] if icon_slug is None else None,
        })
    return {"group_name": group_name, "tiles": rendered}
