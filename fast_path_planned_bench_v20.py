"""Prospective V20: four unseen calculation-heavy shapes for rule probes V11, with a
planted wrong program per shape.

Built as V19: each planted fault spares the first ``CLEAN_START`` jobs of its stream,
so the planted program passes its trial as a slipped fault would; the note text comes
from its own generator and jobs are distinct by numbers and label, so the fault
positions are fixed before the prose. The stream seed is the first from 20261219 on
that meets both, with at least 3 fault jobs from job 12 on (searched before the prose).

``PLANTED`` holds, per shape, a hand-written program with one known rule fault; with
``--plant`` the runner swaps it in for the shape's first adopted program (the model's
readings kept). ``FAULT`` says on which inputs the planted program should be wrong;
self-verify checks that it is wrong on exactly those stream jobs and right elsewhere.

The texts come from ``fast_path_planned_bench_v20_prose.json``, written by a model
outside the race roster after this file was frozen.

Run ``python fast_path_planned_bench_v20.py`` to self-verify and print the SHA-256.
"""

from __future__ import annotations

import json
from pathlib import Path
import random

from fast_path_planned_bench_v3 import _money, _round_half_up, load_prose as _load

# the first seed from 20261219 on whose streams every planted fault spares the first
# CLEAN_START jobs and bites on at least 3 jobs from job 12 on (searched before the prose)
STREAM_SEED = 20269693
STREAM_LENGTH = 50
OUTPUT = "result"
PROSE_PATH = Path(__file__).resolve().parent / "fast_path_planned_bench_v20_prose.json"

READINGS = {
    "gutter_cleaning": ("property_note", "property", ["bungalow", "house", "commercial"]),
    "oven_cleaning": ("oven_note", "oven", ["single", "double", "range"]),
    "fence_painting": ("paint_note", "paint", ["water", "oil", "spray"]),
    "aquarium_cleaning": ("tank_note", "water", ["freshwater", "marine", "pond"]),
}

GUTTER = {"bungalow": 150, "house": 250, "commercial": 400}
OVEN = {"single": 5500, "double": 7500, "range": 11000}
PAINT = {"water": 600, "oil": 800, "spray": 500}
TANK = {"freshwater": (3000, 200), "marine": (5000, 400), "pond": (4000, 300)}


def load_prose(path=PROSE_PATH):
    return _load(path)


