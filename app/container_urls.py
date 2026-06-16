"""
Container URL map — public HTTPS via NPM (tunnel → *.nazarickhq.xyz → NPM → container).
Pi-hole stays LAN-only by choice; use Tailscale IP for it.
Empty string = no link (no web UI).
"""

TAILSCALE_IP = "100.121.223.61"

CONTAINER_URLS: dict[str, str] = {
    "ops-dashboard":                "https://ops.nazarickhq.xyz",
    "n8n":                          "https://n8n.nazarickhq.xyz",
    "grab":                         "https://grab.nazarickhq.xyz",
    "jellyfin":                     "https://jellyfin.nazarickhq.xyz",
    "nextcloud-app":                "https://cloud.nazarickhq.xyz",
    "immich_server":                "https://photos.nazarickhq.xyz",
    "certdrill":                    "https://certdrill.nazarickhq.xyz",
    "study-notes":                  "https://study.nazarickhq.xyz",
    "Nginx-Proxy-Manager-Official": "https://npm.nazarickhq.xyz",
    "qbittorrent":                  "https://qbit.nazarickhq.xyz",
    "vaultwarden":                  "https://vault.nazarickhq.xyz",
    "pihole-v6-unbound":            f"http://{TAILSCALE_IP}/admin",  # LAN/Tailscale only
    "open-webui":                   "",   # offline — configure when running
    "whatsapp-csv-service":         "",
    "ollama":                       "",   # API only — no web UI
    "postgresql16":                 "",   # no web UI
    "Unraid-Cloudflared-Tunnel":    "",   # no web UI
}
