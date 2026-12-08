"""Prospective V9: four unseen calculation-heavy shapes for the steady-audit test.

Each job has one prose note that decides one label; everything else is pricing. Each
shape has at least one rule that bites on only a minority of jobs (a minimum fare, a
day over twelve hours, a fair-use limit, every fifth shirt free), the kind of case a
program can get wrong while passing its adoption checks and its probation. Gold is by
construction: ``reference(inputs, labels)`` with the planted label, checked against
hand-worked cases below. The texts come from ``fast_path_planned_bench_v9_prose.json``,
written by a model outside the race roster after this file was frozen.

Run ``python fast_path_planned_bench_v9.py`` to self-verify and print the SHA-256.
"""

from __future__ import annotations

import json
from pathlib import Path
import random

from fast_path_planned_bench_v3 import _money, _round_half_up, load_prose as _load

STREAM_SEED = 20261208
STREAM_LENGTH = 50
OUTPUT = "result"
PROSE_PATH = Path(__file__).resolve().parent / "fast_path_planned_bench_v9_prose.json"

READINGS = {
    "taxi_fare": ("fare_note", "tariff", ["day", "night", "holiday"]),
    "shift_pay": ("contract_note", "contract", ["standard", "apprentice", "night"]),
    "phone_bill": ("plan_note", "plan", ["pay_as_you_go", "bundle", "unlimited"]),
    "laundry_order": ("service_note", "service", ["standard", "express", "eco"]),
}

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
HALF_HOUR = {"standard": 600, "apprentice": 375, "night": 600}   # base pence per half hour
NIGHT_PREMIUM = 90                                                # pence per half hour, never multiplied
ITEM_PRICE = {"shirt": 250, "trousers": 320, "duvet": 1200}


def load_prose(path=PROSE_PATH):
    return _load(path)


