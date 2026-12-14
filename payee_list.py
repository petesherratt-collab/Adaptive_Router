"""The list of payees the owner puts their own categories on.

Reads the joined table from ``combine_statements.py`` and writes one line per payee,
own transfers left out, with the "your category" column empty for the owner to fill.

A payee is the statement's name for it with any order number after a ``*`` removed
(``AMAZON* A1B2C3D4E LONDON`` and ``AMAZON* Z9Y8X7W6V LONDON`` are one payee,
``AMAZON* LONDON``). ``payee_key`` is the rule, so the filled list can be matched back
to the rows the same way.

    python payee_list.py --combined real_tasks/private/combined.csv \
        --out real_tasks/private/your_categories.csv
"""
from __future__ import annotations

import argparse
import csv
import re
from collections import defaultdict

ORDER_NUMBER = re.compile(r"\*\s*(?=[A-Z0-9]*\d)[A-Z0-9]{8,10}\b")

COLUMNS = ["payee", "account", "times", "money out", "money in", "first", "last",
           "bank's label", "your category"]


def payee_key(merchant: str) -> str:
    """The statement name with an order number after ``*`` removed."""
    return " ".join(ORDER_NUMBER.sub("* ", merchant).split())


def build(rows: list[dict]) -> list[dict]:
    """One line per payee outside own transfers, largest money out first."""
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        if str(r["internal"]) != "True":
            groups[payee_key(r["merchant"])].append(r)
    lines = []
    for payee, rs in groups.items():
        amounts = [float(r["amount"]) for r in rs]
        dates = sorted(r["date"] for r in rs)
        lines.append({
            "payee": payee,
            "account": " and ".join(sorted({r["account"] for r in rs})),
            "times": len(rs),
            "money out": f"{-sum(a for a in amounts if a < 0):.2f}",
            "money in": f"{sum(a for a in amounts if a > 0):.2f}",
            "first": dates[0],
            "last": dates[-1],
            "bank's label": " / ".join(sorted({r["category"] for r in rs if r["category"]})),
            "your category": "",
        })
    lines.sort(key=lambda d: (-float(d["money out"]), -float(d["money in"]), d["payee"].upper()))
    return lines


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--combined", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    with open(args.combined, newline="", encoding="utf-8") as f:
        lines = build(list(csv.DictReader(f)))
    # utf-8-sig so spreadsheet programs read the curly apostrophes in payee names.
    with open(args.out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(lines)
    print(f"{len(lines)} payees written to {args.out}")


if __name__ == "__main__":
    main()
