# Phase 5 — Final Implementation Spec

> Generated from Opus design review + Saleh's decisions on 2026-04-08.
> Implement all items below. Do NOT change the tagline text or remove it.

---

## Saleh's decisions on Opus recommendations

- **3-column grid** → implement as spec'd
- **Tagline** → keep it prominent but reduce from 38px to ~28px. Keep Kalam, keep the gradient. NOT grayed out. Move it BELOW the navbar as a separate element (not inside `<nav>`).
- **Navbar logo** → center the NazarickHQ logo/wordmark horizontally in the navbar
- **Everything else** → implement as recommended (see full list below)

---

## Changes to implement

### 1. Navbar — center the logo
- `.navbar` currently uses `display: flex` left-aligned
- Center the logo: `justify-content: center`
- The logo SVG + wordmark should sit centered in the navbar

### 2. Tagline — move below navbar, resize
- Remove `.tomb-tagline` from inside `<main>` in `index.html`
- Add it BETWEEN `<nav>` and `<main>` in `base.html` as its own element
- Reduce font-size from 38px to ~28px
- Keep Kalam font, keep the gradient (white → crimson), keep `text-align: center`
- Padding: ~16px 0 20px (less vertical space now that it's smaller)

### 3. Grid — switch to 3-column
In `style.css`, `.dashboard-grid`:
```css
grid-template-columns: 1fr 1fr 1fr;
grid-template-areas:
  "docker  docker  unraid"
  "pihole  n8n     n8n"
  "exam    certdrill certdrill";
```
Docker spans 2 columns (more room for container list).
n8n spans 2 columns (more room for execution history).
CertDrill spans 2 columns (more room for topic bars).
Exam gets its own 1-column cell as a hero widget.

Update the tablet breakpoint (~1100px) to collapse to 2-column:
```css
@media (max-width: 1100px) {
  .dashboard-grid {
    grid-template-columns: 1fr 1fr;
    grid-template-areas:
      "docker  unraid"
      "pihole  n8n"
      "exam    certdrill";
  }
}
```

### 4. n8n widget — migrate from table to flex rows
Current: uses `.container-table` with `<table>/<tr>/<td>` structure.
Target: same `.container-row` flex pattern as the Docker widget.
- Each execution row: flex, space-between, `padding: 8px 0`, border-bottom on all but last
- Status dot on left, workflow name in middle, time right
- Use existing `.status-dot`, `.container-name`, `.stat-value--secondary` classes

### 5. Unraid — disk type badges
In `unraid.html`, add a `badge-neutral` badge to each disk row showing its type:
- Parity disks → `<span class="badge badge-neutral">PARITY</span>`
- Data disks → `<span class="badge badge-neutral">DATA</span>`
- Cache disks → `<span class="badge badge-neutral">CACHE</span>`

The `.badge-neutral` class already exists in CSS. Add it to each disk row in the header/name area.

### 6. Inline styles cleanup
Remove ALL inline `style=` attributes from templates. Replace with CSS classes.

**unraid.html inline styles to remove:**
- `style="margin-bottom: 8px"` → add a CSS class or use existing spacing
- `style="color: var(--amber)"` → use `.text-amber` or existing color class
- `style="margin-bottom: 12px"` → spacing class
- `style="background: var(--amber)"` on progress bar → add `.disk-bar--parity` or reuse `.disk-bar--warn`

**n8n.html inline styles to remove:**
- `style="text-align:right;"` on `<th>` → CSS class
- `style="margin-left:6px;"` on badges → CSS class or gap
- `style="font-style: italic;"` on empty message → CSS class

**study_certdrill.html:**
- `style="opacity:0.8;"` on WEAK badge → add `.badge-red--weak` modifier or handle in CSS

### 7. Noise overlay opacity
In `style.css`, increase `.noise-overlay` opacity from `0.035` to `0.05`.

### 8. Row hover opacity
In `style.css`, increase `--surface-row-hover` from `rgba(255,255,255,0.04)` to `rgba(255,255,255,0.06)`.

### 9. Exam widget — structural consistency
The exam widget currently has no `.widget-header` / `.widget-label` wrapper (it was removed when the SEC+ EXAM label was moved inside the countdown template).
The "SEC+ EXAM" label inside `.countdown-fill` as `.countdown-exam-label` (22px Kalam centered) is an intentional design decision — keep it as-is. No change needed here, this is already resolved.

---

## Files to modify

| File | Changes |
|---|---|
| `app/templates/base.html` | Center navbar logo; add tagline element between nav and main |
| `app/templates/index.html` | Remove tomb-tagline h1 (moved to base.html) |
| `app/static/style.css` | 3-col grid, tablet breakpoint, tagline resize, noise/hover tweaks, new utility classes for inline style removal |
| `app/templates/widgets/n8n.html` | Migrate table → flex rows |
| `app/templates/widgets/unraid.html` | Add disk type badges, remove inline styles |
| `app/templates/widgets/study_certdrill.html` | Remove inline opacity style |

---

## Deployment

The app code is baked into the Docker image (no volume mount for /app).
After all changes:
1. SCP all changed files to `/mnt/user/appdata/ops-dashboard/ops-dashboard/`
2. Run `docker-compose up -d --build` from that directory
3. Verify with `curl http://localhost:8010/`

SSH access from Git Bash on Windows:
```bash
/c/Windows/System32/wsl.exe -d Ubuntu -- bash -c "ssh -i ~/wsl2-to-unraid root@100.121.223.61 '<command>'"
```

SCP files from Git Bash (use WSL paths like `/mnt/d/claude/...`):
```bash
/c/Windows/System32/wsl.exe -d Ubuntu -- bash -c "scp -i ~/wsl2-to-unraid /mnt/d/claude/lab/ops-dashboard/app/... root@100.121.223.61:/mnt/user/appdata/ops-dashboard/ops-dashboard/app/..."
```

CSS cache bust: increment `?v=N` on the stylesheet link in `base.html` each time CSS changes.
