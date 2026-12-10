"""Prospective V13: four unseen calculation-heavy shapes for rule probes V4.

Each job has one prose note that decides one label; everything else is pricing. Two
shapes take a list of named items (ski kit, pottery pieces). Each shape has rules that
bite on only some jobs (days beyond five at half price, a free junior helmet, a floor
surcharge, windows beyond twenty at half price, a minimum charge, free mugs, a group
discount, a free seventh day, free miles). Gold is by construction:
``reference(inputs, labels)`` with the planted label, checked against hand-worked cases
below. The reference is also the yardstick for rule-check drops on generated inputs, so
it must give an answer on every input the task defines (empty lists, zero counts). The
texts come from ``fast_path_planned_bench_v13_prose.json``, written by a model outside
the race roster after this file was frozen.

Run ``python fast_path_planned_bench_v13.py`` to self-verify and print the SHA-256.
"""

from __future__ import annotations

import json
from pathlib import Path
import random

from fast_path_planned_bench_v3 import _money, _round_half_up, load_prose as _load

STREAM_SEED = 20261212
STREAM_LENGTH = 50
OUTPUT = "result"
PROSE_PATH = Path(__file__).resolve().parent / "fast_path_planned_bench_v13_prose.json"

READINGS = {
    "ski_rental": ("rental_note", "package", ["standard", "performance", "junior"]),
    "window_cleaning": ("job_note", "property", ["house", "flat", "shop"]),
    "pottery_class": ("booking_note", "session", ["taster", "course", "private"]),
    "van_rental": ("hire_note", "driver", ["standard", "young", "business"]),
}

KIT = {"skis": 1500, "boots": 800, "helmet": 400, "poles": 300}
WINDOW = {"house": 150, "flat": 120, "shop": 200}
MINIMUM = {"house": 1500, "flat": 1500, "shop": 3000}
FIRING = {"mug": 400, "bowl": 500, "plate": 600, "vase": 900}
SESSION = {"taster": 2500, "course": 4000}


def load_prose(path=PROSE_PATH):
    return _load(path)


# ---- references -----------------------------------------------------------

def ref_ski(inputs, labels):
    package = labels["package"]
    day = 0
    for item in inputs["items"]:
        price = KIT[item]
        if package == "performance" and item == "skis":
            price *= 2
        elif package == "junior":
            price = 0 if item == "helmet" else price // 2
        day += price
    days = inputs["days"]
    total = day * min(days, 5) + _round_half_up(day * max(0, days - 5), 2)
    return f"{package}: total {_money(total)} | days {days}"


def ref_windows(inputs, labels):
    kind = labels["property"]
    rate = WINDOW[kind] + 50 * max(0, inputs["floors"] - 2)
    count = inputs["windows"]
    price = rate * min(count, 20) + _round_half_up(rate * max(0, count - 20), 2) + 500 * inputs["skylights"]
    return f"{kind}: price {_money(max(price, MINIMUM[kind]))} | windows {count}"


def ref_pottery(inputs, labels):
    session = labels["session"]
    people, pieces = inputs["people"], inputs["pieces"]
    if session == "private":
        fee = 9000 + 3000 * max(0, people - 2)
    else:
        fee = SESSION[session] * people
        if people >= 6:
            fee = _round_half_up(fee * 9, 10)
    firing = sum(FIRING[p] for p in pieces)
    if session == "taster":
        firing -= FIRING["mug"] * min(people, pieces.count("mug"))
    return f"{session}: total {_money(fee + firing)} | pieces {len(pieces)}"


def ref_van(inputs, labels):
    driver = labels["driver"]
    days, miles = inputs["days"], inputs["miles"]
    charged = days - days // 7
    day_charge = (4500 + (1500 if driver == "young" else 0)) * charged
    if driver == "business":
        day_charge = _round_half_up(day_charge * 9, 10)
    total = day_charge + 25 * max(0, miles - 100 * days)
    return f"{driver}: total {_money(total)} | days charged {charged}"


# ---- generators -------------------------------------------------------------

def _note(r, prose, shape):
    pick = r.choice(READINGS[shape][2])
    return pick, r.choice(prose[shape][pick])


def gen_ski(r, prose):
    label, text = _note(r, prose, "ski_rental")
    items = r.choice([["skis", "boots", "helmet", "poles"], ["skis", "boots"], ["skis", "boots", "helmet"],
                      ["boots", "poles"], ["helmet"], [r.choice(list(KIT)) for _ in range(r.randint(1, 4))]])
    return {"days": r.choice([1, 2, 3, 5, 6, 7, r.randint(1, 10)]), "items": items, "rental_note": text}, \
        {"package": label}


