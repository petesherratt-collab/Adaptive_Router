"""Synthetic rows only: no real statement data."""
import weekly_categories as wc


def row(date, merchant, amount, internal=False):
    return {"date": date, "merchant": merchant, "amount": str(amount), "internal": str(internal), "account": "x"}


def test_weekly_nets_money_back_spreads_rent_and_skips_internal():
    rows = [row("2026-01-02", "CAFE ONE", -3.0), row("2026-01-08", "CAFE ONE", 1.0),  # week 0, money back nets
            row("2026-01-09", "SHOP* AB12CD34 TOWN", -10.0),  # order code dropped
            row("2026-01-09", "LANDLORD", -895.0), row("2026-01-09", "ME", -50.0, internal=True),
            row("2026-01-09", "EMPLOYER", 500.0), row("2026-01-16", "CAFE ONE", -9.0)]  # outside 2 weeks
    cats = {"Cafe one": "eating out", "SHOP* TOWN": "shopping", "LANDLORD": "rent", "EMPLOYER": "wages"}
    table, unmatched = wc.weekly(rows, cats, "2026-01-02", 2, {"rent": 895})
    assert unmatched == []
    assert table == {"rent": [206.54, 206.54], "eating out": [2.0, 0.0], "shopping": [0.0, 10.0],
                     "wages": [0.0, -500.0]}


def test_unmatched_rows_are_reported():
    table, unmatched = wc.weekly([row("2026-01-02", "NEW PLACE", -1.0)], {}, "2026-01-02", 1, {})
    assert [r["merchant"] for r in unmatched] == ["NEW PLACE"]


def test_payee_key_drops_order_codes_after_an_asterisk():
    assert wc.payee_key("amazon.co.uk*NU5JT12H4 353-1247766") == wc.payee_key("amazon.co.uk* 353-1247766")


def test_a_title_cut_short_matches_the_one_payee_it_begins():
    lookup = {wc.payee_key(p): c for p, c in {"Transport for London": "travel", "Transport Museum": "fun",
                                              "Corner Cafe": "food"}.items()}
    assert wc.match(lookup, wc.payee_key("Transport for Lon")) == "travel"
    assert wc.match(lookup, wc.payee_key("Transport")) is None  # too short
    assert wc.match(lookup, wc.payee_key("Transport M")) == "fun"
    assert wc.match(lookup, wc.payee_key("Corner")) is None
