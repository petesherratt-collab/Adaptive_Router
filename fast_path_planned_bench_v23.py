"""Prospective V23: four unseen calculation-heavy shapes for rule probes V16, with a
planted wrong program per shape.

Built as V21: each planted fault spares the first ``CLEAN_START`` jobs of its stream,
so the planted program passes its trial as a slipped fault would; the note text comes
from its own generator and jobs are distinct by numbers and label, so the fault
positions are fixed before the prose. The stream seed is the first from 20261209 on
that meets both, with at least 3 fault jobs from job 12 on (searched before the prose).

Lesson from V21 (rule probes V12): every input's range is stated in its description,
so input probes cannot propose a case the task leaves undefined.

The four faults are of four kinds new to the planted runs: a surcharge applied to a
second label it does not cover, a cap left out, a count rounded to the nearest block
instead of up, and a percentage applied to the whole bill instead of one charge.

``PLANTED`` holds, per shape, a hand-written program with one known rule fault; with
``--plant`` the runner swaps it in for the shape's first adopted program (the model's
readings kept). ``FAULT`` says on which inputs the planted program should be wrong;
self-verify checks that it is wrong on exactly those stream jobs and right elsewhere.

The texts come from ``fast_path_planned_bench_v23_prose.json``, written by a model
outside the race roster after this file was frozen.

Run ``python fast_path_planned_bench_v23.py`` to self-verify and print the SHA-256.
"""

from __future__ import annotations

import json
from pathlib import Path
import random

from fast_path_planned_bench_v3 import _money, _round_half_up, load_prose as _load

# the first seed from 20261209 on whose streams every planted fault spares the first
# CLEAN_START jobs and bites on at least 3 jobs from job 12 on (searched before the prose)
STREAM_SEED = 20270893
STREAM_LENGTH = 50
OUTPUT = "result"
PROSE_PATH = Path(__file__).resolve().parent / "fast_path_planned_bench_v23_prose.json"

READINGS = {
    "car_valeting": ("vehicle_note", "vehicle", ["hatchback", "suv", "van"]),
    "wallpapering": ("paper_note", "paper", ["standard", "vinyl", "mural"]),
    "solar_panel_cleaning": ("mount_note", "mount", ["roof", "flat", "ground"]),
    "locksmith_callout": ("job_note", "job", ["lockout", "replace", "safe"]),
}

CAR = {"hatchback": (1500, 1000), "suv": (2000, 1400), "van": (2500, 1600)}  # wash, interior
PAPER = {"standard": 1800, "vinyl": 2200, "mural": 4000}
SOLAR = {"roof": 3500, "flat": 2800, "ground": 2200}
LOCK = {"lockout": (6000, 2000), "replace": (5000, 3500), "safe": (9000, 4500)}  # callout, per lock


def load_prose(path=PROSE_PATH):
    return _load(path)


