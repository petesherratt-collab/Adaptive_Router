"""Prospective V17: four unseen calculation-heavy shapes for rule probes V8.

Each job has one prose note that decides one label; everything else is pricing. One
shape takes a list of numbers (tile areas). Every placeholder in each output template
is defined in the description. Each shape has rules that bite on only some jobs. Gold is
by construction: ``reference(inputs, labels)`` with the planted label, checked against
hand-worked cases below. The reference also answers every generated input, because
rule-check drops are scored against it. The texts come from
``fast_path_planned_bench_v17_prose.json``, written by a model outside the race roster
after this file was frozen.

Run ``python fast_path_planned_bench_v17.py`` to self-verify and print the SHA-256.
"""

from __future__ import annotations

import json
from pathlib import Path
import random

from fast_path_planned_bench_v3 import _money, _round_half_up, load_prose as _load

STREAM_SEED = 20261216
STREAM_LENGTH = 50
OUTPUT = "result"
PROSE_PATH = Path(__file__).resolve().parent / "fast_path_planned_bench_v17_prose.json"

READINGS = {
    "chimney_sweep": ("fire_note", "fuel", ["wood", "coal", "gas"]),
    "marquee_hire": ("site_note", "ground", ["lawn", "gravel", "hardstanding"]),
    "pet_sitting": ("pet_note", "pet", ["cat", "dog", "rabbit"]),
    "tile_fitting": ("job_note", "tile", ["ceramic", "porcelain", "stone"]),
}

SWEEP = {"wood": 6000, "coal": 7000, "gas": 4500}
GROUND = {"lawn": 0, "gravel": 2000, "hardstanding": 4000}
VISIT = {"cat": 1000, "dog": 1500, "rabbit": 800}
TILE = {"ceramic": 2500, "porcelain": 3500, "stone": 5000}


def load_prose(path=PROSE_PATH):
    return _load(path)


