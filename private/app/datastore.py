"""
Load/save helpers for the four JSON data domains (finances, goals, notes, todos).

Data layout (P1.3): one pretty-printed JSON document per domain in
private/data/ — finances.json, goals.json, notes.json. Schema is documented
in private/data/SCHEMA.md. Conventions:

- IDs: lowercase string slugs with a domain prefix (``txn-0001``, ``goal-0003``,
  ``note-0002``) or plain slugs for categories (``groceries``). Append-only:
  never reuse an id, even if a record is deleted.
- Dates: ISO 8601 ``YYYY-MM-DD`` strings.
- Amounts: dollars as JSON numbers; positive = expense, negative = income.
- Files are last-write-wins per domain; concurrent edits to the same file
  merge via git (see the workflow note in SCHEMA.md).

Pure stdlib — no new dependencies. Import as ``app.datastore`` or standalone:

    from app.datastore import load_all, load_finances, save_goals
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

#: private/data/ — resolved relative to this module so the app works no matter
#: which directory the process is launched from.
DATA_DIR = Path(__file__).resolve().parent.parent / "data"

DOMAINS = ("finances", "goals", "notes", "todos")

#: Top-level record key per domain (finances holds three collections).
_RECORD_KEYS = {
    "finances": ("categories", "transactions", "budget_periods"),
    "goals": ("goals",),
    "notes": ("notes",),
    "todos": ("todos",),
}

_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

GOAL_STATUSES = ("active", "paused", "done")
CATEGORY_KINDS = ("income", "expense")
TODO_PRIORITIES = ("high", "normal", "low")


class DataError(ValueError):
    """A data file is missing, malformed, or fails shape validation."""


# ---------------------------------------------------------------------------
# Serialization
# ---------------------------------------------------------------------------

def dumps_json(obj: Any) -> str:
    """Deterministic JSON: sorted keys, 2-space indent, trailing newline."""
    return json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def write_json(path: Path, obj: Any) -> None:
    """Write *obj* to *path* in canonical form (pretty, sorted keys)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dumps_json(obj), encoding="utf-8")


# ---------------------------------------------------------------------------
# Paths / loading
# ---------------------------------------------------------------------------

def data_dir() -> Path:
    return DATA_DIR


def data_path(domain: str) -> Path:
    if domain not in DOMAINS:
        raise DataError(f"{domain!r}: unknown domain (expected one of {DOMAINS})")
    return DATA_DIR / f"{domain}.json"


def load(domain: str, *, validate: bool = True) -> dict:
    """Load one domain from private/data/<domain>.json as a dict.

    Raises DataError on missing file / bad JSON, and (when *validate*) on
    shape problems.
    """
    path = data_path(domain)
    if not path.exists():
        raise DataError(f"{path}: no such file")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise DataError(f"{path}: invalid JSON ({exc.msg} at line {exc.lineno})") from exc
    if not isinstance(data, dict):
        raise DataError(f"{path}: top level must be an object, got {type(data).__name__}")
    if validate:
        validate_domain(domain, data)
    return data


def load_finances(*, validate: bool = True) -> dict:
    return load("finances", validate=validate)


def load_goals(*, validate: bool = True) -> dict:
    return load("goals", validate=validate)


def load_notes(*, validate: bool = True) -> dict:
    return load("notes", validate=validate)


def load_todos(*, validate: bool = True) -> dict:
    return load("todos", validate=validate)


def load_all(*, validate: bool = True) -> dict:
    """Load every domain: {'finances': ..., 'goals': ..., 'notes': ..., 'todos': ...}."""
    return {domain: load(domain, validate=validate) for domain in DOMAINS}


# ---------------------------------------------------------------------------
# Saving
# ---------------------------------------------------------------------------

def save(domain: str, data: dict, *, validate: bool = True) -> Path:
    """Validate (optional) and write *data* for *domain*; returns the path."""
    if validate:
        validate_domain(domain, data)
    path = data_path(domain)
    write_json(path, data)
    return path


def save_finances(data: dict, *, validate: bool = True) -> Path:
    return save("finances", data, validate=validate)


def save_goals(data: dict, *, validate: bool = True) -> Path:
    return save("goals", data, validate=validate)


def save_notes(data: dict, *, validate: bool = True) -> Path:
    return save("notes", data, validate=validate)


def save_todos(data: dict, *, validate: bool = True) -> Path:
    return save("todos", data, validate=validate)


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------

