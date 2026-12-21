"""
Blueprint with routes: /health and placeholder pages.

The three data pages render counts from the JSON domains loaded via
app.datastore (P1.3); P1.4 replaces these with the real tables/CRUD UI.
"""

from flask import Blueprint, render_template

from app import datastore

main = Blueprint("main", __name__)


@main.route("/health")
def health():
    return {"status": "ok"}, 200


@main.route("/")
def index():
    data = datastore.load_all()
    return render_template(
        "index.html",
        title="Home Dashboard",
        counts={
            "transactions": len(data["finances"]["transactions"]),
            "goals": len(data["goals"]["goals"]),
            "notes": len(data["notes"]["notes"]),
        },
    )


@main.route("/finances")
def finances():
    data = datastore.load_finances()
    categories = data["categories"]
    return render_template(
        "finances.html",
        title="Finances",
        categories=categories,
        category_map={c["id"]: c["name"] for c in categories},
        transactions=data["transactions"],
        budget_periods=data["budget_periods"],
    )


@main.route("/goals")
def goals():
    data = datastore.load_goals()
    return render_template("goals.html", title="Goals", goals=data["goals"])


@main.route("/notes")
def notes():
    data = datastore.load_notes()
    return render_template("notes.html", title="Notes", notes=data["notes"])