"""Prospective V19: four unseen calculation-heavy shapes for rule probes V10, with a
planted wrong program per shape.

As V18, with two changes. Each planted fault is right on the first six jobs of its
stream, so the planted program passes its trial as a real slipped fault would (in V18
two planted programs failed their own trials). And the note text is drawn from its own
generator, so the stream's numbers do not depend on how many texts the prose has: the
fault positions checked here before the prose are the ones the run will meet.

``PLANTED`` holds, per shape, a hand-written program with one known rule fault; with
``--plant`` the runner swaps it in for the shape's first adopted program (the model's
readings kept). ``FAULT`` says on which inputs the planted program should be wrong;
self-verify checks that it is wrong on exactly those stream jobs and right elsewhere.

The texts come from ``fast_path_planned_bench_v19_prose.json``, written by a model
outside the race roster after this file was frozen.

Run ``python fast_path_planned_bench_v19.py`` to self-verify and print the SHA-256.
"""

from __future__ import annotations

import json
from pathlib import Path
import random

from fast_path_planned_bench_v3 import _money, _round_half_up, load_prose as _load

# the first seed from 20261218 on whose streams every planted fault spares the first
# CLEAN_START jobs and bites on at least 3 jobs from job 12 on (searched before the prose)
STREAM_SEED = 20261709
STREAM_LENGTH = 50
OUTPUT = "result"
PROSE_PATH = Path(__file__).resolve().parent / "fast_path_planned_bench_v19_prose.json"

READINGS = {
    "pressure_washing": ("surface_note", "surface", ["patio", "driveway", "decking"]),
    "tree_surgery": ("tree_note", "work", ["pruning", "felling", "stump"]),
    "boiler_service": ("boiler_note", "fuel", ["gas", "oil", "lpg"]),
    "roof_repair": ("roof_note", "roof", ["tile", "slate", "flat"]),
}

WASH = {"patio": 300, "driveway": 250, "decking": 400}
TREE = {"pruning": 8000, "felling": 15000, "stump": 6000}
BOILER = {"gas": 8000, "oil": 11000, "lpg": 9000}
ROOF = {"tile": 1200, "slate": 1800, "flat": 2500}


def load_prose(path=PROSE_PATH):
    return _load(path)


