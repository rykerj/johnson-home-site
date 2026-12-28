#!/usr/bin/env python3
"""
Validate the P1.3 data model (finances / goals / notes).

Checks performed:
1. Every domain file exists in private/data/ and parses as JSON.
2. Shape validation: required fields, types, enums, id conventions,
   date formats, cross-references (category_id / targets -> categories),
   duplicate ids.
3. Save round-trip: serialize each domain to a temp dir, reload, compare
   equality, and confirm the canonical dump is byte-stable (re-dump == dump).
4. Negative test: a deliberately broken document must raise DataError.

Run from anywhere:

    private/.venv/bin/python private/scripts/check_data.py
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

PRIVATE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PRIVATE))

from app.datastore import (  # noqa: E402
    DOMAINS,
    DATA_DIR,
    DataError,
    dumps_json,
    load,
    validate_domain,
)

failures: list[str] = []
passes: list[str] = []


def check(label: str, ok: bool, detail: str = "") -> None:
    (passes if ok else failures).append(label)
    print(f"  {'PASS' if ok else 'FAIL'}  {label}" + (f"  ({detail})" if detail else ""))


def main() -> int:
    print("== check_data: P1.3 data model validation ==\n")

    # 1. Load + validate all domains from private/data/
    print("[1] load + validate (private/data/)")
    loaded: dict = {}
    for domain in DOMAINS:
        try:
            data = load(domain)
        except DataError as exc:
            check(f"{domain}.json loads+validates", False, str(exc))
            continue
        counts = ", ".join(
            f"{k}={len(v)}" for k, v in data.items() if isinstance(v, list)
        )
        check(f"{domain}.json loads+validates", True, counts)
        loaded[domain] = data

    # 2. Re-validate each loaded document directly (belt and braces)
    print("\n[2] direct validate_domain() on loaded docs")
    for domain in DOMAINS:
        if domain not in loaded:
            continue
        try:
            validate_domain(domain, loaded[domain])
            check(f"{domain}: validate_domain ok", True)
        except DataError as exc:
            check(f"{domain}: validate_domain ok", False, str(exc))

    # 3. Save round-trip: temp dir write -> reload -> compare + byte stability
    print("\n[3] save round-trip (temp dir)")
    with tempfile.TemporaryDirectory(prefix="check_data_") as tmp:
        tmp_dir = Path(tmp)
        for domain in DOMAINS:
            if domain not in loaded:
                continue
            original = loaded[domain]
            tmp_path = tmp_dir / f"{domain}.json"
            tmp_path.write_text(dumps_json(original), encoding="utf-8")
            reloaded = json.loads(tmp_path.read_text(encoding="utf-8"))
            check(f"{domain}: round-trip equal", reloaded == original)
            # byte stability: dumping the reloaded data yields identical bytes
            redump = json.loads(dumps_json(reloaded))
            check(f"{domain}: redump stable", redump == reloaded)
            # canonical form check: file content == dumps_json(reloaded)
            check(
                f"{domain}: canonical bytes",
                tmp_path.read_text(encoding="utf-8") == dumps_json(reloaded),
            )

    # 4. Negative test: broken documents must raise DataError
    print("\n[4] negative tests (must raise DataError)")
    broken_docs = {
        "goals": {"goals": [{"id": "goal-x", "title": "t", "progress": 150}]},
        "notes": {"notes": [{"id": "note-x", "title": "t", "body": "b", "tags": "oops"}]},
        "finances": {"categories": [], "transactions": [{"id": "txn-x", "category_id": "nope"}]},
        "todos": {"todos": [{"id": "todo-x", "title": "t", "notes": "", "done": False, "due_date": "tomorrow", "priority": "urgent", "created": "2026-01-01"}]},
    }
    for domain, doc in broken_docs.items():
        try:
            validate_domain(domain, doc)
            check(f"{domain}: broken doc raises", False, "no error raised")
        except DataError as exc:
            check(f"{domain}: broken doc raises", True, str(exc)[:80])

    print()
    print(f"== {len(passes)} passed, {len(failures)} failed ==")
    for f in failures:
        print(f"  failed: {f}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())