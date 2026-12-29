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

> **Resolved (card t_879cd68c, Dec 2026):** the compose path persists now —
> the app writes to `johnson-postgres` whenever `DATABASE_URL` is set
> (compose sets it); `private/data/*.json` remain the seed fixtures + local
> dev fallback. The git-commit-back idea is retired: the database is the
> store; git holds schema + fixtures. Verify with `scripts/check_db.py`.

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

> **Note (night 2026-12-23):** the deploy path pivoted to **Fork B —
> self-hosted compose** (`compose.yaml` at the repo root: `johnson-postgres`
> + `private` app on 8091, Tailscale-only). The Render section above
> documents the original P1.5 path; P1.5 + P4.1 were retired in that pivot.
> Compose is the current path — see `compose.yaml` and the Backups scripts.

## Tailscale access (P4.3)

The private dashboard is reached **only from the tailnet**:

- **Host:** the OnRender box (or any tailnet-joined machine) running
  `docker compose up -d` from the repo root.
- **Ports:** `postgres:17` listens on 5432/udp (container-internal); the
  app listens on **8091** (`ALLOWED_CIDRS=100.64.0.0/10`,
  `AUTH_BYPASS_CIDRS=127.0.0.0/8`).
- **From a tailnet device** (phone or desktop with Tailscale on):
  `http://<host-tailnet-ip>:8091` — e.g. `http://100.64.x.x:8091`.
  Phone test: open in mobile browser while on tailnet. Desktop test:
  same URL from a tailnet-joined laptop.
- **Auth behavior** (verified 2026-12-23, app booted with
  `AUTH_ENABLED=true ALLOWED_CIDRS=100.64.0.0/10 AUTH_BYPASS_CIDRS=127.0.0.0/8`):

  | X-Forwarded-For | Result |
  |---|---|
  | none (127.0.0.1) | 200 (localhost bypass) |
  | 100.64.1.1 | 200 (tailnet) |
  | 203.0.113.5 | 403 (public) |
  | 100.127.255.255 | 200 (in /10) |
  | 100.128.0.1 | 403 (just outside /10) |
  | `not-an-ip` | 403 (invalid) |
  | `203.0.113.5, 100.64.1.1` | 403 (first hop wins) |
  | `100.64.1.1, 203.0.113.5` | 200 (first hop wins) |

  First-hop semantics: `X-Forwarded-For` is parsed left-to-right, first
  entry only — a proxy must append, not prepend.
- **Device test (Ryker):** phone + desktop on tailnet hit
  `http://<host-tailnet-ip>:8091/finances` → 200; confirm `/goals`,
  `/notes` render with data.