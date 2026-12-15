"""Weekly totals for each of the owner's categories, from combine_statements.py output, locally.

    python weekly_categories.py --combined combined.csv --categories categories.csv \\
        --first-day 2026-07-17 --weeks 21 --spread rent=895 --out weekly.csv

``categories.csv`` has columns ``payee`` and ``category``. A row's payee is its merchant
with order codes (words mixing letters and digits) removed, compared ignoring case.
Own transfers and savings moves (``internal``) are left out. Money back nets off its
category. A spread category ignores its actual payments and counts monthly x 12 / 52
each week. Every other row in the weeks must match a payee, or the command fails and
lists them. No model is used; output stays in ``real_tasks/private/`` (git-ignored).
"""

from __future__ import annotations

import argparse
import csv
import datetime
import re
import sys


def payee_key(merchant):
    words = [w for w in merchant.replace("*", "* ").split() if not (re.search(r"[A-Za-z]", w) and re.search(r"\d", w))]
    return " ".join(words).casefold()


def match(lookup, key):
    """The category for a payee key: an exact match, else the one known payee this key begins
    (Monzo's search export cuts titles short: "Transport for Lon"), else None."""
    if key in lookup:
        return lookup[key]
    if len(key) >= 10:
        found = {c for k, c in lookup.items() if k.startswith(key)}
        if len(found) == 1:
            return found.pop()
    return None


def weekly(rows, categories, first_day, weeks, spread):
    """``(table, unmatched)``: table maps category to a list of weekly net amounts out (money in
    is negative); unmatched lists rows in the weeks whose payee has no category."""
    lookup = {payee_key(p): c for p, c in categories.items()}
    start = datetime.date.fromisoformat(first_day)
    table, unmatched = {c: [0.0] * weeks for c in spread}, []
    for r in rows:
        week = (datetime.date.fromisoformat(r["date"]) - start).days // 7
        if not 0 <= week < weeks or r["internal"] in (True, "True"):
            continue
        category = match(lookup, payee_key(r["merchant"]))
        if category is None:
            unmatched.append(r)
        elif category not in spread:
            table.setdefault(category, [0.0] * weeks)[week] -= float(r["amount"])
    for category, monthly in spread.items():
        table[category] = [monthly * 12 / 52] * weeks
    return {c: [round(v, 2) for v in values] for c, values in table.items()}, unmatched


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--combined", required=True)
    parser.add_argument("--categories", required=True)
    parser.add_argument("--first-day", required=True, help="first day of the first week (YYYY-MM-DD)")
    parser.add_argument("--weeks", type=int, required=True)
    parser.add_argument("--spread", action="append", default=[], help="CATEGORY=MONTHLY_AMOUNT, repeatable")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    with open(args.combined, encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    with open(args.categories, encoding="utf-8-sig") as handle:
        categories = {r["payee"]: r["category"] for r in csv.DictReader(handle)}
    spread = {k: float(v) for k, v in (s.split("=", 1) for s in args.spread)}
    table, unmatched = weekly(rows, categories, args.first_day, args.weeks, spread)
    for r in unmatched[:20]:
        print(f"  no category: {r['date']} {r['account']} {r['amount']}", file=sys.stderr)
    if unmatched:
        print(f"{len(unmatched)} rows have no category", file=sys.stderr)
        return 1
    start = datetime.date.fromisoformat(args.first_day)
    heads = [(start + datetime.timedelta(days=7 * w)).isoformat() for w in range(args.weeks)]
    order = sorted(table, key=lambda c: -sum(table[c]))
    with open(args.out, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["category", "kind"] + heads + ["total", "weekly average"])
        for c in order:
            total = sum(table[c])
            sign = 1 if total >= 0 else -1
            writer.writerow([c, "spending" if total >= 0 else "money in"] + [round(sign * v, 2) for v in table[c]]
                            + [round(sign * total, 2), round(sign * total / args.weeks, 2)])
    print(f"{len(table)} categories, {args.weeks} weeks from {args.first_day}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
