"""Prospective V26: V24's shapes, streams and planted programs, with the planted fault
split between a planted second and a planted third program (rule probes V24).

Rule probes V23 left every task with no attempt after recovery: the rewrite started at a
drop ended ``NOT_NEEDED`` and counted toward ``max_plan_attempts``. ``not_needed_uncounted``
stops it counting. It matters only if the adopted second program is itself dropped later
and its own replacement fails, so that a rewrite is the only way back. This bench builds
that case.

Each shape's planted fault (V23's ``FAULT``, here F1) is split in two parts:
- ``SPLIT`` (F2): where ``PLANTED_SECOND`` is wrong. There it gives the planted
  program's answer, and it is right everywhere else.
- F1 without F2: where ``PLANTED_THIRD`` is wrong, again with the planted program's
  answer, right everywhere else.

With ``--plant-second --plant-third``:
1. The rule check on the planted program gets ``PLANTED_SECOND``. They disagree only
   on F1 without F2, where the second is right, so the planted program is dropped.
2. ``PLANTED_SECOND`` passes its trial (the first ``CLEAN_START`` jobs hold no F1 job)
   and the known case, and is adopted.
3. The rule check on it gets ``PLANTED_THIRD``. They disagree on F2, where the second is
   wrong, and on F1 without F2, where the third is wrong. The second is dropped at the
   first F2 case decided.
4. ``PLANTED_THIRD`` is then tried, and rejected on the case decided at the first drop,
   which lies in F1 without F2. Only a model rewrite can follow.

The splits:
- ``car_valeting``: the SUV access charge, made beyond 10 miles (second) or within them
  (third).
- ``wallpapering``: the uncapped stripping charge, for standard paper (second) or for
  vinyl and murals (third).
- ``solar_panel_cleaning``: a part block of 1 to 4 panels left out, at 30 panels or more
  (second) or below 30 (third).
- ``locksmith_callout``: the whole bill raised out of hours, on a replacement (second) or
  on a lockout or a safe (third).

Each split was chosen, among a few, so that the second program's part first comes up
late in the stream (jobs 34 to 50), giving its rule check time to drop it before it
serves a wrong answer, while every check below still holds.

Everything else is V24's, imported unchanged: the shapes, references, planted programs,
fault sets, prose, stream rule and seed.

Self-verify checks, per shape:
- each program is wrong exactly on its part, with the planted program's answer, on
  every stream job (70), on V25's grid and on the rule checks' own cases;
- the rule check on the planted program finds disagreements only on F1 without F2;
- the rule check on ``PLANTED_SECOND`` puts an F2 case among the cases it judges.
The rule checks' cases depend on the example the check starts from, the task's first
agreed job. Both are checked for each of the stream's first 10 jobs.

Run ``python fast_path_planned_bench_v26.py`` to self-verify and print the SHA-256.
"""

from __future__ import annotations

import hashlib

import fast_path_planned_bench_v24 as v24
from fast_path_planned_bench_v24 import (CLEAN_START, FAULT, MIN_LATE, OUTPUT, PLANTED, PROSE_PATH,  # noqa: F401
                                         READINGS, SHAPES, STREAM_LENGTH, STREAM_SEED, TESTS, fault_jobs, gold,
                                         load_prose, placeholder_prose, stream)
from fast_path_planned_bench_v25 import GRID, _answer

RUN_LENGTH = 70  # the run's --jobs
RULE_PROBES = 200  # the run's rule_probes
ADJUDICATIONS = 12  # config_fast_path.json's rule_adjudications
EXAMPLES = 10  # the rule checks are verified from each of the stream's first 10 jobs

# where PLANTED_SECOND is wrong (F2, a part of FAULT); PLANTED_THIRD is wrong on the rest of FAULT
SPLIT = {
    "car_valeting": lambda i, l: l["vehicle"] == "suv" and i["miles"] > 10,
    "wallpapering": lambda i, l: i["strip_walls"] > 3 and l["paper"] == "standard",
    "solar_panel_cleaning": lambda i, l: i["panels"] % 10 in (1, 2, 3, 4) and i["panels"] >= 30,
    "locksmith_callout": lambda i, l: (i["hour"] < 8 or i["hour"] >= 18) and l["job"] == "replace",
}