def gen_windows(r, prose):
    label, text = _note(r, prose, "window_cleaning")
    return {"windows": r.choice([4, 8, 12, 20, 21, 25, r.randint(1, 40)]),
            "floors": r.choice([1, 2, 2, 3, 4, r.randint(1, 6)]),
            "skylights": r.choice([0, 0, 0, 1, 2]), "job_note": text}, {"property": label}


def gen_pottery(r, prose):
    label, text = _note(r, prose, "pottery_class")
    people = r.choice([1, 2, 3, 4, 5, 6, 7, r.randint(1, 10)])
    pieces = [r.choice(["mug", "mug", "bowl", "plate", "vase"]) for _ in range(r.choice([0, 1, 2, 3, r.randint(0, 6)]))]
    return {"people": people, "pieces": pieces, "booking_note": text}, {"session": label}


def gen_van(r, prose):
    label, text = _note(r, prose, "van_rental")
    days = r.choice([1, 2, 3, 6, 7, 8, 14, r.randint(1, 21)])
    return {"days": days, "miles": r.choice([50, 100 * days, 100 * days + 1, r.randint(0, 150 * days)]),
            "hire_note": text}, {"driver": label}


SHAPES = [
    {"name": "ski_rental", "reference": ref_ski, "gen": gen_ski, "description": (
        "Price a ski equipment rental. days is the number of days, and items a JSON array of the items rented, "
        "each one of (skis, boots, helmet or poles); the rental_note input is the customer's message. Decide "
        "from the note which package is wanted, as exactly one of 'standard', 'performance' or 'junior'. Each "
        "item costs per day: skis 15.00, boots 8.00, helmet 4.00, poles 3.00. Performance skis cost twice as "
        "much; the other items cost the same. Junior items cost half price, and a junior helmet is free. Days "
        "after the fifth are charged at half the daily total, rounded to the penny with halves rounded up. "
        "Return the text '<package>: total <total> | days <d>', the total in pounds with two decimals.")},
    {"name": "window_cleaning", "reference": ref_windows, "gen": gen_windows, "description": (
        "Price a window-cleaning job. windows is the number of windows, floors the number of floors of the "
        "building and skylights the number of skylights; the job_note input is the customer's message. Decide "
        "from the note what kind of property it is, as exactly one of 'house', 'flat' or 'shop'. Each window "
        "costs 1.50 for a house, 1.20 for a flat and 2.00 for a shop, plus 0.50 for every floor above the "
        "second. Windows after the twentieth are charged at half price, rounded to the penny with halves "
        "rounded up. Each skylight costs 5.00. The minimum charge is 15.00 for a house or flat and 30.00 for a "
        "shop. Return the text '<property>: price <price> | windows <w>', the price in pounds with two "
        "decimals.")},
    {"name": "pottery_class", "reference": ref_pottery, "gen": gen_pottery, "description": (
        "Price a pottery class booking. people is the number of people, and pieces a JSON array of the pieces "
        "to be fired, each one of (mug, bowl, plate or vase); the booking_note input is the customer's message. "
        "Decide from the note which session is booked, as exactly one of 'taster', 'course' or 'private'. A "
        "taster costs 25.00 and a course 40.00 per person; for six or more people these fees get 10% off, "
        "rounded to the penny with halves rounded up. A private session costs 90.00 for up to two people plus "
        "30.00 for each person beyond two. Firing costs mug 4.00, bowl 5.00, plate 6.00 and vase 9.00 per piece. "
        "On a taster, one mug per person is fired free. Return the text '<session>: total <total> | pieces "
        "<n>', the total in pounds with two decimals.")},
    {"name": "van_rental", "reference": ref_van, "gen": gen_van, "description": (
        "Price a van rental. days is the number of hire days and miles the miles driven; the hire_note input is "
        "the customer's message. Decide from the note which kind of driver is hiring, as exactly one of "
        "'standard', 'young' or 'business'. The van costs 45.00 a day; a young driver pays 15.00 a day more. "
        "Every seventh day is free (one free day for each full 7 days). Business hirers get 10% off the day "
        "charge, rounded to the penny with halves rounded up. Each day includes 100 free miles; every mile "
        "beyond the free miles costs 0.25. Return the text '<driver>: total <total> | days charged <d>', the "
        "total in pounds with two decimals.")},
]
for _shape in SHAPES:
    _shape["output"] = OUTPUT
    _shape["reading"] = READINGS[_shape["name"]]

