"""Prospective V8: four unseen calculation-heavy shapes for a long back-to-back stream.

Each job has one prose note that decides one label; everything else is pricing with the
kinds of rule that have caught models out before: started blocks, caps, halves rounded
up, VAT on a rounded subtotal, a meter that rolls over, a discount with a condition,
and a "not available" case. Gold is by construction: ``reference(inputs, labels)`` with
the planted label, checked against hand-worked cases below. The texts come from
``fast_path_planned_bench_v8_prose.json``, written by a model outside the race roster
after this file was frozen.

Run ``python fast_path_planned_bench_v8.py`` to self-verify and print the SHA-256.
"""

from __future__ import annotations

import json
from pathlib import Path
import random

from fast_path_planned_bench_v3 import _money, _round_half_up, load_prose as _load

STREAM_SEED = 20261207
STREAM_LENGTH = 50
OUTPUT = "result"
PROSE_PATH = Path(__file__).resolve().parent / "fast_path_planned_bench_v8_prose.json"

READINGS = {
    "bike_hire": ("rider_note", "plan", ["casual", "member", "student"]),
    "energy_bill": ("tariff_note", "tariff", ["standard", "economy", "green"]),
    "event_tickets": ("booking_note", "booking", ["family", "group", "school"]),
    "parcel_courier": ("delivery_note", "speed", ["standard", "next_day", "same_day"]),
}

CASUAL_BLOCK = 185          # pence per started 30 minutes
MEMBER_FREE_MINUTES = 45
MEMBER_BLOCK = 100          # pence per started 30 minutes after the free 45
CAP = {"casual": 1500, "student": 1500, "member": 1000}
RATE = {"standard": (2450, 4800), "economy": (2180, 6000), "green": (2610, 4500)}  # 1/100 p per kWh, per day
PRICE = {"child": 800, "adult": 1500, "senior": 1100}
RIDE_IDS = ["R1", "R2", "R3", "R4", "R5", "R6", "R7"]
NAMES = ["Ada", "Ben", "Cal", "Dee", "Eli", "Fay", "Gil", "Hal", "Ira", "Jo", "Kai", "Lee", "Max", "Ned",
         "Ola", "Pip", "Quin", "Rae", "Sam", "Tia", "Uma", "Vic", "Wes", "Xan", "Yuri", "Zed"]


def load_prose(path=PROSE_PATH):
    return _load(path)