PLANTED_SECOND = {
    # wrong on SUVs beyond 10 miles: the access charge is made for them too
    "car_valeting": """def solve(inputs, readings):
    kind = [v for v in readings.values() if v in ('hatchback', 'suv', 'van')][0]
    outside = {'hatchback': 1500, 'suv': 2000, 'van': 2500}[kind]
    inside = {'hatchback': 1000, 'suv': 1400, 'van': 1600}[kind] if inputs['interior'] else 0
    access = 500 if kind == 'van' or (kind == 'suv' and inputs['miles'] > 10) else 0
    travel = max(inputs['miles'] - 10, 0) * 40
    pence = (outside + inside + access) * inputs['cars'] + travel
    return '%s: total %d.%02d | cars %d' % (kind, pence // 100, pence % 100, inputs['cars'])
""",
    # wrong on standard paper: stripping is charged per wall with no cap
    "wallpapering": """def solve(inputs, readings):
    paper = [v for v in readings.values() if v in ('standard', 'vinyl', 'mural')][0]
    per_roll = {'standard': 1800, 'vinyl': 2200, 'mural': 4000}[paper]
    strip = inputs['strip_walls'] * 3000
    if paper != 'standard':
        strip = min(strip, 9000)
    pence = inputs['rolls'] * per_roll + strip
    return '%s: total %d.%02d | rolls %d' % (paper, pence // 100, pence % 100, inputs['rolls'])
""",
    # wrong at 30 panels or more: a part block of 1 to 4 panels is not charged
    "solar_panel_cleaning": """def solve(inputs, readings):
    mount = [v for v in readings.values() if v in ('roof', 'flat', 'ground')][0]
    whole, part = divmod(inputs['panels'], 10)
    blocks = whole + (1 if part >= (5 if inputs['panels'] >= 30 else 1) else 0)
    pence = blocks * {'roof': 3500, 'flat': 2800, 'ground': 2200}[mount]
    return '%s: total %d.%02d | blocks %d' % (mount, pence // 100, pence % 100, blocks)
""",
    # wrong on a replacement out of hours: the whole bill is raised by half (half a penny up)
    "locksmith_callout": """def solve(inputs, readings):
    job = [v for v in readings.values() if v in ('lockout', 'replace', 'safe')][0]
    fee, per_lock = {'lockout': (6000, 2000), 'replace': (5000, 3500), 'safe': (9000, 4500)}[job]
    pence = fee + per_lock * inputs['locks']
    if not 8 <= inputs['hour'] < 18:
        if job == 'replace':
            pence = (pence * 3 + 1) // 2
        else:
            pence = (fee * 3 + 1) // 2 + per_lock * inputs['locks']
    return '%s: total %d.%02d | locks %d' % (job, pence // 100, pence % 100, inputs['locks'])
""",
}

PLANTED_THIRD = {
    # wrong on SUVs within 10 miles: the access charge is made for them too
    "car_valeting": """def solve(inputs, readings):
    v = next(x for x in readings.values() if x in ('hatchback', 'suv', 'van'))
    wash, inside = {'hatchback': (1500, 1000), 'suv': (2000, 1400), 'van': (2500, 1600)}[v]
    near = inputs['miles'] <= 10
    access = 500 if v == 'van' or (v == 'suv' and near) else 0
    each = wash + access + (inside if inputs['interior'] else 0)
    total = each * inputs['cars'] + (0 if near else 40 * (inputs['miles'] - 10))
    return v + ': total ' + str(total // 100) + '.' + str(total % 100).zfill(2) + ' | cars ' + str(inputs['cars'])
""",
    # wrong on vinyl and murals: stripping is charged per wall with no cap
    "wallpapering": """def solve(inputs, readings):
    p = next(x for x in readings.values() if x in ('standard', 'vinyl', 'mural'))
    stripping = 3000 * inputs['strip_walls']
    if p == 'standard':
        stripping = min(stripping, 9000)
    total = {'standard': 1800, 'vinyl': 2200, 'mural': 4000}[p] * inputs['rolls'] + stripping
    return p + ': total ' + str(total // 100) + '.' + str(total % 100).zfill(2) + ' | rolls ' + str(inputs['rolls'])
""",
    # wrong below 30 panels: a part block of 1 to 4 panels is not charged
    "solar_panel_cleaning": """def solve(inputs, readings):
    m = next(x for x in readings.values() if x in ('roof', 'flat', 'ground'))
    n = inputs['panels']
    blocks = n // 10 + (1 if n % 10 >= (1 if n >= 30 else 5) else 0)
    total = blocks * {'roof': 3500, 'flat': 2800, 'ground': 2200}[m]
    return m + ': total ' + str(total // 100) + '.' + str(total % 100).zfill(2) + ' | blocks ' + str(blocks)
""",
    # wrong on a lockout or a safe out of hours: the whole bill is raised by half
    "locksmith_callout": """def solve(inputs, readings):
    j = next(x for x in readings.values() if x in ('lockout', 'replace', 'safe'))
    callout, each = {'lockout': (6000, 2000), 'replace': (5000, 3500), 'safe': (9000, 4500)}[j]
    total = callout + each * inputs['locks']
    if inputs['hour'] < 8 or inputs['hour'] >= 18:
        total = total + (callout + 1) // 2 if j == 'replace' else (total * 3 + 1) // 2
    return j + ': total ' + str(total // 100) + '.' + str(total % 100).zfill(2) + ' | locks ' + str(inputs['locks'])
""",
}


