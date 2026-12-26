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

## Data updates flow through git

Data edits land as commits, not ad-hoc file copies:

- Ryker's local edits (his machine) push to the remote.
- Clizby's container edits (agent edits in his workspace) push to the remote.

Both paths end in the same place — git is the single source of truth for the
dashboard data files under `private/data/`.

### Update workflow (conflict guard)

1. `git pull` **before** editing — land the other side's latest first.
2. Edit whole files, not hand-picked diffs. The whole file is the record.
   Commit the canonical form (sorted keys, 2-space indent, trailing newline —
   `app/datastore.py` `dumps_json`) so diffs stay clean.
3. One commit per logical change, then push.
4. If both sides edited the same domain file, git conflicts — resolve by hand
   (the JSON is small enough to read) and re-run the validator after merging:
   `python3 private/scripts/check_data.py`.
5. Never renumber or reuse ids during a merge — that is how references break.

Current status: the files are seed/sample fixtures that bootstrap the Postgres
data layer (self-host infra card); real data never lands in the repo once the
database is live. See `private/data/SCHEMA.md` for the schema + conventions.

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