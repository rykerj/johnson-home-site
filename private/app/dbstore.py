"""
Postgres-backed data store for the four domains (finances, goals, notes, todos).

Fork B data decision (Dec 2026): personal data lives in the self-hosted
johnson-postgres container — never in git. The JSON files under private/data/
are seed fixtures: they bootstrap an empty database on first boot and serve
as the local-dev fallback when DATABASE_URL is unset (see app/store.py).

Schema (one table per collection):

    categories      (id PK, name, kind)
    transactions    (id PK, date, amount, category_id -> categories.id, description)
    budget_periods  (id PK, label, start, end, targets JSONB)
    goals           (id PK, title, description, status, progress, target_date, created)
    notes           (id PK, title, body, tags JSONB, date)
    todos           (id PK, title, notes, done, due_date, priority, created)

Conventions carried over from the JSON model: prefixed lowercase-slug ids,
append-only (ids never reused), ISO dates, amounts in dollars (positive =
expense, negative = income). Ids are TEXT primary keys; dates are DATE
columns (converted to ISO strings on load); amounts are NUMERIC (converted
to float on load); targets/tags are JSONB.

Saves replace whole collections inside one transaction (delete + insert),
mirroring the JSON backend's "whole file is the record" semantics.

Seeding: on first connect (empty tables), fixture rows from private/data/
*.json are inserted with INSERT ... ON CONFLICT (id) DO NOTHING. Seeding
runs only when every table is empty — a deleted fixture row stays deleted.

psycopg 3 is imported lazily inside connect() so the JSON dev path needs no
driver installed.
"""

from __future__ import annotations

import json
import os
from contextlib import closing
from datetime import date
from typing import Any

from app import datastore

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS categories (
    id   TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('income', 'expense'))
);

