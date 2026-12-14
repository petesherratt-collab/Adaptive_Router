"""Weekly totals for each of the owner's categories, worked out by plain code.

Reads the joined table from ``combine_statements.py`` and the owner's filled payee list
from ``payee_list.py`` (its "your category" column), and writes one line per week with a
total for each category. This is the answer key the router's answers are checked against.

The owner's rules (2026-12-14):

- Weeks run Friday to Thursday. Only full weeks inside the data are counted.
- Money moved between the owner's own accounts, and savings-pot moves, are left out.
- Money coming back (refunds, winnings) comes off its payee's category in the week it
  arrives, so a category can be below zero in a week.
- Rent is spread: each week gets the monthly rent x 12 / 52 in place of the payments.
- Other bills count in the week they are paid.
- A payee put in the category "Leave out" is not counted.

Figures are money spent: money out counts up, money in counts down. Sums are kept in pence.

    python weekly_table.py --combined real_tasks/private/combined.csv \\
        --categories real_tasks/private/your_categories.csv --rent-monthly 895 \\
        --out real_tasks/private/weekly.csv --json real_tasks/private/weekly.json
"""
from __future__ import annotations

import argparse
import csv
import datetime
import json
from collections import defaultdict

from payee_list import payee_key

FRIDAY = 4
NO_CATEGORY = "(no category)"
LEAVE_OUT = "Leave out"


def full_weeks(first: datetime.date, last: datetime.date, start_weekday: int = FRIDAY):
    """The (start, end) of every full week inside ``first``..``last``, oldest first."""
    start = first + datetime.timedelta(days=(start_weekday - first.weekday()) % 7)
    weeks = []
    while start + datetime.timedelta(days=6) <= last:
        weeks.append((start, start + datetime.timedelta(days=6)))
        start += datetime.timedelta(days=7)
    return weeks


def pence(amount: str | float) -> int:
    return round(float(amount) * 100)


def weekly_rent(monthly_pence: int) -> int:
    """Monthly rent x 12 / 52 in pence, rounded half up."""
    return (monthly_pence * 12 * 2 + 52) // 104


def read_categories(lines: list[dict]) -> tuple[dict[str, str], dict[str, list[str]]]:
    """Payee -> category from the filled list. Spellings that differ only in capitals or
    spaces are one category, shown as first written; blanks are ``NO_CATEGORY``.
    Also returns the spellings merged, for the report."""
    shown: dict[str, str] = {}
    spellings: dict[str, set[str]] = defaultdict(set)
    payees: dict[str, str] = {}
    for line in lines:
        payee = line["payee"]
        if payee in payees:
            raise ValueError(f"payee listed twice: {payee!r}")
        written = " ".join((line.get("your category") or "").split())
        if not written:
            payees[payee] = NO_CATEGORY
            continue
        key = written.casefold()
        shown.setdefault(key, written)
        spellings[key].add(written)
        payees[payee] = shown[key]
    merged = {shown[k]: sorted(v) for k, v in spellings.items() if len(v) > 1}
    return payees, merged


def weekly_totals(rows, categories: dict[str, str], *, first=None, last=None,
                  rent_category: str = "Rent", rent_monthly_pence: int | None = None,
                  leave_out: tuple[str, ...] = (LEAVE_OUT,)):
    """Totals in pence: ``{"weeks": [(start, end)], "categories": [...], "table": [{cat: p}],
    "report": {...}}``. Raises ValueError if the list and the rows do not match."""
    outside = [r for r in rows if str(r["internal"]) != "True"]
    seen = {payee_key(r["merchant"]) for r in outside}
    missing = sorted(seen - categories.keys())
    extra = sorted(categories.keys() - seen)
    if missing or extra:
        raise ValueError(f"the payee list does not match the statements: "
                         f"{len(missing)} payees not in the list {missing[:5]}, "
                         f"{len(extra)} listed payees not in the statements {extra[:5]}")

    def same(a: str, b: str) -> bool:
        return a.casefold() == b.casefold()

    rent_name = next((c for c in categories.values() if same(c, rent_category)), None)
    if rent_monthly_pence is not None and rent_name is None:
        raise ValueError(f"no payee is in the category {rent_category!r}; "
                         f"name the rent category with --rent-category")
    dates = [datetime.date.fromisoformat(r["date"]) for r in rows]
    weeks = full_weeks(first or min(dates), last or max(dates))
    if not weeks:
        raise ValueError("no full Friday-to-Thursday week in the data")
    week_of = {weeks[0][0] + datetime.timedelta(days=d): i
               for i in range(len(weeks)) for d in range(7 * i, 7 * i + 7)}

    table = [defaultdict(int) for _ in weeks]
    report = {"rows": len(rows), "own_transfers_and_pots": len(rows) - len(outside),
              "outside_full_weeks": 0, "left_out": 0, "left_out_pence": 0,
              "rent_payments_replaced": 0, "rent_payments_pence": 0,
              "counted": 0, "counted_pence": 0}
    for r in outside:
        cat = categories[payee_key(r["merchant"])]
        spent = -pence(r["amount"])
        if any(same(cat, name) for name in leave_out):
            report["left_out"] += 1
            report["left_out_pence"] += spent
            continue
        if rent_monthly_pence is not None and cat == rent_name:
            report["rent_payments_replaced"] += 1
            report["rent_payments_pence"] += spent
            continue
        week = week_of.get(datetime.date.fromisoformat(r["date"]))
        if week is None:
            report["outside_full_weeks"] += 1
            continue
        table[week][cat] += spent
        report["counted"] += 1
        report["counted_pence"] += spent
    if rent_monthly_pence is not None:
        report["rent_per_week_pence"] = weekly_rent(rent_monthly_pence)
        for week in table:
            week[rent_name] += report["rent_per_week_pence"]

    counted = sum(sum(w.values()) for w in table) - report.get("rent_per_week_pence", 0) * len(weeks)
    assert counted == report["counted_pence"], "weekly totals do not add up to the rows counted"
    names = {c for w in table for c in w}
    order = sorted(names, key=lambda c: (c == NO_CATEGORY, -sum(w[c] for w in table), c.casefold()))
    table = [{c: w[c] for c in order} for w in table]
    report["no_category_payees"] = sorted(p for p, c in categories.items() if c == NO_CATEGORY)
    return {"weeks": weeks, "categories": order, "table": table, "report": report}


