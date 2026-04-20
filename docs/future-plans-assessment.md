# Future Plans — Opus Assessment
> Assessed 2026-04-08. Do not implement until Saleh confirms which items to proceed with.

---

## 1. Unraid Link — Logo or Button
**Verdict: Go with caveats**

Don't make the logo the link — clicking a logo and landing on Unraid instead of reloading the dashboard breaks a universal convention. Better: add a small server/tower icon button to the right side of the navbar. The navbar currently has only a centered logo, so this means switching to a 3-zone layout (left spacer / center logo / right button) — a trivial CSS change.

One note: if the dashboard is ever accessed externally via Cloudflare, the Unraid IP link will break. Not a blocker, just be aware.

---

## 2. Overlord-Themed Container Names + Subdomains
**Verdict: Needs more thought**

Display-name mapping is easy — add a `CONTAINER_DISPLAY_NAMES` dict alongside `container_urls.py`. No Docker containers need to be renamed.

Concern: you'll constantly need to translate "Demiurge" back to "n8n" when debugging logs or SSHing. This is an ops tool — cute names add friction. The widget labels already do the theming (SHIELD, VAULT, AUTOMATIONS, DRILL STATUS) — character names on top would be a second competing layer.

**Recommendation:** Do the subdomains with practical names (`n8n.nazarickhq.xyz`, `pihole.nazarickhq.xyz`). Skip Overlord names on the dashboard itself — the thematic labels already cover that identity.

---

## 3. Navbar Menu — Left and Right of Logo
**Verdict: Don't bother (yet)**

Single-page dashboard with no routes — nothing to navigate to. Adding menu items now means inventing things to put there. If you add actual pages later (settings, logs, study planner), build it then. The one exception: a clock or quick-access utility items could live in the navbar without being a full menu.

---

## 4. Middle Row Equal-Width (1.5× each)
**Verdict: Go — but it's a bigger change than it looks**

A 50/50 split can't be done in a strict 3-column named-area grid (named areas require whole column tracks). To do it properly, the grid needs to switch to **6 columns** — certdrill spans 4 + exam spans 2, pihole spans 3 + n8n spans 3, docker spans 4 + vault spans 2. Every row and breakpoint needs updating.

Also: n8n benefits from extra width (longer workflow names), while pihole's content is compact. The current 1:2 asymmetry matches the content better than equal split would.

---

## 5. Tagline Spacing — Equalize Above and Below
**Verdict: Go (trivial)**

Currently 16px above vs 32px below (20px tagline bottom padding + 12px main-content top padding) — noticeably bottom-heavy.

Fix: set `.tomb-tagline` padding to `24px 0 12px` — gives 24px above and 24px below. Pure CSS, nothing structural.

---

## Summary

| Idea | Verdict | Effort |
|---|---|---|
| Unraid link in navbar | Go (as icon button, not logo) | Trivial |
| Overlord names on dashboard | Skip — do practical subdomains instead | N/A |
| Practical NPM subdomains (n8n.nazarickhq.xyz etc.) | Go | Infrastructure only |
| Navbar menu | Wait until there are pages to link | — |
| Middle row equal split | Go, but requires 6-col grid refactor | Medium |
| Tagline spacing equalized | Go | Trivial |