CREATE TABLE IF NOT EXISTS transactions (
    id          TEXT PRIMARY KEY,
    date         DATE NOT NULL,
    amount      NUMERIC(12,2) NOT NULL,
    category_id TEXT NOT NULL REFERENCES categories (id),
    description TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS budget_periods (
    id      TEXT PRIMARY KEY,
    label   TEXT NOT NULL,
    "start" DATE NOT NULL,
    "end"   DATE NOT NULL,
    targets JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS goals (
    id          TEXT PRIMARY KEY,
    title       TEXT NOT NULL,
    description TEXT NOT NULL,
    status      TEXT NOT NULL CHECK (status IN ('active', 'paused', 'done')),
    progress    INTEGER NOT NULL CHECK (progress BETWEEN 0 AND 100),
    target_date DATE NOT NULL,
    created     DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS notes (
    id    TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    body  TEXT NOT NULL,
    tags  JSONB NOT NULL DEFAULT '[]'::jsonb,
    date  DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS todos (
    id       TEXT PRIMARY KEY,
    title    TEXT NOT NULL,
    notes    TEXT,
    done     BOOLEAN NOT NULL DEFAULT FALSE,
    due_date DATE,
    priority TEXT NOT NULL CHECK (priority IN ('high', 'normal', 'low')),
    created  DATE NOT NULL
);
"""

#: Tables seeded from fixtures and checked for emptiness on first boot.
TABLES = (
    "categories",
    "transactions",
    "budget_periods",
    "goals",
    "notes",
    "todos",
)

#: Schema + seed run once per process (gunicorn workers each do it on first
#: request; the DDL and the empty-check are idempotent).
_initialized = False


# ---------------------------------------------------------------------------
# Connection / init
# ---------------------------------------------------------------------------

def _dsn() -> str:
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        raise datastore.DataError(
            "DATABASE_URL is not set — store.store() should have picked the "
            "JSON backend (see app/store.py)"
        )
    return url


def connect() -> Any:
    """Open a psycopg 3 connection to DATABASE_URL."""
    import psycopg

    return psycopg.connect(_dsn())


def _json(value: Any) -> Any:
    """Wrap a dict/list for a JSONB parameter (psycopg needs the explicit
    Json adapter; bare %s placeholders can't adapt dict/list)."""
    from psycopg.types.json import Json

    return Json(value)


def _ensure_ready(conn: Any) -> None:
    """Create schema and seed fixtures; runs once per process."""
    global _initialized
    if _initialized:
        return
    with conn.cursor() as cur:
        cur.execute(SCHEMA_SQL)
    conn.commit()
    if not _any_rows(conn):
        _seed_fixtures(conn)
    conn.commit()
    _initialized = True


def _any_rows(conn: Any) -> bool:
    with conn.cursor() as cur:
        for table in TABLES:
            cur.execute(f"SELECT EXISTS (SELECT 1 FROM {table})")
            if cur.fetchone()[0]:
                return True
    return False


def _seed_fixtures(conn: Any) -> None:
    """Insert fixture rows from private/data/*.json (idempotent by id)."""
    fin = json.loads(datastore.data_path("finances").read_text(encoding="utf-8"))
    goals = json.loads(datastore.data_path("goals").read_text(encoding="utf-8"))
    notes = json.loads(datastore.data_path("notes").read_text(encoding="utf-8"))
    todos = json.loads(datastore.data_path("todos").read_text(encoding="utf-8"))

    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO categories (id, name, kind) VALUES (%s, %s, %s) "
            "ON CONFLICT (id) DO NOTHING",
            [(c["id"], c["name"], c["kind"]) for c in fin["categories"]],
        )
        cur.executemany(
            "INSERT INTO transactions (id, date, amount, category_id, description) "
            "VALUES (%s, %s, %s, %s, %s) ON CONFLICT (id) DO NOTHING",
            [
                (
                    t["id"],
                    date.fromisoformat(t["date"]),
                    t["amount"],
                    t["category_id"],
                    t["description"],
                )
                for t in fin["transactions"]
            ],
        )
        cur.executemany(
            'INSERT INTO budget_periods (id, label, "start", "end", targets) '
            "VALUES (%s, %s, %s, %s, %s) ON CONFLICT (id) DO NOTHING",
            [
                (
                    p["id"],
                    p["label"],
                    date.fromisoformat(p["start"]),
                    date.fromisoformat(p["end"]),
                    _json(p["targets"]),
                )
                for p in fin["budget_periods"]
            ],
        )
        cur.executemany(
            "INSERT INTO goals (id, title, description, status, progress, "
            "target_date, created) VALUES (%s, %s, %s, %s, %s, %s, %s) "
            "ON CONFLICT (id) DO NOTHING",
            [
                (
                    g["id"],
                    g["title"],
                    g["description"],
                    g["status"],
                    g["progress"],
                    date.fromisoformat(g["target_date"]),
                    date.fromisoformat(g["created"]),
                )
                for g in goals["goals"]
            ],
        )
        cur.executemany(
            "INSERT INTO notes (id, title, body, tags, date) "
            "VALUES (%s, %s, %s, %s, %s) ON CONFLICT (id) DO NOTHING",
            [
                (
                    n["id"],
                    n["title"],
                    n["body"],
                    _json(n["tags"]),
                    date.fromisoformat(n["date"]),
                )
                for n in notes["notes"]
            ],
        )
        cur.executemany(
            "INSERT INTO todos (id, title, notes, done, due_date, priority, created) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s) ON CONFLICT (id) DO NOTHING",
            [
                (
                    t["id"],
                    t["title"],
                    t["notes"],
                    t["done"],
                    date.fromisoformat(t["due_date"]) if t["due_date"] else None,
                    t["priority"],
                    date.fromisoformat(t["created"]),
                )
                for t in todos["todos"]
            ],
        )


# ---------------------------------------------------------------------------
# Loads (rows -> JSON-shaped dicts)
# ---------------------------------------------------------------------------

def load_finances(*, validate: bool = True) -> dict:
    with closing(connect()) as conn:
        _ensure_ready(conn)
        with conn.cursor() as cur:
            cats = [
                {"id": r[0], "name": r[1], "kind": r[2]}
                for r in cur.execute(
                    "SELECT id, name, kind FROM categories ORDER BY id"
                ).fetchall()
            ]
            txns = [
                {
                    "id": r[0],
                    "date": r[1].isoformat(),
                    "amount": float(r[2]),
                    "category_id": r[3],
                    "description": r[4],
                }
                for r in cur.execute(
                    "SELECT id, date, amount, category_id, description "
                    "FROM transactions ORDER BY id"
                ).fetchall()
            ]
            periods = [
                {
                    "id": r[0],
                    "label": r[1],
                    "start": r[2].isoformat(),
                    "end": r[3].isoformat(),
                    "targets": r[4] or {},
                }
                for r in cur.execute(
                    'SELECT id, label, "start", "end", targets '
                    "FROM budget_periods ORDER BY id"
                ).fetchall()
            ]
    data = {"categories": cats, "transactions": txns, "budget_periods": periods}
    if validate:
        datastore.validate_domain("finances", data)
    return data


def load_goals(*, validate: bool = True) -> dict:
    with closing(connect()) as conn:
        _ensure_ready(conn)
        with conn.cursor() as cur:
            goals = [
                {
                    "id": r[0],
                    "title": r[1],
                    "description": r[2],
                    "status": r[3],
                    "progress": r[4],
                    "target_date": r[5].isoformat(),
                    "created": r[6].isoformat(),
                }
                for r in cur.execute(
                    "SELECT id, title, description, status, progress, "
                    "target_date, created FROM goals ORDER BY id"
                ).fetchall()
            ]
    data = {"goals": goals}
    if validate:
        datastore.validate_domain("goals", data)
    return data


def load_notes(*, validate: bool = True) -> dict:
    with closing(connect()) as conn:
        _ensure_ready(conn)
        with conn.cursor() as cur:
            notes = [
                {
                    "id": r[0],
                    "title": r[1],
                    "body": r[2],
                    "tags": r[3] or [],
                    "date": r[4].isoformat(),
                }
                for r in cur.execute(
                    "SELECT id, title, body, tags, date FROM notes ORDER BY id"
                ).fetchall()
            ]
    data = {"notes": notes}
    if validate:
        datastore.validate_domain("notes", data)
    return data


def load_todos(*, validate: bool = True) -> dict:
    with closing(connect()) as conn:
        _ensure_ready(conn)
        with conn.cursor() as cur:
            todos = [
                {
                    "id": r[0],
                    "title": r[1],
                    "notes": r[2],
                    "done": r[3],
                    "due_date": r[4].isoformat() if r[4] else None,
                    "priority": r[5],
                    "created": r[6].isoformat(),
                }
                for r in cur.execute(
                    "SELECT id, title, notes, done, due_date, priority, created "
                    "FROM todos ORDER BY id"
                ).fetchall()
            ]
    data = {"schema_version": 1, "todos": todos}
    if validate:
        datastore.validate_domain("todos", data)
    return data


def load_all(*, validate: bool = True) -> dict:
    return {
        "finances": load_finances(validate=validate),
        "goals": load_goals(validate=validate),
        "notes": load_notes(validate=validate),
        "todos": load_todos(validate=validate),
    }


# ---------------------------------------------------------------------------
# Saves (whole-collection replace inside one transaction)
# ---------------------------------------------------------------------------

def save_finances(data: dict, *, validate: bool = True) -> None:
    if validate:
        datastore.validate_domain("finances", data)
    with closing(connect()) as conn, conn.cursor() as cur:
        with conn.transaction():
            cur.execute("DELETE FROM transactions")
            cur.execute("DELETE FROM budget_periods")
            cur.execute("DELETE FROM categories")
            cur.executemany(
                "INSERT INTO categories (id, name, kind) VALUES (%s, %s, %s)",
                [(c["id"], c["name"], c["kind"]) for c in data["categories"]],
            )
            cur.executemany(
                "INSERT INTO transactions (id, date, amount, category_id, "
                "description) VALUES (%s, %s, %s, %s, %s)",
                [
                    (
                        t["id"],
                        date.fromisoformat(t["date"]),
                        t["amount"],
                        t["category_id"],
                        t["description"],
                    )
                    for t in data["transactions"]
                ],
            )
            cur.executemany(
                'INSERT INTO budget_periods (id, label, "start", "end", targets) '
                "VALUES (%s, %s, %s, %s, %s)",
                [
                    (
                        p["id"],
                        p["label"],
                        date.fromisoformat(p["start"]),
                        date.fromisoformat(p["end"]),
                        _json(p["targets"]),
                    )
                    for p in data["budget_periods"]
                ],
            )


def save_goals(data: dict, *, validate: bool = True) -> None:
    if validate:
        datastore.validate_domain("goals", data)
    with closing(connect()) as conn, conn.cursor() as cur:
        with conn.transaction():
            cur.execute("DELETE FROM goals")
            cur.executemany(
                "INSERT INTO goals (id, title, description, status, progress, "
                "target_date, created) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                [
                    (
                        g["id"],
                        g["title"],
                        g["description"],
                        g["status"],
                        g["progress"],
                        date.fromisoformat(g["target_date"]),
                        date.fromisoformat(g["created"]),
                    )
                    for g in data["goals"]
                ],
            )


def save_notes(data: dict, *, validate: bool = True) -> None:
    if validate:
        datastore.validate_domain("notes", data)
    with closing(connect()) as conn, conn.cursor() as cur:
        with conn.transaction():
            cur.execute("DELETE FROM notes")
            cur.executemany(
                "INSERT INTO notes (id, title, body, tags, date) "
                "VALUES (%s, %s, %s, %s, %s)",
                [
                    (
                        n["id"],
                        n["title"],
                        n["body"],
                        _json(n["tags"]),
                        date.fromisoformat(n["date"]),
                    )
                    for n in data["notes"]
                ],
            )


def save_todos(data: dict, *, validate: bool = True) -> None:
    if validate:
        datastore.validate_domain("todos", data)
    with closing(connect()) as conn, conn.cursor() as cur:
        with conn.transaction():
            cur.execute("DELETE FROM todos")
            cur.executemany(
                "INSERT INTO todos (id, title, notes, done, due_date, priority, "
                "created) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                [
                    (
                        t["id"],
                        t["title"],
                        t["notes"],
                        t["done"],
                        date.fromisoformat(t["due_date"]) if t["due_date"] else None,
                        t["priority"],
                        date.fromisoformat(t["created"]),
                    )
                    for t in data["todos"]
                ],
            )