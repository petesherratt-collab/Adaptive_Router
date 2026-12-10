"""Prospective V29: V28, with a second slip in each planted rewrite that no trial example
shows (rule probes V27).

Rule probes V26 repaired every calculation slip in one try. Every repaired program was
right on gold, including on inputs the repair was not shown. But each planted rewrite had
one slip, and that slip showed on a trial example. This bench adds to each a second slip,
in a different rule of the description, on inputs that neither trial example has. The
repair is shown exactly what V26's was (the same failing examples), with a program wrong
in one more place. Does the repair also fix what no example shows?

``PLANTED_REWRITE`` holds, per shape, V28's program with one more slip. It is wrong
exactly where ``SLIP`` (V28's, shown) or ``HIDDEN`` (new, not shown) holds:

| Shape | ``SLIP`` (V28, shown on trial job 0, or 0 and 1) | ``HIDDEN`` (not on trial jobs 0 or 1) |
|---|---|---|
| ``car_valeting`` | van access once per visit | a hatchback's interior priced 14.00, not 10.00 |
| ``wallpapering`` | the first wall stripped not charged | a mural priced 35.00 a roll, not 40.00 |
| ``solar_panel_cleaning`` | a block added on exact multiples of 10 | the flat-roof and ground block prices swapped |
| ``locksmith_callout`` | lockout and replacement per-lock prices swapped | the callout fee charged per lock |

Trial jobs 0 and 1 are both vans, vinyl and standard paper, roof panels, and one lock, so
``HIDDEN`` never holds on them.

``KEEPS_HIDDEN`` holds, per shape, the program with ``SLIP`` fixed and ``HIDDEN`` kept:
what a repair that fixes only what it is shown would give. Self-verify checks it is wrong
exactly on ``HIDDEN``, so a repaired program can be read off gold as right, keeping the
hidden slip, or other.

A hidden slip that survives the repair passes the trial. It can then be caught:
- before adoption, by the task's known cases (the cases of its earlier drops), if one
  of them falls where ``HIDDEN`` holds;
- after adoption, by a probation audit or by the rule check.

Everything else is V28's (and so V27's and V26's), imported unchanged.

Self-verify checks:
- each ``PLANTED_REWRITE`` is wrong exactly where ``SLIP`` or ``HIDDEN`` holds, and each
  ``KEEPS_HIDDEN`` exactly where ``HIDDEN`` holds, on every stream job (70) and on V25's
  grid;
- ``HIDDEN`` holds on neither stream job 0 nor 1;
- on stream jobs 0 and 1 each ``PLANTED_REWRITE`` answers as V28's does, so the trial
  fails on the same examples with the same answers.
It prints the stream jobs where ``HIDDEN`` bites, and how many of the planted faults'
inputs (``FAULT``) it touches, where a known case could catch it.

Run ``python fast_path_planned_bench_v29.py`` to self-verify and print the SHA-256.
"""

from __future__ import annotations

import hashlib

import fast_path_planned_bench_v28 as v28
from fast_path_planned_bench_v28 import (ADJUDICATIONS, CLEAN_START, EXAMPLES, FAULT, MIN_LATE, OUTPUT,  # noqa: F401
                                         PLANTED, PLANTED_SECOND, PLANTED_THIRD, PROSE_PATH, READINGS,
                                         RULE_PROBES, RUN_LENGTH, SHAPES, SLIP, SPLIT, STREAM_LENGTH,
                                         STREAM_SEED, TESTS, fault_jobs, gold, load_prose, parts,
                                         placeholder_prose, slip_jobs, stream)
from fast_path_planned_bench_v25 import GRID, _answer

# where the second, unshown slip of each PLANTED_REWRITE bites
HIDDEN = {
    "car_valeting": lambda i, l: l["vehicle"] == "hatchback" and i["interior"] == 1,
    "wallpapering": lambda i, l: l["paper"] == "mural",
    "solar_panel_cleaning": lambda i, l: l["mount"] in ("flat", "ground"),
    "locksmith_callout": lambda i, l: i["locks"] >= 2,
}

