"""V22: the V21 bench for rule probes V13, with two input ranges stated.

In rule probes V12, ``pest_control`` never adopted a program: the input probes proposed
jobs with 0 visits, which the description left undefined, and rejected a program that
was right on every stream job. ``drain_unblocking`` left 0 drains undefined in the same
way. V22 states both ranges ("at least 1"). Nothing else changes: the shapes, references,
planted programs, fault predicates, generators, stream seed and hand tests are V21's,
and the prose is V21's file, written and hand-checked before V12. The fault jobs are
therefore the same as V21's.

Run ``python fast_path_planned_bench_v22.py`` to self-verify and print the SHA-256.
"""

from __future__ import annotations

import json
from pathlib import Path
import random

from fast_path_planned_bench_v3 import _money, _round_half_up, load_prose as _load

# the first seed from 20261208 on whose streams every planted fault spares the first
# CLEAN_START jobs and bites on at least 3 jobs from job 12 on (searched before the prose)
STREAM_SEED = 20263792
STREAM_LENGTH = 50
OUTPUT = "result"
# V21's prose, unchanged (the texts describe the labels, not the input ranges)
PROSE_PATH = Path(__file__).resolve().parent / "fast_path_planned_bench_v21_prose.json"

READINGS = {
    "drain_unblocking": ("drain_note", "drain", ["sink", "toilet", "main"]),
    "loft_insulation": ("material_note", "material", ["glass", "sheep", "foam"]),
    "bike_servicing": ("bike_note", "bike", ["road", "mountain", "electric"]),
    "pest_control": ("pest_note", "pest", ["wasps", "rodents", "bedbugs"]),
}

DRAIN = {"sink": 6000, "toilet": 8000, "main": 15000}
LOFT = {"glass": 300, "sheep": 600, "foam": 900}
BIKE = {"road": 4500, "mountain": 5500, "electric": 7500}
PEST = {"wasps": 6000, "rodents": 9000, "bedbugs": 15000}


def load_prose(path=PROSE_PATH):
    return _load(path)


