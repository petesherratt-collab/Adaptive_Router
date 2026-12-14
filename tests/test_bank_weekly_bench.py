"""Synthetic files only: no real statement data."""
import csv

import bank_weekly_bench as b


def write(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8") as handle:
        w = csv.DictWriter(handle, fields)
        w.writeheader()
        w.writerows(rows)


def test_stream_and_gold(tmp_path, monkeypatch):
    fields = ["date", "time", "account", "merchant", "note", "amount", "category", "internal"]
    row = lambda d, acct, m, a, internal="False": {"date": d, "time": "10:00", "account": acct, "merchant": m,
                                                   "note": "", "amount": a, "category": "", "internal": internal}
    write(tmp_path / "combined.csv", fields, [
        row("2026-07-16", "monzo", "CAFE", "-9"),  # before the first week
        row("2026-07-17", "monzo", "CAFE", "-3.5"), row("2026-07-18", "monzo", "CAFE", "1.25"),
        row("2026-07-18", "main", "LANDLORD", "-895"), row("2026-07-19", "main", "ME", "-50", "True"),
        row("2026-07-24", "main", "EMPLOYER", "500")])
    write(tmp_path / "categories_resolved.csv", ["payee", "category"],
          [{"payee": "Cafe", "category": "eating out"}, {"payee": "LANDLORD", "category": "rent"},
           {"payee": "EMPLOYER", "category": "wages"}])
    monkeypatch.setenv("BANK_WEEKLY_DIR", str(tmp_path))
    monkeypatch.setattr(b, "WEEKS", 2)
    instances = b.stream(b.SHAPES[0], length=2)
    assert [i["transactions"] for i, _ in instances] == [
        [["monzo", "eating out", -3.5], ["monzo", "eating out", 1.25], ["current", "rent", -895.0]],
        [["current", "wages", 500.0]]]
    assert [g["summary"] for g in b.gold(b.SHAPES[0], instances)] == [
        "eating out: 2.25 | rent: 206.54", "rent: 206.54 | wages: -500.00"]


def test_summary_rounds_and_never_prints_minus_zero():
    assert b.summary([["monzo", "hobbies", -18.99], ["monzo", "hobbies", 18.99]]) == "hobbies: 0.00 | rent: 206.54"