# Every expected string below was worked out by hand, not taken from the reference.
TESTS = {
    "ski_rental": [
        ({"days": 1, "items": ["skis", "boots"]}, {"package": "standard"}, "standard: total 23.00 | days 1"),
        # (30.00 + 8.00 + 4.00) x 3
        ({"days": 3, "items": ["skis", "boots", "helmet"]}, {"package": "performance"},
         "performance: total 126.00 | days 3"),
        # 7.50 + a free helmet, x 2
        ({"days": 2, "items": ["skis", "helmet"]}, {"package": "junior"}, "junior: total 15.00 | days 2"),
        # 26.00 x 5 + 26.00 x 2 / 2
        ({"days": 7, "items": ["skis", "boots", "poles"]}, {"package": "standard"}, "standard: total 156.00 | days 7"),
        # 5.50 x 5 + 5.50 / 2
        ({"days": 6, "items": ["boots", "poles"]}, {"package": "junior"}, "junior: total 30.25 | days 6"),
        ({"days": 3, "items": []}, {"package": "standard"}, "standard: total 0.00 | days 3"),
    ],
    "window_cleaning": [
        # 12.00, raised to the minimum
        ({"windows": 8, "floors": 1, "skylights": 0}, {"property": "house"}, "house: price 15.00 | windows 8"),
        # 1.70 x 12
        ({"windows": 12, "floors": 3, "skylights": 0}, {"property": "flat"}, "flat: price 20.40 | windows 12"),
        # 2.00 x 20 + 1.00 x 5 + 5.00
        ({"windows": 25, "floors": 2, "skylights": 1}, {"property": "shop"}, "shop: price 50.00 | windows 25"),
        # 2.50 x 20 + 1.25 x 2 + 10.00
        ({"windows": 22, "floors": 4, "skylights": 2}, {"property": "house"}, "house: price 62.50 | windows 22"),
        ({"windows": 5, "floors": 1, "skylights": 0}, {"property": "shop"}, "shop: price 30.00 | windows 5"),
        # 2.70 x 20 + 1.35
        ({"windows": 21, "floors": 5, "skylights": 0}, {"property": "flat"}, "flat: price 55.35 | windows 21"),
    ],
    "pottery_class": [
        # two mugs free, the bowl charged
        ({"people": 2, "pieces": ["mug", "mug", "bowl"]}, {"session": "taster"}, "taster: total 55.00 | pieces 3"),
        ({"people": 1, "pieces": ["vase", "plate"]}, {"session": "course"}, "course: total 55.00 | pieces 2"),
        # no free mug on a private session
        ({"people": 4, "pieces": ["mug"]}, {"session": "private"}, "private: total 154.00 | pieces 1"),
        ({"people": 6, "pieces": []}, {"session": "taster"}, "taster: total 135.00 | pieces 0"),
        # 280.00 -> 252.00, plus 13.00
        ({"people": 7, "pieces": ["mug", "vase"]}, {"session": "course"}, "course: total 265.00 | pieces 2"),
        # one free mug for one person
        ({"people": 1, "pieces": ["mug", "mug"]}, {"session": "taster"}, "taster: total 29.00 | pieces 2"),
    ],
    "van_rental": [
        ({"days": 1, "miles": 80}, {"driver": "standard"}, "standard: total 45.00 | days charged 1"),
        # 60.00 x 2 + 50 miles x 0.25
        ({"days": 2, "miles": 250}, {"driver": "young"}, "young: total 132.50 | days charged 2"),
        ({"days": 3, "miles": 300}, {"driver": "business"}, "business: total 121.50 | days charged 3"),
        # one free day; 700 free miles for 7 days
        ({"days": 7, "miles": 700}, {"driver": "standard"}, "standard: total 270.00 | days charged 6"),
        # 315.00 -> 283.50, plus 200 miles x 0.25
        ({"days": 8, "miles": 1000}, {"driver": "business"}, "business: total 333.50 | days charged 7"),
        ({"days": 1, "miles": 101}, {"driver": "young"}, "young: total 60.25 | days charged 1"),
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
                   "fast_path_planned_bench_v9", "fast_path_planned_bench_v10",
                   "fast_path_planned_bench_v11", "fast_path_planned_bench_v12"):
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
    print("fast_path_planned_bench_v13.py sha256:", bench_sha256())