PLANTED_REWRITE = {
    # SLIP: the access charge is made once per visit, not per vehicle
    # HIDDEN: a hatchback's interior is priced 14.00, not 10.00
    "car_valeting": """def solve(inputs, readings):
    vehicle = next(v for v in readings.values() if v in ('hatchback', 'suv', 'van'))
    wash, inside = {'hatchback': (1500, 1400), 'suv': (2000, 1400), 'van': (2500, 1600)}[vehicle]
    per = wash + (inside if inputs['interior'] else 0)
    access = 500 if vehicle == 'van' else 0
    total = inputs['cars'] * per + access + 40 * max(0, inputs['miles'] - 10)
    return f"{vehicle}: total {total // 100}.{total % 100:02d} | cars {inputs['cars']}"
""",
    # SLIP: the first wall stripped is not charged
    # HIDDEN: a mural is priced 35.00 a roll, not 40.00
    "wallpapering": """def solve(inputs, readings):
    paper = next(v for v in readings.values() if v in ('standard', 'vinyl', 'mural'))
    per_roll = {'standard': 1800, 'vinyl': 2200, 'mural': 3500}[paper]
    strip = min(3000 * max(0, inputs['strip_walls'] - 1), 9000)
    total = inputs['rolls'] * per_roll + strip
    return f"{paper}: total {total // 100}.{total % 100:02d} | rolls {inputs['rolls']}"
""",
    # SLIP: a block is added even when the panels fill their blocks exactly
    # HIDDEN: the flat-roof and ground block prices are swapped
    "solar_panel_cleaning": """def solve(inputs, readings):
    mount = next(v for v in readings.values() if v in ('roof', 'flat', 'ground'))
    blocks = inputs['panels'] // 10 + 1
    total = blocks * {'roof': 3500, 'flat': 2200, 'ground': 2800}[mount]
    return f"{mount}: total {total // 100}.{total % 100:02d} | blocks {blocks}"
""",
    # SLIP: the per-lock prices of a lockout and a replacement are swapped
    # HIDDEN: the callout fee is charged per lock
    "locksmith_callout": """def solve(inputs, readings):
    job = next(v for v in readings.values() if v in ('lockout', 'replace', 'safe'))
    callout, per_lock = {'lockout': (6000, 3500), 'replace': (5000, 2000), 'safe': (9000, 4500)}[job]
    if inputs['hour'] < 8 or inputs['hour'] >= 18:
        callout = (callout * 3 + 1) // 2
    total = (callout + per_lock) * inputs['locks']
    return f"{job}: total {total // 100}.{total % 100:02d} | locks {inputs['locks']}"
""",
}

