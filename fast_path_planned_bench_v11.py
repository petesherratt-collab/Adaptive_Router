"""Prospective V11: four unseen calculation-heavy shapes for the rule-probes-after test.

Each job has one prose note that decides one label; everything else is pricing. Each
shape has rules that bite on only some jobs (every fifth wash free, a fleet discount,
a 30-minute minimum, a second coach, an extra cake tier, free delivery over a line),
the kind of case a program can get wrong while passing its adoption checks. Gold is by
construction: ``reference(inputs, labels)`` with the planted label, checked against
hand-worked cases below. The texts come from ``fast_path_planned_bench_v11_prose.json``,
written by a model outside the race roster after this file was frozen.

Run ``python fast_path_planned_bench_v11.py`` to self-verify and print the SHA-256.
"""

from __future__ import annotations

import json
from pathlib import Path
import random

from fast_path_planned_bench_v3 import _money, _round_half_up, load_prose as _load

STREAM_SEED = 20261210
STREAM_LENGTH = 50
OUTPUT = "result"
PROSE_PATH = Path(__file__).resolve().parent / "fast_path_planned_bench_v11_prose.json"

READINGS = {
    "car_wash": ("wash_note", "service", ["basic", "deluxe", "valet"]),
    "tutor_fees": ("student_note", "level", ["gcse", "a_level", "university"]),
    "coach_hire": ("trip_note", "trip", ["school", "private", "airport"]),
    "cake_order": ("cake_note", "style", ["classic", "vegan", "gluten_free"]),
}

WASH = {"car": 600, "suv": 800, "van": 1000}
BLOCK = {"gcse": 750, "a_level": 900, "university": 1125}


def load_prose(path=PROSE_PATH):
    return _load(path)