def _ceil_div(a, b):
    return -(-a // b)


# ---- references -----------------------------------------------------------

def ref_drain(inputs, labels):
    drain = labels["drain"]
    first, drains, metres = DRAIN[drain], inputs["drains"], inputs["survey_metres"]
    survey = max(200 * metres, 2500) if metres > 0 else 0
    total = first + (drains - 1) * (first // 2) + survey
    return f"{drain}: total {_money(total)} | drains {drains}"


def ref_loft(inputs, labels):
    material = labels["material"]
    layers = _ceil_div(inputs["depth"], 100)
    per = LOFT[material] * layers
    area = inputs["area"]
    total = per * min(area, 50) + _round_half_up(per * max(0, area - 50) * 9, 10)
    return f"{material}: total {_money(total)} | layers {layers}"


def ref_bike(inputs, labels):
    bike = labels["bike"]
    parts = _round_half_up(inputs["parts"] * 11, 10)
    total = inputs["bikes"] * BIKE[bike] + parts
    return f"{bike}: total {_money(total)} | parts {_money(parts)}"


def ref_pest(inputs, labels):
    pest = labels["pest"]
    visits = inputs["visits"]
    total = PEST[pest] + 4000 * (visits - 1) + 1200 * inputs["rooms"] * visits
    return f"{pest}: total {_money(total)} | visits {visits}"


# ---- planted programs (one known fault each) -------------------------------

PLANTED = {
    # fault: the survey minimum is charged even with no survey
    "drain_unblocking": """def solve(inputs, readings):
    drain = next(v for v in readings.values() if v in ('sink', 'toilet', 'main'))
    first = {'sink': 6000, 'toilet': 8000, 'main': 15000}[drain]
    drains = inputs['drains']
    total = first + (drains - 1) * (first // 2) + max(200 * inputs['survey_metres'], 2500)
    return f"{drain}: total {total // 100}.{total % 100:02d} | drains {drains}"
""",
    # fault: over 50 square metres, 10% off the whole area, not only the part over 50
    "loft_insulation": """def solve(inputs, readings):
    material = next(v for v in readings.values() if v in ('glass', 'sheep', 'foam'))
    layers = -(-inputs['depth'] // 100)
    per = {'glass': 300, 'sheep': 600, 'foam': 900}[material] * layers
    area = inputs['area']
    total = per * area
    if area > 50:
        total = (total * 9 * 2 + 10) // 20
    return f"{material}: total {total // 100}.{total % 100:02d} | layers {layers}"
""",
    # fault: the parts markup is rounded down, not to the nearest penny
    "bike_servicing": """def solve(inputs, readings):
    bike = next(v for v in readings.values() if v in ('road', 'mountain', 'electric'))
    parts = inputs['parts'] * 11 // 10
    total = inputs['bikes'] * {'road': 4500, 'mountain': 5500, 'electric': 7500}[bike] + parts
    return f"{bike}: total {total // 100}.{total % 100:02d} | parts {parts // 100}.{parts % 100:02d}"
""",
    # fault: the room charge is made once, not on every visit
    "pest_control": """def solve(inputs, readings):
    pest = next(v for v in readings.values() if v in ('wasps', 'rodents', 'bedbugs'))
    visits = inputs['visits']
    total = {'wasps': 6000, 'rodents': 9000, 'bedbugs': 15000}[pest] + 4000 * (visits - 1) + 1200 * inputs['rooms']
    return f"{pest}: total {total // 100}.{total % 100:02d} | visits {visits}"
""",
}

# where each planted program should be wrong (inputs, labels)
FAULT = {
    "drain_unblocking": lambda i, l: i["survey_metres"] == 0,
    "loft_insulation": lambda i, l: i["area"] > 50,
    "bike_servicing": lambda i, l: i["parts"] % 10 >= 5,
    "pest_control": lambda i, l: i["visits"] > 1 and i["rooms"] > 0,
}
CLEAN_START = 6  # every planted program is right on the first jobs of its stream


# ---- generators -------------------------------------------------------------

def _note(r, prose, shape):
    pick = r.choice(READINGS[shape][2])
    # the text comes from its own generator: one draw from r, whatever the prose holds
    return pick, random.Random(r.random()).choice(prose[shape][pick])


def gen_drain(r, prose):
    label, text = _note(r, prose, "drain_unblocking")
    return {"drains": r.choice([1, 1, 1, 2, 3, r.randint(1, 4)]),
            "survey_metres": r.choice([0, 0, 5, 10, 15, 20, 30, r.randint(1, 60)]),
            "drain_note": text}, {"drain": label}


def gen_loft(r, prose):
    label, text = _note(r, prose, "loft_insulation")
    return {"area": r.choice([20, 30, 35, 40, 45, 50, 60, 75, r.randint(10, 120)]),
            "depth": r.choice([100, 150, 200, 250, 270, 300]),
            "material_note": text}, {"material": label}


def gen_bike(r, prose):
    label, text = _note(r, prose, "bike_servicing")
    return {"bikes": r.choice([1, 1, 1, 2, 3]),
            "parts": r.choice([0, 0, 1200, 2500, 4000, 995, 1845, r.randint(100, 6000)]),
            "bike_note": text}, {"bike": label}


def gen_pest(r, prose):
    label, text = _note(r, prose, "pest_control")
    return {"visits": r.choice([1, 1, 1, 1, 1, 2, 3, r.randint(1, 4)]), "rooms": r.choice([0, 1, 1, 2, 3, 4, r.randint(0, 8)]),
            "pest_note": text}, {"pest": label}


SHAPES = [
    {"name": "drain_unblocking", "reference": ref_drain, "gen": gen_drain, "description": (
        "Price a drain-unblocking callout. drains is the number of blocked drains of the same kind (at least 1) "
        "and "
        "survey_metres the length of drain checked by camera survey, in metres (0 if there is no survey); the "
        "drain_note input is the customer's message. Decide from the note what is blocked, as exactly one of "
        "'sink' (a sink or basin), 'toilet' or 'main' (the main drain or sewer outside). Unblocking the first "
        "drain costs 60.00 for a sink, 80.00 for a toilet and 150.00 for a main drain; each further drain costs "
        "half as much. A camera survey costs 2.00 per metre with a minimum charge of 25.00; with no survey there "
        "is no survey charge. Return the text '<drain>: total <total> | drains <d>', where drain is what is "
        "blocked, total the price in pounds with two decimals and d the number of drains.")},
    {"name": "loft_insulation", "reference": ref_loft, "gen": gen_loft, "description": (
        "Price a loft-insulation job. area is the loft floor area in square metres and depth the insulation "
        "depth in millimetres; the material_note input is the customer's message. Decide from the note which "
        "material they want, as exactly one of 'glass' (glass mineral wool), 'sheep' (sheep's wool) or 'foam' "
        "(spray foam). Each square metre costs, for every started 100 mm of depth, 3.00 with glass mineral wool, "
        "6.00 with sheep's wool and 9.00 with spray foam. The area beyond the first 50 square metres costs 10% "
        "less, rounded to the penny with halves rounded up. Return the text '<material>: total <total> | layers "
        "<l>', where material is the material, total the price in pounds with two decimals and l the number of "
        "started 100 mm of depth.")},
    {"name": "bike_servicing", "reference": ref_bike, "gen": gen_bike, "description": (
        "Price a bike service. bikes is the number of bikes of the same kind and parts the cost of the parts "
        "fitted, in pence, for the whole job; the bike_note input is the customer's message. Decide from the "
        "note what kind of bike it is, as exactly one of 'road', 'mountain' or 'electric'. Servicing costs per "
        "bike 45.00 for a road bike, 55.00 for a mountain bike and 75.00 for an electric bike. Parts are charged "
        "at cost plus 10%, rounded to the penny with halves rounded up. Return the text '<bike>: total <total> | "
        "parts <p>', where bike is the kind of bike, total the price in pounds with two decimals and p the parts "
        "charge in pounds with two decimals.")},
    {"name": "pest_control", "reference": ref_pest, "gen": gen_pest, "description": (
        "Price a pest-control job. visits is the number of visits (at least 1) and rooms the number of rooms "
        "treated; the "
        "pest_note input is the customer's message. Decide from the note what the pest is, as exactly one of "
        "'wasps', 'rodents' (rats or mice) or 'bedbugs'. The first visit costs 60.00 for wasps, 90.00 for "
        "rodents and 150.00 for bedbugs; each further visit costs 40.00. Every room is treated on every visit, "
        "at 12.00 per room per visit. Return the text '<pest>: total <total> | visits <v>', where pest is the "
        "pest, total the price in pounds with two decimals and v the number of visits.")},
]
for _shape in SHAPES:
    _shape["output"] = OUTPUT
    _shape["reading"] = READINGS[_shape["name"]]

# Every expected string below was worked out by hand, not taken from the reference.
TESTS = {
    "drain_unblocking": [
        ({"drains": 1, "survey_metres": 0}, {"drain": "sink"}, "sink: total 60.00 | drains 1"),
        # 80.00 + 40.00, no survey charge
        ({"drains": 2, "survey_metres": 0}, {"drain": "toilet"}, "toilet: total 120.00 | drains 2"),
        # 10.00 survey raised to the minimum
        ({"drains": 1, "survey_metres": 5}, {"drain": "main"}, "main: total 175.00 | drains 1"),
        # 60.00 + 30.00 + 30.00 + 40.00
        ({"drains": 3, "survey_metres": 20}, {"drain": "sink"}, "sink: total 160.00 | drains 3"),
        ({"drains": 1, "survey_metres": 13}, {"drain": "main"}, "main: total 176.00 | drains 1"),
    ],
    "loft_insulation": [
        ({"area": 40, "depth": 270}, {"material": "glass"}, "glass: total 360.00 | layers 3"),
        ({"area": 50, "depth": 100}, {"material": "sheep"}, "sheep: total 300.00 | layers 1"),
        # 50 x 18.00 + 10 x 16.20
        ({"area": 60, "depth": 200}, {"material": "foam"}, "foam: total 1062.00 | layers 2"),
        # 50 x 6.00 + 25 x 5.40
        ({"area": 75, "depth": 150}, {"material": "glass"}, "glass: total 435.00 | layers 2"),
        ({"area": 51, "depth": 270}, {"material": "sheep"}, "sheep: total 916.20 | layers 3"),
    ],
    "bike_servicing": [
        ({"bikes": 1, "parts": 0}, {"bike": "road"}, "road: total 45.00 | parts 0.00"),
        ({"bikes": 2, "parts": 1000}, {"bike": "mountain"}, "mountain: total 121.00 | parts 11.00"),
        # 9.95 + 10% = 10.945, rounded up to 10.95
        ({"bikes": 1, "parts": 995}, {"bike": "electric"}, "electric: total 85.95 | parts 10.95"),
        # 18.45 + 10% = 20.295 -> 20.30
        ({"bikes": 3, "parts": 1845}, {"bike": "road"}, "road: total 155.30 | parts 20.30"),
        # 12.34 + 10% = 13.574 -> 13.57
        ({"bikes": 1, "parts": 1234}, {"bike": "mountain"}, "mountain: total 68.57 | parts 13.57"),
    ],
    "pest_control": [
        ({"visits": 1, "rooms": 0}, {"pest": "wasps"}, "wasps: total 60.00 | visits 1"),
        ({"visits": 1, "rooms": 2}, {"pest": "rodents"}, "rodents: total 114.00 | visits 1"),
        # 150.00 + 40.00 + 2 visits x 12.00
        ({"visits": 2, "rooms": 1}, {"pest": "bedbugs"}, "bedbugs: total 214.00 | visits 2"),
        # 90.00 + 80.00 + 3 visits x 3 rooms x 12.00
        ({"visits": 3, "rooms": 3}, {"pest": "rodents"}, "rodents: total 278.00 | visits 3"),
        ({"visits": 2, "rooms": 0}, {"pest": "wasps"}, "wasps: total 100.00 | visits 2"),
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
                   "fast_path_planned_bench_v18", "fast_path_planned_bench_v19",
                   "fast_path_planned_bench_v20"):
        earlier |= {s["name"] for s in importlib.import_module(module).SHAPES}
    names = [s["name"] for s in SHAPES]
    assert len(names) == len(set(names)) and not set(names) & earlier, "shape names must be new before V21"
    # a repeat of V21: only the two stated ranges differ
    v21 = importlib.import_module("fast_path_planned_bench_v21")
    assert names == [s["name"] for s in v21.SHAPES] and PLANTED == v21.PLANTED and STREAM_SEED == v21.STREAM_SEED
    for mine, theirs in zip(SHAPES, v21.SHAPES):
        if mine["name"] in ("drain_unblocking", "pest_control"):
            assert mine["description"] != theirs["description"] and "(at least 1)" in mine["description"]
            assert mine["description"].replace(" (at least 1)", "") == theirs["description"]
        else:
            assert mine["description"] == theirs["description"]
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
    print("fast_path_planned_bench_v22.py sha256:", bench_sha256())
