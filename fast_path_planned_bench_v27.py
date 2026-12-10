"""Prospective V27: V26 (the planted fault split between a planted second and a planted
third program) with a planted rewrite that fails its trial (rule probes V25).

Rule probes V21 and V24 saw ``locksmith_callout``'s model rewrite write the total with a
'£' sign the task does not ask for. It failed its trial on every example, was rejected,
and used the task's last attempt. After the next drop, nothing could follow and the task
raced to the end. ``rewrite_repairs`` gives such a rewrite one repair try: the writer is
shown the program and the examples it got wrong, and asked for a corrected program within
the same attempt.

To test that on every shape, not only when the model happens to slip, ``PLANTED_REWRITE``
holds, per shape, a program that is right in every way but one: it writes '£' before the
total. With ``--plant-rewrite`` the runner swaps every rewrite after a drop, as written,
for it (the model's readings kept), before its trial. The repair is then the model's own.

Everything else is V26's, imported unchanged: the shapes, streams, prose, planted
programs, splits and seed.

Self-verify checks that each ``PLANTED_REWRITE`` gives exactly the reference's answer
with '£' put before the total, on every stream job (70) and on V25's grid. So it fails
every trial example, and nothing else is wrong with it.

Run ``python fast_path_planned_bench_v27.py`` to self-verify and print the SHA-256.
"""

from __future__ import annotations

import hashlib

import fast_path_planned_bench_v26 as v26
from fast_path_planned_bench_v26 import (ADJUDICATIONS, CLEAN_START, EXAMPLES, FAULT, MIN_LATE, OUTPUT,  # noqa: F401
                                         PLANTED, PLANTED_SECOND, PLANTED_THIRD, PROSE_PATH, READINGS,
                                         RULE_PROBES, RUN_LENGTH, SHAPES, SPLIT, STREAM_LENGTH, STREAM_SEED,
                                         TESTS, fault_jobs, gold, load_prose, parts, placeholder_prose, stream)
from fast_path_planned_bench_v25 import GRID, _answer

PLANTED_REWRITE = {
    "car_valeting": """def solve(inputs, readings):
    vehicle = next(v for v in readings.values() if v in ('hatchback', 'suv', 'van'))
    wash, inside = {'hatchback': (1500, 1000), 'suv': (2000, 1400), 'van': (2500, 1600)}[vehicle]
    per = wash + (inside if inputs['interior'] else 0) + (500 if vehicle == 'van' else 0)
    total = inputs['cars'] * per + 40 * max(0, inputs['miles'] - 10)
    return f"{vehicle}: total £{total // 100}.{total % 100:02d} | cars {inputs['cars']}"
""",
    "wallpapering": """def solve(inputs, readings):
    paper = next(v for v in readings.values() if v in ('standard', 'vinyl', 'mural'))
    per_roll = {'standard': 1800, 'vinyl': 2200, 'mural': 4000}[paper]
    total = inputs['rolls'] * per_roll + min(3000 * inputs['strip_walls'], 9000)
    return f"{paper}: total £{total // 100}.{total % 100:02d} | rolls {inputs['rolls']}"
""",
    "solar_panel_cleaning": """def solve(inputs, readings):
    mount = next(v for v in readings.values() if v in ('roof', 'flat', 'ground'))
    blocks = (inputs['panels'] + 9) // 10
    total = blocks * {'roof': 3500, 'flat': 2800, 'ground': 2200}[mount]
    return f"{mount}: total £{total // 100}.{total % 100:02d} | blocks {blocks}"
""",
    "locksmith_callout": """def solve(inputs, readings):
    job = next(v for v in readings.values() if v in ('lockout', 'replace', 'safe'))
    callout, per_lock = {'lockout': (6000, 2000), 'replace': (5000, 3500), 'safe': (9000, 4500)}[job]
    if inputs['hour'] < 8 or inputs['hour'] >= 18:
        callout = (callout * 3 + 1) // 2
    total = callout + per_lock * inputs['locks']
    return f"{job}: total £{total // 100}.{total % 100:02d} | locks {inputs['locks']}"
""",
}


def self_verify(prose=None):
    v26.self_verify(prose)
    prose = prose if prose is not None else (load_prose() if PROSE_PATH.exists() else placeholder_prose())
    for shape in SHAPES:
        name, label_name, values = shape["name"], shape["reading"][1], shape["reading"][2]
        code = PLANTED_REWRITE[name]
        assert code not in (PLANTED[name], PLANTED_SECOND[name], PLANTED_THIRD[name])

        def verify(inputs, label):
            right = shape["reference"](inputs, {label_name: label})
            got = _answer(code, shape, inputs, label)
            assert got == right.replace(": total ", ": total £", 1), (name, inputs, label, got, right)
            assert got != right
        checked = 0
        for inputs, labels in stream(shape, prose=prose, length=RUN_LENGTH):
            verify(inputs, labels[label_name])
            checked += 1
        for inputs in GRID[name]:
            for label in values:
                verify(inputs, label)
                checked += 1
        print(f"  {name}: PLANTED_REWRITE differs from the reference by its '£' alone, on {checked} answers")
    print("self_verify OK (V27): each PLANTED_REWRITE fails every example by its '£' sign alone")


def bench_sha256():
    with open(__file__, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


if __name__ == "__main__":
    self_verify()
    print("fast_path_planned_bench_v27.py sha256:", bench_sha256())
