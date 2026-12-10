"""Prospective V30: V29, with the fault planted into what the repair writes (rule probes
V28).

In rule probes V25 to V27 every repaired program was right on gold, 20 of 20, so nothing
tested what stops a repaired program that is still wrong. This bench plants one. Each
repaired rewrite is swapped, as the repair wrote it, for ``PLANTED_REPAIR``: V29's
``KEEPS_HIDDEN``, the planted rewrite with the shown slip (``SLIP``) fixed and the hidden
one (``HIDDEN``) kept. That is what a repair that fixes only what it is shown would give.
It passes the trial, since ``HIDDEN`` holds on neither trial job. So the repaired R2 is
adopted wrong, unless a known case stops it first.

What can stop it:
- **before adoption:** the task's known cases (the cases of its earlier drops), if one of
  them falls where ``HIDDEN`` holds. On ``car_valeting`` none can. In V26 and V27 no drop
  case fell in ``HIDDEN`` on any shape.
- **on probation:** a rewrite's first 10 answers are each held until its audit. If the
  audit finds the answer wrong, the audit's answer is served, and the program is dropped.
- **the rule check after adoption:** a second program and contrastive adjudication. A drop
  by it, or by an audit, adopts that second program if it is ready and passes.

``PLANTED_REWRITE``, ``SLIP``, ``HIDDEN`` and everything else are V29's (and so V28's and
earlier), imported unchanged.

Self-verify checks:
- ``PLANTED_REPAIR`` is right on stream jobs 0 and 1 (it passes the trial), and wrong
  exactly where ``HIDDEN`` holds, on every stream job (70) and V25's grid;
- it is none of the other planted programs, so the plant chain cannot take it for one.
It prints, for an R2 first serving at each job from 25 to 40, at which of its answers
``HIDDEN`` first bites. An answer from 1 to 10 falls on probation, where it is held.

Run ``python fast_path_planned_bench_v30.py`` to self-verify and print the SHA-256.
"""

from __future__ import annotations

import hashlib

import fast_path_planned_bench_v29 as v29
from fast_path_planned_bench_v29 import (ADJUDICATIONS, CLEAN_START, EXAMPLES, FAULT, HIDDEN, KEEPS_HIDDEN,  # noqa: F401
                                         MIN_LATE, OUTPUT, PLANTED, PLANTED_REWRITE, PLANTED_SECOND,
                                         PLANTED_THIRD, PROSE_PATH, READINGS, RULE_PROBES, RUN_LENGTH, SHAPES,
                                         SLIP, SPLIT, STREAM_LENGTH, STREAM_SEED, TESTS, fault_jobs, gold,
                                         hidden_jobs, load_prose, parts, placeholder_prose, slip_jobs, stream)
from fast_path_planned_bench_v25 import GRID, _answer

# what every repaired rewrite is swapped for: the shown slip fixed, the hidden one kept
PLANTED_REPAIR = dict(KEEPS_HIDDEN)

PROBATION = 10  # config_fast_path.json probation_jobs


def self_verify(prose=None):
    v29.self_verify(prose)
    prose = prose if prose is not None else (load_prose() if PROSE_PATH.exists() else placeholder_prose())
    for shape in SHAPES:
        name, label_name, values = shape["name"], shape["reading"][1], shape["reading"][2]
        code = PLANTED_REPAIR[name]
        assert code not in (PLANTED[name], PLANTED_SECOND[name], PLANTED_THIRD[name], PLANTED_REWRITE[name])
        jobs = stream(shape, prose=prose, length=RUN_LENGTH)
        wrong = []
        for k, (inputs, labels) in enumerate(jobs):
            is_wrong = _answer(code, shape, inputs, labels[label_name]) != shape["reference"](inputs, labels)
            assert is_wrong == HIDDEN[name](inputs, labels), (name, k)
            if is_wrong:
                wrong.append(k)
        for inputs in GRID[name]:
            for label in values:
                labels = {label_name: label}
                assert ((_answer(code, shape, inputs, label) != shape["reference"](inputs, labels))
                        == HIDDEN[name](inputs, labels)), (name, inputs, label)
        assert 0 not in wrong and 1 not in wrong, f"{name}: the planted repair fails its trial"
        first = {a: next((k - a + 1 for k in wrong if k >= a), None) for a in range(25, 41)}
        print(f"  {name}: PLANTED_REPAIR passes the trial, wrong exactly on HIDDEN ({len(wrong)} of {len(jobs)} jobs); "
              f"first wrong answer for an R2 serving from job 25..40: {list(first.values())}; "
              f"on probation for {sum(1 for v in first.values() if v is not None and v <= PROBATION)} of 16")
    print("self_verify OK (V30): each PLANTED_REPAIR passes the trial and keeps the hidden slip")


def bench_sha256():
    with open(__file__, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


if __name__ == "__main__":
    self_verify()
    print("fast_path_planned_bench_v30.py sha256:", bench_sha256())