def _errors(data: dict, domain: str) -> list[str]:
    """Collect validation problems for a loaded domain document (no raises)."""
    errs: list[str] = []
    keys = _RECORD_KEYS[domain]
    for key in keys:
        if key not in data:
            errs.append(f"missing top-level key {key!r}")
    if errs:
        return errs

    if domain == "finances":
        errs += _validate_finances(data)
    elif domain == "goals":
        errs += _validate_goals(data)
    elif domain == "notes":
        errs += _validate_notes(data)
    elif domain == "todos":
        errs += _validate_todos(data)
    return errs


def validate_domain(domain: str, data: dict) -> None:
    """Raise DataError listing the first few problems in *data*."""
    errs = _errors(data, domain)
    if errs:
        shown = "; ".join(errs[:5])
        suffix = f" (+{len(errs) - 5} more)" if len(errs) > 5 else ""
        raise DataError(f"{domain}.json: {len(errs)} problem(s): {shown}{suffix}")


def _is_record(value: Any) -> bool:
    return isinstance(value, dict)


def _check_records(data: dict, key: str) -> tuple[list, list[str]]:
    """Fetch data[key] as a list of dicts; return (records, errors)."""
    errs: list[str] = []
    value = data.get(key)
    if not isinstance(value, list):
        return [], [f"{key}: must be a list, got {type(value).__name__}"]
    records = []
    for i, item in enumerate(value):
        if not _is_record(item):
            errs.append(f"{key}[{i}]: must be an object, got {type(item).__name__}")
        else:
            records.append(item)
    return records, errs


def _check_id(record: dict, errs: list[str], where: str, prefix_re: re.Pattern | None = None) -> None:
    rid = record.get("id")
    if not isinstance(rid, str) or not rid:
        errs.append(f"{where}.id: must be a non-empty string")
        return
    if not _ID_RE.match(rid):
        errs.append(f"{where}.id: {rid!r} is not a lowercase slug (id convention)")
    if prefix_re and not prefix_re.match(rid):
        errs.append(f"{where}.id: {rid!r} does not match expected prefix")


def _check_str(record: dict, errs: list[str], where: str, field: str) -> None:
    val = record.get(field)
    if not isinstance(val, str):
        errs.append(f"{where}.{field}: must be a string, got {type(val).__name__}")


def _check_date(record: dict, errs: list[str], where: str, field: str) -> None:
    val = record.get(field)
    if not isinstance(val, str) or not _DATE_RE.match(val):
        errs.append(f"{where}.{field}: {val!r} is not an ISO date (YYYY-MM-DD)")


def _check_progress(record: dict, errs: list[str], where: str) -> None:
    val = record.get("progress")
    if not isinstance(val, int) or isinstance(val, bool) or not (0 <= val <= 100):
        errs.append(f"{where}.progress: {val!r} is not an int in 0..100")


def _check_status(record: dict, errs: list[str], where: str) -> None:
    val = record.get("status")
    if val not in GOAL_STATUSES:
        errs.append(f"{where}.status: {val!r} not in {GOAL_STATUSES}")


# ---------------------------------------------------------------------------
# Per-domain validation
# ---------------------------------------------------------------------------

