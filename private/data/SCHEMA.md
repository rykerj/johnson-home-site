# private/data/ — Schema

One JSON document per data domain. Files are committed to the repo and flow
through git — there is no database. Four domains:

> **Seed-fixture status (Dec 2026):** these files are seed/sample fixtures,
> not the runtime source of truth. The data layer moves to a self-hosted
> Postgres (P2.4 + self-host infra); the app reads the database, and these
> files only bootstrap it. Keep them as obvious samples — real data never
> lands in the repo.

| Domain    | File             | Contents                                        |
|-----------|------------------|-------------------------------------------------|
| Finances  | `finances.json`  | categories, transactions, budget_periods       |
| Goals     | `goals.json`     | goals (items with progress + target dates)      |
| Notes     | `notes.json`     | notes (freeform, tags, date)                    |
| Todos     | `todos.json`     | todos (open/done items with priority + due)     |

## Conventions (apply to all domains)

- **IDs**: lowercase string slugs, `^[a-z0-9][a-z0-9-]*$`. Prefixed per record
  type: categories use plain slugs (`groceries`), transactions `txn-NNNN`,
  budget periods `bp-YYYY-MM`, goals `goal-NNNN`, notes `note-NNNN`.
  Numbers are zero-padded 4 digits. **Append-only**: never reuse an id, even
  after deleting a record (history stays diffable and references stay valid).
- **Dates**: ISO 8601 `YYYY-MM-DD` strings (no times — day granularity).
- **Money**: dollars as JSON numbers, **positive = expense, negative = income**
  (a payroll deposit is `-4200`). This makes budget sums read naturally:
  total spend = sum of positive amounts.
- **Enum-ish fields**: documented per record below; validators reject unknowns.
- **Key order / formatting**: pretty-printed, `sort_keys=True`, 2-space indent,
  trailing newline (see `app/datastore.py` `dumps_json`). Commit the canonical
  form and diffs stay clean.
- **Top-level shape**: each file is one object whose keys are its collections
  (`{"categories": [...], "transactions": [...], "budget_periods": [...]}`).
  Extra unknown top-level keys are tolerated; missing required keys fail.

## finances.json

```json
{
  "categories": [ ... ],
  "transactions": [ ... ],
  "budget_periods": [ ... ]
}
```

### categories[]

| Field | Type   | Notes                                            |
|-------|--------|--------------------------------------------------|
| id    | string | slug, referenced by transactions/targets        |
| name  | string | display label ("Groceries", "Salary")           |
| kind  | enum   | `income` \| `expense`                           |

### transactions[]

| Field        | Type    | Notes                                          |
|--------------|---------|------------------------------------------------|
| id           | string  | `txn-NNNN`, append-only                       |
| date         | string  | ISO `YYYY-MM-DD`                              |
| amount       | number  | dollars; positive = expense, negative = income |
| category_id  | string  | must match a `categories[].id`                |
| description  | string  | freeform, one line                            |

### budget_periods[]

| Field   | Type    | Notes                                          |
|----------|---------|------------------------------------------------|
| id       | string  | `bp-YYYY-MM`                                  |
| label    | string  | display label ("December 2026")               |
| start    | string  | ISO date, first day of period                 |
| end      | string  | ISO date, last day of period                  |
| targets  | object  | `category_id -> number` monthly target (dollars) |

Budget periods are templates; transactions are not required to fall inside
one (the validator does not enforce containment).

Example:

```json
{
  "id": "bp-2026-12",
  "label": "December 2026",
  "start": "2026-12-01",
  "end": "2026-12-31",
  "targets": { "groceries": 1100, "fuel": 120, "housing": 1450 }
}
```

## goals.json

```json
{ "goals": [ ... ] }
```

### goals[]

| Field       | Type    | Notes                                          |
|-------------|---------|------------------------------------------------|
| id          | string  | `goal-NNNN`                                   |
| title       | string  | short label ("Emergency fund: $10,000")       |
| description | string  | freeform detail                                |
| status      | enum    | `active` \| `paused` \| `done`                |
| progress    | integer | 0–100 percent                                  |
| target_date | string  | ISO date (nullable by convention; sample data always sets it) |
| created     | string  | ISO date, when the goal was created           |

