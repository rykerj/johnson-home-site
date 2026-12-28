"""
Blueprint with the dashboard pages and CRUD routes (P1.4).

GET pages:
- ``/``            home dashboard (summary cards: finances, next up, goals)
- ``/finances``    transactions table, category totals, budget periods vs
                   actuals, add-transaction form
- ``/goals``       goal list + per-goal progress/status update, add-goal form
- ``/notes``       notes list (chronological), tag filter, add-note form
- ``/notes/<id>/edit``  note editor (GET renders the form)

POST routes (Post/Redirect/Get — every handler redirects back to its page,
so a refresh never double-posts):
- ``/finances/transaction/add``          add a transaction
- ``/finances/transaction/<id>/edit``    edit a transaction (GET renders the editor)
- ``/finances/transaction/<id>/delete``  delete a transaction
- ``/goals/goal/add``                    add a goal
- ``/goals/goal/<id>/update``            update goal progress/status
- ``/notes/note/add``                    add a note
- ``/notes/note/<id>/edit``              save note edits (POST; GET renders)
- ``/notes/note/<id>/delete``            delete a note

Generated ids follow the append-only convention (``txn-NNNN`` etc.): the
number is max(existing) + 1, zero-padded to 4 digits. Saves go through
``app.datastore`` so the JSON files stay canonical (sorted keys, 2-space
indent, trailing newline) and re-validated on write.
"""

from __future__ import annotations

import math
import re
from datetime import date, datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app import datastore

main = Blueprint("main", __name__)

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def fmt_money(amount: float) -> str:
    """``-4200`` -> ``-$4,200.00``. Registered as the Jinja ``money`` filter."""
    value = float(amount)
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value):,.2f}"


def _today() -> str:
    return date.today().isoformat()


def _next_id(records: list[dict], prefix: str) -> str:
    """Append-only id: ``prefix`` + (max number seen) + 1, zero-padded 4 digits."""
    max_n = 0
    for record in records:
        rid = record.get("id")
        if isinstance(rid, str) and rid.startswith(prefix):
            tail = rid[len(prefix):]
            if tail.isdigit():
                max_n = max(max_n, int(tail))
    return f"{prefix}{max_n + 1:04d}"


def _form(name: str, default: str = "") -> str:
    """Strip a form field (missing -> default)."""
    value = request.form.get(name)
    if value is None:
        return default
    return value.strip()


def _is_iso_date(value: str) -> bool:
    if not _DATE_RE.match(value):
        return False
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        return False
    return True


def _parse_amount(raw: str) -> float | None:
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(value):
        return None
    return value


def _parse_progress(raw: str) -> int | None:
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return None
    if 0 <= value <= 100:
        return value
    return None


def _parse_tags(raw: str) -> list[str]:
    """Comma-separated -> deduped lowercase slug list (order preserved)."""
    tags: list[str] = []
    for part in raw.split(","):
        tag = part.strip().lower()
        if tag and tag not in tags:
            tags.append(tag)
    return tags


def _flash_all(messages: list[str], category: str = "error") -> None:
    for message in messages:
        flash(message, category)


_PRIORITY_RANK = {"high": 0, "normal": 1, "low": 2}


def finances_month_summary(finances: dict, month: str | None = None) -> dict:
    """Month-scoped (YYYY-MM) spend/income + top spending categories.

    Schema convention: positive amount = expense, negative = income.
    Shared aggregation for the home summary card and the finances page.
    """
    transactions = finances["transactions"]
    scoped = (
        transactions
        if month is None
        else [t for t in transactions if t["date"][:7] == month]
    )
    spend = sum(t["amount"] for t in scoped if t["amount"] >= 0)
    income = sum(-t["amount"] for t in scoped if t["amount"] < 0)
    cat_spend: dict[str, float] = {}
    for t in scoped:
        if t["amount"] >= 0:
            cid = t["category_id"]
            cat_spend[cid] = cat_spend.get(cid, 0.0) + t["amount"]
    category_map = {c["id"]: c["name"] for c in finances["categories"]}
    top = sorted(cat_spend.items(), key=lambda kv: kv[1], reverse=True)[:3]
    top_categories = [
        {"id": cid, "name": category_map.get(cid, cid), "amount": amt}
        for cid, amt in top
    ]
    return {
        "spend": spend,
        "income": income,
        "net": income - spend,
        "top_categories": top_categories,
        "count": len(scoped),
    }


