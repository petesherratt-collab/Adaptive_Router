"""Prospective V24: V23's four shapes and planted programs, on streams where each planted
fault first bites after probation (rule probes V17).

V23 (rule probes V16) placed every fault early, so each planted program met its fault
while on probation, where the hold replaced the wrong answer. This bench asks what
happens when the fault first bites after probation, where answers are not held and only
the 25% audit sample and the background rule check stand between it and the customer.

Everything but the streams is V23's, imported unchanged: the shapes and descriptions,
the references, the planted programs and their ``FAULT`` sets, and the hand-checked
prose.

**Streams.** V23's generator, with one change: while the stream holds fewer than
``CLEAN_START`` jobs, a drawn job on which the planted program would be wrong is
redrawn. From job ``CLEAN_START`` on, jobs are drawn as in V23 (still distinct from all
earlier jobs). Adoption has come at jobs 11 to 17 and probation lasts 10 answers, so
``CLEAN_START = 30`` puts the first fault after probation for any program adopted by
job 20. The seed is the first from 20261209 on where every shape has at least
``MIN_LATE`` fault jobs from job ``CLEAN_START`` on.

Why the redraw rather than a seed search: a natural stream with no fault in 30 jobs was
found for three shapes, after 118,438 to 713,132 seeds, but not for
``solar_panel_cleaning`` in 2.08 million. Its fault-free panel counts run out under the
distinct-jobs rule: over 40,486 streams its first fault came by job 22 at the latest.
One rule for all four shapes was preferred to a mix. The early jobs are fault-free by
construction, like a season in which the faulty case does not come up.

The stream does not depend on the prose: jobs are distinct by numbers and label, and the
note text comes from its own generator draw.

Run ``python fast_path_planned_bench_v24.py`` to self-verify and print the SHA-256.
"""

from __future__ import annotations

import json
import random

import fast_path_planned_bench_v23 as v23
from fast_path_planned_bench_v23 import (FAULT, OUTPUT, PLANTED, PROSE_PATH, READINGS, SHAPES,  # noqa: F401
                                         TESTS, gold, load_prose, placeholder_prose)

# the first seed from 20261209 on where every shape has at least MIN_LATE fault jobs from
# job CLEAN_START on (searched before the plan was written)
STREAM_SEED = 20261209
STREAM_LENGTH = 50
CLEAN_START = 30  # no planted fault bites before this job
MIN_LATE = 3  # fault jobs from CLEAN_START on


def stream(shape, seed=None, length=STREAM_LENGTH, prose=None):
    """V23's stream, except that a job the planted program would get wrong is redrawn
    while the stream holds fewer than ``CLEAN_START`` jobs."""
    seed = STREAM_SEED if seed is None else seed
    prose = prose if prose is not None else load_prose()
    fault = FAULT[shape["name"]]
    rng = random.Random(f"{seed}:{shape['name']}")
    seen, out = set(), []
    for _ in range(length * 200):
        inputs, labels = shape["gen"](rng, prose)
        if len(out) < CLEAN_START and fault(inputs, labels):
            continue
        # distinct by numbers and label, not by note text, so the prose cannot shift the stream
        key = json.dumps([{k: v for k, v in inputs.items() if k != shape["reading"][0]}, labels], sort_keys=True)
        if key not in seen:
            seen.add(key)
            out.append((inputs, labels))
            if len(out) == length:
                return out
    raise ValueError(f"{shape['name']}: generator cannot supply {length} distinct inputs")


def fault_jobs(prose=None, seed=None):
    prose = prose if prose is not None else (load_prose() if PROSE_PATH.exists() else placeholder_prose())
    return {s["name"]: [k for k, (i, l) in enumerate(stream(s, seed=seed, prose=prose)) if FAULT[s["name"]](i, l)]
            for s in SHAPES}


def qualifies(faults):
    return all(f and f[0] >= CLEAN_START and len(f) >= MIN_LATE for f in faults.values())


def self_verify(prose=None):
    if prose is None:
        prose = load_prose() if PROSE_PATH.exists() else placeholder_prose()
    for shape in SHAPES:
        for inputs, labels, expected in TESTS[shape["name"]]:
            assert shape["reference"](inputs, labels) == expected, shape["name"]
        instances = stream(shape, prose=prose)
        assert len(instances) == STREAM_LENGTH
        assert instances == stream(shape, prose=prose), "not reproducible"
        planted = {"readings": [{"id": "r", "input": shape["reading"][0], "labels": shape["reading"][2],
                                 "spec": ""}],
                   "code": PLANTED[shape["name"]]}
        for inputs, labels in instances:
            wrong = v23._run_planted(planted, inputs, labels, shape) != shape["reference"](inputs, labels)
            assert wrong == FAULT[shape["name"]](inputs, labels), f"{shape['name']}: planted fault misplaced"
        assert len({g[OUTPUT] for g in gold(shape, instances)}) > 10, f"{shape['name']}: answers too uniform"
    assert qualifies(fault_jobs(prose)), "a fault bites too early or too rarely"
    for seed in range(20261209, STREAM_SEED):
        assert not qualifies(fault_jobs(prose, seed)), f"seed {seed} also qualifies"
    print(f"self_verify OK: {len(SHAPES)} job shapes, {STREAM_LENGTH} jobs each; fault jobs {fault_jobs(prose)}")


def bench_sha256():
    import hashlib
    with open(__file__, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


if __name__ == "__main__":
    self_verify()
    print("fast_path_planned_bench_v24.py sha256:", bench_sha256())