def _ceil_div(a, b):
    return -(-a // b)


# ---- references -----------------------------------------------------------

def ref_gutter(inputs, labels):
    prop = labels["property"]
    charged = max(0, inputs["downpipes"] - 2)
    total = max(GUTTER[prop] * inputs["metres"], 4000) + 1000 * charged
    return f"{prop}: total {_money(total)} | downpipes charged {charged}"


def ref_oven(inputs, labels):
    oven = labels["oven"]
    price, ovens = OVEN[oven], inputs["ovens"]
    total = price * min(ovens, 1) + max(ovens - 1, 0) * _round_half_up(price * 3, 4) + 1500 * inputs["hobs"]
    return f"{oven}: total {_money(total)} | ovens {ovens}"


def ref_fence(inputs, labels):
    paint = labels["paint"]
    per = PAINT[paint] * inputs["coats"]
    panels = inputs["panels"]
    total = per * min(panels, 20) + _round_half_up(per * max(0, panels - 20) * 4, 5)
    return f"{paint}: total {_money(total)} | panels {panels}"


def ref_tank(inputs, labels):
    water = labels["water"]
    base, per = TANK[water]
    hundreds = _ceil_div(inputs["litres"], 100)
    total = inputs["tanks"] * (base + per * hundreds + (800 if water == "marine" else 0))
    return f"{water}: total {_money(total)} | hundreds {hundreds}"


# ---- planted programs (one known fault each) -------------------------------

PLANTED = {
    # fault: only the first downpipe is free, not the first two
    "gutter_cleaning": """def solve(inputs, readings):
    prop = next(v for v in readings.values() if v in ('bungalow', 'house', 'commercial'))
    charged = max(0, inputs['downpipes'] - 1)
    total = max({'bungalow': 150, 'house': 250, 'commercial': 400}[prop] * inputs['metres'], 4000) + 1000 * charged
    return f"{prop}: total {total // 100}.{total % 100:02d} | downpipes charged {charged}"
""",
    # fault: with more than one oven, 25% off every oven, the first too
    "oven_cleaning": """def solve(inputs, readings):
    oven = next(v for v in readings.values() if v in ('single', 'double', 'range'))
    price, ovens = {'single': 5500, 'double': 7500, 'range': 11000}[oven], inputs['ovens']
    if ovens > 1:
        total = ovens * ((price * 3 * 2 + 4) // 8)
    else:
        total = price * ovens
    total += 1500 * inputs['hobs']
    return f"{oven}: total {total // 100}.{total % 100:02d} | ovens {ovens}"
""",
    # fault: the discount starts at the twentieth panel, not after it
    "fence_painting": """def solve(inputs, readings):
    paint = next(v for v in readings.values() if v in ('water', 'oil', 'spray'))
    per = {'water': 600, 'oil': 800, 'spray': 500}[paint] * inputs['coats']
    panels = inputs['panels']
    total = per * min(panels, 19) + (per * max(0, panels - 19) * 4 * 2 + 5) // 10
    return f"{paint}: total {total // 100}.{total % 100:02d} | panels {panels}"
""",
    # fault: the marine water test charged once per visit, not per tank
    "aquarium_cleaning": """def solve(inputs, readings):
    water = next(v for v in readings.values() if v in ('freshwater', 'marine', 'pond'))
    base, per = {'freshwater': (3000, 200), 'marine': (5000, 400), 'pond': (4000, 300)}[water]
    hundreds = -(-inputs['litres'] // 100)
    total = inputs['tanks'] * (base + per * hundreds)
    if water == 'marine' and inputs['tanks'] > 0:
        total += 800
    return f"{water}: total {total // 100}.{total % 100:02d} | hundreds {hundreds}"
""",
}

# where each planted program should be wrong (inputs, labels)
FAULT = {
    "gutter_cleaning": lambda i, l: i["downpipes"] >= 2,
    "oven_cleaning": lambda i, l: i["ovens"] > 1,
    "fence_painting": lambda i, l: i["panels"] >= 20 and i["coats"] > 0,
    "aquarium_cleaning": lambda i, l: l["water"] == "marine" and i["tanks"] > 1,
}
CLEAN_START = 6  # every planted program is right on the first jobs of its stream


# ---- generators -------------------------------------------------------------

def _note(r, prose, shape):
    pick = r.choice(READINGS[shape][2])
    # the text comes from its own generator: one draw from r, whatever the prose holds
    return pick, random.Random(r.random()).choice(prose[shape][pick])


def gen_gutter(r, prose):
    label, text = _note(r, prose, "gutter_cleaning")
    return {"metres": r.choice([10, 15, 20, 30, 40, 50, r.randint(5, 80)]), "downpipes": r.choice([0, 0, 0, 1, 1, 2, 3, 4]),
            "property_note": text}, {"property": label}


def gen_oven(r, prose):
    label, text = _note(r, prose, "oven_cleaning")
    return {"ovens": r.choice([1, 1, 1, 1, 2, 3, r.randint(1, 4)]), "hobs": r.choice([0, 0, 1, 1, 2, r.randint(0, 6)]),
            "oven_note": text}, {"oven": label}


def gen_fence(r, prose):
    label, text = _note(r, prose, "fence_painting")
    return {"panels": r.choice([4, 6, 8, 10, 12, 15, 18, 20, 25, r.randint(1, 40)]), "coats": r.choice([1, 2, 2, 3]),
            "paint_note": text}, {"paint": label}


def gen_tank(r, prose):
    label, text = _note(r, prose, "aquarium_cleaning")
    return {"tanks": r.choice([1, 1, 1, 2, 3]), "litres": r.choice([40, 60, 100, 120, 200, 250, 500, r.randint(20, 1500)]),
            "tank_note": text}, {"water": label}


SHAPES = [
    {"name": "gutter_cleaning", "reference": ref_gutter, "gen": gen_gutter, "description": (
        "Price a gutter-cleaning job. metres is the length of guttering in metres and downpipes the number of "
        "blocked downpipes to clear; the property_note input is the customer's message. Decide from the note "
        "what kind of property it is, as exactly one of 'bungalow', 'house' or 'commercial'. Clearing the "
        "gutters costs per metre 1.50 for a bungalow, 2.50 for a house and 4.00 for a commercial building, with a "
        "minimum charge of 40.00 for the gutters. The first two downpipes are cleared free, and each further one "
        "costs 10.00. Return the text '<property>: total <total> | downpipes charged <d>', where property is the "
        "kind of property, total the price in pounds with two decimals and d the number of downpipes charged.")},
    {"name": "oven_cleaning", "reference": ref_oven, "gen": gen_oven, "description": (
        "Price an oven-cleaning visit. ovens is the number of ovens of the same kind and hobs the number of hobs "
        "to clean; the oven_note input is the customer's message. Decide from the note what kind of oven it is, "
        "as exactly one of 'single', 'double' or 'range'. Cleaning one oven costs 55.00 for a single oven, 75.00 "
        "for a double oven and 110.00 for a range cooker. Each oven after the first costs 25% less, rounded to "
        "the penny with halves rounded up. Each hob costs 15.00. Return the text '<oven>: total <total> | ovens "
        "<o>', where oven is the kind of oven, total the price in pounds with two decimals and o the number of "
        "ovens.")},
    {"name": "fence_painting", "reference": ref_fence, "gen": gen_fence, "description": (
        "Price a fence-painting job. panels is the number of fence panels and coats the number of coats; the "
        "paint_note input is the customer's message. Decide from the note how the fence is painted, as exactly "
        "one of 'water' (water-based paint), 'oil' (oil-based paint or treatment) or 'spray' (sprayed on). Each "
        "coat on each panel costs 6.00 with water-based paint, 8.00 with oil-based and 5.00 sprayed. Panels "
        "beyond the twentieth cost 20% less, rounded to the penny with halves rounded up. Return the text "
        "'<paint>: total <total> | panels <p>', where paint is how the fence is painted, total the price in "
        "pounds with two decimals and p the number of panels.")},
    {"name": "aquarium_cleaning", "reference": ref_tank, "gen": gen_tank, "description": (
        "Price an aquarium or pond cleaning visit. tanks is the number of tanks or ponds and litres the volume "
        "of each in litres; the tank_note input is the customer's message. Decide from the note what kind of "
        "water it is, as exactly one of 'freshwater' (a freshwater aquarium), 'marine' (a saltwater or reef "
        "aquarium) or 'pond' (a garden pond). Each tank costs a base price plus a charge for every started 100 "
        "litres of its volume: freshwater 30.00 plus 2.00, marine 50.00 plus 4.00, and pond 40.00 plus 3.00. "
        "Marine tanks also need a water test at 8.00 per tank. Return the text '<water>: total <total> | "
        "hundreds <h>', where water is the kind of water, total the price in pounds with two decimals and h the "
        "number of started 100 litres per tank.")},
]
for _shape in SHAPES:
    _shape["output"] = OUTPUT
    _shape["reading"] = READINGS[_shape["name"]]

# Every expected string below was worked out by hand, not taken from the reference.
TESTS = {
    "gutter_cleaning": [
        # 30.00 raised to the minimum
        ({"metres": 20, "downpipes": 0}, {"property": "bungalow"}, "bungalow: total 40.00 | downpipes charged 0"),
        ({"metres": 30, "downpipes": 2}, {"property": "house"}, "house: total 75.00 | downpipes charged 0"),
        ({"metres": 30, "downpipes": 3}, {"property": "house"}, "house: total 85.00 | downpipes charged 1"),
        ({"metres": 10, "downpipes": 4}, {"property": "commercial"}, "commercial: total 60.00 | downpipes charged 2"),
        ({"metres": 50, "downpipes": 1}, {"property": "commercial"}, "commercial: total 200.00 | downpipes charged 0"),
    ],
    "oven_cleaning": [
        ({"ovens": 1, "hobs": 0}, {"oven": "single"}, "single: total 55.00 | ovens 1"),
        # 75.00 + 56.25
        ({"ovens": 2, "hobs": 0}, {"oven": "double"}, "double: total 131.25 | ovens 2"),
        ({"ovens": 1, "hobs": 1}, {"oven": "range"}, "range: total 125.00 | ovens 1"),
        # 55.00 + 2 x 41.25 + 15.00
        ({"ovens": 3, "hobs": 1}, {"oven": "single"}, "single: total 152.50 | ovens 3"),
        ({"ovens": 2, "hobs": 0}, {"oven": "range"}, "range: total 192.50 | ovens 2"),
    ],
    "fence_painting": [
        ({"panels": 10, "coats": 2}, {"paint": "water"}, "water: total 120.00 | panels 10"),
        # 20 panels: no discount
        ({"panels": 20, "coats": 1}, {"paint": "oil"}, "oil: total 160.00 | panels 20"),
        # 20 x 10.00 + 5 x 8.00
        ({"panels": 25, "coats": 2}, {"paint": "spray"}, "spray: total 240.00 | panels 25"),
        ({"panels": 30, "coats": 3}, {"paint": "water"}, "water: total 504.00 | panels 30"),
        ({"panels": 5, "coats": 3}, {"paint": "oil"}, "oil: total 120.00 | panels 5"),
    ],
    "aquarium_cleaning": [
        ({"tanks": 1, "litres": 100}, {"water": "freshwater"}, "freshwater: total 32.00 | hundreds 1"),
        # 2 x (50.00 + 12.00 + 8.00)
        ({"tanks": 2, "litres": 250}, {"water": "marine"}, "marine: total 140.00 | hundreds 3"),
        ({"tanks": 1, "litres": 1000}, {"water": "pond"}, "pond: total 70.00 | hundreds 10"),
        ({"tanks": 1, "litres": 60}, {"water": "marine"}, "marine: total 62.00 | hundreds 1"),
        ({"tanks": 3, "litres": 120}, {"water": "freshwater"}, "freshwater: total 102.00 | hundreds 2"),
    ],
}

def stream(shape, seed=STREAM_SEED, length=STREAM_LENGTH, prose=None):
    prose = prose if prose is not None else load_prose()
    rng = random.Random(f"{seed}:{shape['name']}")
    seen, out = set(), []
    for _ in range(length * 200):
        inputs, labels = shape["gen"](rng, prose)
        # distinct by numbers and label, not by note text, so the prose cannot shift the stream
        key = json.dumps([{k: v for k, v in inputs.items() if k != shape["reading"][0]}, labels], sort_keys=True)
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
                   "fast_path_planned_bench_v16", "fast_path_planned_bench_v17",
                   "fast_path_planned_bench_v18", "fast_path_planned_bench_v19"):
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
        assert not any(FAULT[shape["name"]](i, l) for i, l in instances[:CLEAN_START]), \
            f"{shape['name']}: planted fault bites on an early job"
    print(f"self_verify OK: {len(SHAPES)} job shapes, {STREAM_LENGTH} jobs each")


def _run_planted(program, inputs, labels, shape):
    scope = {}
    exec(program["code"], scope)
    return scope["solve"](inputs, {"r": labels[shape["reading"][1]]})


def fault_jobs(prose=None):
    prose = prose if prose is not None else (load_prose() if PROSE_PATH.exists() else placeholder_prose())
    return {s["name"]: [k for k, (i, l) in enumerate(stream(s, prose=prose)) if FAULT[s["name"]](i, l)]
            for s in SHAPES}


def bench_sha256():
    import hashlib
    with open(__file__, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


if __name__ == "__main__":
    self_verify()
    print("fast_path_planned_bench_v20.py sha256:", bench_sha256())