def money(p: int) -> str:
    return f"{p / 100:.2f}"


def write_csv(result, path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["week from (Fri)", "week to (Thu)", *result["categories"], "total"])
        for (start, end), week in zip(result["weeks"], result["table"]):
            w.writerow([start.isoformat(), end.isoformat(),
                        *(money(week[c]) for c in result["categories"]),
                        money(sum(week.values()))])


def write_json(result, path: str, rules: dict) -> None:
    out = {"rules": rules, "categories": result["categories"], "report": result["report"],
           "weeks": [{"from": s.isoformat(), "to": e.isoformat(), "pence": week}
                     for (s, e), week in zip(result["weeks"], result["table"])]}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--combined", required=True)
    parser.add_argument("--categories", required=True, help="the owner's filled payee list")
    parser.add_argument("--rent-monthly", type=float, help="monthly rent in pounds, to spread weekly")
    parser.add_argument("--rent-category", default="Rent")
    parser.add_argument("--leave-out", action="append", help=f"a category not counted "
                        f"(default {LEAVE_OUT!r}; give the flag again for more)")
    parser.add_argument("--start", help="first day of the data (YYYY-MM-DD); default the first row")
    parser.add_argument("--end", help="last day of the data (YYYY-MM-DD); default the last row")
    parser.add_argument("--out", required=True, help="the weekly table, one line per week")
    parser.add_argument("--json", help="the same in pence, with the rules and the report")
    args = parser.parse_args()

    with open(args.combined, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    with open(args.categories, newline="", encoding="utf-8-sig") as f:
        categories, merged = read_categories(list(csv.DictReader(f)))
    leave_out = tuple(args.leave_out or [LEAVE_OUT])
    day = datetime.date.fromisoformat
    result = weekly_totals(rows, categories,
                           first=day(args.start) if args.start else None,
                           last=day(args.end) if args.end else None,
                           rent_category=args.rent_category,
                           rent_monthly_pence=pence(args.rent_monthly) if args.rent_monthly else None,
                           leave_out=leave_out)
    write_csv(result, args.out)
    if args.json:
        write_json(result, args.json, {"week": "Friday to Thursday", "rent_monthly": args.rent_monthly,
                                       "rent_category": args.rent_category, "leave_out": leave_out,
                                       "money_back": "comes off its category"})

    rep, weeks = result["report"], result["weeks"]
    print(f"{len(weeks)} weeks, {weeks[0][0]} to {weeks[-1][1]}; {len(result['categories'])} categories")
    print(f"rows: {rep['rows']}; own transfers and pots {rep['own_transfers_and_pots']}; "
          f"left out {rep['left_out']} ({money(rep['left_out_pence'])}); "
          f"outside full weeks {rep['outside_full_weeks']}; counted {rep['counted']}")
    if "rent_per_week_pence" in rep:
        print(f"rent: {money(rep['rent_per_week_pence'])} a week in place of "
              f"{rep['rent_payments_replaced']} payments ({money(rep['rent_payments_pence'])})")
    for name, spellings in merged.items():
        print(f"merged spellings into {name!r}: {spellings}")
    if rep["no_category_payees"]:
        print(f"{len(rep['no_category_payees'])} payees have no category and are counted under "
              f"{NO_CATEGORY!r}")
    for c in result["categories"]:
        print(f"  {c:30} {money(sum(w[c] for w in result['table'])):>10}")
    print(f"written to {args.out}" + (f" and {args.json}" if args.json else ""))


if __name__ == "__main__":
    main()
