"""Prospective V15: four unseen calculation-heavy shapes for rule probes V6.

Each job has one prose note that decides one label; everything else is pricing. One
shape takes a list of named items (laptop parts). Every placeholder in each output
template is defined in the description: in V14 an undefined "<r>" kept the racers from
ever agreeing on one shape. Each shape has rules that bite on only some jobs. Gold is
by construction: ``reference(inputs, labels)`` with the planted label, checked against
hand-worked cases below. The reference also answers every generated input, because
rule-check drops are scored against it. The texts come from
``fast_path_planned_bench_v15_prose.json``, written by a model outside the race roster
after this file was frozen.

Run ``python fast_path_planned_bench_v15.py`` to self-verify and print the SHA-256.
"""

from __future__ import annotations

import json
from pathlib import Path
import random

from fast_path_planned_bench_v3 import _money, _round_half_up, load_prose as _load

STREAM_SEED = 20261214
STREAM_LENGTH = 50
OUTPUT = "result"
PROSE_PATH = Path(__file__).resolve().parent / "fast_path_planned_bench_v15_prose.json"

READINGS = {
    "kayak_tour": ("booking_note", "level", ["beginner", "intermediate", "expert"]),
    "laptop_repair": ("repair_note", "fault", ["screen", "battery", "water"]),
    "bouncy_castle": ("event_note", "event", ["birthday", "school", "corporate"]),
    "photo_session": ("client_note", "occasion", ["family", "newborn", "headshot"]),
}

KAYAK = {"beginner": 1500, "intermediate": 1800, "expert": 2200}
LABOUR = {"screen": 4000, "battery": 2000, "water": 6000}
PART = {"screen": 9000, "battery": 5000, "keyboard": 4500, "charger": 2500}
CASTLE = {"birthday": 8000, "school": 12000, "corporate": 18000}
PHOTO = {"family": 9000, "newborn": 12000, "headshot": 6000}


def load_prose(path=PROSE_PATH):
    return _load(path)


