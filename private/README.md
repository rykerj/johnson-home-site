# private/ — Home Dashboard

Private Flask/FastAPI dashboard for the Johnson family. Three data domains:
**finances**, **goals**, and **notes**.

## What will live here (planned structure)

```
private/
├── app/          # Flask/FastAPI app skeleton: entrypoint, routes, templates
├── data/         # JSON/markdown data files for the three domains (flow through git)
├── ui/           # dashboard frontend assets
└── deploy/       # OnRender deploy config
```

- `app/` — Flask/FastAPI app skeleton (entrypoint, routes, templates).
- `data/` — data model files (JSON/markdown). These are edited by both Ryker (local
  edits) and Clizby (container edits); changes reach production as git pushes.
- `ui/` — dashboard UI (charts, goal trackers, notes views).
- `deploy/` — OnRender config.

## Deploy

- Hosted on **OnRender**, auto-deploy on git push.
- **Tailscale-only access** first (no public auth). Cloudflare Access is opt-in later.

## Status

Placeholder README only — the app itself is scaffolded in a later card (P1.2).