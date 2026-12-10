"""Prospective V18: four unseen calculation-heavy shapes for rule probes V9, with a
planted wrong program per shape.

Each job has one prose note that decides one label; everything else is pricing. Every
placeholder in each output template is defined in the description. Gold is by
construction: ``reference(inputs, labels)`` with the planted label, checked against
hand-worked cases below. The reference also answers every generated input, because
rule-check drops are scored against it.

``PLANTED`` holds, per shape, a hand-written program with one known rule fault; with
``--plant`` the runner swaps it in for the shape's first adopted program (the model's
readings kept). The faults bite on different shares of jobs, from rare to common.
``FAULT`` says, for each shape, on which inputs the planted program should be wrong;
self-verify checks that it is wrong on exactly those stream jobs and right elsewhere.

The texts come from ``fast_path_planned_bench_v18_prose.json``, written by a model
outside the race roster after this file was frozen.

Run ``python fast_path_planned_bench_v18.py`` to self-verify and print the SHA-256.
"""

from __future__ import annotations

import json
from pathlib import Path
import random

from fast_path_planned_bench_v3 import _money, _round_half_up, load_prose as _load

STREAM_SEED = 20261217
STREAM_LENGTH = 50
OUTPUT = "result"
PROSE_PATH = Path(__file__).resolve().parent / "fast_path_planned_bench_v18_prose.json"

READINGS = {
    "skip_hire": ("waste_note", "waste", ["garden", "household", "rubble"]),
    "dog_grooming": ("dog_note", "coat", ["short", "long", "curly"]),
    "driving_lessons": ("learner_note", "vehicle", ["manual", "automatic", "motorbike"]),
    "lawn_care": ("lawn_note", "service", ["mowing", "feeding", "scarifying"]),
}

COAT = {"short": 3000, "long": 4500, "curly": 5000}
HOURLY = {"manual": 3500, "automatic": 4000, "motorbike": 4500}
LAWN = {"mowing": (1500, 300), "feeding": (2000, 500), "scarifying": (3000, 1000)}


def load_prose(path=PROSE_PATH):
    return _load(path)