def _ceil_div(a, b):
    return -(-a // b)


# ---- references -----------------------------------------------------------

def ref_taxi(inputs, labels):
    tariff = labels["tariff"]
    metered = 320 + 30 * _ceil_div(max(0, inputs["distance_m"] - 1000), 200) + 25 * (inputs["waiting_seconds"] // 60)
    if tariff == "night":
        metered = _round_half_up(metered * 3, 20) * 10      # x1.5, to the nearest 10p, halves up
    elif tariff == "holiday":
        metered = _round_half_up(metered * 2, 10) * 10
    fare = max(600, metered + 100 * max(0, inputs["passengers"] - 4))
    return f"{tariff}: {_money(fare)}"


def ref_shift(inputs, labels):
    contract = labels["contract"]
    base, pay, overtime, breaches = HALF_HOUR[contract], 0, 0, 0
    for shift in inputs["shifts"]:
        halves = round(shift["hours"] * 2)
        if halves > 24:
            breaches += 1
            halves = 24
        if shift["day"] == "Sun":
            pay += halves * base * 2
        elif contract == "apprentice":
            pay += halves * base
        else:
            extra = max(0, halves - 16)
            overtime += extra
            pay += (halves - extra) * base + extra * base * 3 // 2
        if contract == "night":
            pay += halves * NIGHT_PREMIUM
    return f"{contract}: pay {_money(pay)} | overtime hours {overtime // 2}.{5 * (overtime % 2)} | breaches {breaches}"


def ref_phone(inputs, labels):
    plan = labels["plan"]
    minutes = sum(_ceil_div(s, 60) for s in inputs["calls"] if s >= 3)
    texts, data = inputs["texts"], inputs["data_mb"]
    if plan == "pay_as_you_go":
        bill = min(2500, 10 * minutes + 5 * texts + data)
    elif plan == "bundle":
        bill = 1200 + 8 * max(0, minutes - 300) + 4 * max(0, texts - 500) + 100 * _ceil_div(max(0, data - 5000), 500)
    else:
        bill = 3000 + 200 * _ceil_div(max(0, data - 100000), 10000)
    return f"{plan}: bill {_money(bill)} | minutes {minutes}"


def ref_laundry(inputs, labels):
    service = labels["service"]
    counts = {"shirt": 0, "trousers": 0, "duvet": 0}
    for item in inputs["items"]:
        counts[item["type"]] += item["count"]
    sub = sum(ITEM_PRICE[t] * n for t, n in counts.items()) - ITEM_PRICE["shirt"] * (counts["shirt"] // 5)
    if service == "express":
        sub = max(1000, _round_half_up(sub * 3, 2))
    elif service == "eco":
        sub = _round_half_up(sub * 9, 10)
    total = sub if sub >= 3000 else sub + 300
    return f"{service}: total {_money(total)} | items {sum(counts.values())}"


# ---- generators -------------------------------------------------------------

def _note(r, prose, shape):
    pick = r.choice(READINGS[shape][2])
    return pick, r.choice(prose[shape][pick])


def gen_taxi(r, prose):
    label, text = _note(r, prose, "taxi_fare")
    distance = r.choice([r.randint(200, 1500), r.randint(1000, 6000), r.randint(3000, 25000), 1000, 1200, 1201])
    waiting = r.choice([0, 0, 59, 60, 119, r.randint(0, 900)])
    return {"distance_m": distance, "waiting_seconds": waiting, "passengers": r.choice([1, 1, 2, 2, 3, 4, 5, 6, 8]),
            "fare_note": text}, {"tariff": label}


def gen_shift(r, prose):
    label, text = _note(r, prose, "shift_pay")
    days = sorted(r.sample(DAYS, r.randint(1, 6)), key=DAYS.index)
    shifts = [{"day": d, "hours": r.choice([4, 6, 7.5, 8, 8, 8.5, 9, 10, 11.5, 12, r.randint(2, 26) / 2])} for d in days]
    return {"shifts": shifts, "contract_note": text}, {"contract": label}


def gen_phone(r, prose):
    label, text = _note(r, prose, "phone_bill")
    calls = [r.choice([1, 2, 3, 59, 60, 61, r.randint(1, 1800), r.randint(600, 5400)]) for _ in range(r.randint(0, 12))]
    data = r.choice([r.randint(0, 4000), r.randint(4500, 7000), 5000, r.randint(20000, 99000), r.randint(99000, 130000)])
    return {"calls": calls, "texts": r.choice([0, 12, r.randint(0, 600), 500, 501]), "data_mb": data,
            "plan_note": text}, {"plan": label}


def gen_laundry(r, prose):
    label, text = _note(r, prose, "laundry_order")
    kinds = r.sample(["shirt", "trousers", "duvet"], r.randint(1, 3))
    items = [{"type": k, "count": r.choice([1, 2, 3, 4, 5, 6, r.randint(1, 12)]) if k != "duvet" else r.randint(1, 2)}
             for k in kinds]
    if r.random() < 0.15:  # now and then a second line of a type already listed
        extra = r.choice(kinds)
        items.append({"type": extra, "count": r.randint(1, 4) if extra != "duvet" else 1})
    return {"items": items, "service_note": text}, {"service": label}


SHAPES = [
    {"name": "taxi_fare", "reference": ref_taxi, "gen": gen_taxi, "description": (
        "Work out a taxi fare. distance_m is the trip length in metres, waiting_seconds is the time spent waiting, "
        "passengers is the number of passengers, and the fare_note input is a message about when the trip was. "
        "Decide from the note which tariff applies, as exactly one of 'day', 'night' or 'holiday'. The metered fare "
        "is 3.20, which covers the first 1000 metres, plus 0.30 for every started 200 metres beyond 1000, plus 0.25 "
        "for every full minute of waiting. At night the metered fare is one and a half times that, and on a holiday "
        "twice that, in each case rounded to the nearest 0.10 with halves rounded up. Then add 1.00 for each "
        "passenger beyond the fourth. The fare is never less than 6.00. Return the text '<tariff>: <fare>' with the "
        "fare in pounds with two decimals.")},
    {"name": "shift_pay", "reference": ref_shift, "gen": gen_shift, "description": (
        "Work out a week's pay. The shifts input is a JSON array of objects with keys 'day' (Mon to Sun) and 'hours' "
        "(a multiple of 0.5); the contract_note input is a message from the worker. Decide from the note which "
        "contract the worker is on, as exactly one of 'standard', 'apprentice' or 'night'. The base rate is 12.00 an "
        "hour for standard and night workers and 7.50 an hour for apprentices. No more than 12 hours of a shift are "
        "paid; a shift longer than 12 hours is a breach. On Monday to Saturday, paid hours beyond 8 in a shift are "
        "overtime, paid at one and a half times the base rate, except that apprentices get no overtime and are paid "
        "the base rate for every hour. Every paid Sunday hour is paid at twice the base rate and is not overtime. "
        "Night workers also get a premium of 1.80 for every paid hour, which is never multiplied. Return the text "
        "'<contract>: pay <pay> | overtime hours <h> | breaches <b>', the pay in pounds with two decimals, h the "
        "overtime hours with one decimal and b the number of shifts that were breaches.")},
    {"name": "phone_bill", "reference": ref_phone, "gen": gen_phone, "description": (
        "Work out a month's phone bill. The calls input is a JSON array of call lengths in seconds, texts is the "
        "number of texts sent and data_mb is the data used in megabytes; the plan_note input is the customer's "
        "message. Decide from the note which plan the customer is on, as exactly one of 'pay_as_you_go', 'bundle' "
        "or 'unlimited'. A call shorter than 3 seconds is not charged and does not count; every other call counts as "
        "its started minutes. Pay as you go costs 0.10 a minute, 0.05 a text and 0.01 a megabyte, and the month's "
        "bill is capped at 25.00. The bundle costs 12.00 and includes 300 minutes, 500 texts and 5000 megabytes; "
        "beyond those it costs 0.08 a minute, 0.04 a text and 1.00 for every started 500 megabytes. Unlimited costs "
        "30.00, plus 2.00 for every started 10000 megabytes beyond a fair-use limit of 100000 megabytes. Return the "
        "text '<plan>: bill <bill> | minutes <m>', the bill in pounds with two decimals and m the minutes that "
        "count.")},
    {"name": "laundry_order", "reference": ref_laundry, "gen": gen_laundry, "description": (
        "Price a laundry order. The items input is a JSON array of objects with keys 'type' (one of shirt, trousers "
        "or duvet) and 'count'; the same type may appear more than once. The service_note input is the customer's "
        "message. Decide from the note which service the customer wants, as exactly one of 'standard', 'express' or "
        "'eco'. A shirt costs 2.50, trousers 3.20 and a duvet 12.00, and every fifth shirt in the order is free. "
        "Express costs one and a half times that, rounded to the penny with halves rounded up, and an express order "
        "is never less than 10.00 before any fee. Eco is 10% off, rounded to the penny with halves rounded up. A "
        "collection fee of 3.00 is then added, unless the order is already 30.00 or more. Return the text "
        "'<service>: total <total> | items <n>', the total in pounds with two decimals and n the number of items.")},
]
for _shape in SHAPES:
    _shape["output"] = OUTPUT
    _shape["reading"] = READINGS[_shape["name"]]

# Every expected string below was worked out by hand, not taken from the reference.
TESTS = {
    "taxi_fare": [
        # 1000 m is covered by the 3.20; minimum fare lifts it to 6.00
        ({"distance_m": 1000, "waiting_seconds": 0, "passengers": 2}, {"tariff": "day"}, "day: 6.00"),
        # 4000 m beyond -> 20 started blocks = 6.00; 2 minutes 0.50; 5th passenger 1.00: 3.20+6.00+0.50+1.00
        ({"distance_m": 5000, "waiting_seconds": 120, "passengers": 5}, {"tariff": "day"}, "day: 10.70"),
        # 2100 m beyond -> 10.5 -> 11 blocks = 3.30; 6.50 x 1.5 = 9.75 -> nearest 0.10, half up: 9.80
        ({"distance_m": 3100, "waiting_seconds": 0, "passengers": 1}, {"tariff": "night"}, "night: 9.80"),
        # 119 s is one full minute: 3.45 x 2 = 6.90
        ({"distance_m": 1000, "waiting_seconds": 119, "passengers": 1}, {"tariff": "holiday"}, "holiday: 6.90"),
        # 3.20 x 1.5 = 4.80, below the minimum
        ({"distance_m": 500, "waiting_seconds": 0, "passengers": 4}, {"tariff": "night"}, "night: 6.00"),
        # 201 m beyond -> 2 blocks 0.60; 10 minutes 2.50: 6.30; passengers 5 and 6: 8.30
        ({"distance_m": 1201, "waiting_seconds": 600, "passengers": 6}, {"tariff": "day"}, "day: 8.30"),
        # passengers are added after the multiplier: 3.20 x 2 = 6.40, + 4.00 = 10.40
        ({"distance_m": 900, "waiting_seconds": 30, "passengers": 8}, {"tariff": "holiday"}, "holiday: 10.40"),
    ],
    "shift_pay": [
        # Mon 8 x 12 = 96; Tue 8 x 12 + 1.5 x 18 = 123; Sun 4 x 24 = 96: 315
        ({"shifts": [{"day": "Mon", "hours": 8}, {"day": "Tue", "hours": 9.5}, {"day": "Sun", "hours": 4}]},
         {"contract": "standard"}, "standard: pay 315.00 | overtime hours 1.5 | breaches 0"),
        # apprentice: Mon 10 x 7.50 = 75; Sun 2 x 15 = 30
        ({"shifts": [{"day": "Mon", "hours": 10}, {"day": "Sun", "hours": 2}]}, {"contract": "apprentice"},
         "apprentice: pay 105.00 | overtime hours 0.0 | breaches 0"),
        # night: Mon 96 + 18 + 9 x 1.80 = 130.20; Sun 72 + 3 x 1.80 = 77.40: 207.60
        ({"shifts": [{"day": "Mon", "hours": 9}, {"day": "Sun", "hours": 3}]}, {"contract": "night"},
         "night: pay 207.60 | overtime hours 1.0 | breaches 0"),
        # 13.5 hours: 12 paid, 4 of them overtime: 96 + 72 = 168
        ({"shifts": [{"day": "Wed", "hours": 13.5}]}, {"contract": "standard"},
         "standard: pay 168.00 | overtime hours 4.0 | breaches 1"),
        # Sunday breach: 12 paid x 24 = 288; no overtime on Sunday
        ({"shifts": [{"day": "Sun", "hours": 12.5}]}, {"contract": "standard"},
         "standard: pay 288.00 | overtime hours 0.0 | breaches 1"),
        # night breach: 12 paid: 96 + 72 = 168 + 12 x 1.80 = 21.60: 189.60
        ({"shifts": [{"day": "Fri", "hours": 13}]}, {"contract": "night"},
         "night: pay 189.60 | overtime hours 4.0 | breaches 1"),
        # apprentice breach: 12 x 7.50 = 90
        ({"shifts": [{"day": "Sat", "hours": 12.5}]}, {"contract": "apprentice"},
         "apprentice: pay 90.00 | overtime hours 0.0 | breaches 1"),
    ],
    "phone_bill": [
        # 60 s -> 1, 61 s -> 2, 2 s free: 3 minutes 0.30; texts 0.15; 150 MB 1.50
        ({"calls": [60, 61, 2], "texts": 3, "data_mb": 150}, {"plan": "pay_as_you_go"},
         "pay_as_you_go: bill 1.95 | minutes 3"),
        # 60 minutes 6.00 + 2000 MB 20.00 = 26.00 -> capped 25.00
        ({"calls": [3600], "texts": 0, "data_mb": 2000}, {"plan": "pay_as_you_go"},
         "pay_as_you_go: bill 25.00 | minutes 60"),
        ({"calls": [600], "texts": 10, "data_mb": 5000}, {"plan": "bundle"}, "bundle: bill 12.00 | minutes 10"),
        # 18001 s -> 301 minutes: 0.08; 502 texts: 0.08; 5001 MB: one started 500 -> 1.00
        ({"calls": [18001], "texts": 502, "data_mb": 5001}, {"plan": "bundle"}, "bundle: bill 13.16 | minutes 301"),
        # exactly 3 s counts as a started minute
        ({"calls": [3], "texts": 0, "data_mb": 100001}, {"plan": "unlimited"}, "unlimited: bill 32.00 | minutes 1"),
        ({"calls": [], "texts": 900, "data_mb": 100000}, {"plan": "unlimited"}, "unlimited: bill 30.00 | minutes 0"),
        # 120000 MB: 20000 over -> 2 blocks 4.00
        ({"calls": [2, 1], "texts": 0, "data_mb": 120000}, {"plan": "unlimited"}, "unlimited: bill 34.00 | minutes 0"),
    ],
    "laundry_order": [
        # 4 shirts 10.00 + trousers 3.20 = 13.20 + fee 3.00
        ({"items": [{"type": "shirt", "count": 4}, {"type": "trousers", "count": 1}]}, {"service": "standard"},
         "standard: total 16.20 | items 5"),
        # 5 shirts: the fifth free -> 10.00 + fee
        ({"items": [{"type": "shirt", "count": 5}]}, {"service": "standard"}, "standard: total 13.00 | items 5"),
        # shirts split across lines still count together: 3 + 2 = 5 -> one free
        ({"items": [{"type": "shirt", "count": 3}, {"type": "shirt", "count": 2}]}, {"service": "standard"},
         "standard: total 13.00 | items 5"),
        # express 3.75 -> minimum 10.00, + fee
        ({"items": [{"type": "shirt", "count": 1}]}, {"service": "express"}, "express: total 13.00 | items 1"),
        # eco 36.00 -> 32.40, no fee
        ({"items": [{"type": "duvet", "count": 3}]}, {"service": "eco"}, "eco: total 32.40 | items 3"),
        # 5.70 -> 5.13 + fee
        ({"items": [{"type": "trousers", "count": 1}, {"type": "shirt", "count": 1}]}, {"service": "eco"},
         "eco: total 8.13 | items 2"),
        # 11 shirts, 2 free: 22.50 x 1.5 = 33.75, no fee
        ({"items": [{"type": "shirt", "count": 11}]}, {"service": "express"}, "express: total 33.75 | items 11"),
        # 2.50 + 3.20 x 3 = 12.10 -> eco 10.89 + fee
        ({"items": [{"type": "shirt", "count": 1}, {"type": "trousers", "count": 3}]}, {"service": "eco"},
         "eco: total 13.89 | items 4"),
    ],
}


def stream(shape, seed=STREAM_SEED, length=STREAM_LENGTH, prose=None):
    prose = prose if prose is not None else load_prose()
    rng = random.Random(f"{seed}:{shape['name']}")
    seen, out = set(), []
    for _ in range(length * 200):
        inputs, labels = shape["gen"](rng, prose)
        key = json.dumps(inputs, sort_keys=True)
        if key not in seen:
            seen.add(key)
            out.append((inputs, labels))
            if len(out) == length:
                return out
    raise ValueError(f"{shape['name']}: generator cannot supply {length} distinct inputs")


def gold(shape, instances):
    return [{OUTPUT: shape["reference"](inputs, labels)} for inputs, labels in instances]


def placeholder_prose():
    return {s: {label: [f"placeholder {label} {i}" for i in range(3)] for label in values}
            for s, (_, _, values) in READINGS.items()}


def self_verify(prose=None):
    import importlib
    earlier = set()
    for module in ("fast_path_jobs_bench_v1", "fast_path_jobs_bench_v2_large", "fast_path_planned_bench_v2",
                   "fast_path_planned_bench_v3", "fast_path_planned_bench_v4", "fast_path_planned_bench_v5",
                   "fast_path_planned_bench_v6", "fast_path_planned_bench_v7", "fast_path_planned_bench_v8"):
        earlier |= {s["name"] for s in importlib.import_module(module).SHAPES}
    names = [s["name"] for s in SHAPES]
    assert len(names) == len(set(names)) and not set(names) & earlier, "shape names must be new"
    if prose is None:
        prose = load_prose() if PROSE_PATH.exists() else placeholder_prose()
    for shape in SHAPES:
        for inputs, labels, expected in TESTS[shape["name"]]:
            got = shape["reference"](inputs, labels)
            assert got == expected, f"{shape['name']}: {got!r} != {expected!r}"
        values = shape["reading"][2]
        assert all(f"'{v}'" in shape["description"] for v in values), f"{shape['name']}: label missing"
        assert set(prose[shape["name"]]) == set(values) and all(prose[shape["name"]][v] for v in values)
        instances = stream(shape, prose=prose)
        assert [i for i, _ in instances] == [i for i, _ in stream(shape, prose=prose)], "not reproducible"
        for inputs, _ in instances:
            for name in inputs:
                assert name in shape["description"], f"{shape['name']}: input {name} not named"
        assert len({g[OUTPUT] for g in gold(shape, instances)}) > 10, f"{shape['name']}: answers too uniform"
    print(f"self_verify OK: {len(SHAPES)} job shapes, {STREAM_LENGTH} jobs each")


def bench_sha256():
    import hashlib
    with open(__file__, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


if __name__ == "__main__":
    self_verify()
    print("fast_path_planned_bench_v9.py sha256:", bench_sha256())
