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
PLANTED = {}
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


def weeks(base=None):
    """The ``WEEKS`` weeks' transaction lists, and the categories table they were drawn with."""
    base = Path(base or folder())
    with open(base / "combined.csv", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    with open(base / "categories_resolved.csv", encoding="utf-8-sig") as handle:
        categories = {r["payee"]: r["category"] for r in csv.DictReader(handle)}
    lookup = {weekly_categories.payee_key(p): c for p, c in categories.items()}
    start = datetime.date.fromisoformat(FIRST_DAY)
    out = [[] for _ in range(WEEKS)]
    for r in sorted(rows, key=lambda r: (r["date"], r["time"])):
        week = (datetime.date.fromisoformat(r["date"]) - start).days // 7
        if 0 <= week < WEEKS and r["internal"] != "True":
            category = lookup[weekly_categories.payee_key(r["merchant"])]  # unmatched rows fail here
            out[week].append([ACCOUNTS[r["account"]], category, round(float(r["amount"]), 2)])
    table, unmatched = weekly_categories.weekly(rows, categories, FIRST_DAY, WEEKS, {"rent": RENT_MONTHLY})
    assert not unmatched
    for w, transactions in enumerate(out):  # the gold must agree with the weekly table
        for part in summary(transactions).split(" | "):
            category, figure = part.split(": ")
            assert abs(table[category][w] - float(figure)) < 0.005, (w, category)
    return out


def stream(shape, seed=STREAM_SEED, length=WEEKS):
    if shape["name"] != "bank_weekly":
        raise ValueError(shape["name"])
    return [({"transactions": t}, {}) for t in weeks()[:length]]


def gold(shape, instances):
    return [{"summary": summary(inputs["transactions"])} for inputs, _labels in instances]