def _ceil_div(a, b):
    return -(-a // b)


# ---- references -----------------------------------------------------------

def ref_wash(inputs, labels):
    surface = labels["surface"]
    area = inputs["area"]
    total = max(WASH[surface] * area, 6000) + 150 * inputs["coats"] * area
    return f"{surface}: total {_money(total)} | square metres {area}"


def ref_tree(inputs, labels):
    work = labels["work"]
    height = inputs["height"]
    each = TREE[work]
    if work != "stump":
        each = each * 2 if height > 20 else _round_half_up(each * 3, 2) if height > 10 else each
    total = each * inputs["trees"]
    if work == "felling" and inputs["trees"] < 5:
        total += 3000 * inputs["trees"]
    return f"{work}: total {_money(total)} | trees {inputs['trees']}"


def ref_boiler(inputs, labels):
    fuel = labels["fuel"]
    bled = max(0, inputs["radiators"] - 8)
    total = BOILER[fuel] + (2500 if inputs["years"] > 2 else 0) + 300 * bled
    return f"{fuel}: total {_money(total)} | radiators bled {bled}"


def ref_roof(inputs, labels):
    roof = labels["roof"]
    units, rate = inputs["units"], ROOF[roof]
    total = 5000 + rate * min(units, 50) + _round_half_up(rate * 9 * max(0, units - 50), 10)
    if inputs["storeys"] >= (3 if roof == "flat" else 2):
        total += 40000
    return f"{roof}: total {_money(total)} | units {units}"


# ---- planted programs (one known fault each) -------------------------------

PLANTED = {
    # fault: the minimum charge applied to washing and sealing together, not washing alone
    "pressure_washing": """def solve(inputs, readings):
    surface = next(v for v in readings.values() if v in ('patio', 'driveway', 'decking'))
    area = inputs['area']
    rate = {'patio': 300, 'driveway': 250, 'decking': 400}[surface]
    total = max(rate * area + 150 * inputs['coats'] * area, 6000)
    return f"{surface}: total {total // 100}.{total % 100:02d} | square metres {area}"
""",
    # fault: the height surcharge also applied to stump grinding
    "tree_surgery": """def solve(inputs, readings):
    work = next(v for v in readings.values() if v in ('pruning', 'felling', 'stump'))
    height = inputs['height']
    each = {'pruning': 8000, 'felling': 15000, 'stump': 6000}[work]
    if height > 20:
        each = each * 2
    elif height > 10:
        each = (each * 3 * 2 + 2) // 4
    total = each * inputs['trees']
    if work == 'felling' and inputs['trees'] < 5:
        total += 3000 * inputs['trees']
    return f"{work}: total {total // 100}.{total % 100:02d} | trees {inputs['trees']}"
""",
    # fault: a boiler last serviced exactly two years ago taken as overdue
    "boiler_service": """def solve(inputs, readings):
    fuel = next(v for v in readings.values() if v in ('gas', 'oil', 'lpg'))
    bled = max(0, inputs['radiators'] - 8)
    total = {'gas': 8000, 'oil': 11000, 'lpg': 9000}[fuel] + 300 * bled
    if inputs['years'] >= 2:
        total += 2500
    return f"{fuel}: total {total // 100}.{total % 100:02d} | radiators bled {bled}"
""",
    # fault: over 50 units, the 10% off applied to every unit, not only those beyond 50
    "roof_repair": """def solve(inputs, readings):
    roof = next(v for v in readings.values() if v in ('tile', 'slate', 'flat'))
    units = inputs['units']
    rate = {'tile': 1200, 'slate': 1800, 'flat': 2500}[roof]
    work = rate * units
    if units > 50:
        work = (work * 9 * 2 + 10) // 20
    total = 5000 + work
    if inputs['storeys'] >= (3 if roof == 'flat' else 2):
        total += 40000
    return f"{roof}: total {total // 100}.{total % 100:02d} | units {units}"
""",
}

# where each planted program should be wrong (inputs, labels)
FAULT = {
    "pressure_washing": lambda i, l: WASH[l["surface"]] * i["area"] < 6000 and i["coats"] > 0 and i["area"] > 0,
    "tree_surgery": lambda i, l: l["work"] == "stump" and i["height"] > 10 and i["trees"] > 0,
    "boiler_service": lambda i, l: i["years"] == 2,
    "roof_repair": lambda i, l: i["units"] > 50,
}
CLEAN_START = 6  # every planted program is right on the first jobs of its stream


# ---- generators -------------------------------------------------------------

def _note(r, prose, shape):
    pick = r.choice(READINGS[shape][2])
    # the text comes from its own generator: one draw from r, whatever the prose holds
    return pick, random.Random(r.random()).choice(prose[shape][pick])


def gen_wash(r, prose):
    label, text = _note(r, prose, "pressure_washing")
    return {"area": r.choice([10, 15, 20, 25, 30, 40, 60, r.randint(5, 100)]), "coats": r.choice([0, 0, 1, 2]),
            "surface_note": text}, {"surface": label}


def gen_tree(r, prose):
    label, text = _note(r, prose, "tree_surgery")
    return {"trees": r.choice([1, 1, 2, 3, 5, r.randint(1, 8)]), "height": r.choice([5, 8, 10, 12, 15, 20, 25, r.randint(3, 30)]),
            "tree_note": text}, {"work": label}


def gen_boiler(r, prose):
    label, text = _note(r, prose, "boiler_service")
    return {"years": r.choice([0, 1, 1, 2, 3, 4, r.randint(0, 6)]), "radiators": r.choice([4, 6, 8, 9, 10, 12, r.randint(3, 20)]),
            "boiler_note": text}, {"fuel": label}


def gen_roof(r, prose):
    label, text = _note(r, prose, "roof_repair")
    return {"units": r.choice([5, 10, 20, 30, 50, 51, 60, 80, r.randint(1, 120)]), "storeys": r.choice([1, 1, 2, 2, 3]),
            "roof_note": text}, {"roof": label}


SHAPES = [
    {"name": "pressure_washing", "reference": ref_wash, "gen": gen_wash, "description": (
        "Price a pressure-washing job. area is the area to clean in square metres and coats the number of coats "
        "of sealant applied afterwards; the surface_note input is the customer's message. Decide from the note "
        "what surface is cleaned, as exactly one of 'patio', 'driveway' or 'decking'. Washing costs per square "
        "metre 3.00 for a patio, 2.50 for a driveway and 4.00 for decking, with a minimum charge of 60.00 for "
        "the washing. Each coat of sealant costs 1.50 per square metre, on top of the washing. Return the text "
        "'<surface>: total <total> | square metres <m>', where surface is the surface, total the price in "
        "pounds with two decimals and m the area in square metres.")},
    {"name": "tree_surgery", "reference": ref_tree, "gen": gen_tree, "description": (
        "Price a tree-surgery job. trees is the number of trees and height their height in metres; the "
        "tree_note input is the customer's message. Decide from the note what work is wanted, as exactly one of "
        "'pruning', 'felling' or 'stump' (grinding out a stump). Each tree costs 80.00 to prune, 150.00 to fell "
        "and 60.00 for a stump. Pruning and felling cost 50% more per tree for trees over 10 metres, rounded to "
        "the penny with halves rounded up, or double for trees over 20 metres; a stump's price does not depend "
        "on the height. Felling fewer than five trees adds 30.00 per tree for taking the wood away. Return the "
        "text '<work>: total <total> | trees <t>', where work is the work, total the price in pounds with two "
        "decimals and t the number of trees.")},
    {"name": "boiler_service", "reference": ref_boiler, "gen": gen_boiler, "description": (
        "Price a boiler service. years is the number of whole years since the boiler was last serviced and "
        "radiators the number of radiators in the house; the boiler_note input is the customer's message. "
        "Decide from the note what fuel the boiler burns, as exactly one of 'gas', 'oil' or 'lpg'. A service "
        "costs 80.00 for gas, 110.00 for oil and 90.00 for LPG. A boiler last serviced more than two years ago "
        "costs 25.00 more. The first eight radiators are bled free, and each further radiator costs 3.00. "
        "Return the text '<fuel>: total <total> | radiators bled <r>', where fuel is the fuel, total the price "
        "in pounds with two decimals and r the number of radiators charged for bleeding.")},
    {"name": "roof_repair", "reference": ref_roof, "gen": gen_roof, "description": (
        "Price a roof repair. units is the number of tiles or slates replaced, or square metres of felt for a "
        "flat roof, and storeys the number of storeys of the house; the roof_note input is the customer's "
        "message. Decide from the note what kind of roof it is, as exactly one of 'tile', 'slate' or 'flat'. "
        "Each unit costs 12.00 for tile, 18.00 for slate and 25.00 for flat. Units beyond the fiftieth cost 10% "
        "less, rounded to the penny with halves rounded up. A call-out costs 50.00. Scaffolding costs 400.00, "
        "needed for a tile or slate roof on two or more storeys, or a flat roof on three or more. Return the "
        "text '<roof>: total <total> | units <u>', where roof is the kind of roof, total the price in pounds "
        "with two decimals and u the number of units.")},
]
for _shape in SHAPES:
    _shape["output"] = OUTPUT
    _shape["reading"] = READINGS[_shape["name"]]

# Every expected string below was worked out by hand, not taken from the reference.
TESTS = {
    "pressure_washing": [
        # 30.00 washing raised to 60.00, then a coat of sealant
        ({"area": 10, "coats": 1}, {"surface": "patio"}, "patio: total 75.00 | square metres 10"),
        ({"area": 40, "coats": 0}, {"surface": "driveway"}, "driveway: total 100.00 | square metres 40"),
        # 160.00 + 2 coats x 60.00
        ({"area": 40, "coats": 2}, {"surface": "decking"}, "decking: total 280.00 | square metres 40"),
        ({"area": 15, "coats": 0}, {"surface": "decking"}, "decking: total 60.00 | square metres 15"),
        ({"area": 20, "coats": 2}, {"surface": "patio"}, "patio: total 120.00 | square metres 20"),
    ],
    "tree_surgery": [
        ({"trees": 2, "height": 8}, {"work": "pruning"}, "pruning: total 160.00 | trees 2"),
        # 225.00 each + 30.00 each for the wood
        ({"trees": 2, "height": 12}, {"work": "felling"}, "felling: total 510.00 | trees 2"),
        # five trees: no charge for the wood; 300.00 each
        ({"trees": 5, "height": 25}, {"work": "felling"}, "felling: total 1500.00 | trees 5"),
        # a stump's price ignores the height
        ({"trees": 3, "height": 25}, {"work": "stump"}, "stump: total 180.00 | trees 3"),
        # 10 m is not over 10 m
        ({"trees": 1, "height": 10}, {"work": "pruning"}, "pruning: total 80.00 | trees 1"),
    ],
    "boiler_service": [
        ({"years": 1, "radiators": 6}, {"fuel": "gas"}, "gas: total 80.00 | radiators bled 0"),
        # two years is not more than two
        ({"years": 2, "radiators": 8}, {"fuel": "oil"}, "oil: total 110.00 | radiators bled 0"),
        ({"years": 3, "radiators": 10}, {"fuel": "lpg"}, "lpg: total 121.00 | radiators bled 2"),
        ({"years": 0, "radiators": 12}, {"fuel": "oil"}, "oil: total 122.00 | radiators bled 4"),
        ({"years": 5, "radiators": 9}, {"fuel": "gas"}, "gas: total 108.00 | radiators bled 1"),
    ],
    "roof_repair": [
        ({"units": 10, "storeys": 1}, {"roof": "tile"}, "tile: total 170.00 | units 10"),
        # 50 units: no discount; scaffolding on two storeys
        ({"units": 50, "storeys": 2}, {"roof": "slate"}, "slate: total 1350.00 | units 50"),
        # 50 x 12.00 + 10 x 10.80
        ({"units": 60, "storeys": 1}, {"roof": "tile"}, "tile: total 758.00 | units 60"),
        # a flat roof on two storeys needs no scaffolding
        ({"units": 20, "storeys": 2}, {"roof": "flat"}, "flat: total 550.00 | units 20"),
        # 50 x 25.00 + 30 x 22.50 + scaffolding
        ({"units": 80, "storeys": 3}, {"roof": "flat"}, "flat: total 2375.00 | units 80"),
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
                   "fast_path_planned_bench_v18"):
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
    print("fast_path_planned_bench_v19.py sha256:", bench_sha256())
