# private/ — Home Dashboard

Private Flask dashboard for the Johnson family. Three data domains: **finances**, **goals**, and **notes**.

## Framework choice

**Flask** over FastAPI:

- **Template rendering** — Jinja2 built-in; FastAPI needs extra setup for HTML responses
- **Lighter footprint** — fewer dependencies for a small private app
- **Middleware model** — `before_request` hook is dead-simple for auth
- **Deployment** — gunicorn works out of the box on OnRender

FastAPI wins on async APIs and auto-docs, but this is a server-rendered dashboard with no async endpoints and no public API surface. Flask is the right pick.

## Project structure

```
private/
├── app/              # Flask app skeleton
│   ├── __init__.py   # app factory
│   ├── auth.py       # Tailscale auth middleware
│   ├── main.py       # dev entrypoint
│   ├── routes.py     # blueprint with routes
│   ├── templates/    # Jinja2 templates (base + pages)
│   └── static/       # CSS
├── data/             # JSON/markdown data files (P1.3+)
├── requirements.txt  # dependencies
└── README.md         # this file
```

Future cards will add:

- **P1.3** — data model (JSON files in `data/`, loaded by routes)
- **P1.4** — dashboard UI (sidebar nav → tables/forms, richer templates)
- **P1.5** — OnRender deploy config (`deploy/` or root `render.yaml`)
- **P2.1-P2.3** — module logic (finances, goals, notes)

## Auth model

**Tailscale-only access** (no public auth):

1. Requests arrive via the tailnet — client IP falls within Tailscale's CGNAT range (`100.64.0.0/10`) or a configurable CIDR list.
2. The `TailscaleAuth` middleware checks each request before it hits routes.
3. Deny 403 if the IP is outside the allowed ranges.

**Config (env vars):**

- `AUTH_ENABLED` — `true` (default) or `false` to bypass auth in local dev
- `ALLOWED_CIDRS` — comma-separated CIDR list (default: `100.64.0.0/10`)
- `AUTH_BYPASS_CIDRS` — CIDRs that bypass auth even when enabled (default: `127.0.0.0/8,::1/128`)

**Local dev bypass:**

```bash
AUTH_ENABLED=false flask --app app.main run --debug
```

## Local run instructions

### 1. Create virtualenv + install deps

```bash
cd private/
uv venv .venv
source .venv/bin/activate
uv pip install -r requirements.txt
```

(Or use `python -m venv .venv` + `pip install -r requirements.txt` if `uv` isn't available.)

### 2. Start the app (dev mode)

```bash
# From private/
python -m app.main

# Or with Flask CLI
flask --app app.main run --debug

# With AUTH_ENABLED=false (skip auth middleware)
AUTH_ENABLED=false python -m app.main
```

App listens on `http://localhost:5000`.

### 3. Verify

```bash
curl http://localhost:5000/health   # -> {"status": "ok"}
curl http://localhost:5000/         # -> renders sidebar + home page
curl http://localhost:5000/finances # -> finances placeholder
```

### 4. Auth testing

```bash
# Bypass (AUTH_ENABLED=false)
curl http://localhost:5000/health

# Simulate tailnet IP
curl -H "X-Forwarded-For: 100.64.1.1" http://localhost:5000/health

# Simulate public IP (should 403)
curl -H "X-Forwarded-For: 8.8.8.8" http://localhost:5000/health
```

### 5. Production (OnRender)

```bash
gunicorn app:app
```

Set `AUTH_ENABLED=true` and `ALLOWED_CIDRS` to match your tailnet.

## Planned structure (P1.3+)

- `data/` — JSON/markdown files for finances, goals, notes (edited locally and in-container; changes reach prod via git push)
- `app/routes.py` — module logic loads JSON from `data/`, renders templates
- `app/templates/` — dashboard UI (sidebar nav, tables, forms)
- `deploy/` or `render.yaml` — OnRender config

## Deploy

- Hosted on **OnRender**, auto-deploy on git push.
- **Tailscale-only access** first (no public auth). Cloudflare Access is opt-in later.