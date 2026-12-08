"""Prospective V10: four unseen calculation-heavy shapes for the rule-probe test.

Each job has one prose note that decides one label; everything else is pricing. Each
shape has rules that bite on only a minority of jobs (a free seventh night on long
stays, binding over 40 pages, a second infant per adult paying, a floor on the returned
water, a daily cap), the kind of case a program can get wrong while passing its
adoption checks. Gold is by construction: ``reference(inputs, labels)`` with the
planted label, checked against hand-worked cases below. The texts come from
``fast_path_planned_bench_v10_prose.json``, written by a model outside the race roster
after this file was frozen.

Run ``python fast_path_planned_bench_v10.py`` to self-verify and print the SHA-256.
"""

from __future__ import annotations

import json
from pathlib import Path
import random

from fast_path_planned_bench_v3 import _money, _round_half_up, load_prose as _load

STREAM_SEED = 20261209
STREAM_LENGTH = 50
OUTPUT = "result"
PROSE_PATH = Path(__file__).resolve().parent / "fast_path_planned_bench_v10_prose.json"

READINGS = {
    "pet_boarding": ("care_note", "service", ["basic", "premium", "vet"]),
    "print_shop": ("order_note", "service", ["standard", "rush", "student"]),
    "ferry_fare": ("ticket_note", "ticket", ["single", "return", "day_return"]),
    "water_bill": ("tariff_note", "tariff", ["metered", "unmetered", "social"]),
}

VEHICLE = {"none": 0, "car": 2500, "van": 4000}


def load_prose(path=PROSE_PATH):
    return _load(path)