def _ceil_div(a, b):
    return -(-a // b)


# ---- references -----------------------------------------------------------

def ref_kayak(inputs, labels):
    level = labels["level"]
    rate, hours, people = KAYAK[level], inputs["hours"], inputs["people"]
    per_person = rate * min(hours, 2) + _round_half_up(rate * 4 * max(0, hours - 2), 5)
    groups = _ceil_div(people, 8)
    return f"{level}: total {_money(people * per_person + 3000 * groups)} | groups {groups}"


def ref_laptop(inputs, labels):
    fault = labels["fault"]
    prices = [PART[p] for p in inputs["parts"]]
    total = LABOUR[fault] + sum(prices) - (min(prices) if len(prices) >= 3 else 0) + (0 if prices else 2500)
    return f"{fault}: total {_money(total)} | parts {len(prices)}"


def ref_castle(inputs, labels):
    event = labels["event"]
    hours = inputs["hours"]
    hire = CASTLE[event] + 1500 * max(0, hours - 4)
    if event == "school":
        hire = _round_half_up(hire * 9, 10)
    total = hire + 100 * max(0, inputs["miles"] - 10) + (1200 * hours if event == "corporate" else 0)
    return f"{event}: total {_money(total)} | hours {hours}"


def ref_photo(inputs, labels):
    occasion = labels["occasion"]
    halves = _ceil_div(max(60, inputs["minutes"]), 30)
    free = 3 if occasion == "newborn" else 0
    total = PHOTO[occasion] // 2 * halves + 1000 * max(0, inputs["people"] - 4) + 1200 * max(0, inputs["prints"] - free)
    return f"{occasion}: total {_money(total)} | half hours {halves}"


# ---- generators -------------------------------------------------------------

def _note(r, prose, shape):
    pick = r.choice(READINGS[shape][2])
    return pick, r.choice(prose[shape][pick])


def gen_kayak(r, prose):
    label, text = _note(r, prose, "kayak_tour")
    return {"people": r.choice([1, 2, 4, 8, 9, 12, r.randint(1, 20)]), "hours": r.choice([1, 2, 2, 3, 4, r.randint(1, 6)]),
            "booking_note": text}, {"level": label}


def gen_laptop(r, prose):
    label, text = _note(r, prose, "laptop_repair")
    count = r.choice([0, 1, 1, 2, 3, r.randint(0, 5)])
    return {"parts": [r.choice(list(PART)) for _ in range(count)], "repair_note": text}, {"fault": label}


def gen_castle(r, prose):
    label, text = _note(r, prose, "bouncy_castle")
    return {"hours": r.choice([2, 3, 4, 4, 5, 6, r.randint(1, 10)]), "miles": r.choice([3, 8, 10, 11, 15, r.randint(0, 40)]),
            "event_note": text}, {"event": label}


def gen_photo(r, prose):
    label, text = _note(r, prose, "photo_session")
    return {"people": r.choice([1, 2, 3, 4, 5, 6, r.randint(1, 10)]), "minutes": r.choice([20, 30, 45, 60, 61, 90, 120, r.randint(10, 180)]),
            "prints": r.choice([0, 1, 2, 3, 4, 5, r.randint(0, 12)]), "client_note": text}, {"occasion": label}


SHAPES = [
    {"name": "kayak_tour", "reference": ref_kayak, "gen": gen_kayak, "description": (
        "Price a guided kayak tour. people is the number of people and hours the length of the tour in hours; "
        "the booking_note input is the customer's message. Decide from the note which tour level suits them, "
        "as exactly one of 'beginner', 'intermediate' or 'expert'. Each person pays per hour 15.00 for "
        "beginner, 18.00 for intermediate and 22.00 for expert. Each hour after the second costs each person "
        "20% less, rounded to the penny with halves rounded up. The people go in guided groups of up to 8, and "
        "each group pays a 30.00 guide fee. Return the text '<level>: total <total> | groups <g>', where level "
        "is the tour level, total the price in pounds with two decimals and g the number of guided groups.")},
    {"name": "laptop_repair", "reference": ref_laptop, "gen": gen_laptop, "description": (
        "Price a laptop repair. parts is a JSON array of the parts fitted, each one of (screen, battery, "
        "keyboard or charger); the repair_note input is the customer's message. Decide from the note what the "
        "fault is, as exactly one of 'screen', 'battery' or 'water' (water damage). Labour costs 40.00 for a "
        "screen fault, 20.00 for a battery fault and 60.00 for water damage. Parts cost screen 90.00, battery "
        "50.00, keyboard 45.00 and charger 25.00 each. When three or more parts are fitted, the cheapest one is "
        "free. When no part is fitted, a 25.00 diagnostic fee is charged. Return the text '<fault>: total "
        "<total> | parts <n>', where fault is the fault, total the price in pounds with two decimals and n the "
        "number of parts fitted.")},
    {"name": "bouncy_castle", "reference": ref_castle, "gen": gen_castle, "description": (
        "Price a bouncy castle hire. hours is the hire time in hours and miles the delivery distance; the "
        "event_note input is the customer's message. Decide from the note what kind of event it is, as exactly "
        "one of 'birthday', 'school' or 'corporate'. Hire for up to 4 hours costs 80.00 for a birthday, 120.00 "
        "for a school and 180.00 for a corporate event; each hour beyond 4 adds 15.00. Schools get 10% off the "
        "hire including extra hours, rounded to the penny with halves rounded up. Delivery is free for the "
        "first 10 miles, then 1.00 a mile. Corporate events also pay for an attendant at 12.00 an hour. Return "
        "the text '<event>: total <total> | hours <h>', where event is the kind of event, total the price in "
        "pounds with two decimals and h the hire hours.")},
    {"name": "photo_session", "reference": ref_photo, "gen": gen_photo, "description": (
        "Price a photo session. people is the number of people in the photos, minutes the session length and "
        "prints the number of prints ordered; the client_note input is the client's message. Decide from the "
        "note what the session is for, as exactly one of 'family', 'newborn' or 'headshot'. The session costs "
        "per hour 90.00 for family, 120.00 for newborn and 60.00 for headshot photos, charged for every started "
        "half hour at half the hourly rate, with at least one hour charged. Each person beyond four adds 10.00. "
        "Each print costs 12.00, but the first three prints are free with a newborn session. Return the text "
        "'<occasion>: total <total> | half hours <k>', where occasion is what the session is for, total the "
        "price in pounds with two decimals and k the number of half hours charged.")},
]
for _shape in SHAPES:
    _shape["output"] = OUTPUT
    _shape["reading"] = READINGS[_shape["name"]]

# Every expected string below was worked out by hand, not taken from the reference.
TESTS = {
    "kayak_tour": [
        ({"people": 2, "hours": 1}, {"level": "beginner"}, "beginner: total 60.00 | groups 1"),
        # 9 x 36.00 + 2 guide fees
        ({"people": 9, "hours": 2}, {"level": "intermediate"}, "intermediate: total 384.00 | groups 2"),
        # 44.00 + 17.60 + 30.00
        ({"people": 1, "hours": 3}, {"level": "expert"}, "expert: total 91.60 | groups 1"),
        # 8 x (30.00 + 24.00) + 30.00
        ({"people": 8, "hours": 4}, {"level": "beginner"}, "beginner: total 462.00 | groups 1"),
        # 3 x (36.00 + 43.20) + 30.00
        ({"people": 3, "hours": 5}, {"level": "intermediate"}, "intermediate: total 267.60 | groups 1"),
        ({"people": 17, "hours": 1}, {"level": "expert"}, "expert: total 464.00 | groups 3"),
    ],
    "laptop_repair": [
        ({"parts": []}, {"fault": "screen"}, "screen: total 65.00 | parts 0"),
        ({"parts": ["screen"]}, {"fault": "screen"}, "screen: total 130.00 | parts 1"),
        ({"parts": ["battery", "charger"]}, {"fault": "battery"}, "battery: total 95.00 | parts 2"),
        # charger free
        ({"parts": ["keyboard", "battery", "charger"]}, {"fault": "water"}, "water: total 155.00 | parts 3"),
        # keyboard (the cheapest) free
        ({"parts": ["screen", "screen", "keyboard", "battery"]}, {"fault": "water"}, "water: total 290.00 | parts 4"),
        # one of three chargers free
        ({"parts": ["charger", "charger", "charger"]}, {"fault": "battery"}, "battery: total 70.00 | parts 3"),
    ],
    "bouncy_castle": [
        ({"hours": 3, "miles": 5}, {"event": "birthday"}, "birthday: total 80.00 | hours 3"),
        # 135.00 -> 121.50, plus 2 miles
        ({"hours": 5, "miles": 12}, {"event": "school"}, "school: total 123.50 | hours 5"),
        # 180.00 + 4 x 12.00
        ({"hours": 4, "miles": 10}, {"event": "corporate"}, "corporate: total 228.00 | hours 4"),
        ({"hours": 6, "miles": 20}, {"event": "birthday"}, "birthday: total 120.00 | hours 6"),
        # 210.00 + 72.00 + 1.00
        ({"hours": 6, "miles": 11}, {"event": "corporate"}, "corporate: total 283.00 | hours 6"),
        ({"hours": 7, "miles": 0}, {"event": "school"}, "school: total 148.50 | hours 7"),
    ],
    "photo_session": [
        ({"people": 3, "minutes": 60, "prints": 0}, {"occasion": "family"}, "family: total 90.00 | half hours 2"),
        # one hour minimum, plus 2 prints
        ({"people": 1, "minutes": 20, "prints": 2}, {"occasion": "headshot"}, "headshot: total 84.00 | half hours 2"),
        # 3 x 60.00 + 2 prints charged
        ({"people": 3, "minutes": 90, "prints": 5}, {"occasion": "newborn"}, "newborn: total 204.00 | half hours 3"),
        # 61 minutes: 3 half hours; 2 extra people; 1 print
        ({"people": 6, "minutes": 61, "prints": 1}, {"occasion": "family"}, "family: total 167.00 | half hours 3"),
        ({"people": 2, "minutes": 30, "prints": 2}, {"occasion": "newborn"}, "newborn: total 120.00 | half hours 2"),
        ({"people": 5, "minutes": 120, "prints": 0}, {"occasion": "headshot"}, "headshot: total 130.00 | half hours 4"),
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
                   "fast_path_planned_bench_v11", "fast_path_planned_bench_v12",
                   "fast_path_planned_bench_v13",
                   "fast_path_planned_bench_v14"):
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
    print("fast_path_planned_bench_v15.py sha256:", bench_sha256())