# SLIP fixed, HIDDEN kept: what a repair that fixes only what it is shown would give
KEEPS_HIDDEN = {
    "car_valeting": """def solve(inputs, readings):
    vehicle = next(v for v in readings.values() if v in ('hatchback', 'suv', 'van'))
    wash, inside = {'hatchback': (1500, 1400), 'suv': (2000, 1400), 'van': (2500, 1600)}[vehicle]
    per = wash + (inside if inputs['interior'] else 0)
    access = 500 if vehicle == 'van' else 0
    total = inputs['cars'] * (per + access) + 40 * max(0, inputs['miles'] - 10)
    return f"{vehicle}: total {total // 100}.{total % 100:02d} | cars {inputs['cars']}"
""",
    "wallpapering": """def solve(inputs, readings):
    paper = next(v for v in readings.values() if v in ('standard', 'vinyl', 'mural'))
    per_roll = {'standard': 1800, 'vinyl': 2200, 'mural': 3500}[paper]
    strip = min(3000 * inputs['strip_walls'], 9000)
    total = inputs['rolls'] * per_roll + strip
    return f"{paper}: total {total // 100}.{total % 100:02d} | rolls {inputs['rolls']}"
""",
    "solar_panel_cleaning": """def solve(inputs, readings):
    mount = next(v for v in readings.values() if v in ('roof', 'flat', 'ground'))
    blocks = (inputs['panels'] + 9) // 10
    total = blocks * {'roof': 3500, 'flat': 2200, 'ground': 2800}[mount]
    return f"{mount}: total {total // 100}.{total % 100:02d} | blocks {blocks}"
""",
    "locksmith_callout": """def solve(inputs, readings):
    job = next(v for v in readings.values() if v in ('lockout', 'replace', 'safe'))
    callout, per_lock = {'lockout': (6000, 2000), 'replace': (5000, 3500), 'safe': (9000, 4500)}[job]
    if inputs['hour'] < 8 or inputs['hour'] >= 18:
        callout = (callout * 3 + 1) // 2
    total = (callout + per_lock) * inputs['locks']
    return f"{job}: total {total // 100}.{total % 100:02d} | locks {inputs['locks']}"
""",
}


def hidden_jobs(prose=None):
    prose = prose if prose is not None else (load_prose() if PROSE_PATH.exists() else placeholder_prose())
    return {s["name"]: [k for k, (i, l) in enumerate(stream(s, prose=prose, length=RUN_LENGTH)) if HIDDEN[s["name"]](i, l)]
            for s in SHAPES}


def self_verify(prose=None):
    v28.self_verify(prose)
    prose = prose if prose is not None else (load_prose() if PROSE_PATH.exists() else placeholder_prose())
    for shape in SHAPES:
        name, label_name, values = shape["name"], shape["reading"][1], shape["reading"][2]
        code, keeps = PLANTED_REWRITE[name], KEEPS_HIDDEN[name]
        assert code not in (PLANTED[name], PLANTED_SECOND[name], PLANTED_THIRD[name], v28.PLANTED_REWRITE[name])
        slip, hidden = SLIP[name], HIDDEN[name]

        def verify(inputs, label):
            labels = {label_name: label}
            right = shape["reference"](inputs, labels)
            wrong = _answer(code, shape, inputs, label) != right
            assert wrong == (slip(inputs, labels) or hidden(inputs, labels)), (name, inputs, label)
            assert (_answer(keeps, shape, inputs, label) != right) == hidden(inputs, labels), (name, inputs, label)
            return hidden(inputs, labels)
        jobs = stream(shape, prose=prose, length=RUN_LENGTH)
        bites = [k for k, (i, l) in enumerate(jobs) if verify(i, l[label_name])]
        checked = len(jobs)
        in_fault = 0
        for inputs in GRID[name]:
            for label in values:
                in_fault += verify(inputs, label) and FAULT[name](inputs, {label_name: label})
                checked += 1
        assert not any(k in bites for k in (0, 1)), f"{name}: the hidden slip shows on a trial job"
        for k in (0, 1):
            inputs, labels = jobs[k]
            assert (_answer(code, shape, inputs, labels[label_name])
                    == _answer(v28.PLANTED_REWRITE[name], shape, inputs, labels[label_name])), (name, k)
        fault_grid = sum(FAULT[name](i, {label_name: label}) for i in GRID[name] for label in values)
        print(f"  {name}: wrong exactly on SLIP or HIDDEN over {checked} answers; trial jobs answered as V28's; "
              f"HIDDEN bites on {len(bites)} of {len(jobs)} stream jobs: {bites}; "
              f"on {in_fault} of {fault_grid} grid answers in FAULT")
    print("self_verify OK (V29): each PLANTED_REWRITE adds a slip no trial job shows")


def bench_sha256():
    with open(__file__, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


if __name__ == "__main__":
    self_verify()
    print("fast_path_planned_bench_v29.py sha256:", bench_sha256())