def _ceil_div(a, b):
    return -(-a // b)


# ---- references -----------------------------------------------------------

def ref_wash(inputs, labels):
    service = labels["service"]
    total, free = 0, 0
    for position, kind in enumerate(inputs["vehicles"], 1):
        if position % 5 == 0:
            free += 1
            continue
        price = WASH[kind]
        total += price + 400 if service == "deluxe" else price * 5 // 2 if service == "valet" else price
    if inputs["vehicles"].count("van") >= 3:
        total = _round_half_up(total * 85, 100)
    return f"{service}: total {_money(total)} | washes {len(inputs['vehicles'])} | free {free}"


def ref_tutor(inputs, labels):
    level = labels["level"]
    minutes = sum(_ceil_div(max(30, m), 15) * 15 for m in inputs["sessions"])
    fee = minutes // 15 * BLOCK[level]
    if minutes >= 600:
        fee = _round_half_up(fee * 9, 10)
    return f"{level}: fee {_money(fee)} | charged minutes {minutes}"


def ref_coach(inputs, labels):
    trip = labels["trip"]
    people = inputs["passengers"]
    vehicles, base = (1, 15000) if people <= 16 else (1, 30000) if people <= 49 else (_ceil_div(people, 49), 30000)
    if trip == "school":
        base = base * 4 // 5
    price = vehicles * (base + 120 * max(0, inputs["distance_km"] - 50) + 2500 * max(0, inputs["hours"] - 8))
    if trip == "airport":
        price += 3000 * vehicles
    return f"{trip}: price {_money(price)} | vehicles {vehicles}"


def ref_cake(inputs, labels):
    style = labels["style"]
    tiers = max(inputs["tiers"], _ceil_div(inputs["guests"], 20))
    price = 4500 * tiers + 80 * inputs["guests"]
    if style == "vegan":
        price = _round_half_up(price * 23, 20)
    elif style == "gluten_free":
        price = price * 6 // 5
    if price < 15000:
        price += 1200
    return f"{style}: total {_money(price)} | tiers {tiers}"


# ---- generators -------------------------------------------------------------

def _note(r, prose, shape):
    pick = r.choice(READINGS[shape][2])
    return pick, r.choice(prose[shape][pick])


def gen_wash(r, prose):
    label, text = _note(r, prose, "car_wash")
    count = r.choice([1, 2, 3, 4, 4, 5, 6, 10, r.randint(1, 12)])
    kinds = r.choice([["car", "car", "suv", "van"], ["car", "suv"], ["van", "van", "car"]])
    return {"vehicles": [r.choice(kinds) for _ in range(count)], "wash_note": text}, {"service": label}


def gen_tutor(r, prose):
    label, text = _note(r, prose, "tutor_fees")
    sessions = [r.choice([20, 29, 30, 45, 60, 61, 90, 120, 180, r.randint(10, 180)]) for _ in range(r.randint(1, 12))]
    return {"sessions": sessions, "student_note": text}, {"level": label}


def gen_coach(r, prose):
    label, text = _note(r, prose, "coach_hire")
    return {"passengers": r.choice([8, 16, 17, 30, 49, 50, r.randint(1, 49), r.randint(1, 120)]),
            "distance_km": r.choice([20, 50, 51, r.randint(1, 300)]),
            "hours": r.choice([2, 4, 6, 8, 9, r.randint(1, 12)]), "trip_note": text}, {"trip": label}


def gen_cake(r, prose):
    label, text = _note(r, prose, "cake_order")
    tiers = r.randint(1, 4)
    guests = r.choice([r.randint(1, 20 * tiers), r.randint(1, 20 * tiers), 20 * tiers, 20 * tiers + 1, r.randint(1, 110)])
    return {"tiers": tiers, "guests": guests, "cake_note": text}, {"style": label}


SHAPES = [
    {"name": "car_wash", "reference": ref_wash, "gen": gen_wash, "description": (
        "Price a car-wash visit. The vehicles input is a JSON array of vehicle types (car, suv or van), in the "
        "order they are washed; the wash_note input is the customer's message. Decide from the note which service "
        "is wanted, as exactly one of 'basic', 'deluxe' or 'valet'. A basic wash costs 6.00 for a car, 8.00 for an "
        "suv and 10.00 for a van. Deluxe adds 4.00 to each wash; a valet costs two and a half times the basic "
        "price. Every fifth wash in the list (the 5th, 10th and so on) is free. If at least three of the vehicles "
        "are vans, the total gets 15% off, rounded to the penny with halves rounded up. Return the text "
        "'<service>: total <total> | washes <n> | free <k>', the total in pounds with two decimals and k the free "
        "washes.")},
    {"name": "tutor_fees", "reference": ref_tutor, "gen": gen_tutor, "description": (
        "Work out a month's tutoring fee. The sessions input is a JSON array of session lengths in minutes; the "
        "student_note input is a message about the student. Decide from the note which level the student studies "
        "at, as exactly one of 'gcse', 'a_level' or 'university'. The hourly rates are 30.00 for gcse, 36.00 for "
        "a_level and 45.00 for university, charged for every started 15 minutes. A session shorter than 30 "
        "minutes is charged as 30 minutes. If the charged minutes for the month come to 600 or more, the fee gets "
        "10% off, rounded to the penny with halves rounded up. Return the text '<level>: fee <fee> | charged "
        "minutes <m>', the fee in pounds with two decimals.")},
    {"name": "coach_hire", "reference": ref_coach, "gen": gen_coach, "description": (
        "Price a coach hire. passengers is the number of passengers, distance_km the trip length and hours the "
        "hire time; the trip_note input is the organiser's message. Decide from the note what kind of trip it is, "
        "as exactly one of 'school', 'private' or 'airport'. Up to 16 passengers travel in one minibus at a base "
        "price of 150.00; 17 to 49 in one coach at 300.00; 50 or more need as many coaches as it takes at 49 seats "
        "each, each at 300.00. For each vehicle, add 1.20 for every kilometre beyond 50 and 25.00 for every hour "
        "beyond 8. A school trip gets 20% off each vehicle's base price only. An airport trip adds 30.00 per "
        "vehicle. Return the text '<trip>: price <price> | vehicles <v>', the price in pounds with two "
        "decimals.")},
    {"name": "cake_order", "reference": ref_cake, "gen": gen_cake, "description": (
        "Price a celebration cake. tiers is the number of tiers asked for and guests the number of guests; the "
        "cake_note input is the customer's message. Decide from the note which style of cake is wanted, as exactly "
        "one of 'classic', 'vegan' or 'gluten_free'. Each tier serves at most 20 guests, so if too few tiers are "
        "asked for, tiers are added until there are enough. The price is 45.00 a tier plus 0.80 a guest. Vegan "
        "costs 15% more and gluten free 20% more, rounded to the penny with halves rounded up. Delivery costs "
        "12.00, but is free for a cake of 150.00 or more before delivery. Return the text '<style>: total <total> "
        "| tiers <t>', the total in pounds with two decimals and t the tiers made.")},
]
for _shape in SHAPES:
    _shape["output"] = OUTPUT
    _shape["reading"] = READINGS[_shape["name"]]

# Every expected string below was worked out by hand, not taken from the reference.
TESTS = {
    "car_wash": [
        ({"vehicles": ["car", "suv"]}, {"service": "basic"}, "basic: total 14.00 | washes 2 | free 0"),
        # 4 x 10.00, the 5th free
        ({"vehicles": ["car", "car", "car", "car", "suv"]}, {"service": "deluxe"},
         "deluxe: total 40.00 | washes 5 | free 1"),
        # 3 x 25.00 = 75.00, three vans -> 63.75
        ({"vehicles": ["van", "van", "van"]}, {"service": "valet"}, "valet: total 63.75 | washes 3 | free 0"),
        # the 5th (a van) free: 30.00 + 6.00 = 36.00; four vans listed -> 30.60
        ({"vehicles": ["van", "van", "van", "car", "van"]}, {"service": "basic"},
         "basic: total 30.60 | washes 5 | free 1"),
        # 10 suvs, 5th and 10th free: 8 x 12.00
        ({"vehicles": ["suv"] * 10}, {"service": "deluxe"}, "deluxe: total 96.00 | washes 10 | free 2"),
        # two vans only: no fleet discount
        ({"vehicles": ["van", "van", "car"]}, {"service": "basic"}, "basic: total 26.00 | washes 3 | free 0"),
    ],
    "tutor_fees": [
        # 4 + 3 blocks x 7.50
        ({"sessions": [60, 45]}, {"level": "gcse"}, "gcse: fee 52.50 | charged minutes 105"),
        # 20 minutes is charged as 30: 2 x 9.00
        ({"sessions": [20]}, {"level": "a_level"}, "a_level: fee 18.00 | charged minutes 30"),
        # 61 -> 75 minutes: 5 x 11.25
        ({"sessions": [61]}, {"level": "university"}, "university: fee 56.25 | charged minutes 75"),
        # 600 minutes: 40 x 7.50 = 300.00 -> 270.00
        ({"sessions": [120] * 5}, {"level": "gcse"}, "gcse: fee 270.00 | charged minutes 600"),
        # 585 + 30 = 615: 41 x 11.25 = 461.25 -> 415.125 -> 415.13
        ({"sessions": [585, 15]}, {"level": "university"}, "university: fee 415.13 | charged minutes 615"),
        # 599 -> 600 charged: the discount applies on charged minutes
        ({"sessions": [599]}, {"level": "a_level"}, "a_level: fee 324.00 | charged minutes 600"),
    ],
    "coach_hire": [
        ({"passengers": 10, "distance_km": 40, "hours": 4}, {"trip": "private"}, "private: price 150.00 | vehicles 1"),
        # 240.00 + 30 km x 1.20
        ({"passengers": 30, "distance_km": 80, "hours": 6}, {"trip": "school"}, "school: price 276.00 | vehicles 1"),
        # 150.00 + 25.00 + 30.00
        ({"passengers": 16, "distance_km": 50, "hours": 9}, {"trip": "airport"}, "airport: price 205.00 | vehicles 1"),
        # 2 x (300.00 + 60.00 + 50.00)
        ({"passengers": 50, "distance_km": 100, "hours": 10}, {"trip": "private"}, "private: price 820.00 | vehicles 2"),
        ({"passengers": 17, "distance_km": 51, "hours": 8}, {"trip": "school"}, "school: price 241.20 | vehicles 1"),
        # 99 -> 3 coaches: 900.00 + 90.00
        ({"passengers": 99, "distance_km": 10, "hours": 2}, {"trip": "airport"}, "airport: price 990.00 | vehicles 3"),
    ],
    "cake_order": [
        ({"tiers": 1, "guests": 20}, {"style": "classic"}, "classic: total 73.00 | tiers 1"),
        # 21 guests need 2 tiers
        ({"tiers": 1, "guests": 21}, {"style": "classic"}, "classic: total 118.80 | tiers 2"),
        # 98.00 x 1.15 = 112.70 + delivery
        ({"tiers": 2, "guests": 10}, {"style": "vegan"}, "vegan: total 124.70 | tiers 2"),
        # 175.00 x 1.2 = 210.00, no delivery
        ({"tiers": 3, "guests": 50}, {"style": "gluten_free"}, "gluten_free: total 210.00 | tiers 3"),
        ({"tiers": 3, "guests": 30}, {"style": "classic"}, "classic: total 159.00 | tiers 3"),
        # 149.40 is under 150.00: delivery is charged
        ({"tiers": 3, "guests": 18}, {"style": "classic"}, "classic: total 161.40 | tiers 3"),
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
                   "fast_path_planned_bench_v6", "fast_path_planned_bench_v7", "fast_path_planned_bench_v8",
                   "fast_path_planned_bench_v9", "fast_path_planned_bench_v10"):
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
    print("fast_path_planned_bench_v11.py sha256:", bench_sha256())