def _ceil_div(a, b):
    return -(-a // b)


# ---- references -----------------------------------------------------------

def ref_car(inputs, labels):
    vehicle = labels["vehicle"]
    wash, inside = CAR[vehicle]
    per = wash + (inside if inputs["interior"] else 0) + (500 if vehicle == "van" else 0)
    total = inputs["cars"] * per + 40 * max(0, inputs["miles"] - 10)
    return f"{vehicle}: total {_money(total)} | cars {inputs['cars']}"


def ref_paper(inputs, labels):
    paper = labels["paper"]
    total = inputs["rolls"] * PAPER[paper] + min(3000 * inputs["strip_walls"], 9000)
    return f"{paper}: total {_money(total)} | rolls {inputs['rolls']}"


def ref_solar(inputs, labels):
    mount = labels["mount"]
    blocks = _ceil_div(inputs["panels"], 10)
    return f"{mount}: total {_money(blocks * SOLAR[mount])} | blocks {blocks}"


def ref_lock(inputs, labels):
    job = labels["job"]
    callout, per = LOCK[job]
    hour = inputs["hour"]
    if hour < 8 or hour >= 18:
        callout = _round_half_up(callout * 3, 2)
    total = callout + inputs["locks"] * per
    return f"{job}: total {_money(total)} | locks {inputs['locks']}"


# ---- planted programs (one known fault each) -------------------------------

PLANTED = {
    # fault: the van access charge is made for SUVs too
    "car_valeting": """def solve(inputs, readings):
    vehicle = next(v for v in readings.values() if v in ('hatchback', 'suv', 'van'))
    wash, inside = {'hatchback': (1500, 1000), 'suv': (2000, 1400), 'van': (2500, 1600)}[vehicle]
    per = wash + (inside if inputs['interior'] else 0) + (500 if vehicle in ('suv', 'van') else 0)
    total = inputs['cars'] * per + 40 * max(0, inputs['miles'] - 10)
    return f"{vehicle}: total {total // 100}.{total % 100:02d} | cars {inputs['cars']}"
""",
    # fault: the stripping charge has no cap
    "wallpapering": """def solve(inputs, readings):
    paper = next(v for v in readings.values() if v in ('standard', 'vinyl', 'mural'))
    total = inputs['rolls'] * {'standard': 1800, 'vinyl': 2200, 'mural': 4000}[paper] + 3000 * inputs['strip_walls']
    return f"{paper}: total {total // 100}.{total % 100:02d} | rolls {inputs['rolls']}"
""",
    # fault: panels are counted in blocks of 10 rounded to the nearest block, not up
    "solar_panel_cleaning": """def solve(inputs, readings):
    mount = next(v for v in readings.values() if v in ('roof', 'flat', 'ground'))
    blocks = (inputs['panels'] + 5) // 10
    total = blocks * {'roof': 3500, 'flat': 2800, 'ground': 2200}[mount]
    return f"{mount}: total {total // 100}.{total % 100:02d} | blocks {blocks}"
""",
    # fault: out of hours, 50% is added to the whole bill, not only the callout fee
    "locksmith_callout": """def solve(inputs, readings):
    job = next(v for v in readings.values() if v in ('lockout', 'replace', 'safe'))
    callout, per = {'lockout': (6000, 2000), 'replace': (5000, 3500), 'safe': (9000, 4500)}[job]
    total = callout + inputs['locks'] * per
    if inputs['hour'] < 8 or inputs['hour'] >= 18:
        total = (total * 3 * 2 + 2) // 4
    return f"{job}: total {total // 100}.{total % 100:02d} | locks {inputs['locks']}"
""",
}

# where each planted program should be wrong (inputs, labels)
FAULT = {
    "car_valeting": lambda i, l: l["vehicle"] == "suv",
    "wallpapering": lambda i, l: i["strip_walls"] > 3,
    "solar_panel_cleaning": lambda i, l: i["panels"] % 10 in (1, 2, 3, 4),
    "locksmith_callout": lambda i, l: i["hour"] < 8 or i["hour"] >= 18,
}
CLEAN_START = 6  # every planted program is right on the first jobs of its stream


# ---- generators -------------------------------------------------------------

def _note(r, prose, shape):
    pick = r.choice(READINGS[shape][2])
    # the text comes from its own generator: one draw from r, whatever the prose holds
    return pick, random.Random(r.random()).choice(prose[shape][pick])


def gen_car(r, prose):
    label, text = _note(r, prose, "car_valeting")
    return {"cars": r.choice([1, 1, 1, 2, 3, r.randint(1, 6)]), "interior": r.choice([0, 1]),
            "miles": r.choice([0, 2, 5, 8, 10, 12, 15, r.randint(0, 30)]),
            "vehicle_note": text}, {"vehicle": label}


def gen_paper(r, prose):
    label, text = _note(r, prose, "wallpapering")
    return {"rolls": r.choice([4, 6, 8, 10, 12, 15, r.randint(1, 30)]),
            "strip_walls": r.choice([0, 0, 1, 2, 3, 4, 5, r.randint(0, 6)]),
            "paper_note": text}, {"paper": label}


def gen_solar(r, prose):
    label, text = _note(r, prose, "solar_panel_cleaning")
    return {"panels": r.choice([10, 12, 16, 18, 20, 24, 30, 40, r.randint(5, 60)]),
            "mount_note": text}, {"mount": label}


def gen_lock(r, prose):
    label, text = _note(r, prose, "locksmith_callout")
    return {"locks": r.choice([1, 1, 1, 2, 3, r.randint(1, 6)]),
            "hour": r.choice([9, 10, 11, 14, 15, 16, 20, 22, r.randint(0, 23)]),
            "job_note": text}, {"job": label}


SHAPES = [
    {"name": "car_valeting", "reference": ref_car, "gen": gen_car, "description": (
        "Price a mobile car-valeting visit. cars is the number of vehicles of the same kind (at least 1), "
        "interior is 1 if the inside of every vehicle is cleaned too and 0 if not, and miles is the distance "
        "to the customer in whole miles (0 or more); the vehicle_note input is the customer's message. Decide "
        "from the note what kind of vehicle it is, as exactly one of 'hatchback', 'suv' or 'van'. An outside "
        "wash costs per vehicle 15.00 for a hatchback, 20.00 for an SUV and 25.00 for a van. Cleaning the "
        "inside costs per vehicle 10.00 for a hatchback, 14.00 for an SUV and 16.00 for a van. Vans only also "
        "pay an access charge of 5.00 per vehicle. Travel costs 0.40 for each mile beyond the first 10. "
        "Return the text '<vehicle>: total <total> | cars <c>', where vehicle is the kind of vehicle, total "
        "the price in pounds with two decimals and c the number of vehicles.")},
    {"name": "wallpapering", "reference": ref_paper, "gen": gen_paper, "description": (
        "Price a wallpapering job. rolls is the number of rolls to hang (at least 1) and strip_walls the "
        "number of walls to strip of old paper first (0 or more); the paper_note input is the customer's "
        "message. Decide from the note what is being hung, as exactly one of 'standard' (ordinary "
        "wallpaper), 'vinyl' (vinyl wallpaper) or 'mural' (a printed wall mural, counted in rolls). Hanging "
        "costs per roll 18.00 for standard paper, 22.00 for vinyl and 40.00 for a mural. Stripping costs "
        "30.00 per wall, but at most 90.00 for the whole job. Return the text '<paper>: total <total> | rolls "
        "<r>', where paper is what is hung, total the price in pounds with two decimals and r the number of "
        "rolls.")},
    {"name": "solar_panel_cleaning", "reference": ref_solar, "gen": gen_solar, "description": (
        "Price a solar-panel cleaning visit. panels is the number of panels (at least 1); the mount_note "
        "input is the customer's message. Decide from the note how the panels are mounted, as exactly one of "
        "'roof' (on a pitched roof), 'flat' (on a flat roof) or 'ground' (ground-mounted). Panels are "
        "cleaned in blocks of 10, and every started block is charged in full: 35.00 per block on a pitched "
        "roof, 28.00 on a flat roof and 22.00 on the ground. Return the text '<mount>: total <total> | blocks "
        "<b>', where mount is how the panels are mounted, total the price in pounds with two decimals and b "
        "the number of blocks charged.")},
    {"name": "locksmith_callout", "reference": ref_lock, "gen": gen_lock, "description": (
        "Price a locksmith callout. locks is the number of locks worked on (at least 1) and hour the hour "
        "the call comes in, from 0 to 23; the job_note input is the customer's message. Decide from the note "
        "what the job is, as exactly one of 'lockout' (the customer is locked out and needs to get in), "
        "'replace' (a lock to be changed or replaced) or 'safe' (a safe to be opened). The callout fee is "
        "60.00 for a lockout, 50.00 for a replacement and 90.00 for a safe, and each lock costs 20.00, 35.00 "
        "or 45.00 respectively. A call before 8 (hour below 8) or from 18 on (hour 18 or more) is out of "
        "hours: the callout fee, and only the callout fee, costs 50% more. Return the text '<job>: total "
        "<total> | locks <n>', where job is the job, total the price in pounds with two decimals and n the "
        "number of locks.")},
]
for _shape in SHAPES:
    _shape["output"] = OUTPUT
    _shape["reading"] = READINGS[_shape["name"]]

# Every expected string below was worked out by hand, not taken from the reference.
TESTS = {
    "car_valeting": [
        ({"cars": 1, "interior": 0, "miles": 0}, {"vehicle": "hatchback"}, "hatchback: total 15.00 | cars 1"),
        # 2 x (20.00 + 14.00); 5 miles is within the first 10
        ({"cars": 2, "interior": 1, "miles": 5}, {"vehicle": "suv"}, "suv: total 68.00 | cars 2"),
        # 25.00 + 5.00 access
        ({"cars": 1, "interior": 0, "miles": 0}, {"vehicle": "van"}, "van: total 30.00 | cars 1"),
        # 3 x (25.00 + 5.00 + 16.00) + 5 miles x 0.40
        ({"cars": 3, "interior": 1, "miles": 15}, {"vehicle": "van"}, "van: total 140.00 | cars 3"),
        ({"cars": 1, "interior": 1, "miles": 10}, {"vehicle": "hatchback"}, "hatchback: total 25.00 | cars 1"),
        # 2 x 20.00 + 20 miles x 0.40
        ({"cars": 2, "interior": 0, "miles": 30}, {"vehicle": "suv"}, "suv: total 48.00 | cars 2"),
    ],
    "wallpapering": [
        ({"rolls": 6, "strip_walls": 0}, {"paper": "standard"}, "standard: total 108.00 | rolls 6"),
        ({"rolls": 10, "strip_walls": 2}, {"paper": "vinyl"}, "vinyl: total 280.00 | rolls 10"),
        ({"rolls": 4, "strip_walls": 3}, {"paper": "mural"}, "mural: total 250.00 | rolls 4"),
        # stripping 150.00 capped at 90.00
        ({"rolls": 8, "strip_walls": 5}, {"paper": "standard"}, "standard: total 234.00 | rolls 8"),
        ({"rolls": 1, "strip_walls": 4}, {"paper": "vinyl"}, "vinyl: total 112.00 | rolls 1"),
    ],
    "solar_panel_cleaning": [
        ({"panels": 10}, {"mount": "roof"}, "roof: total 35.00 | blocks 1"),
        # 12 panels: 2 started blocks
        ({"panels": 12}, {"mount": "flat"}, "flat: total 56.00 | blocks 2"),
        ({"panels": 20}, {"mount": "ground"}, "ground: total 44.00 | blocks 2"),
        ({"panels": 25}, {"mount": "roof"}, "roof: total 105.00 | blocks 3"),
        ({"panels": 3}, {"mount": "ground"}, "ground: total 22.00 | blocks 1"),
    ],
    "locksmith_callout": [
        ({"locks": 1, "hour": 10}, {"job": "lockout"}, "lockout: total 80.00 | locks 1"),
        # 50.00 x 1.5 + 2 x 35.00
        ({"locks": 2, "hour": 20}, {"job": "replace"}, "replace: total 145.00 | locks 2"),
        # 8 is in hours
        ({"locks": 1, "hour": 8}, {"job": "safe"}, "safe: total 135.00 | locks 1"),
        ({"locks": 1, "hour": 7}, {"job": "safe"}, "safe: total 180.00 | locks 1"),
        # 60.00 x 1.5 + 3 x 20.00
        ({"locks": 3, "hour": 18}, {"job": "lockout"}, "lockout: total 150.00 | locks 3"),
        ({"locks": 2, "hour": 17}, {"job": "replace"}, "replace: total 120.00 | locks 2"),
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
                   "fast_path_planned_bench_v20", "fast_path_planned_bench_v21",
                   "fast_path_planned_bench_v22"):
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
    print("fast_path_planned_bench_v23.py sha256:", bench_sha256())