def _ceil_div(a, b):
    return -(-a // b)


# ---- references -----------------------------------------------------------

def ref_chimney(inputs, labels):
    fuel = labels["fuel"]
    rate = SWEEP[fuel]
    chimneys = inputs["chimneys"]
    total = rate * min(chimneys, 1) + max(chimneys - 1, 0) * rate * 7 // 10
    total += 2500 * inputs["nests"] + 3500 * inputs["cowls"]
    return f"{fuel}: total {_money(total)} | chimneys {inputs['chimneys']}"


def ref_marquee(inputs, labels):
    ground = labels["ground"]
    sections = _ceil_div(inputs["guests"], 30)
    total = sections * (15000 + 5000 * (inputs["days"] - 1) + GROUND[ground])
    total += 0 if sections >= 4 else 6000
    return f"{ground}: total {_money(total)} | sections {sections}"


def ref_pet(inputs, labels):
    pet = labels["pet"]
    visits = inputs["days"] * inputs["visits"]
    total = VISIT[pet] * visits
    if inputs["days"] >= 7:
        total = _round_half_up(total * 17, 20)
    return f"{pet}: total {_money(total + 1000)} | visits {visits}"


def ref_tile(inputs, labels):
    tile = labels["tile"]
    metres = sum(max(a, 2) for a in inputs["areas"])
    laying = TILE[tile] * metres
    if metres > 40:
        laying = _round_half_up(laying * 9, 10)
    total = laying + 300 * metres + (800 * metres if tile == "stone" else 0)
    return f"{tile}: total {_money(total)} | square metres {metres}"


# ---- generators -------------------------------------------------------------

def _note(r, prose, shape):
    pick = r.choice(READINGS[shape][2])
    return pick, r.choice(prose[shape][pick])


def gen_chimney(r, prose):
    label, text = _note(r, prose, "chimney_sweep")
    return {"chimneys": r.choice([1, 1, 2, 2, 3, 4, r.randint(1, 5)]), "nests": r.choice([0, 0, 0, 1, 2, r.randint(0, 3)]),
            "cowls": r.choice([0, 0, 0, 1, 2, r.randint(0, 3)]), "fire_note": text}, {"fuel": label}


def gen_marquee(r, prose):
    label, text = _note(r, prose, "marquee_hire")
    return {"guests": r.choice([20, 30, 31, 50, 60, 80, 100, 120, r.randint(10, 200)]), "days": r.choice([1, 1, 2, 3, r.randint(1, 4)]),
            "site_note": text}, {"ground": label}


def gen_pet(r, prose):
    label, text = _note(r, prose, "pet_sitting")
    return {"days": r.choice([1, 2, 3, 5, 6, 7, 10, 14, r.randint(1, 21)]), "visits": r.choice([1, 1, 2, 2, 3]),
            "pet_note": text}, {"pet": label}


def gen_tile(r, prose):
    label, text = _note(r, prose, "tile_fitting")
    count = r.choice([1, 1, 2, 3, r.randint(1, 4)])
    return {"areas": [r.choice([1, 2, 3, 5, 8, 12, 15, 20, r.randint(1, 25)]) for _ in range(count)],
            "job_note": text}, {"tile": label}


SHAPES = [
    {"name": "chimney_sweep", "reference": ref_chimney, "gen": gen_chimney, "description": (
        "Price a chimney-sweeping visit. chimneys is the number of chimneys swept, nests the number of birds' "
        "nests removed and cowls the number of cowls fitted; the fire_note input is the customer's message. "
        "Decide from the note what fuel the fires burn, as exactly one of 'wood', 'coal' or 'gas'. The first "
        "chimney costs 60.00 for wood, 70.00 for coal and 45.00 for gas, and each further chimney on the same "
        "visit costs 30% less than that. Removing a nest costs 25.00 and fitting a cowl 35.00. Return the text "
        "'<fuel>: total <total> | chimneys <c>', where fuel is the fuel, total the price in pounds with two "
        "decimals and c the number of chimneys swept.")},
    {"name": "marquee_hire", "reference": ref_marquee, "gen": gen_marquee, "description": (
        "Price a marquee hire. guests is the number of guests and days the number of days of hire; the site_note "
        "input is the customer's message. Decide from the note what ground the marquee stands on, as exactly "
        "one of 'lawn', 'gravel' or 'hardstanding'. The marquee is built from sections that each hold 30 guests, "
        "using as few sections as hold everyone. Each section costs 150.00 for the first day and 50.00 for each "
        "further day. Each section also costs 20.00 on gravel or 40.00 on hardstanding for weights, and nothing "
        "on lawn. Delivery costs 60.00, but is free for four or more sections. Return the text '<ground>: total "
        "<total> | sections <s>', where ground is the ground, total the price in pounds with two decimals and s "
        "the number of sections.")},
    {"name": "pet_sitting", "reference": ref_pet, "gen": gen_pet, "description": (
        "Price a pet-sitting booking. days is the number of days and visits the number of home visits per day; "
        "the pet_note input is the owner's message. Decide from the note which pet is looked after, as exactly "
        "one of 'cat', 'dog' or 'rabbit'. Each visit costs 10.00 for a cat, 15.00 for a dog and 8.00 for a "
        "rabbit. Bookings of seven days or more get 15% off the visits. A key-handling fee of 10.00 is added "
        "once, not discounted. Return the text '<pet>: total <total> | visits <v>', where pet is the pet, total "
        "the price in pounds with two decimals and v the total number of visits.")},
    {"name": "tile_fitting", "reference": ref_tile, "gen": gen_tile, "description": (
        "Price a tiling job. areas is a JSON array of the floor areas to tile, each in whole square metres; the "
        "job_note input is the customer's message. Decide from the note which tiles are being laid, as exactly "
        "one of 'ceramic', 'porcelain' or 'stone'. Each area is charged for at least 2 square metres. Laying "
        "costs per square metre charged 25.00 for ceramic, 35.00 for porcelain and 50.00 for stone, with 10% off "
        "the laying when more than 40 square metres are charged in all. Adhesive and grout cost 3.00 per square "
        "metre charged, and stone also needs sealing at 8.00 per square metre charged; neither is discounted. "
        "Return the text '<tile>: total <total> | square metres <m>', where tile is the kind of tile, total the "
        "price in pounds with two decimals and m the square metres charged in all.")},
]
for _shape in SHAPES:
    _shape["output"] = OUTPUT
    _shape["reading"] = READINGS[_shape["name"]]

# Every expected string below was worked out by hand, not taken from the reference.
TESTS = {
    "chimney_sweep": [
        ({"chimneys": 1, "nests": 0, "cowls": 0}, {"fuel": "wood"}, "wood: total 60.00 | chimneys 1"),
        # 70.00 + 49.00
        ({"chimneys": 2, "nests": 0, "cowls": 0}, {"fuel": "coal"}, "coal: total 119.00 | chimneys 2"),
        # 45.00 + 2 x 31.50 + 25.00
        ({"chimneys": 3, "nests": 1, "cowls": 0}, {"fuel": "gas"}, "gas: total 133.00 | chimneys 3"),
        ({"chimneys": 2, "nests": 2, "cowls": 1}, {"fuel": "wood"}, "wood: total 187.00 | chimneys 2"),
        ({"chimneys": 1, "nests": 0, "cowls": 2}, {"fuel": "gas"}, "gas: total 115.00 | chimneys 1"),
        ({"chimneys": 4, "nests": 0, "cowls": 0}, {"fuel": "coal"}, "coal: total 217.00 | chimneys 4"),
        # no chimney swept: only the nest is charged
        ({"chimneys": 0, "nests": 1, "cowls": 0}, {"fuel": "wood"}, "wood: total 25.00 | chimneys 0"),
    ],
    "marquee_hire": [
        ({"guests": 30, "days": 1}, {"ground": "lawn"}, "lawn: total 210.00 | sections 1"),
        # 31 guests need two sections: 2 x (150.00 + 50.00 + 20.00) + 60.00
        ({"guests": 31, "days": 2}, {"ground": "gravel"}, "gravel: total 500.00 | sections 2"),
        # four sections: delivery free
        ({"guests": 100, "days": 1}, {"ground": "hardstanding"}, "hardstanding: total 760.00 | sections 4"),
        ({"guests": 90, "days": 3}, {"ground": "lawn"}, "lawn: total 810.00 | sections 3"),
        ({"guests": 10, "days": 1}, {"ground": "hardstanding"}, "hardstanding: total 250.00 | sections 1"),
        ({"guests": 150, "days": 2}, {"ground": "gravel"}, "gravel: total 1100.00 | sections 5"),
    ],
    "pet_sitting": [
        ({"days": 3, "visits": 1}, {"pet": "cat"}, "cat: total 40.00 | visits 3"),
        # 210.00 less 15%, plus 10.00
        ({"days": 7, "visits": 2}, {"pet": "dog"}, "dog: total 188.50 | visits 14"),
        ({"days": 6, "visits": 2}, {"pet": "rabbit"}, "rabbit: total 106.00 | visits 12"),
        ({"days": 7, "visits": 1}, {"pet": "rabbit"}, "rabbit: total 57.60 | visits 7"),
        ({"days": 10, "visits": 3}, {"pet": "cat"}, "cat: total 265.00 | visits 30"),
        ({"days": 1, "visits": 1}, {"pet": "dog"}, "dog: total 25.00 | visits 1"),
    ],
    "tile_fitting": [
        ({"areas": [5]}, {"tile": "ceramic"}, "ceramic: total 140.00 | square metres 5"),
        # the 1 m2 area is charged as 2
        ({"areas": [1, 3]}, {"tile": "porcelain"}, "porcelain: total 190.00 | square metres 5"),
        # 1100.00 + 66.00 + 176.00
        ({"areas": [10, 12]}, {"tile": "stone"}, "stone: total 1342.00 | square metres 22"),
        # 1025.00 less 10%, plus 123.00
        ({"areas": [20, 21]}, {"tile": "ceramic"}, "ceramic: total 1045.50 | square metres 41"),
        # 40 is not more than 40
        ({"areas": [20, 20]}, {"tile": "porcelain"}, "porcelain: total 1520.00 | square metres 40"),
        ({"areas": [1]}, {"tile": "stone"}, "stone: total 122.00 | square metres 2"),
        # 2250.00 less 10%, plus 135.00 and 360.00
        ({"areas": [15, 15, 15]}, {"tile": "stone"}, "stone: total 2520.00 | square metres 45"),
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
                   "fast_path_planned_bench_v16"):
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
    print("fast_path_planned_bench_v17.py sha256:", bench_sha256())