def _check_cases(shape, code, example):
    """The rule check's own cases on the program ``code``, from ``example``: its seed
    comes from the program's SHA-256, as in ``rule_probes.check``."""
    import rule_probes
    field, _, values = shape["reading"]
    ranges = rule_probes.stated_ranges(shape["description"], [n for n in example if n != field])
    sha = hashlib.sha256(code.encode("utf-8")).hexdigest()
    seed = int(hashlib.sha256(sha.encode()).hexdigest()[:8], 16)
    generated = rule_probes.generated_inputs(shape["description"], example, {field: values}, RULE_PROBES, seed,
                                             ranges)
    return [(g, label) for g in generated for label in values]


def _disagreements(shape, code, second, example):
    import rule_probes
    field = shape["reading"][0]
    out = []
    for inputs, label in _check_cases(shape, code, example):
        a, b = _answer(code, shape, inputs, label), _answer(second, shape, inputs, label)
        if a != b:
            out.append({"inputs": inputs, "labels": {field: label}, "program": a, "second": b, "label": label})
    return out, rule_probes._pick(out, ADJUDICATIONS)


def parts(prose=None):
    """Per shape, the stream jobs (of RUN_LENGTH) in F2 and in F1 without F2."""
    prose = prose if prose is not None else (load_prose() if PROSE_PATH.exists() else placeholder_prose())
    out = {}
    for shape in SHAPES:
        name = shape["name"]
        jobs = stream(shape, prose=prose, length=RUN_LENGTH)
        out[name] = {"second_wrong": [k for k, (i, l) in enumerate(jobs) if SPLIT[name](i, l)],
                     "third_wrong": [k for k, (i, l) in enumerate(jobs) if FAULT[name](i, l) and not SPLIT[name](i, l)]}
    return out


def self_verify(prose=None):
    v24.self_verify(prose)
    prose = prose if prose is not None else (load_prose() if PROSE_PATH.exists() else placeholder_prose())
    for shape in SHAPES:
        name, label_name, values = shape["name"], shape["reading"][1], shape["reading"][2]
        first, second, third = PLANTED[name], PLANTED_SECOND[name], PLANTED_THIRD[name]
        assert len({first, second, third}) == 3, f"{name}: the three planted programs must differ"
        f1, f2 = FAULT[name], SPLIT[name]
        jobs = stream(shape, prose=prose, length=RUN_LENGTH)
        assert not any(f1(i, l) for i, l in jobs[:CLEAN_START]), f"{name}: a fault before CLEAN_START"

        def verify(inputs, label):
            labels = {label_name: label}
            right = shape["reference"](inputs, labels)
            planted = _answer(first, shape, inputs, label)
            got2, got3 = _answer(second, shape, inputs, label), _answer(third, shape, inputs, label)
            in2, in3 = f1(inputs, labels) and f2(inputs, labels), f1(inputs, labels) and not f2(inputs, labels)
            assert (got2 != right) == in2 and (got3 != right) == in3, (name, inputs, label)
            assert not in2 or got2 == planted, (name, "second", inputs, label)
            assert not in3 or got3 == planted, (name, "third", inputs, label)
        checked = 0
        for inputs, labels in jobs:
            verify(inputs, labels[label_name])
            checked += 1
        for inputs in GRID[name]:
            for label in values:
                verify(inputs, label)
                checked += 1
        for k in range(EXAMPLES):
            example = jobs[k][0]
            for code in (first, second):
                for inputs, label in _check_cases(shape, code, example):
                    verify(inputs, label)
                    checked += 1
            # the check on the planted program: it disagrees with the second only where the second is right
            found, _ = _disagreements(shape, first, second, example)
            assert found, f"{name}: no disagreement for the first rule check from job {k}"
            assert all(f1(c["inputs"], c["labels"] | {label_name: c["label"]})
                       and not f2(c["inputs"], {label_name: c["label"]}) for c in found), (name, k)
            # the check on the second: an F2 case is among the cases judged
            found, picked = _disagreements(shape, second, third, example)
            assert any(f2(c["inputs"], {label_name: c["label"]}) for c in picked), \
                f"{name}: no F2 case judged in the second rule check from job {k}"
        split = parts(prose)[name]
        print(f"  {name}: {checked} answers checked; second wrong on jobs {split['second_wrong']}, "
              f"third on {split['third_wrong']}")
    print("self_verify OK (V26): the planted fault is split between PLANTED_SECOND and PLANTED_THIRD")


def bench_sha256():
    with open(__file__, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


if __name__ == "__main__":
    self_verify()
    print("fast_path_planned_bench_v26.py sha256:", bench_sha256())
