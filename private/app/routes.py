"""
Blueprint with routes: /health and placeholder pages.
"""

from flask import Blueprint, render_template

main = Blueprint("main", __name__)


@main.route("/health")
def health():
    return {"status": "ok"}, 200


@main.route("/")
def index():
    return render_template("index.html", title="Home Dashboard")


@main.route("/finances")
def finances():
    return render_template("finances.html", title="Finances")


@main.route("/goals")
def goals():
    return render_template("goals.html", title="Goals")


@main.route("/notes")
def notes():
    return render_template("notes.html", title="Notes")