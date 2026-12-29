"""
Data store facade — backend selection for the four domains.

- DATABASE_URL set   -> app.dbstore (Postgres; the live store per the Fork B
  data decision — personal data never lands in git)
- DATABASE_URL unset -> app.datastore (JSON files under private/data/;
  local-dev fallback and seed-fixture source)

Same load/save API as app.datastore's helpers, so routes import this module
and the backend choice stays a deployment concern (compose sets DATABASE_URL;
a plain `flask run` does not). scripts/check_data.py keeps validating the
JSON model directly; scripts/check_db.py verifies the Postgres path.
"""

from __future__ import annotations

import os

from app import datastore


def _postgres() -> bool:
    return bool(os.environ.get("DATABASE_URL", "").strip())


def _pg():
    from app import dbstore

    return dbstore


def load_finances(*, validate: bool = True) -> dict:
    if _postgres():
        return _pg().load_finances(validate=validate)
    return datastore.load_finances(validate=validate)


def load_goals(*, validate: bool = True) -> dict:
    if _postgres():
        return _pg().load_goals(validate=validate)
    return datastore.load_goals(validate=validate)


def load_notes(*, validate: bool = True) -> dict:
    if _postgres():
        return _pg().load_notes(validate=validate)
    return datastore.load_notes(validate=validate)


def load_todos(*, validate: bool = True) -> dict:
    if _postgres():
        return _pg().load_todos(validate=validate)
    return datastore.load_todos(validate=validate)


def load_all(*, validate: bool = True) -> dict:
    if _postgres():
        return _pg().load_all(validate=validate)
    return datastore.load_all(validate=validate)


def save_finances(data: dict, *, validate: bool = True) -> None:
    if _postgres():
        _pg().save_finances(data, validate=validate)
        return
    datastore.save_finances(data, validate=validate)


def save_goals(data: dict, *, validate: bool = True) -> None:
    if _postgres():
        _pg().save_goals(data, validate=validate)
        return
    datastore.save_goals(data, validate=validate)


def save_notes(data: dict, *, validate: bool = True) -> None:
    if _postgres():
        _pg().save_notes(data, validate=validate)
        return
    datastore.save_notes(data, validate=validate)


def save_todos(data: dict, *, validate: bool = True) -> None:
    if _postgres():
        _pg().save_todos(data, validate=validate)
        return
    datastore.save_todos(data, validate=validate)