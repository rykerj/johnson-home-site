# private/ — Home Dashboard

Private Flask dashboard for the Johnson family. Four data domains: **finances**, **goals**, **notes**, and **todos**.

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
├── app/              # Flask app
│   ├── __init__.py   # app factory
│   ├── auth.py       # Tailscale auth middleware
│   ├── datastore.py  # load/save + validation for the JSON data domains
│   ├── store.py      # backend selection: Postgres (DATABASE_URL) or JSON
│   ├── dbstore.py    # Postgres-backed store (schema DDL + load/save/seed)
│   ├── main.py       # dev entrypoint
│   ├── routes.py     # blueprint with routes
│   ├── templates/    # Jinja2 templates (base + pages)
│   └── static/       # CSS
├── data/             # JSON data files + SCHEMA.md (P1.3)
│   ├── finances.json
│   ├── goals.json
│   ├── notes.json
│   ├── todos.json
│   └── SCHEMA.md
├── scripts/          # check_data.py — validate data + round-trip save
├── requirements.txt  # dependencies
└── README.md         # this file
```

Future cards will add:

- **P1.4** — dashboard UI (sidebar nav → tables/forms, richer templates)
- **P1.5** — OnRender deploy config (`deploy/` or root `render.yaml`)
- **P2.1-P2.3** — module logic (finances, goals, notes)

## Data model (P1.3)

Four domains — **finances**, **goals**, **notes**, **todos** — live in
**Postgres** (Fork B data decision): `app/store.py` selects the backend from
`DATABASE_URL` (compose sets it → `app/dbstore.py`; unset → the JSON files
via `app/datastore.py`). The JSON files are seed fixtures (first-boot
bootstrap) + the local-dev fallback. Full field docs live in
`data/SCHEMA.md`:

- `data/finances.json` — `categories` (id/name/kind), `transactions`
  (id/date/amount/category_id/description), `budget_periods` (id/label/
  start/end + per-category `targets`)
- `data/goals.json` — `goals` (id/title/description/status/progress/
  target_date/created)
- `data/notes.json` — `notes` (id/title/body/tags/date)
- `data/todos.json` — `todos` (id/title/notes/done/due_date/priority/created)

Conventions: prefixed lowercase-slug ids (`txn-0001`, `goal-0003`, `note-0002`,
plain slugs for categories), append-only ids, ISO 8601 dates, amounts in
dollars (positive = expense, negative = income), enum fields (`kind`,
`status`). Files are pretty-printed with sorted keys and a trailing newline.

**Load/save:** `app/datastore.py` (pure stdlib) — `load_all()`,
`load_finances()/load_goals()/load_notes()/load_todos()`, matching `save_*`, explicit
`DataError` messages, lenient-but-explicit shape validation.

**Workflow caveat:** last-write-wins **per file** at the git level — two
people editing the same domain file conflict in git; resolve by hand and
re-run the check script.

**Validate:**

```bash
private/.venv/bin/python private/scripts/check_data.py
```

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

## Planned structure (P1.4+)

- `data/` — JSON files for finances, goals, notes, todos (edited locally and in-container; changes reach prod via git push) — **shipped in P1.3**
- `app/routes.py` — module logic loads JSON from `data/` via `app.datastore`, renders templates — **wired in P1.3 (light)**
- `app/templates/` — dashboard UI (sidebar nav, tables, forms) — P1.4
- `deploy/` or `render.yaml` — OnRender config — P1.5

## Deploy

- Hosted on **OnRender**, auto-deploy on git push.
- **Tailscale-only access** first (no public auth). Cloudflare Access is opt-in later.

## Backups

Host-side scripts (run where the compose containers run — the agent
container has no docker):

- `scripts/backup.sh` — nightly `pg_dump` of `johnson-postgres` into a
  staging dir, retention (7 newest nightly + 1 weekly snapshot per week
  bucket for the last 4 weeks), optional off-box copy (`BACKUP_OFFBOX=r2`
  via rclone, or `BACKUP_OFFBOX=rsync` via rsync — off-box destination is
  a Ryker decision; staging-only works until then). Lockfile-guarded.
- `scripts/restore-drill.sh` — quarterly drill: newest dump → scratch
  postgres container → per-table row-count comparison against prod →
  scratch dropped. Exits non-zero on mismatch.
- `scripts/retention.sh` + `scripts/test_retention.sh` — retention logic
  and its unit test (12 fake dumps, 2/week over 6 weeks → asserts 10 kept).

Cron wiring (host crontab):

```
0 3 * * * BACKUP_DIR=/var/backups/johnson /path/to/private/scripts/backup.sh
```

Quarterly drill: run `restore-drill.sh` manually after any schema change
or on a schedule (e.g. first Sunday of the quarter).