def period_actuals(transactions: list[dict], period: dict) -> dict[str, float]:
    """Positive-amount transactions per targeted category inside the period
    window. Shared by budget_period_status (index card) and the /finances
    budget view — one formula, no duplicated math."""
    rows: dict[str, float] = {}
    for txn in transactions:
        cid = txn["category_id"]
        if (
            cid in period["targets"]
            and txn["amount"] > 0
            and period["start"] <= txn["date"] <= period["end"]
        ):
            rows[cid] = rows.get(cid, 0.0) + txn["amount"]
    return rows


def budget_period_status(finances: dict) -> dict | None:
    """The budget period covering today, with target vs actual spend."""
    today = _today()
    transactions = finances["transactions"]
    for period in finances["budget_periods"]:
        if period["start"] <= today <= period["end"]:
            target = sum(period["targets"].values())
            actual = sum(period_actuals(transactions, period).values())
            return {
                "period": period,
                "target": target,
                "actual": actual,
                "remaining": target - actual,
            }
    return None


def goals_summary(goals: list[dict]) -> dict:
    """High-level goal status for the home summary card."""
    today = date.today()
    active = [g for g in goals if g["status"] == "active"]
    counts: dict[str, int] = {}
    for g in goals:
        counts[g["status"]] = counts.get(g["status"], 0) + 1
    rows = []
    for g in sorted(active, key=lambda g: g["target_date"]):
        days = (date.fromisoformat(g["target_date"]) - today).days
        rows.append(
            {
                "id": g["id"],
                "title": g["title"],
                "status": g["status"],
                "progress": g["progress"],
                "target_date": g["target_date"],
                "days": days,
                "overdue": days < 0,
            }
        )
    counts_label = " · ".join(
        f"{counts[s]} {s}" for s in ("active", "paused", "done") if counts.get(s)
    )
    return {
        "active_count": len(active),
        "total": len(goals),
        "counts_label": counts_label,
        "rows": rows[:3],
        "next_due": rows[0] if rows else None,
    }


def _todo_sort_key(todo: dict) -> tuple:
    due = todo.get("due_date") or "9999-12-31"
    return (
        1 if todo.get("done") else 0,
        _PRIORITY_RANK.get(todo.get("priority") or "", 1),
        due,
        todo.get("id", ""),
    )


def top_todos(todos: list[dict], limit: int = 3) -> list[dict]:
    """Open todos first: priority rank, then due date (nulls last), then id."""
    open_todos = [t for t in todos if not t.get("done")]
    return sorted(open_todos, key=_todo_sort_key)[:limit]


# ---------------------------------------------------------------------------
# GET pages
# ---------------------------------------------------------------------------

@main.route("/health")
def health():
    return {"status": "ok"}, 200


@main.route("/")
def index():
    data = datastore.load_all()
    this_month = date.today().strftime("%Y-%m")
    month_label = date.today().strftime("%B %Y")
    open_todos = [t for t in data["todos"]["todos"] if not t.get("done")]
    notes = data["notes"]["notes"]
    latest_note = max(notes, key=lambda n: n["date"]) if notes else None
    return render_template(
        "index.html",
        title="Home Dashboard",
        month_label=month_label,
        fin=finances_month_summary(data["finances"], this_month),
        period=budget_period_status(data["finances"]),
        goals=goals_summary(data["goals"]["goals"]),
        todos=top_todos(data["todos"]["todos"]),
        open_count=len(open_todos),
        note_count=len(notes),
        latest_note=latest_note,
    )


