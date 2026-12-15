"""Synthetic layouts only: no real statement text."""
import combine_statements
import monzo_pdf

TEXT = "\n".join([
    "Transaction ID   Date   Time   Type   Name   Emoji   Category   Amount   Currency   Money Out   Money In",
    "tx_0000AAA1",
    "        01/02/2026      09:00:01 Card payment   Corner Cafe   \U0001F37D   Eating out   -2.5 GBP   -2.5 GBP"
    "   1 High Street   CORNER CAFE TOWN GBR -2.5",
    "tx_0000AAA2",
    "        01/02/2026      10:00:02 Card payment          \U0001F686",
    "                         City Buses Ltd   Transport   -1,003.7 GBP   -1,003.7 GBP   Fare for Monday",
    "                                                                                     Station",
    "\ftx_0000AAA3",
    "        02/02/2026      11:00:03 Card payment          \U0001F378Inn Eating out",
    "                         The Old - J D                 -3.49 GBP   -3.49 GBP   47 High Street",
    "tx_0000AAA4",
    "        02/02/2026      12:00:04 overdraft                       General   -0.02 GBP   -0.02 GBP"
    "   This is the charge   -0.02",
    "tx_0000AAA5",
    "        03/02/2026      13:00:05 Faster payment A N OTHER     Transfers   100 GBP   100 GBP   REF   100",
    "tx_0000AAA6",
    "        03/02/2026      14:00:06 Pot transfer   Rainy day Pot   Savings   -0.75 GBP   -0.75 GBP   Round up",
])


def test_parse_reads_each_transaction():
    rows, problems = monzo_pdf.parse_text(TEXT)
    assert problems == []
    assert [r["Transaction ID"] for r in rows] == [f"tx_0000AAA{n}" for n in range(1, 7)]
    assert [r["Amount"] for r in rows] == ["-2.5", "-1003.7", "-3.49", "-0.02", "100", "-0.75"]
    assert [r["Type"] for r in rows] == ["Card payment"] * 3 + ["overdraft", "Faster payment", "Pot transfer"]
    assert [r["Category"] for r in rows] == ["Eating out", "Transport", "Eating out", "General", "Transfers",
                                             "Savings"]
    assert rows[0]["Name"] == "Corner Cafe"  # emoji dropped
    assert rows[1]["Name"] == "City Buses Ltd"  # name on the line after the type
    assert rows[2]["Name"] == "Inn The Old - J D"  # name wrapped around the category: both parts kept
    assert rows[3]["Name"] == "overdraft"  # no name: the type stands in
    assert rows[0]["Date"] == "01/02/2026" and rows[0]["Time"] == "09:00:01"


def test_unknown_category_is_reported():
    text = "tx_0000BBB1\n  01/02/2026  09:00:01 Card payment   Shop   Made up   -2 GBP   -2 GBP"
    rows, problems = monzo_pdf.parse_text(text)
    assert problems and problems[0][0] == "tx_0000BBB1"


def test_cross_check_agrees_and_catches_a_wrong_amount():
    rows, _ = monzo_pdf.parse_text(TEXT)
    cells = [("09:00:01", "Card payment", "Eating out", "-2.5"),
             ("h 10:00:02", "Card payment", "Transport", "-1,003.7"),  # stray letter from the date cell
             ("11:00:03", "Card payment", "Eating out", "-3.49"),
             ("12:00:04", "overdraft", "General", "-0.02"),
             ("13:00:05", "Faster payment", "Transfers", "100"),
             ("14:00:06", "Pot transfer", "Savings", "-0.75")]
    assert monzo_pdf.cross_check(rows, cells) == []
    wrong = list(cells)
    wrong[2] = ("11:00:03", "Card payment", "Eating out", "-3.94")
    assert [p[0] for p in monzo_pdf.cross_check(rows, wrong)] == [3]
    assert monzo_pdf.cross_check(rows, cells[:-1])[0][0] == 0


def test_combine_marks_monzo_savings_internal_whatever_the_case():
    main_rows = [{"date": "2026-02-01", "kind": "Transfer to", "merchant": "A N OTHER", "description": "x",
                  "amount": "-100.0"}]
    monzo_rows = [{"date": "2026-02-02", "time": "10:00", "merchant": "A N OTHER", "note": "", "amount": 100.0,
                   "category": "Transfers"},
                  {"date": "2026-02-02", "time": "11:00", "merchant": "Rainy day Pot", "note": "", "amount": -0.75,
                   "category": "Savings"},
                  {"date": "2026-02-02", "time": "12:00", "merchant": "Cafe", "note": "", "amount": -2.5,
                   "category": "Eating out"}]
    rows, paired = combine_statements.combine(main_rows, monzo_rows, "OTHER", end="2026-02-02")
    assert paired == 1
    assert {r["merchant"]: r["internal"] for r in rows if r["account"] == "monzo"} == \
        {"A N OTHER": True, "Rainy day Pot": True, "Cafe": False}


SEARCH = "\n".join([
    "ID              Created         Title             Subtitle          Amount         Currency   Categories",
    "tx_0000AbC31/07/26, 23:08 A N OTHERRef-1                        100 GBP        transfers",
    "tx_0000AbD 31/07/26, 7:05 Corner Cafe                          -2.5 GBP       eating_out",
    "\ftx_0000AbE",
    "             30/07/26, 10:50 Buses For LonTravel charge         -1,001.75 GBP       transport",
])


def test_search_export_reads_each_transaction_and_joins_the_table_cells():
    rows, problems = monzo_pdf.parse_search_text(SEARCH)
    assert problems == []
    assert [(r["Created"], r["Amount"], r["Categories"]) for r in rows] == [
        ("31/07/26, 23:08", "100", "transfers"), ("31/07/26, 7:05", "-2.5", "eating_out"),
        ("30/07/26, 10:50", "-1001.75", "transport")]
    cells = [["tx_0000AbC", "31/07/26, 23:08", "A N OTHE", "R Ref-1", "100", "GBP", "transfers"],
             ["tx_0000Ab", "D 31/07/26, 7:05", "Corner Cafe", "", "-2.5", "GBP", "eating_out"],
             ["tx_0000AbE", "30/07/26, 10:50", "Buses For Lon", "Travel charge", "e -1,001.75", "GBP", "transport"]]
    joined, disagreements = monzo_pdf.search_rows(rows, cells)
    assert disagreements == []
    assert [r["Title"] for r in joined] == ["A N OTHE", "Corner Cafe", "Buses For Lon"]
    wrong = [list(c) for c in cells]
    wrong[1][4] = "-2.6"
    assert [d[0] for d in monzo_pdf.search_rows(rows, wrong)[1]] == [2]
