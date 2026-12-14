import csv
import datetime
import json
import subprocess
import sys
from pathlib import Path

import pytest

from weekly_table import (NO_CATEGORY, full_weeks, read_categories, weekly_rent,
                          weekly_totals)

D = datetime.date
ROOT = Path(__file__).resolve().parent.parent


def row(date, merchant, amount, internal=False, account="monzo"):
    return {"date": date, "time": "", "account": account, "merchant": merchant, "note": "",
            "amount": str(amount), "category": "", "internal": str(internal)}


# Made-up rows from Mon 13 Jul to Thu 30 Jul 2026: two full Friday-to-Thursday weeks,
# Fri 17 to Thu 23 Jul and Fri 24 to Thu 30 Jul.
ROWS = [
    row("2026-07-13", "Corner Shop", -5.00),            # before the first Friday
    row("2026-07-17", "Corner Shop", -10.00),           # week 1, Friday
    row("2026-07-20", "Cafe", -4.50),                   # week 1
    row("2026-07-23", "Corner Shop", -2.25),            # week 1, Thursday
    row("2026-07-24", "Corner Shop", -8.00),            # week 2, Friday
    row("2026-07-25", "Corner Shop", 3.00),             # week 2, money back
    row("2026-07-26", "Bookmaker", -10.00),             # week 2
    row("2026-07-27", "Bookmaker", 80.00),              # week 2, a win
    row("2026-07-20", "Landlord", -895.00, account="main"),   # rent, replaced
    row("2026-07-21", "Wages Ltd", 1500.00, account="main"),  # left out
    row("2026-07-22", "Owner Name", -100.00, internal=True, account="main"),
    row("2026-07-22", "Owner Name", 100.00, internal=True),
    row("2026-07-28", "AMAZON* A1B2C3D4E LONDON", -12.00, account="main"),  # week 2
    row("2026-07-30", "AMAZON* Z9Y8X7W6V LONDON", -7.00, account="main"),   # week 2, Thu
]
CATS = {"Corner Shop": "Groceries", "Cafe": "Eating out", "Bookmaker": "Betting",
        "Landlord": "Rent", "Wages Ltd": "Leave out", "AMAZON* LONDON": "Shopping"}


def test_full_weeks_friday_to_thursday():
    weeks = full_weeks(D(2026, 7, 13), D(2026, 12, 11))
    assert len(weeks) == 21
    assert weeks[0] == (D(2026, 7, 17), D(2026, 7, 23))
    assert weeks[-1] == (D(2026, 12, 4), D(2026, 12, 10))
    assert all(s.weekday() == 4 and (e - s).days == 6 for s, e in weeks)
    assert full_weeks(D(2026, 7, 17), D(2026, 7, 23)) == [(D(2026, 7, 17), D(2026, 7, 23))]
    assert full_weeks(D(2026, 7, 17), D(2026, 7, 22)) == []


def test_weekly_rent_is_monthly_times_12_over_52():
    assert weekly_rent(89500) == 20654          # 206.538..., the agreed 206.54
    assert weekly_rent(52 * 100) == 1200


def test_the_owners_rules():
    result = weekly_totals(ROWS, CATS, rent_monthly_pence=89500)
    assert result["weeks"] == [(D(2026, 7, 17), D(2026, 7, 23)), (D(2026, 7, 24), D(2026, 7, 30))]
    week1, week2 = result["table"]
    assert week1 == {"Rent": 20654, "Groceries": 1225, "Shopping": 0, "Eating out": 450,
                     "Betting": 0}
    # Money back comes off its category, so betting is below zero in week 2.
    assert week2 == {"Rent": 20654, "Groceries": 500, "Shopping": 1900, "Eating out": 0,
                     "Betting": -7000}
    rep = result["report"]
    assert rep["own_transfers_and_pots"] == 2
    assert (rep["left_out"], rep["left_out_pence"]) == (1, -150000)
    assert (rep["rent_payments_replaced"], rep["rent_payments_pence"]) == (1, 89500)
    assert rep["outside_full_weeks"] == 1
    assert rep["counted"] == 9
    assert result["categories"][0] == "Rent"