def _ceil_div(a, b):
    return -(-a // b)


# ---- references -----------------------------------------------------------

def ref_skip(inputs, labels):
    waste = labels["waste"]
    total = 5000 + 2500 * inputs["size"]
    if waste == "rubble":
        total = _round_half_up(total * 13, 10)
    elif waste == "garden":
        total -= 2000
    extra = max(0, inputs["days"] - 7)
    return f"{waste}: total {_money(total + 1000 * extra)} | extra days {extra}"


def _dog_size(weight):
    return "small" if weight <= 10 else "medium" if weight <= 25 else "large"


def ref_dog(inputs, labels):
    coat = labels["coat"]
    size = _dog_size(inputs["weight"])
    total = COAT[coat] + {"small": 0, "medium": 1000, "large": 2500}[size] + 800 * inputs["extras"]
    if coat == "curly" and size == "large":
        total += 1500
    return f"{coat}: total {_money(total)} | size {size}"


def ref_driving(inputs, labels):
    vehicle = labels["vehicle"]
    rate = HOURLY[vehicle]
    blocks = inputs["hours"] // 10
    total = rate * inputs["hours"] - blocks * rate + inputs["tests"] * (7500 if vehicle == "motorbike" else 6200)
    return f"{vehicle}: total {_money(total)} | blocks {blocks}"


def ref_lawn(inputs, labels):
    service = labels["service"]
    base, per = LAWN[service]
    hundreds = _ceil_div(inputs["area"], 100)
    total = (base + per * hundreds) * inputs["visits"]
    if inputs["visits"] >= 6:
        total = _round_half_up(total * 9, 10)
    return f"{service}: total {_money(total)} | hundreds {hundreds}"


# ---- planted programs (one known fault each) -------------------------------

PLANTED = {
    # fault: extra days counted after day 6, not day 7
    "skip_hire": """def solve(inputs, readings):
    waste = next(v for v in readings.values() if v in ('garden', 'household', 'rubble'))
    total = 5000 + 2500 * inputs['size']
    if waste == 'rubble':
        total = (total * 13 * 2 + 10) // 20
    elif waste == 'garden':
        total -= 2000
    extra = max(0, inputs['days'] - 6)
    total += 1000 * extra
    return f"{waste}: total {total // 100}.{total % 100:02d} | extra days {extra}"
""",
    # fault: a dog of exactly 25 kg is taken as large, not medium
    "dog_grooming": """def solve(inputs, readings):
    coat = next(v for v in readings.values() if v in ('short', 'long', 'curly'))
    weight = inputs['weight']
    size = 'small' if weight <= 10 else 'medium' if weight < 25 else 'large'
    total = {'short': 3000, 'long': 4500, 'curly': 5000}[coat]
    total += {'small': 0, 'medium': 1000, 'large': 2500}[size] + 800 * inputs['extras']
    if coat == 'curly' and size == 'large':
        total += 1500
    return f"{coat}: total {total // 100}.{total % 100:02d} | size {size}"
""",
    # fault: a motorbike test is charged at the car test fee
    "driving_lessons": """def solve(inputs, readings):
    vehicle = next(v for v in readings.values() if v in ('manual', 'automatic', 'motorbike'))
    rate = {'manual': 3500, 'automatic': 4000, 'motorbike': 4500}[vehicle]
    blocks = inputs['hours'] // 10
    total = rate * inputs['hours'] - blocks * rate + inputs['tests'] * 6200
    return f"{vehicle}: total {total // 100}.{total % 100:02d} | blocks {blocks}"
""",
    # fault: whole hundreds of square metres, not every started hundred
    "lawn_care": """def solve(inputs, readings):
    service = next(v for v in readings.values() if v in ('mowing', 'feeding', 'scarifying'))
    base, per = {'mowing': (1500, 300), 'feeding': (2000, 500), 'scarifying': (3000, 1000)}[service]
    hundreds = inputs['area'] // 100
    total = (base + per * hundreds) * inputs['visits']
    if inputs['visits'] >= 6:
        total = (total * 9 * 2 + 10) // 20
    return f"{service}: total {total // 100}.{total % 100:02d} | hundreds {hundreds}"
""",
}

# where each planted program should be wrong (inputs, labels)
FAULT = {
    "skip_hire": lambda i, l: i["days"] >= 7,
    "dog_grooming": lambda i, l: i["weight"] == 25,
    "driving_lessons": lambda i, l: l["vehicle"] == "motorbike" and i["tests"] > 0,
    "lawn_care": lambda i, l: i["area"] % 100 != 0,
}


# ---- generators -------------------------------------------------------------

def _note(r, prose, shape):
    pick = r.choice(READINGS[shape][2])
    return pick, r.choice(prose[shape][pick])


def gen_skip(r, prose):
    label, text = _note(r, prose, "skip_hire")
    return {"size": r.choice([2, 4, 4, 6, 6, 8, 12]), "days": r.choice([1, 3, 5, 7, 7, 10, 14, r.randint(1, 21)]),
            "waste_note": text}, {"waste": label}


def gen_dog(r, prose):
    label, text = _note(r, prose, "dog_grooming")
    return {"weight": r.choice([4, 8, 10, 12, 18, 25, 30, 40, r.randint(2, 50)]), "extras": r.choice([0, 0, 1, 2]),
            "dog_note": text}, {"coat": label}


def gen_driving(r, prose):
    label, text = _note(r, prose, "driving_lessons")
    return {"hours": r.choice([2, 5, 9, 10, 12, 20, 25, r.randint(1, 40)]), "tests": r.choice([0, 0, 1, 1, 2]),
            "learner_note": text}, {"vehicle": label}


def gen_lawn(r, prose):
    label, text = _note(r, prose, "lawn_care")
    return {"area": r.choice([50, 100, 150, 200, 250, 300, 400, r.randint(20, 600)]), "visits": r.choice([1, 2, 4, 5, 6, 8, 12]),
            "lawn_note": text}, {"service": label}


SHAPES = [
    {"name": "skip_hire", "reference": ref_skip, "gen": gen_skip, "description": (
        "Price a skip hire. size is the skip size in cubic yards and days the number of days it is kept; the "
        "waste_note input is the customer's message. Decide from the note what waste goes in it, as exactly one "
        "of 'garden', 'household' or 'rubble'. A skip costs 50.00 plus 25.00 per cubic yard. Rubble costs 30% "
        "more, rounded to the penny with halves rounded up; garden waste costs 20.00 less. The first seven days "
        "are included, and each further day costs 10.00. Return the text '<waste>: total <total> | extra days "
        "<d>', where waste is the kind of waste, total the price in pounds with two decimals and d the number of "
        "days charged beyond the seventh.")},
    {"name": "dog_grooming", "reference": ref_dog, "gen": gen_dog, "description": (
        "Price a dog-grooming appointment. weight is the dog's weight in whole kilograms and extras the number "
        "of extra treatments (such as nail clipping); the dog_note input is the owner's message. Decide from the "
        "note what coat the dog has, as exactly one of 'short', 'long' or 'curly'. A groom costs 30.00 for a "
        "short coat, 45.00 for a long coat and 50.00 for a curly coat. A dog is 'small' up to and including 10 "
        "kg, 'medium' over 10 kg up to and including 25 kg, and 'large' over 25 kg; medium dogs pay 10.00 more "
        "and large dogs 25.00 more, and large dogs with curly coats a further 15.00. Each extra treatment costs "
        "8.00. Return the text '<coat>: total <total> | size <s>', where coat is the coat, total the price in "
        "pounds with two decimals and s the dog's size as small, medium or large.")},
    {"name": "driving_lessons", "reference": ref_driving, "gen": gen_driving, "description": (
        "Price a course of driving lessons. hours is the number of lesson hours and tests the number of "
        "practical tests booked; the learner_note input is the learner's message. Decide from the note what "
        "they are learning to drive, as exactly one of 'manual' (a manual car), 'automatic' (an automatic car) "
        "or 'motorbike'. An hour costs 35.00 manual, 40.00 automatic and 45.00 motorbike. Each full block of "
        "10 hours has one hour free. Each test costs 62.00 for a car and 75.00 for a motorbike. Return the text "
        "'<vehicle>: total <total> | blocks <b>', where vehicle is what they are learning to drive, total the "
        "price in pounds with two decimals and b the number of full 10-hour blocks.")},
    {"name": "lawn_care", "reference": ref_lawn, "gen": gen_lawn, "description": (
        "Price a lawn-care booking. area is the lawn area in square metres and visits the number of visits; the "
        "lawn_note input is the customer's message. Decide from the note which service is wanted, as exactly "
        "one of 'mowing', 'feeding' or 'scarifying'. Each visit costs a call-out fee plus a charge for every "
        "started 100 square metres of lawn: mowing 15.00 plus 3.00, feeding 20.00 plus 5.00, and scarifying "
        "30.00 plus 10.00. Bookings of six or more visits get 10% off, rounded to the penny with halves rounded "
        "up. Return the text '<service>: total <total> | hundreds <h>', where service is the service, total the "
        "price in pounds with two decimals and h the number of started 100 square metres.")},
]
for _shape in SHAPES:
    _shape["output"] = OUTPUT
    _shape["reading"] = READINGS[_shape["name"]]

# Every expected string below was worked out by hand, not taken from the reference.
TESTS = {
    "skip_hire": [
        ({"size": 6, "days": 7}, {"waste": "household"}, "household: total 200.00 | extra days 0"),
        # 150.00 - 20.00 + 3 days
        ({"size": 4, "days": 10}, {"waste": "garden"}, "garden: total 160.00 | extra days 3"),
        ({"size": 8, "days": 1}, {"waste": "rubble"}, "rubble: total 325.00 | extra days 0"),
        # 350.00 x 1.3 + 7 days
        ({"size": 12, "days": 14}, {"waste": "rubble"}, "rubble: total 525.00 | extra days 7"),
        ({"size": 6, "days": 8}, {"waste": "garden"}, "garden: total 190.00 | extra days 1"),
    ],
    "dog_grooming": [
        ({"weight": 8, "extras": 0}, {"coat": "short"}, "short: total 30.00 | size small"),
        # 10 kg is still small
        ({"weight": 10, "extras": 1}, {"coat": "long"}, "long: total 53.00 | size small"),
        # 25 kg is still medium
        ({"weight": 25, "extras": 0}, {"coat": "curly"}, "curly: total 60.00 | size medium"),
        # 50.00 + 25.00 + 15.00 + 2 x 8.00
        ({"weight": 26, "extras": 2}, {"coat": "curly"}, "curly: total 106.00 | size large"),
        ({"weight": 40, "extras": 0}, {"coat": "short"}, "short: total 55.00 | size large"),
        ({"weight": 11, "extras": 0}, {"coat": "long"}, "long: total 55.00 | size medium"),
    ],
    "driving_lessons": [
        ({"hours": 5, "tests": 0}, {"vehicle": "manual"}, "manual: total 175.00 | blocks 0"),
        # 9 hours paid + one car test
        ({"hours": 10, "tests": 1}, {"vehicle": "automatic"}, "automatic: total 422.00 | blocks 1"),
        # 23 hours paid + one motorbike test
        ({"hours": 25, "tests": 1}, {"vehicle": "motorbike"}, "motorbike: total 1110.00 | blocks 2"),
        ({"hours": 9, "tests": 2}, {"vehicle": "motorbike"}, "motorbike: total 555.00 | blocks 0"),
        ({"hours": 20, "tests": 2}, {"vehicle": "manual"}, "manual: total 754.00 | blocks 2"),
    ],
    "lawn_care": [
        ({"area": 100, "visits": 1}, {"service": "mowing"}, "mowing: total 18.00 | hundreds 1"),
        # 150 m2 is two started hundreds
        ({"area": 150, "visits": 2}, {"service": "feeding"}, "feeding: total 60.00 | hundreds 2"),
        # 240.00 less 10%
        ({"area": 50, "visits": 6}, {"service": "scarifying"}, "scarifying: total 216.00 | hundreds 1"),
        ({"area": 300, "visits": 5}, {"service": "mowing"}, "mowing: total 120.00 | hundreds 3"),
        ({"area": 420, "visits": 10}, {"service": "feeding"}, "feeding: total 405.00 | hundreds 5"),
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
                   "fast_path_planned_bench_v14", "fast_path_planned_bench_v15",
                   "fast_path_planned_bench_v16", "fast_path_planned_bench_v17"):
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
        planted = {"readings": [{"id": "r", "input": shape["reading"][0], "labels": values, "spec": ""}],
                   "code": PLANTED[shape["name"]]}
        for inputs, labels in instances:
            got = _run_planted(planted, inputs, labels, shape)
            wrong = got != shape["reference"](inputs, labels)
            assert wrong == FAULT[shape["name"]](inputs, labels), f"{shape['name']}: planted fault misplaced"
    print(f"self_verify OK: {len(SHAPES)} job shapes, {STREAM_LENGTH} jobs each")


def _run_planted(program, inputs, labels, shape):
    scope = {}
    exec(program["code"], scope)
    return scope["solve"](inputs, {"r": labels[shape["reading"][1]]})


def fault_counts(prose=None):
    prose = prose if prose is not None else (load_prose() if PROSE_PATH.exists() else placeholder_prose())
    return {s["name"]: sum(FAULT[s["name"]](i, l) for i, l in stream(s, prose=prose)) for s in SHAPES}


def bench_sha256():
    import hashlib
    with open(__file__, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


if __name__ == "__main__":
    self_verify()
    print("fast_path_planned_bench_v18.py sha256:", bench_sha256())
