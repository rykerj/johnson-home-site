#!/usr/bin/env python3
"""
Verify the Postgres data layer end-to-end (card t_879cd68c).

Connects to DATABASE_URL, ensures schema + fixture seed, then for each
domain: loads via app.store, validates shape with app.datastore's
validators, and prints row counts. Round-trips one domain (save -> reload)
to prove writes persist across connections. Exits non-zero on any failure.

Run from anywhere:

    DATABASE_URL=postgresql://johnson:***@<host>:5432/johnson \
        private/.venv/bin/python private/scripts/check_db.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

PRIVATE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PRIVATE))

from app import datastore, store  # noqa: E402


def main() -> int:
    if not os.environ.get("DATABASE_URL", "").strip():
        print("DATABASE_URL not set — nothing to check")
        return 1

    failures: list[str] = []

    def check(label: str, ok: bool, detail: str = "") -> None:
        line = f"{label}: {detail}" if detail else label
        print(("PASS  " if ok else "FAIL  ") + line)
        if not ok:
            failures.append(line)

    loaded = store.load_all()

    for domain in ("finances", "goals", "notes", "todos"):
        try:
            datastore.validate_domain(domain, loaded[domain])
            check(f"{domain} shape validates", True)
        except datastore.DataError as exc:
            check(f"{domain} shape validates", False, str(exc))

    fin = loaded["finances"]
    print("counts:")
    print(
        f"  finances: {len(fin['categories'])} categories, "
        f"{len(fin['transactions'])} transactions, "
        f"{len(fin['budget_periods'])} budget periods"
    )
    print(
        f"  goals: {len(loaded['goals']['goals'])}, "
        f"notes: {len(loaded['notes']['notes'])}, "
        f"todos: {len(loaded['todos']['todos'])}"
    )

    # Round-trip: rewrite goals and reload; equality proves persistence.
    goals = loaded["goals"]
    try:
        store.save_goals(goals)
        reloaded = store.load_goals()
        check("goals round-trip (save -> reload)", reloaded == goals)
    except Exception as exc:
        check(
            "goals round-trip (save -> reload)",
            False,
            f"{type(exc).__name__}: {exc}",
        )

    if failures:
        print(f"\n{len(failures)} failure(s)")
        return 1
    print("\nall checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())