@main.route("/finances")
def finances():
    data = datastore.load_finances()
    categories = data["categories"]
    transactions = data["transactions"]
    category_map = {c["id"]: c["name"] for c in categories}
    kind_map = {c["id"]: c["kind"] for c in categories}

    # Category totals: spend = sum of positive amounts, income = sum of
    # absolute negative amounts (schema: positive = expense, negative = income).
    totals = {c["id"]: {"spend": 0.0, "income": 0.0} for c in categories}
    for txn in transactions:
        cid = txn["category_id"]
        if cid in totals:
            if txn["amount"] >= 0:
                totals[cid]["spend"] += txn["amount"]
            else:
                totals[cid]["income"] += -txn["amount"]
    category_totals = [
        {
            "id": c["id"],
            "name": c["name"],
            "kind": c["kind"],
            "spend": totals[c["id"]]["spend"],
            "income": totals[c["id"]]["income"],
        }
        for c in categories
    ]
    total_spend = sum(row["spend"] for row in category_totals)
    total_income = sum(row["income"] for row in category_totals)

    # Budget periods vs actuals (actual = positive transactions inside the
    # period window, per targeted category).
    today = _today()
    budget_view = []
    for period in sorted(data["budget_periods"], key=lambda p: p["start"]):
        actuals = period_actuals(transactions, period)
        rows = []
        for cid, target in sorted(period["targets"].items()):
            rows.append(
                {
                    "category": category_map.get(cid, cid),
                    "target": target,
                    "actual": actuals.get(cid, 0.0),
                    "remaining": target - actuals.get(cid, 0.0),
                }
            )
        budget_view.append(
            {
                "period": period,
                "rows": rows,
                "current": period["start"] <= today <= period["end"],
            }
        )

    return render_template(
        "finances.html",
        title="Finances",
        categories=categories,
        category_map=category_map,
        transactions=sorted(
            transactions, key=lambda t: (t["date"], t["id"]), reverse=True
        ),
        budget_periods=data["budget_periods"],
        category_totals=category_totals,
        total_spend=total_spend,
        total_income=total_income,
        budget_view=budget_view,
        today=today,
    )


@main.route("/goals")
def goals():
    data = datastore.load_goals()
    return render_template(
        "goals.html", title="Goals", goals=data["goals"], today=_today()
    )


@main.route("/todos")
def todos():
    data = datastore.load_todos()
    return render_template(
        "todos.html",
        title="Todos",
        todos=sorted(data["todos"], key=_todo_sort_key),
    )


@main.route("/notes")
def notes():
    data = datastore.load_notes()
    all_notes = sorted(data["notes"], key=lambda n: (n["date"], n["id"]), reverse=True)

    tag_counts: dict[str, int] = {}
    for note in all_notes:
        for tag in note["tags"]:
            tag_counts[tag] = tag_counts.get(tag, 0) + 1

    active_tag = (request.args.get("tag") or "").strip()
    visible = [
        n for n in all_notes if not active_tag or active_tag in n["tags"]
    ]

    return render_template(
        "notes.html",
        title="Notes",
        notes=visible,
        all_tags=sorted(tag_counts),
        tag_counts=tag_counts,
        active_tag=active_tag,
        today=_today(),
    )


@main.route("/notes/<note_id>/edit", methods=["GET", "POST"])
def note_edit(note_id: str):
    """GET renders the editor; POST saves it (PRG redirect back to /notes)."""
    data = datastore.load_notes()
    note = next((n for n in data["notes"] if n["id"] == note_id), None)
    if note is None:
        flash(f"{note_id}: no such note", "error")
        return redirect(url_for("main.notes"))

    if request.method == "GET":
        return render_template("note_edit.html", title="Edit Note", note=note)

    title = _form("title")
    body = _form("body")
    tags = _parse_tags(_form("tags"))
    note_date = _form("date")

    errors: list[str] = []
    if not title:
        errors.append("Title is required.")
    if not _is_iso_date(note_date):
        errors.append("Date must be an ISO date (YYYY-MM-DD).")
    if errors:
        _flash_all(errors)
        return render_template("note_edit.html", title="Edit Note", note=note)

    note["title"] = title
    note["body"] = body
    note["tags"] = tags
    note["date"] = note_date
    datastore.save_notes(data)
    flash(f"Saved {note_id}", "success")
    return redirect(url_for("main.notes"))


# ---------------------------------------------------------------------------
# Todos CRUD
# ---------------------------------------------------------------------------

@main.route("/todos/todo/add", methods=["POST"])
def todo_add():
    title = _form("title")
    notes = _form("notes")
    due = _form("due_date")
    priority = _form("priority", "normal")

    errors: list[str] = []
    if not title:
        errors.append("Title is required.")
    if due and not _is_iso_date(due):
        errors.append("Due date must be an ISO date (YYYY-MM-DD).")
    if priority not in ("high", "normal", "low"):
        errors.append("Priority must be high, normal, or low.")
    if errors:
        _flash_all(errors)
        return redirect(url_for("main.todos"))

    data = datastore.load_todos()
    data["todos"].append(
        {
            "id": _next_id(data["todos"], "todo-"),
            "title": title,
            "notes": notes,
            "done": False,
            "due_date": due or None,
            "priority": priority,
            "created": _today(),
        }
    )
    datastore.save_todos(data)
    flash(f"Added {title}", "success")
    return redirect(url_for("main.todos"))