def test_rent_counts_as_paid_without_a_monthly_figure():
    week1, week2 = weekly_totals(ROWS, CATS)["table"]
    assert week1["Rent"] == 89500 and week2["Rent"] == 0


def test_list_must_match_the_statements():
    with pytest.raises(ValueError, match="1 payees not in the list"):
        weekly_totals(ROWS, {k: v for k, v in CATS.items() if k != "Cafe"})
    with pytest.raises(ValueError, match="1 listed payees not in the statements"):
        weekly_totals(ROWS, {**CATS, "Elsewhere": "Groceries"})


def test_rent_category_must_exist_when_spreading():
    with pytest.raises(ValueError, match="no payee is in the category 'Rent'"):
        weekly_totals(ROWS, {**CATS, "Landlord": "Housing"}, rent_monthly_pence=89500)
    result = weekly_totals(ROWS, {**CATS, "Landlord": "Housing"}, rent_category="housing",
                           rent_monthly_pence=89500)
    assert result["table"][0]["Housing"] == 20654


def test_read_categories_merges_spellings_and_marks_blanks():
    lines = [{"payee": "A", "your category": "Groceries"},
             {"payee": "B", "your category": " groceries "},
             {"payee": "C", "your category": "Eating  out"},
             {"payee": "D", "your category": ""}]
    cats, merged = read_categories(lines)
    assert cats == {"A": "Groceries", "B": "Groceries", "C": "Eating out", "D": NO_CATEGORY}
    assert merged == {"Groceries": ["Groceries", "groceries"]}
    with pytest.raises(ValueError, match="listed twice"):
        read_categories(lines + [{"payee": "A", "your category": "X"}])


def test_blank_categories_are_counted_last_and_reported():
    result = weekly_totals(ROWS, {**CATS, "Cafe": NO_CATEGORY})
    assert result["categories"][-1] == NO_CATEGORY
    assert result["report"]["no_category_payees"] == ["Cafe"]


def test_command_line(tmp_path):
    combined = tmp_path / "combined.csv"
    with open(combined, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(ROWS[0]))
        w.writeheader()
        w.writerows(ROWS)
    lines = tmp_path / "your_categories.csv"
    subprocess.run([sys.executable, str(ROOT / "payee_list.py"), "--combined", str(combined),
                    "--out", str(lines)], check=True, capture_output=True)
    with open(lines, newline="", encoding="utf-8-sig") as f:
        filled = [{**d, "your category": CATS[d["payee"]]} for d in csv.DictReader(f)]
    with open(lines, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(filled[0]))
        w.writeheader()
        w.writerows(filled)
    out, js = tmp_path / "weekly.csv", tmp_path / "weekly.json"
    done = subprocess.run([sys.executable, str(ROOT / "weekly_table.py"), "--combined", str(combined),
                           "--categories", str(lines), "--rent-monthly", "895",
                           "--out", str(out), "--json", str(js)],
                          check=True, capture_output=True, text=True)
    assert "2 weeks, 2026-07-17 to 2026-07-30" in done.stdout
    assert "rent: 206.54 a week in place of 1 payments (895.00)" in done.stdout
    with open(out, newline="", encoding="utf-8-sig") as f:
        table = list(csv.reader(f))
    # Categories run from the most spent to the least over all weeks.
    assert table[0] == ["week from (Fri)", "week to (Thu)", "Rent", "Shopping", "Groceries",
                        "Eating out", "Betting", "total"]
    assert table[2] == ["2026-07-24", "2026-07-30", "206.54", "19.00", "5.00", "0.00", "-70.00",
                        "160.54"]
    data = json.loads(js.read_text(encoding="utf-8"))
    assert data["weeks"][1]["pence"]["Betting"] == -7000
    assert data["rules"]["week"] == "Friday to Thursday"