def _ceil_div(a, b):
    return -(-a // b)


# ---- references -----------------------------------------------------------

def ref_bikes(inputs, labels):
    plan, total, free = labels["plan"], 0, 0
    for ride in inputs["rides"]:
        m = ride["minutes"]
        if plan == "member":
            cost = MEMBER_BLOCK * _ceil_div(max(0, m - MEMBER_FREE_MINUTES), 30)
        else:
            cost = CASUAL_BLOCK * _ceil_div(m, 30)
            if plan == "student":
                cost = _round_half_up(cost, 2)
        free += cost == 0
        total += cost
    longest = inputs["rides"][0]
    for ride in inputs["rides"][1:]:
        if ride["minutes"] > longest["minutes"]:
            longest = ride
    return f"{plan}: total {_money(min(total, CAP[plan]))} | longest {longest['id']} | free rides {free}"


def ref_energy(inputs, labels):
    tariff = labels["tariff"]
    units = inputs["end_reading"] - inputs["start_reading"]
    if units < 0:  # the five-digit meter rolled over
        units += 100000
    rate, standing = RATE[tariff]
    pence = _round_half_up(units * rate + inputs["days"] * standing, 100)
    bill = _round_half_up(pence * 105, 100)
    return f"{tariff}: {units} units | bill {_money(bill)}"


def _band(age):
    if age < 5:
        return "free"
    if age <= 15:
        return "child"
    if age <= 64:
        return "adult"
    return "senior"


def ref_tickets(inputs, labels):
    booking = labels["booking"]
    bands = [_band(p["age"]) for p in inputs["people"]]
    free = bands.count("free")
    prices = [PRICE[b] for b in bands if b != "free"]
    if booking == "school":
        free_adults = min(bands.count("child") // 10, bands.count("adult"))
        free += free_adults
        total = sum(prices) - free_adults * PRICE["adult"]
    else:
        total = sum(prices)
        if booking == "family" and bands.count("adult") >= 2 and bands.count("child") >= 1:
            total = _round_half_up(total * 9, 10)
        if booking == "group" and len(prices) >= 10:
            total = _round_half_up(total * 85, 100)
        total += 150
    return f"{booking}: total {_money(total)} | paying {len(bands) - free} | free {free}"


def ref_courier(inputs, labels):
    speed = labels["speed"]
    if speed == "same_day" and inputs["distance_km"] > 30:
        return "same_day: unavailable"
    grams = sum(inputs["items"])
    price = 399 + 50 * _ceil_div(max(0, grams - 2000), 500) + 2 * max(0, inputs["distance_km"] - 50)
    if speed == "next_day":
        price = _round_half_up(price * 3, 2)
    elif speed == "same_day":
        price *= 2
    return f"{speed}: {_money(price)}"


# ---- generators -------------------------------------------------------------

def _note(r, prose, shape):
    pick = r.choice(READINGS[shape][2])
    return pick, r.choice(prose[shape][pick])


def gen_bikes(r, prose):
    label, text = _note(r, prose, "bike_hire")
    ids = r.sample(RIDE_IDS, r.randint(1, 5))
    rides = [{"id": i, "minutes": r.choice([30, 31, 45, 46, 60, 61, 75, 76, r.randint(1, 240)])} for i in ids]
    return {"rides": rides, "rider_note": text}, {"plan": label}


def gen_energy(r, prose):
    label, text = _note(r, prose, "energy_bill")
    start = r.choice([r.randint(0, 99999), r.randint(99000, 99999)])
    end = (start + r.randint(0, 2500)) % 100000
    return {"start_reading": start, "end_reading": end, "days": r.randint(1, 92), "tariff_note": text}, \
        {"tariff": label}


def gen_tickets(r, prose):
    label, text = _note(r, prose, "event_tickets")
    count = r.choice([r.randint(2, 6), r.randint(8, 14), r.randint(18, 30)])
    names = [r.choice(NAMES) + str(i) for i in range(count)]
    if label == "school":
        ages = [r.randint(6, 15) for _ in range(count - r.randint(1, 4))]
        ages += [r.randint(25, 60) for _ in range(count - len(ages))]
    else:
        ages = [r.choice([r.randint(0, 4), r.randint(5, 15), r.randint(16, 64), r.randint(65, 90)])
                for _ in range(count)]
    return {"people": [{"name": n, "age": a} for n, a in zip(names, ages)], "booking_note": text}, \
        {"booking": label}


def gen_courier(r, prose):
    label, text = _note(r, prose, "parcel_courier")
    items = [r.choice([250, 500, 750, 1000, 1500, r.randint(50, 3000)]) for _ in range(r.randint(1, 4))]
    return {"items": items, "distance_km": r.choice([5, 29, 30, 31, 50, 51, r.randint(1, 120)]),
            "delivery_note": text}, {"speed": label}


SHAPES = [
    {"name": "bike_hire", "reference": ref_bikes, "gen": gen_bikes, "description": (
        "Price a day's bike hire. The rides input is a JSON array of objects with keys 'id' and 'minutes'; the "
        "rider_note input is a message from the rider. Decide from the note which plan the rider is on, as exactly "
        "one of 'casual', 'member' or 'student'. A casual ride costs 1.85 for every started 30 minutes. A student "
        "ride costs half the casual price, rounded to the penny with halves rounded up. A member ride is free for "
        "the first 45 minutes and then costs 1.00 for every started 30 minutes after those 45. The day's total is "
        "capped at 15.00 for casual and student riders and at 10.00 for members. The longest ride has the most "
        "minutes, the first in the list on a tie. Return the text '<plan>: total <total> | longest <id> | free rides "
        "<k>', the total in pounds with two decimals and k the number of rides that cost nothing.")},
    {"name": "energy_bill", "reference": ref_energy, "gen": gen_energy, "description": (
        "Work out an electricity bill. start_reading and end_reading are readings of a five-digit meter (00000 to "
        "99999) and days is the length of the billing period; the tariff_note input is a message about the "
        "customer's tariff. Decide from the note which tariff applies, as exactly one of 'standard', 'economy' or "
        "'green'. The units used are the end reading minus the start reading; if that is negative the meter has "
        "rolled over, so add 100000. Rates per unit and standing charges per day are: standard 24.50p and 48.00p; "
        "economy 21.80p and 60.00p; green 26.10p and 45.00p. The charge before VAT is units times the rate plus "
        "days times the standing charge, rounded to the penny with halves rounded up. The bill adds 5% VAT to that, "
        "rounded to the penny with halves rounded up. Return the text '<tariff>: <units> units | bill <bill>', the "
        "bill in pounds with two decimals.")},
    {"name": "event_tickets", "reference": ref_tickets, "gen": gen_tickets, "description": (
        "Price a booking of event tickets. The people input is a JSON array of objects with keys 'name' and 'age'; "
        "the booking_note input is the organiser's message. Decide from the note what kind of booking it is, as "
        "exactly one of 'family', 'group' or 'school'. Under 5 is free; 5 to 15 is a child at 8.00; 16 to 64 is an "
        "adult at 15.00; 65 and over is a senior at 11.00. A family booking with at least two adults and at least "
        "one child gets 10% off the tickets; a group booking with at least ten paying people gets 15% off the "
        "tickets; each discount is rounded to the penny with halves rounded up. A school booking gets one adult "
        "free for every full ten children, as far as there are adults. Family and group bookings add a booking fee "
        "of 1.50 after any discount; school bookings have no fee. Return the text '<booking>: total <total> | paying "
        "<p> | free <f>', the total in pounds with two decimals, p the people who pay and f the people who go "
        "free.")},
    {"name": "parcel_courier", "reference": ref_courier, "gen": gen_courier, "description": (
        "Quote a courier delivery. The items input is a JSON array of parcel weights in grams, distance_km is a "
        "whole number of kilometres, and the delivery_note input is the customer's message. Decide from the note "
        "which speed the customer wants, as exactly one of 'standard', 'next_day' or 'same_day'. The standard "
        "price is 3.99 for up to 2000 grams in total, plus 0.50 for every started 500 grams over 2000, plus 0.02 "
        "for every kilometre over 50. Next day costs one and a half times the standard price, rounded to the penny "
        "with halves rounded up; same day costs twice the standard price and is not available beyond 30 km. Return "
        "the text '<speed>: <price>' with the price in pounds with two decimals, or 'same_day: unavailable'.")},
]
for _shape in SHAPES:
    _shape["output"] = OUTPUT
    _shape["reading"] = READINGS[_shape["name"]]

# Every expected string below was worked out by hand, not taken from the reference.
TESTS = {
    "bike_hire": [
        # casual: 1, 2, 2, 2 started blocks x 185 = 185 + 370 + 370 + 370 = 1295
        ({"rides": [{"id": "A", "minutes": 30}, {"id": "B", "minutes": 31}, {"id": "C", "minutes": 45},
                    {"id": "D", "minutes": 46}]}, {"plan": "casual"}, "casual: total 12.95 | longest D | free rides 0"),
        # member: A, B, C free; D has 1 minute over 45 -> one block, 100
        ({"rides": [{"id": "A", "minutes": 30}, {"id": "B", "minutes": 31}, {"id": "C", "minutes": 45},
                    {"id": "D", "minutes": 46}]}, {"plan": "member"}, "member: total 1.00 | longest D | free rides 3"),
        # student: 185/2 = 92.5 -> 93 (half up), then 185, 185, 185 -> 648
        ({"rides": [{"id": "A", "minutes": 30}, {"id": "B", "minutes": 31}, {"id": "C", "minutes": 45},
                    {"id": "D", "minutes": 46}]}, {"plan": "student"}, "student: total 6.48 | longest D | free rides 0"),
        # casual cap: 740 + 740 + 185 = 1665 -> 1500; X and Y tie on minutes, X first
        ({"rides": [{"id": "X", "minutes": 120}, {"id": "Y", "minutes": 120}, {"id": "Z", "minutes": 10}]},
         {"plan": "casual"}, "casual: total 15.00 | longest X | free rides 0"),
        # member cap: X 255 over -> 9 blocks 900; Y 55 over -> 2 blocks 200; 1100 -> 1000
        ({"rides": [{"id": "X", "minutes": 300}, {"id": "Y", "minutes": 100}]}, {"plan": "member"},
         "member: total 10.00 | longest X | free rides 0"),
    ],
    "energy_bill": [
        # 100 units x 2450 = 245000; 30 x 4800 = 144000; 389000/100 = 3890p; x1.05 = 4084.5 -> 4085
        ({"start_reading": 1000, "end_reading": 1100, "days": 30}, {"tariff": "standard"},
         "standard: 100 units | bill 40.85"),
        # rollover: 10 - 99990 + 100000 = 20 units; 20 x 2180 + 6000 = 49600 -> 496p; x1.05 = 520.8 -> 521
        ({"start_reading": 99990, "end_reading": 10, "days": 1}, {"tariff": "economy"},
         "economy: 20 units | bill 5.21"),
        # 3 x 2610 + 4500 = 12330 -> 123.3 -> 123p; x1.05 = 129.15 -> 129
        ({"start_reading": 0, "end_reading": 3, "days": 1}, {"tariff": "green"}, "green: 3 units | bill 1.29"),
        # 0 units: 2 x 4800 = 9600 -> 96p; x1.05 = 100.8 -> 101
        ({"start_reading": 500, "end_reading": 500, "days": 2}, {"tariff": "standard"},
         "standard: 0 units | bill 1.01"),
    ],
    "event_tickets": [
        # 1500 + 1500 + 800 + free = 3800; family qualifies -> 3420; + 150 = 3570
        ({"people": [{"name": "A", "age": 40}, {"name": "B", "age": 38}, {"name": "C", "age": 10},
                     {"name": "D", "age": 3}]}, {"booking": "family"}, "family: total 35.70 | paying 3 | free 1"),
        # only one adult: no discount; 1500 + 800 + 150 = 2450
        ({"people": [{"name": "A", "age": 40}, {"name": "C", "age": 10}]}, {"booking": "family"},
         "family: total 24.50 | paying 2 | free 0"),
        # 10 adults: 15000 x 0.85 = 12750; + 150 = 12900
        ({"people": [{"name": f"P{i}", "age": 30} for i in range(10)]}, {"booking": "group"},
         "group: total 129.00 | paying 10 | free 0"),
        # 9 paying adults and a toddler: no discount; 13500 + 150 = 13650
        ({"people": [{"name": f"P{i}", "age": 30} for i in range(9)] + [{"name": "T", "age": 2}]},
         {"booking": "group"}, "group: total 136.50 | paying 9 | free 1"),
        # 20 children 16000; 3 adults, 2 free -> 1500; no fee: 17500
        ({"people": [{"name": f"C{i}", "age": 9} for i in range(20)] + [{"name": f"T{i}", "age": 35} for i in range(3)]},
         {"booking": "school"}, "school: total 175.00 | paying 21 | free 2"),
        # family with a senior: 1500 + 1500 + 800 + 1100 = 4900 -> 4410; + 150 = 4560
        ({"people": [{"name": "A", "age": 40}, {"name": "B", "age": 41}, {"name": "C", "age": 7},
                     {"name": "G", "age": 70}]}, {"booking": "family"}, "family: total 45.60 | paying 4 | free 0"),
    ],
    "parcel_courier": [
        ({"items": [1000, 1000], "distance_km": 10}, {"speed": "standard"}, "standard: 3.99"),
        # 2001 g -> one started 500 g: 449; next day 673.5 -> 674 (half up)
        ({"items": [2001], "distance_km": 10}, {"speed": "next_day"}, "next_day: 6.74"),
        # 4500 g -> 5 started 500 g: 399 + 250 = 649; same day x2 = 1298
        ({"items": [2000, 2500], "distance_km": 20}, {"speed": "same_day"}, "same_day: 12.98"),
        # exactly 30 km is allowed; 31 is not
        ({"items": [100], "distance_km": 30}, {"speed": "same_day"}, "same_day: 7.98"),
        ({"items": [100], "distance_km": 31}, {"speed": "same_day"}, "same_day: unavailable"),
        # 60 km: 10 over -> +20; 399 + 20 = 419
        ({"items": [100], "distance_km": 60}, {"speed": "standard"}, "standard: 4.19"),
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
                   "fast_path_planned_bench_v6", "fast_path_planned_bench_v7"):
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
    print("fast_path_planned_bench_v8.py sha256:", bench_sha256())