Example:

```json
{
  "id": "goal-0001",
  "title": "Emergency fund: $10,000",
  "description": "Build a 6-month emergency fund.",
  "status": "active",
  "progress": 68,
  "target_date": "2027-06-30",
  "created": "2026-02-10"
}
```

## notes.json

```json
{ "notes": [ ... ] }
```

### notes[]

| Field | Type        | Notes                                        |
|--------|-------------|----------------------------------------------|
| id     | string      | `note-NNNN`                                 |
| title  | string      | short label                                  |
| body   | string      | freeform text (plain text / light markdown)  |
| tags   | string[]    | lowercase slugs, may be empty                |
| date   | string      | ISO date of the note                        |

Example:

```json
{
  "id": "note-0001",
  "title": "Grill maintenance routine",
  "body": "Deep clean the griddle plates every 2 weeks. ...",
  "tags": ["home", "maintenance", "grill"],
  "date": "2026-11-12"
}
```

## Load/save helpers

`private/app/datastore.py` (pure stdlib):

- `load_finances() / load_goals() / load_notes()` — load + validate one domain
- `load_all()` — all three as `{"finances": ..., "goals": ..., "notes": ...}`
- `save_finances(data) / save_goals(data) / save_notes(data)` — validate +
  write canonical JSON (pretty, sorted keys, trailing newline)
- `load("domain", validate=False)` / `save(domain, data)` — generic forms
- `DataError` — raised with explicit messages (`"finances.json: 2 problem(s): ..."`)

Validation is lenient-but-explicit: required fields, types, enums, id slug
format, ISO dates, duplicate ids, and cross-references (transaction
`category_id` and budget `targets` keys must match category ids). Unknown
extra keys are allowed so the schema can grow.

Run the check script (load + validate + round-trip save):

```bash
private/.venv/bin/python private/scripts/check_data.py
```

## todos.json

### Document shape

```json
{
  "schema_version": 1,
  "todos": [ ... ]
}
```

### Fields per record

| Field | Type | Required | Notes |
|---|---|---|---|
| `id` | string | yes | `todo-NNNN` (zero-padded 4-digit), unique |
| `title` | string | yes | non-empty after strip |
| `notes` | string | no | free text; `""` when empty |
| `done` | bool | yes | open/closed flag |
| `due_date` | string \| null | yes | ISO date `YYYY-MM-DD`, or `null` for no due date |
| `priority` | string | yes | `high` / `normal` / `low` |
| `created` | string | yes | ISO date `YYYY-MM-DD` |

### Notes

- Top-todo sort (dashboard summary card): open todos first, then priority rank
  (high > normal > low), then due date ascending (`null` last), then id.
- `due_date` is nullable — validation accepts `null` (no due date) but rejects
  any other non-string value.
- Seed fixture convention as above: ids follow the same append-only `NNNN`
  sequence; keep them as obvious samples.

## Git-based update workflow (caveat)

Data files are edited by **both** Ryker (local machine) and Clizby
(container) and merge via git:

1. Edit `private/data/*.json` (or have the UI write through datastore).
2. `git add private/data/ && git commit` — one commit per logical change.
3. Push; deploy follows the push (P2.4 documents the deploy workflow).

**Merging:** last-write-wins **per file** at the git level. Two people editing
*the same domain file* concurrently will conflict in git's merge (or, if one
side rebases/force-writes, the later write wins silently). Practical rules:

- Commit whole files, not hand-picked diffs — the whole file is the record.
- If both sides edited the same file, resolve the merge by hand (the JSON is
  small enough to read) and re-run `scripts/check_data.py` after merging.
- Never renumber or reuse ids during a merge — that is how references break.

## Consumers

- `app/routes.py` — placeholder pages render counts from the loaded domains
  (P1.4 builds the real tables/CRUD UI on top of this model).
- P2.1–P2.3 — module logic (finances math, goal progress, note search) will
  import `app.datastore` rather than touching JSON directly.