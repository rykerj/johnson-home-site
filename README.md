# johnson-sites

Monorepo for the Johnson family web presence. Two site trees live side by side:

| Tree | What it is | Stack | Deploys to |
|------|------------|-------|------------|
| `private/` | Home dashboard — finances, goals, notes | Flask (Python) | Self-hosted via docker compose (Ryker's host), Tailscale-only access |
| `public/` | Family blog + Amway link-out + small games/widgets | Astro | GitHub Pages |

## Site trees

### `private/` — Home Dashboard

Private dashboard for the Johnson family covering three data domains: **finances**,
**goals**, and **notes**.

- `app/` — Flask app (factory, Tailscale auth middleware, routes, datastore helpers)
- `data/` — JSON data files (the data domains; these flow through git) + `SCHEMA.md`
- `scripts/check_data.py` — data-model validator (load + validate + round-trip)
- `static/` + `templates/` — dashboard frontend
- `Dockerfile` — app image (python:3.12-slim + gunicorn), built from `compose.yaml`

Access model: Tailscale-only first (no public auth). Cloudflare Access is an opt-in
later if phone access friction turns out to be real. See `private/README.md`.

### `public/` — Astro blog

Public family blog with an Amway store link page and small games/widgets.

- `src/` — Astro source (pages, layouts, components)
- `content/` — blog posts (markdown/mdx)
- `styles/` — global styles

No auth. See `public/README.md`.

## Deploy pipeline

- **private → self-hosted compose**: `compose.yaml` at the repo root defines the
  postgres sibling + the dashboard app (`docker compose up -d` on Ryker's host,
  app on `:8091`, DB container-network only). The retired Render path
  (`render.yaml` + `private/DEPLOY.md`) stays in the tree for reference.
- **public → GitHub Pages**: Astro static build published on push to `main`
  (card P4.2 wires the workflow).

## Data storage (Postgres) + git fixtures

The live store is the self-hosted `johnson-postgres` container (compose stack,
container-network only). The app picks its backend from `DATABASE_URL`
(`app/store.py`): set (compose) → Postgres via `app/dbstore.py`; unset (local
dev) → the JSON files under `private/data/` via `app/datastore.py`.

`private/data/*.json` are **seed fixtures + dev fallback** — they bootstrap an
empty database on first boot (idempotent, first-boot only) and never carry
real data once the database is live. Postgres DDL lives in `app/dbstore.py`;
field conventions in `private/data/SCHEMA.md`.

Writes (UI forms or the store API) land in Postgres and survive container
rebuilds; the `pg_dump` backup scripts cover the DB. Verify a database:

    DATABASE_URL=postgresql://... private/.venv/bin/python private/scripts/check_db.py

### Fixture/schema edit workflow (conflict guard)

Git edits apply to the fixtures and schema, not live data:

1. `git pull` **before** editing — land the other side's latest first.
2. Edit whole files, not hand-picked diffs. The whole file is the record.
   Commit the canonical form (sorted keys, 2-space indent, trailing newline —
   `app/datastore.py` `dumps_json`) so diffs stay clean.
3. One commit per logical change, then push.
4. If both sides edited the same fixture file, git conflicts — resolve by hand
   (the JSON is small enough to read) and re-run the validator after merging:
   `python3 private/scripts/check_data.py`.
5. Never renumber or reuse ids during a merge — that is how references break.

## Branch conventions

- `main` is the stable branch. Day-to-day work happens on `develop`.
- **develop → PR to main.** Daily commits land on `develop`; open a PR for Ryker to
  review; he merges into `main` himself. We never commit directly to `main`
  day-to-day.
- Sole exception: the **scaffold bootstrap commit** below (the initial commit that
  created this repo may land directly on `main`).

## Repo status

- Remote: `github.com/rykerj/johnson-home-site` (Ryker created it). PR #1 merged
  `develop` → `main` (scaffold + P1.x work).
- Owner steps still pending: GitHub Pages workflow for `public/` (P4.2), and the
  host-side `docker compose up -d` first-deploy verification for `private/`
  (self-host infra card).

## History note

- The scaffold bootstrap commit (`README.md`, `.gitignore`, tree placeholders) landed
  directly on `main` as the documented one-off exception above; `develop` was cut
  from it.