def _ceil_div(a, b):
    return -(-a // b)


# ---- references -----------------------------------------------------------

def ref_pets(inputs, labels):
    service = labels["service"]
    nights = max(1, inputs["check_out_day"] - inputs["check_in_day"])
    free = nights // 7 if nights >= 14 else 0
    total = 0
    for position, pet in enumerate(inputs["pets"]):
        nightly = 1200 if pet["kind"] == "cat" else 1800 + (400 if pet["weight_kg"] > 25 else 0)
        charge = nightly * (nights - free)
        if service == "premium":
            charge = _round_half_up(charge * 13, 10)
        if position > 0:
            charge = _round_half_up(charge * 9, 10)
        total += charge
    if service == "vet":
        total += 2500
    return f"{service}: total {_money(total)} | nights {nights}"


def ref_print(inputs, labels):
    service = labels["service"]
    pages, copies = inputs["pages"], inputs["copies"]
    sheets = copies * (_ceil_div(pages, 2) if inputs["duplex"] else pages)
    total = pages * copies * 5 + (250 * copies if pages > 40 else 0)
    if copies >= 50:
        total = _round_half_up(total * 8, 10)
    if service == "student":
        total = _round_half_up(total * 9, 10)
    elif service == "rush":
        total += 500
    return f"{service}: total {_money(max(300, total))} | sheets {sheets}"


def ref_ferry(inputs, labels):
    ticket = labels["ticket"]
    ages = inputs["passengers"]
    payers = sum(1 for a in ages if a >= 16)
    infants = sum(1 for a in ages if a < 5)
    single = sum(1250 if 16 <= a <= 64 else 900 if a >= 65 else 630 if a >= 5 else 0 for a in ages)
    single += 630 * max(0, infants - payers) + VEHICLE[inputs["vehicle"]]
    if ticket == "return":
        single = _round_half_up(single * 18, 10)
    elif ticket == "day_return":
        single = _round_half_up(single * 3, 2)
    return f"{ticket}: total {_money(single)} | travellers {len(ages)}"


def ref_water(inputs, labels):
    tariff = labels["tariff"]
    units, days = inputs["end_reading"] - inputs["start_reading"], inputs["days"]
    if tariff == "unmetered":
        bill = 110 * days
    else:
        bill = 195 * min(units, 30) + 240 * max(0, units - 30) + 160 * (units * 9 // 10) + 12 * days
        if tariff == "social":
            bill = min(bill, 150 * days)
    return f"{tariff}: {units} m3 | bill {_money(bill)}"


# ---- generators -------------------------------------------------------------

def _note(r, prose, shape):
    pick = r.choice(READINGS[shape][2])
    return pick, r.choice(prose[shape][pick])


def gen_pets(r, prose):
    label, text = _note(r, prose, "pet_boarding")
    start = r.randint(1, 300)
    end = start + r.choice([0, 1, 2, 3, 5, 7, 10, 13, 14, 15, 21, r.randint(0, 30)])
    pets = []
    for _ in range(r.choice([1, 1, 2, 3])):
        kind = r.choice(["dog", "dog", "cat"])
        weight = r.choice([8, 15, 25, 26, 32, r.randint(3, 45)]) if kind == "dog" else r.randint(2, 7)
        pets.append({"kind": kind, "weight_kg": weight})
    return {"check_in_day": start, "check_out_day": end, "pets": pets, "care_note": text}, {"service": label}


def gen_print(r, prose):
    label, text = _note(r, prose, "print_shop")
    return {"pages": r.choice([1, 2, 3, 10, 20, 40, 41, 42, r.randint(1, 120)]),
            "copies": r.choice([1, 1, 2, 5, 10, 49, 50, 60, r.randint(1, 100)]),
            "duplex": r.random() < 0.5, "order_note": text}, {"service": label}


def gen_ferry(r, prose):
    label, text = _note(r, prose, "ferry_fare")
    ages = [r.choice([r.randint(0, 4), r.randint(5, 15), r.randint(16, 64), r.randint(16, 64), r.randint(65, 90),
                      4, 5, 15, 16, 64, 65]) for _ in range(r.randint(1, 5))]
    return {"passengers": ages, "vehicle": r.choice(["none", "none", "car", "van"]), "ticket_note": text}, \
        {"ticket": label}


def gen_water(r, prose):
    label, text = _note(r, prose, "water_bill")
    start = r.randint(0, 5000)
    units = r.choice([r.randint(0, 29), r.randint(0, 29), 30, 31, r.randint(25, 60), 0, 1])
    return {"start_reading": start, "end_reading": start + units, "days": r.randint(1, 92), "tariff_note": text}, \
        {"tariff": label}


SHAPES = [
    {"name": "pet_boarding", "reference": ref_pets, "gen": gen_pets, "description": (
        "Price a stay at a pet hotel. check_in_day and check_out_day are day numbers; the pets input is a JSON "
        "array of objects with keys 'kind' (dog or cat) and 'weight_kg'; the care_note input is the owner's "
        "message. Decide from the note which service the owner wants, as exactly one of 'basic', 'premium' or "
        "'vet'. The nights are check_out_day minus check_in_day, but a stay is always at least 1 night. A cat "
        "costs 12.00 a night; a dog costs 18.00 a night, plus 4.00 a night if it weighs more than 25 kg. On a stay "
        "of 14 nights or more, every seventh night is free for each pet. Premium costs 30% more for each pet, "
        "rounded to the penny with halves rounded up. Every pet after the first in the list gets 10% off its own "
        "charge (after any premium), rounded to the penny with halves rounded up. The vet service adds a single "
        "vet fee of 25.00 to the stay. Return the text '<service>: total <total> | nights <n>', the total in pounds "
        "with two decimals.")},
    {"name": "print_shop", "reference": ref_print, "gen": gen_print, "description": (
        "Price a print order. pages is the number of pages in the document, copies the number of copies, and "
        "duplex says whether it is printed on both sides; the order_note input is the customer's message. Decide "
        "from the note which service applies, as exactly one of 'standard', 'rush' or 'student'. Every printed page "
        "costs 0.05, whether or not it is duplex. A document of more than 40 pages is bound, at 2.50 a copy. An "
        "order of 50 copies or more gets 20% off, rounded to the penny with halves rounded up. Students then get "
        "10% off, rounded to the penny with halves rounded up; rush adds a flat 5.00. No order costs less than "
        "3.00. The sheets are the copies times the pages, or times half the pages rounded up if duplex. Return the "
        "text '<service>: total <total> | sheets <s>', the total in pounds with two decimals.")},
    {"name": "ferry_fare", "reference": ref_ferry, "gen": gen_ferry, "description": (
        "Price a ferry booking. The passengers input is a JSON array of ages, vehicle is one of none, car or van, "
        "and the ticket_note input is the traveller's message. Decide from the note which ticket is wanted, as "
        "exactly one of 'single', 'return' or 'day_return'. A single fare is 12.50 for an adult aged 16 to 64, "
        "9.00 for a senior aged 65 or over, and 6.30 for a child aged 5 to 15. A child under 5 travels free, but "
        "only one such infant per adult or senior; any further infant pays the child fare. A car costs 25.00 and a "
        "van 40.00 on a single. A return costs 1.8 times the whole single price and a day return 1.5 times it, in "
        "each case rounded to the penny with halves rounded up. Return the text '<ticket>: total <total> | "
        "travellers <n>', the total in pounds with two decimals and n the number of passengers.")},
    {"name": "water_bill", "reference": ref_water, "gen": gen_water, "description": (
        "Work out a water bill. start_reading and end_reading are meter readings in cubic metres and days is the "
        "length of the billing period; the tariff_note input is a message about the customer's tariff. Decide "
        "from the note which tariff applies, as exactly one of 'metered', 'unmetered' or 'social'. The units are "
        "the end reading minus the start reading. On the metered tariff, water costs 1.95 a cubic metre for the "
        "first 30 cubic metres and 2.40 for each one after that; sewerage is charged on 90% of the units, rounded "
        "down to a whole cubic metre, at 1.60 a cubic metre; and there is a standing charge of 0.12 a day. The "
        "social tariff is worked out the same way but never costs more than 1.50 a day. The unmetered tariff is a "
        "flat 1.10 a day, whatever the units. Return the text '<tariff>: <units> m3 | bill <bill>', the bill in "
        "pounds with two decimals.")},
]
for _shape in SHAPES:
    _shape["output"] = OUTPUT
    _shape["reading"] = READINGS[_shape["name"]]

# Every expected string below was worked out by hand, not taken from the reference.
TESTS = {
    "pet_boarding": [
        # 3 nights x 18.00
        ({"check_in_day": 10, "check_out_day": 13, "pets": [{"kind": "dog", "weight_kg": 20}]}, {"service": "basic"},
         "basic: total 54.00 | nights 3"),
        # same-day stay is 1 night; dog 22.00 x 1.3 = 28.60; cat 12.00 x 1.3 = 15.60, second pet -10% = 14.04
        ({"check_in_day": 5, "check_out_day": 5, "pets": [{"kind": "dog", "weight_kg": 30}, {"kind": "cat", "weight_kg": 4}]},
         {"service": "premium"}, "premium: total 42.64 | nights 1"),
        # 14 nights: 2 free -> 12 x 12.00 = 144.00, + vet 25.00
        ({"check_in_day": 0, "check_out_day": 14, "pets": [{"kind": "cat", "weight_kg": 3}]}, {"service": "vet"},
         "vet: total 169.00 | nights 14"),
        # 13 nights: none free
        ({"check_in_day": 0, "check_out_day": 13, "pets": [{"kind": "cat", "weight_kg": 3}]}, {"service": "basic"},
         "basic: total 156.00 | nights 13"),
        # exactly 25 kg: no surcharge
        ({"check_in_day": 1, "check_out_day": 3, "pets": [{"kind": "dog", "weight_kg": 25}]}, {"service": "basic"},
         "basic: total 36.00 | nights 2"),
        # 21 nights: 3 free -> 18 x 18.00 = 324.00; second dog 18 x 22.00 = 396.00 -> 356.40
        ({"check_in_day": 0, "check_out_day": 21, "pets": [{"kind": "dog", "weight_kg": 10}, {"kind": "dog", "weight_kg": 26}]},
         {"service": "basic"}, "basic: total 680.40 | nights 21"),
    ],
    "print_shop": [
        # 20 pages x 0.05 = 1.00 -> minimum 3.00
        ({"pages": 10, "copies": 2, "duplex": False}, {"service": "standard"}, "standard: total 3.00 | sheets 20"),
        # 41 pages: 2.05 + binding 2.50; duplex sheets 21
        ({"pages": 41, "copies": 1, "duplex": True}, {"service": "standard"}, "standard: total 4.55 | sheets 21"),
        # 2000 pages 100.00 -> bulk 80.00 -> student 72.00; sheets 50 x 20
        ({"pages": 40, "copies": 50, "duplex": True}, {"service": "student"}, "student: total 72.00 | sheets 1000"),
        ({"pages": 3, "copies": 1, "duplex": False}, {"service": "rush"}, "rush: total 5.15 | sheets 3"),
        # 2.25 + 2.50 = 4.75 -> student 4.275 -> 4.28
        ({"pages": 45, "copies": 1, "duplex": False}, {"service": "student"}, "student: total 4.28 | sheets 45"),
        # 49 copies: no bulk; 49 x 0.50 = 24.50
        ({"pages": 10, "copies": 49, "duplex": True}, {"service": "standard"}, "standard: total 24.50 | sheets 245"),
    ],
    "ferry_fare": [
        ({"passengers": [30, 8, 2], "vehicle": "none"}, {"ticket": "single"}, "single: total 18.80 | travellers 3"),
        # (12.50 + 25.00) x 1.8 = 67.50
        ({"passengers": [40], "vehicle": "car"}, {"ticket": "return"}, "return: total 67.50 | travellers 1"),
        # two infants, one adult: the second infant pays 6.30
        ({"passengers": [30, 1, 3], "vehicle": "none"}, {"ticket": "single"}, "single: total 18.80 | travellers 3"),
        # (9.00 + 6.30 + 40.00) x 1.5 = 82.95
        ({"passengers": [70, 10], "vehicle": "van"}, {"ticket": "day_return"}, "day_return: total 82.95 | travellers 2"),
        # no adult: the infant pays
        ({"passengers": [10, 2], "vehicle": "none"}, {"ticket": "single"}, "single: total 12.60 | travellers 2"),
        # boundaries: 5 and 15 child, 16 and 64 adult, 65 senior: 6.30 x 2 + 12.50 x 2 + 9.00 = 46.60
        ({"passengers": [5, 15, 16, 64, 65], "vehicle": "none"}, {"ticket": "single"},
         "single: total 46.60 | travellers 5"),
    ],
    "water_bill": [
        # 10 x 1.95 + 9 x 1.60 + 30 x 0.12 = 19.50 + 14.40 + 3.60
        ({"start_reading": 100, "end_reading": 110, "days": 30}, {"tariff": "metered"}, "metered: 10 m3 | bill 37.50"),
        # 30 x 1.95 + 5 x 2.40 = 70.50; 31.5 -> 31 x 1.60 = 49.60; 1.20: 121.30
        ({"start_reading": 0, "end_reading": 35, "days": 10}, {"tariff": "metered"}, "metered: 35 m3 | bill 121.30"),
        # the same, capped at 10 x 1.50
        ({"start_reading": 0, "end_reading": 35, "days": 10}, {"tariff": "social"}, "social: 35 m3 | bill 15.00"),
        # 1 unit: 0.9 -> 0 sewerage; 1.95 + 3.60 = 5.55, under the cap
        ({"start_reading": 7, "end_reading": 8, "days": 30}, {"tariff": "social"}, "social: 1 m3 | bill 5.55"),
        ({"start_reading": 0, "end_reading": 50, "days": 30}, {"tariff": "unmetered"}, "unmetered: 50 m3 | bill 33.00"),
        # exactly 30: 58.50 + 27 x 1.60 = 43.20 + 0.12
        ({"start_reading": 0, "end_reading": 30, "days": 1}, {"tariff": "metered"}, "metered: 30 m3 | bill 101.82"),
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
                   "fast_path_planned_bench_v9"):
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
    print("fast_path_planned_bench_v10.py sha256:", bench_sha256())
