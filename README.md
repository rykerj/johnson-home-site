# johnson-sites

Monorepo for the Johnson family web presence. Two site trees live side by side:

| Tree | What it is | Stack | Deploys to |
|------|------------|-------|------------|
| `private/` | Home dashboard — finances, goals, notes | Flask/FastAPI (Python) | OnRender, **Tailscale-only** access |
| `public/` | Family blog + Amway link-out + small games/widgets | Astro | GitHub Pages |

## Site trees

### `private/` — Home Dashboard

Private dashboard for the Johnson family covering three data domains: **finances**,
**goals**, and **notes**. Planned structure (scaffolded in a later card):

- `app/` — Flask/FastAPI app skeleton (entrypoint, routes, templates)
- `data/` — JSON/markdown data files (the data domains; these flow through git)
- `ui/` — dashboard frontend assets
- `deploy/` — OnRender config

Access model: Tailscale-only first (no public auth). Cloudflare Access is an opt-in
later if phone access friction turns out to be real. See `private/README.md`.

### `public/` — Astro blog

Public family blog with an Amway store link page and small games/widgets. Planned
structure (scaffolded in a later card):

- `src/` — Astro source (pages, layouts, components)
- `content/` — blog posts (markdown/mdx)
- `public/` — static assets

No auth. See `public/README.md`.

## Deploy pipeline

- **private → OnRender**: OnRender auto-deploys on git push. Tailscale-only network
  access to the service.
- **public → GitHub Pages**: Astro static build published to GitHub Pages on push.
- Both pipelines attach once the remote exists and the platforms are configured
  (owner step, see below).

## Data updates flow through git

Data edits land as commits, not ad-hoc file copies:

- Ryker's local edits (his machine) push to the remote.
- Clizby's container edits (agent edits in his workspace) push to the remote.

Both paths end in the same place — git is the single source of truth for the
dashboard data files under `private/data/`.

## Branch conventions

- `main` is the stable branch. Day-to-day work happens on `develop`.
- **develop → PR to main.** Daily commits land on `develop`; open a PR for Ryker to
  review; he merges into `main` himself. We never commit directly to `main`
  day-to-day.
- Sole exception: the **scaffold bootstrap commit** below (the initial commit that
  created this repo may land directly on `main`).

## Repo status / pending owner steps

- This repo was scaffolded locally (git init, initial commit, `develop` cut from
  `main`). **No GitHub remote exists yet.**
- Pending owner step: **Ryker creates the GitHub repo** (or provides a PAT), then:
  `git remote add origin <repo-url>`, push `main` + `develop`, and connect the
  OnRender (private) and GitHub Pages (public) deploy pipelines.

## History note

- The scaffold bootstrap commit (`README.md`, `.gitignore`, tree placeholders) landed
  directly on `main` as the documented one-off exception above; `develop` was cut
  from it.