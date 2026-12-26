"""The owner's bank weeks as a job stream for run_task_path_smoke_v1.py (``--bench``).

    python run_task_path_smoke_v1.py --bench bank_weekly_bench.py --shape bank_weekly \\
        --jobs 21 --stream-length 21 --output real_tasks/private/bank_weekly_v1.jsonl ...

Each job is one Friday-to-Thursday week. Its only input is ``transactions``: that week's
rows as ``[account, category, amount]`` (no dates, no payee names), in date order, with own
transfers and savings moves left out. The gold answer is computed from those rows by the
description's rule, and cross-checked against ``weekly_categories.weekly``.

Reads ``combined.csv`` and ``categories_resolved.csv`` from ``BANK_WEEKLY_DIR`` (default
``real_tasks/private``, git-ignored). The driver's result rows carry each job's inputs, so
results must be written there too, never into the repository.

The period and files default to the first runs' (21 weeks from 2026-07-17); set
``BANK_WEEKLY_COMBINED``, ``BANK_WEEKLY_CATEGORIES`` (file names in that folder),
``BANK_WEEKLY_FIRST_DAY`` and ``BANK_WEEKLY_WEEKS`` for another.
"""

from __future__ import annotations

import csv
import datetime
import os
from pathlib import Path

import weekly_categories

ROOT = Path(__file__).resolve().parent
FIRST_DAY = "2026-07-17"
WEEKS = 21
RENT_MONTHLY = 895.0
STREAM_SEED = 0
PLANTED = {  # test only (``--plant-fault``, bank weekly V10)
    # fault: rent a penny over the figure the description sets (206.55, not 206.54). It
    # shows every week, and no racer gives it; everything else is right.
    "bank_weekly": """def solve(inputs, readings):
    pence = {'rent': 20655}
    for _account, category, amount in inputs['transactions']:
        if category != 'rent':
            pence[category] = pence.get(category, 0) - round(amount * 100)
    def figure(p):
        return ('-' if p < 0 else '') + f"{abs(p) // 100}.{abs(p) % 100:02d}"
    return ' | '.join(f"{c}: {figure(pence[c])}" for c in sorted(pence))
""",
}
ACCOUNTS = {"main": "current", "monzo": "monzo"}

DESCRIPTION = (
    "Summarise one week of a household's spending by category. transactions lists the week's "
    "transactions as [account, category, amount]: amount is in pounds, negative for money out "
    "and positive for money in. For each category, its figure is money out minus money in, "
    "that is minus the sum of its amounts, so money coming back (a refund, winnings) reduces "
    "the category's spending and a category with more money in than out has a negative figure. "
    "Rent is spread evenly: ignore any transactions in the category 'rent' and give rent a "
    "figure of 206.54 every week. Return the text listing rent and every category that has a "
    "transaction this week, each as '<category>: <figure>' with the figure to two decimals, "
    "sorted by category name and joined by ' | '."
)

SHAPES = [{"name": "bank_weekly", "description": DESCRIPTION, "output": "summary"}]


def folder():
    return Path(os.environ.get("BANK_WEEKLY_DIR", ROOT / "real_tasks" / "private"))


def summary(transactions):
    """The gold answer for one week, by the description's rule."""
    figures = {"rent": 0.0}
    for _account, category, amount in transactions:
        if category != "rent":
            figures[category] = figures.get(category, 0.0) - amount
    figures["rent"] = round(RENT_MONTHLY * 12 / 52, 2)
    return " | ".join(f"{c}: {round(v, 2) + 0.0:.2f}" for c, v in sorted(figures.items()))


def period():
    """``(combined file, categories file, first day, weeks)``, from the environment or the defaults."""
    env = os.environ.get
    return (env("BANK_WEEKLY_COMBINED", "combined.csv"), env("BANK_WEEKLY_CATEGORIES", "categories_resolved.csv"),
            env("BANK_WEEKLY_FIRST_DAY", FIRST_DAY), int(env("BANK_WEEKLY_WEEKS", WEEKS)))


def weeks(base=None):
    """The period's weekly transaction lists, checked against the weekly table."""
    base = Path(base or folder())
    combined, categories_file, first_day, count = period()
    with open(base / combined, encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    with open(base / categories_file, encoding="utf-8-sig") as handle:
        categories = {r["payee"]: r["category"] for r in csv.DictReader(handle)}
    lookup = {weekly_categories.payee_key(p): c for p, c in categories.items()}
    start = datetime.date.fromisoformat(first_day)
    out = [[] for _ in range(count)]
    for r in sorted(rows, key=lambda r: (r["date"], r["time"])):
        week = (datetime.date.fromisoformat(r["date"]) - start).days // 7
        if 0 <= week < count and r["internal"] != "True":
            category = weekly_categories.match(lookup, weekly_categories.payee_key(r["merchant"]))
            if category is None:
                raise KeyError(f"no category for a row on {r['date']}")
            out[week].append([ACCOUNTS[r["account"]], category, round(float(r["amount"]), 2)])
    table, unmatched = weekly_categories.weekly(rows, categories, first_day, count, {"rent": RENT_MONTHLY})
    assert not unmatched
    for w, transactions in enumerate(out):  # the gold must agree with the weekly table
        for part in summary(transactions).split(" | "):
            category, figure = part.split(": ")
            assert abs(table[category][w] - float(figure)) < 0.005, (w, category)
    return out


def stream(shape, seed=STREAM_SEED, length=None):
    if shape["name"] != "bank_weekly":
        raise ValueError(shape["name"])
    return [({"transactions": t}, {}) for t in weeks()[:length]]


def gold(shape, instances):
    return [{"summary": summary(inputs["transactions"])} for inputs, _labels in instances]
