"""Prospective V28: V27, with the planted rewrite's '£' sign replaced by a calculation slip
(rule probes V26).

Rule probes V25 repaired every planted rewrite in one try, but the planted fault was the
easiest kind: a '£' sign, wrong on every input and plain to see in any example. This bench
plants instead a calculation slip that is wrong on only some inputs. The repair is shown
only the trial examples it got wrong, so it must find the rule from those and the task's
description, and fix it for inputs it was not shown.

``PLANTED_REWRITE`` holds, per shape, a program right in every way but one slip, wrong
exactly on ``SLIP``:
- ``car_valeting``: the van access charge is made once per visit, not per vehicle
  (wrong on vans with 2 or more cars).
- ``wallpapering``: the first wall stripped is not charged (wrong on 1 to 3 walls; from
  4 walls the cap hides it).
- ``solar_panel_cleaning``: a block is added even when the panels fill their blocks
  exactly (wrong on multiples of 10).
- ``locksmith_callout``: the per-lock prices of a lockout and a replacement are swapped
  (wrong on lockouts and replacements).

The trial examples are the task's first two agreed jobs, normally stream jobs 0 and 1.
The slip shows on job 0 only for ``car_valeting``, ``wallpapering`` and
``locksmith_callout``. It shows on both for ``solar_panel_cleaning``, whose jobs 0 and 1
are both multiples of 10. There a repair that only removes the extra block passes its
trial but is wrong on every other count of panels.

Everything else is V27's (and so V26's), imported unchanged: the shapes, streams, prose,
planted programs, splits and seed.

Self-verify checks:
- each ``PLANTED_REWRITE`` is wrong exactly on its ``SLIP``, on every stream job (70)
  and on V25's grid;
- the slip shows on at least one of stream jobs 0 and 1.
It prints the stream jobs where the slip bites, so a repair's reach can be read off gold.

Run ``python fast_path_planned_bench_v28.py`` to self-verify and print the SHA-256.
"""

from __future__ import annotations

import hashlib

import fast_path_planned_bench_v27 as v27
from fast_path_planned_bench_v27 import (ADJUDICATIONS, CLEAN_START, EXAMPLES, FAULT, MIN_LATE, OUTPUT,  # noqa: F401
                                         PLANTED, PLANTED_SECOND, PLANTED_THIRD, PROSE_PATH, READINGS,
                                         RULE_PROBES, RUN_LENGTH, SHAPES, SPLIT, STREAM_LENGTH, STREAM_SEED,
                                         TESTS, fault_jobs, gold, load_prose, parts, placeholder_prose, stream)
from fast_path_planned_bench_v25 import GRID, _answer

# where each PLANTED_REWRITE is wrong
SLIP = {
    "car_valeting": lambda i, l: l["vehicle"] == "van" and i["cars"] >= 2,
    "wallpapering": lambda i, l: 1 <= i["strip_walls"] <= 3,
    "solar_panel_cleaning": lambda i, l: i["panels"] % 10 == 0,
    "locksmith_callout": lambda i, l: l["job"] in ("lockout", "replace"),
}

PLANTED_REWRITE = {
    # slip: the access charge is made once per visit, not per vehicle
    "car_valeting": """def solve(inputs, readings):
    vehicle = next(v for v in readings.values() if v in ('hatchback', 'suv', 'van'))
    wash, inside = {'hatchback': (1500, 1000), 'suv': (2000, 1400), 'van': (2500, 1600)}[vehicle]
    per = wash + (inside if inputs['interior'] else 0)
    access = 500 if vehicle == 'van' else 0
    total = inputs['cars'] * per + access + 40 * max(0, inputs['miles'] - 10)
    return f"{vehicle}: total {total // 100}.{total % 100:02d} | cars {inputs['cars']}"
""",
    # slip: the first wall stripped is not charged
    "wallpapering": """def solve(inputs, readings):
    paper = next(v for v in readings.values() if v in ('standard', 'vinyl', 'mural'))
    per_roll = {'standard': 1800, 'vinyl': 2200, 'mural': 4000}[paper]
    strip = min(3000 * max(0, inputs['strip_walls'] - 1), 9000)
    total = inputs['rolls'] * per_roll + strip
    return f"{paper}: total {total // 100}.{total % 100:02d} | rolls {inputs['rolls']}"
""",
    # slip: a block is added even when the panels fill their blocks exactly
    "solar_panel_cleaning": """def solve(inputs, readings):
    mount = next(v for v in readings.values() if v in ('roof', 'flat', 'ground'))
    blocks = inputs['panels'] // 10 + 1
    total = blocks * {'roof': 3500, 'flat': 2800, 'ground': 2200}[mount]
    return f"{mount}: total {total // 100}.{total % 100:02d} | blocks {blocks}"
""",
    # slip: the per-lock prices of a lockout and a replacement are swapped
    "locksmith_callout": """def solve(inputs, readings):
    job = next(v for v in readings.values() if v in ('lockout', 'replace', 'safe'))
    callout, per_lock = {'lockout': (6000, 3500), 'replace': (5000, 2000), 'safe': (9000, 4500)}[job]
    if inputs['hour'] < 8 or inputs['hour'] >= 18:
        callout = (callout * 3 + 1) // 2
    total = callout + per_lock * inputs['locks']
    return f"{job}: total {total // 100}.{total % 100:02d} | locks {inputs['locks']}"
""",
}


def slip_jobs(prose=None):
    prose = prose if prose is not None else (load_prose() if PROSE_PATH.exists() else placeholder_prose())
    return {s["name"]: [k for k, (i, l) in enumerate(stream(s, prose=prose, length=RUN_LENGTH)) if SLIP[s["name"]](i, l)]
            for s in SHAPES}


def self_verify(prose=None):
    v27.self_verify(prose)
    prose = prose if prose is not None else (load_prose() if PROSE_PATH.exists() else placeholder_prose())
    for shape in SHAPES:
        name, label_name, values = shape["name"], shape["reading"][1], shape["reading"][2]
        code = PLANTED_REWRITE[name]
        assert code not in (PLANTED[name], PLANTED_SECOND[name], PLANTED_THIRD[name], v27.PLANTED_REWRITE[name])

        def verify(inputs, label):
            labels = {label_name: label}
            wrong = _answer(code, shape, inputs, label) != shape["reference"](inputs, labels)
            assert wrong == SLIP[name](inputs, labels), (name, inputs, label)
            return wrong
        jobs = stream(shape, prose=prose, length=RUN_LENGTH)
        bites = [k for k, (i, l) in enumerate(jobs) if verify(i, l[label_name])]
        checked = len(jobs)
        for inputs in GRID[name]:
            for label in values:
                verify(inputs, label)
                checked += 1
        trial = [k for k in (0, 1) if k in bites]
        assert trial, f"{name}: the slip does not show on stream jobs 0 and 1"
        print(f"  {name}: wrong exactly on its slip over {checked} answers; shows on trial jobs {trial}; "
              f"bites on {len(bites)} of {len(jobs)} stream jobs: {bites}")
    print("self_verify OK (V28): each PLANTED_REWRITE has one calculation slip, shown on a trial job")


def bench_sha256():
    with open(__file__, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


if __name__ == "__main__":
    self_verify()
    print("fast_path_planned_bench_v28.py sha256:", bench_sha256())