@main.route("/todos/todo/<todo_id>/toggle", methods=["POST"])
def todo_toggle(todo_id: str):
    data = datastore.load_todos()
    todo = next((t for t in data["todos"] if t["id"] == todo_id), None)
    if todo is None:
        flash(f"{todo_id}: no such todo", "error")
        return redirect(url_for("main.todos"))
    todo["done"] = not todo.get("done", False)
    datastore.save_todos(data)
    flash("Marked done" if todo["done"] else "Reopened", "success")
    return redirect(url_for("main.todos"))


@main.route("/todos/todo/<todo_id>/delete", methods=["POST"])
def todo_delete(todo_id: str):
    data = datastore.load_todos()
    todo = next((t for t in data["todos"] if t["id"] == todo_id), None)
    if todo is None:
        flash(f"{todo_id}: no such todo", "error")
        return redirect(url_for("main.todos"))
    data["todos"].remove(todo)
    datastore.save_todos(data)
    flash(f"Deleted {todo_id}", "success")
    return redirect(url_for("main.todos"))


# ---------------------------------------------------------------------------
# Finances CRUD
# ---------------------------------------------------------------------------

@main.route("/finances/transaction/add", methods=["POST"])
def transaction_add():
    data = datastore.load_finances()
    kind_map = {c["id"]: c["kind"] for c in data["categories"]}

    txn_date = _form("date")
    amount = _parse_amount(_form("amount"))
    category_id = _form("category_id")
    description = _form("description")

    errors: list[str] = []
    if not _is_iso_date(txn_date):
        errors.append("Date must be an ISO date (YYYY-MM-DD).")
    if amount is None:
        errors.append("Amount must be a number (dollars).")
    if category_id not in kind_map:
        errors.append("Category is required and must exist.")
    if not description:
        errors.append("Description is required.")
    if errors:
        _flash_all(errors)
        return redirect(url_for("main.finances"))
    assert amount is not None  # guaranteed by the error checks above

    # Sign convention: positive = expense, negative = income. Income
    # categories are entered as positive amounts and stored negated.
    if kind_map[category_id] == "income" and amount > 0:
        amount = -amount

    txn = {
        "id": _next_id(data["transactions"], "txn-"),
        "date": txn_date,
        "amount": round(amount, 2),
        "category_id": category_id,
        "description": description,
    }
    data["transactions"].append(txn)
    datastore.save_finances(data)
    flash(f"Added {txn['id']} — {description}", "success")
    return redirect(url_for("main.finances"))


@main.route("/finances/transaction/<txn_id>/edit", methods=["GET", "POST"])
def txn_edit(txn_id: str):
    """GET renders the editor; POST saves it (PRG redirect back to /finances)."""
    data = datastore.load_finances()
    kind_map = {c["id"]: c["kind"] for c in data["categories"]}
    txn = next((t for t in data["transactions"] if t["id"] == txn_id), None)
    if txn is None:
        flash(f"{txn_id}: no such transaction", "error")
        return redirect(url_for("main.finances"))

    if request.method == "GET":
        return render_template(
            "txn_edit.html",
            title="Edit Transaction",
            txn=txn,
            categories=data["categories"],
            txn_amount=abs(txn["amount"]),
        )

    txn_date = _form("date")
    amount = _parse_amount(_form("amount"))
    category_id = _form("category_id")
    description = _form("description")

    errors: list[str] = []
    if not _is_iso_date(txn_date):
        errors.append("Date must be an ISO date (YYYY-MM-DD).")
    if amount is None:
        errors.append("Amount must be a number (dollars).")
    if category_id not in kind_map:
        errors.append("Category is required and must exist.")
    if not description:
        errors.append("Description is required.")
    if errors:
        _flash_all(errors)
        return render_template(
            "txn_edit.html",
            title="Edit Transaction",
            txn=txn,
            categories=data["categories"],
            txn_amount=abs(txn["amount"]),
        )
    assert amount is not None  # guaranteed by the error checks above

    # Sign convention: positive = expense, negative = income. Income
    # categories are entered as positive amounts and stored negated.
    if kind_map[category_id] == "income" and amount > 0:
        amount = -amount

    txn["date"] = txn_date
    txn["amount"] = round(amount, 2)
    txn["category_id"] = category_id
    txn["description"] = description
    datastore.save_finances(data)
    flash(f"Saved {txn_id} — {description}", "success")
    return redirect(url_for("main.finances"))