def _validate_finances(data: dict) -> list[str]:
    errs: list[str] = []

    # Categories
    cats, cerrs = _check_records(data, "categories")
    errs += cerrs
    seen_cat_ids: set[str] = set()
    for i, cat in enumerate(cats):
        where = f"categories[{i}] (id={cat.get('id', '?')!r})"
        _check_id(cat, errs, where)
        _check_str(cat, errs, where, "name")
        kind = cat.get("kind")
        if kind not in CATEGORY_KINDS:
            errs.append(f"{where}.kind: {kind!r} not in {CATEGORY_KINDS}")
        cid = cat.get("id")
        if isinstance(cid, str):
            if cid in seen_cat_ids:
                errs.append(f"{where}.id: duplicate category id {cid!r}")
            seen_cat_ids.add(cid)

    # Transactions
    txns, terrs = _check_records(data, "transactions")
    errs += terrs
    seen_txn_ids: set[str] = set()
    for i, txn in enumerate(txns):
        where = f"transactions[{i}] (id={txn.get('id', '?')!r})"
        _check_id(txn, errs, where)
        _check_date(txn, errs, where, "date")
        amount = txn.get("amount")
        if not isinstance(amount, (int, float)) or isinstance(amount, bool):
            errs.append(f"{where}.amount: {amount!r} is not a number (dollars)")
        _check_str(txn, errs, where, "description")
        cid = txn.get("category_id")
        if not isinstance(cid, str):
            errs.append(f"{where}.category_id: must be a string")
        elif seen_cat_ids and cid not in seen_cat_ids:
            errs.append(f"{where}.category_id: {cid!r} does not match any category id")
        tid = txn.get("id")
        if isinstance(tid, str):
            if tid in seen_txn_ids:
                errs.append(f"{where}.id: duplicate transaction id {tid!r}")
            seen_txn_ids.add(tid)

    # Budget periods
    periods, pererrs = _check_records(data, "budget_periods")
    errs += pererrs
    seen_bp_ids: set[str] = set()
    for i, period in enumerate(periods):
        where = f"budget_periods[{i}] (id={period.get('id', '?')!r})"
        _check_id(period, errs, where)
        _check_str(period, errs, where, "label")
        _check_date(period, errs, where, "start")
        _check_date(period, errs, where, "end")
        targets = period.get("targets")
        if not isinstance(targets, dict):
            errs.append(f"{where}.targets: must be an object mapping category_id -> number")
        else:
            for cid, target in targets.items():
                if not isinstance(cid, str):
                    errs.append(f"{where}.targets: key {cid!r} is not a string")
                elif seen_cat_ids and cid not in seen_cat_ids:
                    errs.append(f"{where}.targets: {cid!r} does not match any category id")
                if not isinstance(target, (int, float)) or isinstance(target, bool):
                    errs.append(f"{where}.targets[{cid!r}]: {target!r} is not a number")
        pid = period.get("id")
        if isinstance(pid, str):
            if pid in seen_bp_ids:
                errs.append(f"{where}.id: duplicate budget period id {pid!r}")
            seen_bp_ids.add(pid)

    # Cross-record: dates within period bounds are intentionally NOT enforced
    # (periods are templates; transactions may land outside any period).
    return errs


def _validate_goals(data: dict) -> list[str]:
    errs: list[str] = []
    goals, gerrs = _check_records(data, "goals")
    errs += gerrs
    seen_ids: set[str] = set()
    for i, goal in enumerate(goals):
        where = f"goals[{i}] (id={goal.get('id', '?')!r})"
        _check_id(goal, errs, where)
        _check_str(goal, errs, where, "title")
        _check_str(goal, errs, where, "description")
        _check_status(goal, errs, where)
        _check_progress(goal, errs, where)
        _check_date(goal, errs, where, "target_date")
        _check_date(goal, errs, where, "created")
        gid = goal.get("id")
        if isinstance(gid, str):
            if gid in seen_ids:
                errs.append(f"{where}.id: duplicate goal id {gid!r}")
            seen_ids.add(gid)
    return errs


def _validate_notes(data: dict) -> list[str]:
    errs: list[str] = []
    notes, nerrs = _check_records(data, "notes")
    errs += nerrs
    seen_ids: set[str] = set()
    for i, note in enumerate(notes):
        where = f"notes[{i}] (id={note.get('id', '?')!r})"
        _check_id(note, errs, where)
        _check_str(note, errs, where, "title")
        _check_str(note, errs, where, "body")
        _check_date(note, errs, where, "date")
        tags = note.get("tags")
        if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
            errs.append(f"{where}.tags: must be a list of strings")
        nid = note.get("id")
        if isinstance(nid, str):
            if nid in seen_ids:
                errs.append(f"{where}.id: duplicate note id {nid!r}")
            seen_ids.add(nid)
    return errs


def _validate_todos(data: dict) -> list[str]:
    errs: list[str] = []
    todos, terrs = _check_records(data, "todos")
    errs += terrs
    seen_ids: set[str] = set()
    for i, todo in enumerate(todos):
        where = f"todos[{i}] (id={todo.get('id', '?')!r})"
        _check_id(todo, errs, where)
        _check_str(todo, errs, where, "title")
        done = todo.get("done")
        if not isinstance(done, bool):
            errs.append(f"{where}.done: {done!r} is not a bool")
        due = todo.get("due_date")
        if due is not None and not (isinstance(due, str) and _DATE_RE.match(due)):
            errs.append(f"{where}.due_date: {due!r} is not an ISO date or null")
        priority = todo.get("priority")
        if priority not in TODO_PRIORITIES:
            errs.append(f"{where}.priority: {priority!r} not in {TODO_PRIORITIES}")
        notes = todo.get("notes")
        if notes is not None and not isinstance(notes, str):
            errs.append(f"{where}.notes: {type(notes).__name__} is not a string")
        _check_date(todo, errs, where, "created")
        tid = todo.get("id")
        if isinstance(tid, str):
            if tid in seen_ids:
                errs.append(f"{where}.id: duplicate todo id {tid!r}")
            seen_ids.add(tid)
    return errs