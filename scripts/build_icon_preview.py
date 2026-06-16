"""Generate the icon-preview.html with inlined SVGs so it works over file://."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ICONS = ROOT / "app" / "static" / "icons"
OUT = ROOT / "docs" / "icon-preview.html"

TILES = [
    ("Infrastructure", [
        ("nginx-proxy-manager", "NPM",      "npm.nazarickhq.xyz"),
        ("n8n",                 "n8n",      "n8n.nazarickhq.xyz"),
        ("pi-hole",             "Pi-hole",  "100.121.223.61/admin"),
    ]),
    ("Media", [
        ("jellyfin",            "Jellyfin", "jellyfin.nazarickhq.xyz"),
        ("qbittorrent",         "qBit",     "qbit.nazarickhq.xyz"),
        (None,                  "Grab",     "grab.nazarickhq.xyz"),  # placeholder
    ]),
    ("Personal", [
        ("nextcloud",           "Cloud",    "cloud.nazarickhq.xyz"),
        ("immich",              "Photos",   "photos.nazarickhq.xyz"),
        ("vaultwarden",         "Vault",    "vault.nazarickhq.xyz"),
        (None,                  "CertDrill","certdrill.nazarickhq.xyz"),  # placeholder
    ]),
]


def svg_for(slug: str | None, label: str) -> str:
    if slug is None:
        letter = label[0]
        return f'<span class="placeholder-mark">{letter}</span>'
    return (ICONS / f"{slug}.mono.svg").read_text(encoding="utf-8")


def render_tiles(tiles):
    out = []
    for slug, label, url in tiles:
        svg = svg_for(slug, label)
        out.append(f'''    <div class="tile">
      <div class="icon">{svg}</div>
      <span class="name">{label}</span>
      <span class="url">{url}</span>
    </div>''')
    return "\n".join(out)


def render_group(title, tiles):
    return f'''  <div class="group-label">{title}</div>
  <div class="grid">
{render_tiles(tiles)}
  </div>
'''


GROUPS_HTML = "\n".join(render_group(t, tiles) for t, tiles in TILES)

HTML = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>NazarickHQ Icon Preview — dashboard-icons</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Kalam:wght@400;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
  :root {{
    --bg: #080B14;
    --navy: #0D1F3F;
    --crimson: #931122;
    --text: #F1F5F9;
    --text-dim: #64748B;
    --surface: rgba(255,255,255,0.04);
    --border: rgba(255,255,255,0.08);
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    padding: 48px 32px;
    background: var(--bg);
    background-image:
      radial-gradient(circle at 15% 20%, rgba(147,17,34,0.18), transparent 40%),
      radial-gradient(circle at 85% 80%, rgba(13,31,63,0.55), transparent 45%),
      radial-gradient(circle at 50% 50%, rgba(100,116,139,0.08), transparent 60%);
    color: var(--text);
    font-family: 'JetBrains Mono', monospace;
    min-height: 100vh;
  }}
  h1 {{
    font-family: 'Kalam', cursive;
    font-weight: 700;
    font-size: 42px;
    margin: 0 0 8px;
    background: linear-gradient(135deg, #F1F5F9, #931122);
    -webkit-background-clip: text;
    background-clip: text;
    color: transparent;
  }}
  .sub {{ color: var(--text-dim); margin: 0 0 12px; font-size: 14px; max-width: 780px; line-height: 1.6; }}
  .sub a {{ color: var(--crimson); }}

  .style-picker {{
    display: inline-flex;
    gap: 8px;
    margin: 24px 0 8px;
    padding: 6px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    backdrop-filter: blur(16px);
    flex-wrap: wrap;
  }}
  .style-picker button {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 12px;
    background: transparent;
    color: var(--text-dim);
    border: 0;
    padding: 8px 14px;
    border-radius: 8px;
    cursor: pointer;
    transition: all 0.2s ease;
  }}
  .style-picker button.active {{
    background: rgba(147,17,34,0.2);
    color: var(--text);
    box-shadow: inset 0 0 0 1px rgba(147,17,34,0.4);
  }}
  .style-picker button:hover:not(.active) {{ color: var(--text); }}

  .group-label {{
    font-family: 'Kalam', cursive;
    font-size: 24px;
    margin: 40px 0 16px;
    color: var(--text);
  }}
  .grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 20px;
    max-width: 1200px;
  }}
  .tile {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 22px 16px;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 10px;
    backdrop-filter: blur(16px);
    box-shadow: 0 8px 32px rgba(0,0,0,0.4), inset 0 1px 0 rgba(255,255,255,0.06);
    transition: transform 0.3s ease, border-color 0.3s ease;
    cursor: pointer;
  }}
  .tile:hover {{
    transform: translateY(-2px);
    border-color: rgba(147,17,34,0.4);
  }}

  .icon {{
    width: 56px; height: 56px;
    display: flex; align-items: center; justify-content: center;
  }}
  .icon svg {{ width: 100%; height: 100%; display: block; }}

  .tile .name {{ font-size: 13px; color: var(--text); font-weight: 500; }}
  .tile .url {{ font-size: 10px; color: var(--text-dim); letter-spacing: 0.02em; text-align: center; }}

  /* 1. Navy → Crimson on hover */
  body[data-style="hover"] .icon {{ color: var(--navy); transition: color 0.3s ease; }}
  body[data-style="hover"] .tile:hover .icon {{ color: var(--crimson); }}

  /* 2. Navy always */
  body[data-style="navy"] .icon {{ color: var(--navy); }}

  /* 3. Crimson always */
  body[data-style="crimson"] .icon {{ color: var(--crimson); }}

  /* 4. Light → Crimson on hover */
  body[data-style="light"] .icon {{ color: #CBD5E1; transition: color 0.3s ease; }}
  body[data-style="light"] .tile:hover .icon {{ color: var(--crimson); }}

  /* 5. Crimson badge */
  body[data-style="badge"] .icon {{
    background: var(--crimson);
    color: #F1F5F9;
    border-radius: 14px;
    padding: 10px;
    transition: background 0.3s ease;
  }}
  body[data-style="badge"] .tile:hover .icon {{ background: var(--navy); }}

  /* 6. Navy badge + crimson icon */
  body[data-style="badge-alt"] .icon {{
    background: var(--navy);
    color: var(--crimson);
    border-radius: 14px;
    padding: 10px;
    transition: all 0.3s ease;
  }}
  body[data-style="badge-alt"] .tile:hover .icon {{ background: var(--crimson); color: var(--navy); }}

  .placeholder-mark {{
    font-family: 'Kalam', cursive;
    font-size: 40px;
    line-height: 1;
  }}
</style>
</head>
<body data-style="light">
  <h1>NazarickHQ Icon Set</h1>
  <p class="sub">Icons pulled from <a href="https://github.com/homarr-labs/dashboard-icons">dashboard-icons</a>, stripped of brand colors so CSS <code>color</code> controls the fill. Click a style below to switch.</p>

  <div class="style-picker" role="tablist">
    <button data-pick="hover">Navy → Crimson hover</button>
    <button data-pick="navy">Navy only</button>
    <button data-pick="crimson">Crimson only</button>
    <button class="active" data-pick="light">Light → Crimson hover</button>
    <button data-pick="badge">Crimson badge</button>
    <button data-pick="badge-alt">Navy badge + crimson</button>
  </div>

{GROUPS_HTML}

  <p class="sub" style="margin-top:48px">
    <strong style="color:var(--text)">Placeholders:</strong>
    Grab and CertDrill aren't in dashboard-icons (custom apps) — shown with a Kalam letter. Swap in your own SVGs later.
  </p>

<script>
  document.querySelectorAll('.style-picker button').forEach(btn => {{
    btn.addEventListener('click', () => {{
      document.body.dataset.style = btn.dataset.pick;
      document.querySelectorAll('.style-picker button').forEach(b => b.classList.toggle('active', b === btn));
    }});
  }});
</script>
</body>
</html>
"""

OUT.write_text(HTML, encoding="utf-8")
print(f"Wrote {OUT}")