@main.route("/finances/transaction/<txn_id>/delete", methods=["POST"])
def transaction_delete(txn_id: str):
    data = datastore.load_finances()
    before = len(data["transactions"])
    data["transactions"] = [
        t for t in data["transactions"] if t["id"] != txn_id
    ]
    if len(data["transactions"]) == before:
        flash(f"{txn_id}: no such transaction", "error")
        return redirect(url_for("main.finances"))
    datastore.save_finances(data)
    flash(f"Deleted {txn_id}", "success")
    return redirect(url_for("main.finances"))


# ---------------------------------------------------------------------------
# Goals CRUD
# ---------------------------------------------------------------------------

@main.route("/goals/goal/add", methods=["POST"])
def goal_add():
    data = datastore.load_goals()

    title = _form("title")
    description = _form("description")
    target_date = _form("target_date")
    status = _form("status", "active")

    errors: list[str] = []
    if not title:
        errors.append("Title is required.")
    if not _is_iso_date(target_date):
        errors.append("Target date must be an ISO date (YYYY-MM-DD).")
    if status not in datastore.GOAL_STATUSES:
        errors.append(f"Status must be one of {datastore.GOAL_STATUSES}.")
    if errors:
        _flash_all(errors)
        return redirect(url_for("main.goals"))

    goal = {
        "id": _next_id(data["goals"], "goal-"),
        "title": title,
        "description": description,
        "status": status,
        "progress": 0,
        "target_date": target_date,
        "created": _today(),
    }
    data["goals"].append(goal)
    datastore.save_goals(data)
    flash(f"Added {goal['id']} — {title}", "success")
    return redirect(url_for("main.goals"))


@main.route("/goals/goal/<goal_id>/update", methods=["POST"])
def goal_update(goal_id: str):
    data = datastore.load_goals()
    goal = next((g for g in data["goals"] if g["id"] == goal_id), None)
    if goal is None:
        flash(f"{goal_id}: no such goal", "error")
        return redirect(url_for("main.goals"))

    progress = _parse_progress(_form("progress"))
    status = _form("status", goal["status"])

    errors: list[str] = []
    if progress is None:
        errors.append("Progress must be an integer 0-100.")
    if status not in datastore.GOAL_STATUSES:
        errors.append(f"Status must be one of {datastore.GOAL_STATUSES}.")
    if errors:
        _flash_all(errors)
        return redirect(url_for("main.goals"))

    goal["progress"] = progress
    goal["status"] = status
    datastore.save_goals(data)
    flash(f"Updated {goal_id} — {progress}% ({status})", "success")
    return redirect(url_for("main.goals"))


# ---------------------------------------------------------------------------
# Notes CRUD
# ---------------------------------------------------------------------------

@main.route("/notes/note/add", methods=["POST"])
def note_add():
    data = datastore.load_notes()

    title = _form("title")
    body = _form("body")
    tags = _parse_tags(_form("tags"))
    note_date = _form("date") or _today()

    errors: list[str] = []
    if not title:
        errors.append("Title is required.")
    if not _is_iso_date(note_date):
        errors.append("Date must be an ISO date (YYYY-MM-DD).")
    if errors:
        _flash_all(errors)
        return redirect(url_for("main.notes"))

    note = {
        "id": _next_id(data["notes"], "note-"),
        "title": title,
        "body": body,
        "tags": tags,
        "date": note_date,
    }
    data["notes"].append(note)
    datastore.save_notes(data)
    flash(f"Added {note['id']} — {title}", "success")
    return redirect(url_for("main.notes"))


@main.route("/notes/note/<note_id>/delete", methods=["POST"])
def note_delete(note_id: str):
    data = datastore.load_notes()
    before = len(data["notes"])
    data["notes"] = [n for n in data["notes"] if n["id"] != note_id]
    if len(data["notes"]) == before:
        flash(f"{note_id}: no such note", "error")
        return redirect(url_for("main.notes"))
    datastore.save_notes(data)
    flash(f"Deleted {note_id}", "success")
    return redirect(url_for("main.notes"))