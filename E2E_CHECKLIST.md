# E2E checklist — Johnson Sites (P4.4)

Verified 2026-12-23 night (agent: Clizby). Every item below was actually
exercised, not assumed. Re-run order: boot app → pages → CRUD → auth → public.

## Private dashboard

- [x] `/health` → 200
- [x] `/` (home) → 200
- [x] `/finances` → 200 (list + budget period + categories render)
- [x] `/goals` → 200 (goal list renders)
- [x] `/notes` → 200 (notes list renders)

## Private CRUD flows (live app, AUTH_ENABLED=false)

- [x] **Transaction add** — POST `/finances/transaction/add` (date,
  category_id=groceries, description, amount) → 302 → `txn-0005` in
  `data/finances.json`, page shows it.
- [x] **Transaction edit** — GET `/finances/transaction/txn-0005/edit` →
  200 (editor renders); POST → 302 → description/amount updated in JSON.
- [x] **Transaction delete** — POST `.../txn-0005/delete` → 302 → gone
  from JSON and page.
- [x] **Goal add** — POST `/goals/goal/add` → 302 → `goal-0002` in
  `data/goals.json`, page shows it.
- [x] **Goal update** — POST `/goals/goal/goal-0002/update` (progress,
  status) → 302 → progress 55 applied. *By design:* update applies
  progress/status only (route docstring); title/description are not
  rewritten on update.
- [x] **Note add** — POST `/notes/note/add` → 302 → `note-0002` in
  `data/notes.json`, page shows it.
- [x] **Note delete** — POST `/notes/note/note-0002/delete` → 302 → gone
  from JSON and page.
- [x] **Note edit** — `/notes/<id>/edit` GET renders the form; POST saves
  (verified in P2.3 pass).
- [x] **Data canonical** — JSON files are the source of truth; datastore
  rewrites normalize keys/indent + trailing newline (residue-free after
  the E2E pass).

## Auth / stop-path

- [x] **Auth matrix** (app booted `AUTH_ENABLED=true
  ALLOWED_CIDRS=100.64.0.0/10 AUTH_BYPASS_CIDRS=127.0.0.0/8`; port
  8091 after the 8090→8091 move, re-verified live 2026-12-26):
  - no XFF (127.0.0.1) → 200 (localhost bypass)
  - XFF 100.64.1.1 → 200 (tailnet)
  - XFF 203.0.113.5 → 403 (public)
  - XFF 100.127.255.255 → 200 (in /10); 100.128.0.1 → 403 (just outside)
  - XFF garbage → 403; multi-hop XFF → first hop wins
- [x] **Stop-path** — Morning-Pause job cancels the night run via
  `hermes cron cancel 6867cada2fe6`; cancel landing is expected, not an
  error.

## Public site

- [x] `npm run build` → 8 pages built, complete (2.44s)
- [x] Link check (`links.js`) clean across posts/games/Amway page
- [x] Deploy workflow (`deploy-public.yml`) committed; Pages flip is
  Ryker's (P4.2 blocked on it)

## Data layer — Postgres (card t_879cd68c)

Verified locally against a pip-installed PostgreSQL (`pgserver`, Python 3.11
venv; harness: scratch/test_dbstore.py):

- [x] **Seed import** — empty DB → DDL + fixture import (4 categories, 4
  transactions, 1 budget period; goals/notes/todos seeded)
- [x] **Shape parity** — DB load == JSON fixtures (dates/amounts/targets/tags
  round-trip; DB returns ORDER BY id, fixtures keep file order — content
  parity, order-insensitive)
- [x] **Add/delete** — transaction added via the store API survives reload;
  delete restores the fixture set
- [x] **Persistence across rebuild** — a fresh process reading the same
  DATABASE_URL sees the added transaction (container-rebuild simulation)
- [x] **Re-seed guard** — deleted fixture row stays deleted (seed is
  first-boot-only)
- [x] **JSON fallback** — DATABASE_URL unset → app.datastore path unchanged
- [ ] **Live-DB check** (Ryker's host): `scripts/check_db.py` green against
  the compose Postgres; add a transaction via the UI → `docker compose up -d
  --build` → it survives the rebuild

## Result

**E2E checklist green.** Project board: all cards done/blocked-on-Ryker
(P4.2 Pages flip, backup off-box destination, compose up + device test).