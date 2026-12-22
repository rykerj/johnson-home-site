# DEPLOY.md — OnRender deployment (private dashboard)

Card P1.5. The private Flask dashboard runs as a Render web service pointed
at this monorepo. Config lives in two places: `render.yaml` (repo root,
blueprint spec) and this document (manual creation + operations).

## What runs where

| Service        | Runtime          | Host              | Notes                          |
|----------------|------------------|-------------------|--------------------------------|
| Private app    | Python (gunicorn)| Render web service| This document                  |
| Public blog    | Astro static     | GitHub Pages      | Separate — card P4.2           |

## Service config (authoritative values)

- **Runtime:** Python
- **Root directory:** `private` (blueprint `rootDir`; manual creation: point the service at the repo and cd into `private/` for build/start)
- **Build command:** `pip install -r requirements.txt`
- **Start command:** `gunicorn app:app --bind 0.0.0.0:${PORT:-8000}`
  (Render injects `$PORT`; gunicorn must bind it explicitly)
- **Health check path:** `/health` (defined in `app/routes.py`)
- **Region:** oregon (change freely)
- **Plan:** starter (cheapest always-on; no free tier for new services)

## Environment variables

| Key                 | Value                  | Notes                                          |
|---------------------|------------------------|------------------------------------------------|
| `SECRET_KEY`        | (generated)            | Blueprint uses `generateValue: true`          |
| `AUTH_ENABLED`      | `true`                 | Tailscale-only auth; `false` bypasses         |
| `ALLOWED_CIDRS`     | `100.64.0.0/10`        | Tailscale CGNAT range                          |
| `AUTH_BYPASS_CIDRS` | `127.0.0.0/8,::1/128`  | localhost bypass for dev/health checks         |

Defaults match `app/__init__.py`; overriding any of them via the Render
dashboard or blueprint is all that's needed.

## Two ways to create the service

**A. Blueprint (preferred):** Ryker merges `develop` -> `main`, then in the
Render dashboard: New → Blueprint → select `rykerj/johnson-home-site` →
Render reads `render.yaml` and provisions `johnson-private-dashboard`.

**B. Manual:** New → Web Service → select the repo → set build/start
commands and env vars from the tables above → health check `/health`.

## Data persistence caveat (important)

`private/data/*.json` live in the git tree and are the source of truth.
Render's disk is **ephemeral** — a redeploy resets it, and writes made by
the live app vanish on restart. The proper fix is card **P2.4 (data
pipeline, git-based updates)**: the app commits data changes back to the
repo instead of relying on persistent disk. Until P2.4 lands, treat live
writes as scratch; edit data via the repo (or re-apply after deploy).

## Verifying a deploy

1. `curl https://<service>.onrender.com/health` → 200
2. `curl -I https://<service>.onrender.com/` → 200 (or 302/401 if auth is
   enabled and the request doesn't come from a Tailscale IP — expected;
   access via `tailscale` from the home network)
3. Pages: `/finances`, `/goals`, `/notes` render with data.

## First-deploy status

Config committed (P1.5). **First deploy verification needs Ryker**: either
his OnRender API token (CLI/API provisioning) or ~2 minutes of manual
service creation (option B). Card stays blocked until one of those happens.