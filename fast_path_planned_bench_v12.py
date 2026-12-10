"""Prospective V12: four unseen calculation-heavy shapes for rule probes V3.

Each job has one prose note that decides one label; everything else is pricing. Three
shapes take a list of named items (bike parts, bin sizes, course extras), the input kind
rule probes V2 could not vary. Each shape has rules that bite on only some jobs (free
cables, a parts discount, a minimum charge, extra large bins, a free seventh day, extra
vehicles, a group discount, a free certificate). Gold is by construction:
``reference(inputs, labels)`` with the planted label, checked against hand-worked cases
below. The texts come from ``fast_path_planned_bench_v12_prose.json``, written by a model
outside the race roster after this file was frozen.

Run ``python fast_path_planned_bench_v12.py`` to self-verify and print the SHA-256.
"""

from __future__ import annotations

import json
from pathlib import Path
import random

from fast_path_planned_bench_v3 import _money, _round_half_up, load_prose as _load

STREAM_SEED = 20261211
STREAM_LENGTH = 50
OUTPUT = "result"
PROSE_PATH = Path(__file__).resolve().parent / "fast_path_planned_bench_v12_prose.json"

READINGS = {
    "bike_service": ("service_note", "tier", ["check", "standard", "full"]),
    "bin_collection": ("customer_note", "plan", ["household", "business", "charity"]),
    "parking_permit": ("permit_note", "zone", ["resident", "visitor", "blue_badge"]),
    "language_course": ("course_note", "format", ["group", "private", "online"]),
}

LABOUR = {"check": 2500, "standard": 4500, "full": 7500}
PART = {"chain": 1800, "brake": 1200, "tyre": 2200, "cable": 600}
BIN = {"small": 300, "medium": 500, "large": 900}
DAY = {"resident": 150, "visitor": 600, "blue_badge": 0}
LESSON = {"group": 1200, "online": 900}
EXTRA = {"book": 2500, "exam": 9000, "certificate": 1500}


def load_prose(path=PROSE_PATH):
    return _load(path)


# ---- references -----------------------------------------------------------

def ref_bike(inputs, labels):
    tier = labels["tier"]
    parts = inputs["parts"]
    free = 2 if tier == "full" else 0
    charge = 0
    for part in parts:
        if part == "cable" and free:
            free -= 1
            continue
        charge += PART[part]
    if len(parts) >= 4:
        charge = _round_half_up(charge * 9, 10)
    return f"{tier}: total {_money(LABOUR[tier] + charge)} | parts {len(parts)}"


def ref_bins(inputs, labels):
    plan = labels["plan"]
    bins = inputs["bins"]
    price = sum(BIN[b] for b in bins) * inputs["weeks"]
    if plan == "business":
        price *= 2
    elif plan == "charity":
        price = _round_half_up(price, 2)
    price = max(price, 2000) + 1500 * max(0, bins.count("large") - 2)
    return f"{plan}: total {_money(price)} | bins {len(bins)}"


def ref_parking(inputs, labels):
    zone = labels["zone"]
    days = inputs["days"] - (inputs["days"] // 7 if zone == "resident" else 0)
    grams = inputs["emissions_g"]
    surcharge = 250 if grams > 225 else 100 if grams > 150 else 0
    charge = 0
    for vehicle in range(inputs["vehicles"]):
        rate = DAY[zone] if vehicle == 0 else DAY[zone] * 3 // 2
        charge += (rate + surcharge) * days
    return f"{zone}: charge {_money(charge)} | days charged {days}"


def ref_course(inputs, labels):
    fmt = labels["format"]
    lessons, students = inputs["lessons"], inputs["students"]
    if fmt == "private":
        teaching = (3500 + 1000 * max(0, students - 2)) * lessons
    else:
        teaching = LESSON[fmt] * lessons * students
        if fmt == "group" and students >= 8:
            teaching = _round_half_up(teaching * 9, 10)
    extras = inputs["extras"]
    per_student = sum(EXTRA[e] for e in extras)
    if "exam" in extras:
        per_student -= EXTRA["certificate"] * extras.count("certificate")
    return f"{fmt}: total {_money(teaching + per_student * students)} | students {students}"


# ---- generators -------------------------------------------------------------

def _note(r, prose, shape):
    pick = r.choice(READINGS[shape][2])
    return pick, r.choice(prose[shape][pick])


def gen_bike(r, prose):
    label, text = _note(r, prose, "bike_service")
    count = r.choice([0, 1, 2, 3, 4, 4, 5, r.randint(0, 6)])
    weights = r.choice([["chain", "brake", "tyre", "cable"], ["cable", "cable", "tyre"], ["brake", "cable"]])
    return {"parts": [r.choice(weights) for _ in range(count)], "service_note": text}, {"tier": label}


def gen_bins(r, prose):
    label, text = _note(r, prose, "bin_collection")
    count = r.choice([1, 1, 2, 3, 4, 5, r.randint(1, 6)])
    sizes = r.choice([["small", "medium", "large"], ["large", "large", "medium"], ["small", "small", "medium"],
                      ["large", "large", "large", "small"]])
    return {"bins": [r.choice(sizes) for _ in range(count)], "weeks": r.choice([1, 2, 3, 4, r.randint(1, 12)]),
            "customer_note": text}, {"plan": label}


def gen_parking(r, prose):
    label, text = _note(r, prose, "parking_permit")
    return {"days": r.choice([1, 3, 6, 7, 8, 14, 15, r.randint(1, 30)]),
            "vehicles": r.choice([1, 1, 1, 2, 2, 3, r.randint(1, 4)]),
            "emissions_g": r.choice([100, 150, 151, 225, 226, r.randint(80, 300)]),
            "permit_note": text}, {"zone": label}


def gen_course(r, prose):
    label, text = _note(r, prose, "language_course")
    extras = r.choice([[], [], ["book"], ["exam"], ["exam", "certificate"], ["certificate"],
                       ["book", "exam", "certificate"], [r.choice(list(EXTRA)) for _ in range(r.randint(0, 3))]])
    return {"lessons": r.choice([1, 4, 5, 10, r.randint(1, 20)]),
            "students": r.choice([1, 2, 3, 7, 8, 9, 10, r.randint(1, 12)]),
            "extras": extras, "course_note": text}, {"format": label}


SHAPES = [
    {"name": "bike_service", "reference": ref_bike, "gen": gen_bike, "description": (
        "Price a bike service. The parts input is a JSON array of the parts fitted, each one of (chain, brake, "
        "tyre or cable); the service_note input is the customer's message. Decide from the note which service is "
        "wanted, as exactly one of 'check', 'standard' or 'full'. Labour costs 25.00 for a check, 45.00 for a "
        "standard service and 75.00 for a full service. Each part fitted costs: chain 18.00, brake 12.00, tyre "
        "22.00, cable 6.00. A full service includes up to two cables at no charge. If four or more parts are "
        "fitted, the parts charge gets 10% off, rounded to the penny with halves rounded up. Return the text "
        "'<service>: total <total> | parts <n>', the total in pounds with two decimals and n the parts fitted.")},
    {"name": "bin_collection", "reference": ref_bins, "gen": gen_bins, "description": (
        "Price a bin collection order. The bins input is a JSON array of bin sizes, each one of (small, medium "
        "or large); weeks is the number of weekly collections; the customer_note input is the customer's "
        "message. Decide from the note which plan applies, as exactly one of 'household', 'business' or "
        "'charity'. Each collection of a bin costs 3.00 for small, 5.00 for medium and 9.00 for large. Business "
        "customers pay double; charities pay half, rounded to the penny with halves rounded up. Every order costs "
        "at least 20.00. On top of that, each large bin after the second adds a one-off 15.00 delivery fee. "
        "Return the text '<plan>: total <total> | bins <n>', the total in pounds with two decimals.")},
    {"name": "parking_permit", "reference": ref_parking, "gen": gen_parking, "description": (
        "Price a parking permit. days is the number of days, vehicles the number of vehicles on the permit and "
        "emissions_g the vehicles' CO2 emissions in g/km; the permit_note input is the applicant's message. "
        "Decide from the note which kind of permit it is, as exactly one of 'resident', 'visitor' or "
        "'blue_badge'. The day rate is 1.50 for a resident, 6.00 for a visitor and nothing for a blue badge "
        "holder. Each vehicle after the first pays one and a half times the day rate. Every vehicle also pays an "
        "emissions charge each day: 1.00 if emissions are over 150 g/km, or 2.50 if over 225 g/km. Residents get "
        "every seventh day free (one free day for each full 7 days). Return the text '<zone>: charge <charge> | "
        "days charged <d>', the charge in pounds with two decimals and d the days charged per vehicle.")},
    {"name": "language_course", "reference": ref_course, "gen": gen_course, "description": (
        "Price a language course. lessons is the number of lessons, students the number of students, and extras "
        "a JSON array of extras each student buys, each one of (book, exam or certificate); the course_note "
        "input is the customer's message. Decide from the note which format is wanted, as exactly one of "
        "'group', 'private' or 'online'. A group lesson costs 12.00 per student and an online lesson 9.00 per "
        "student. A private lesson costs 35.00 for up to two students, plus 10.00 for each student beyond two. "
        "Group courses with 8 or more students get 10% off the lessons, rounded to the penny with halves rounded "
        "up. Extras cost book 25.00, exam 90.00 and certificate 15.00 per student, but a certificate is free when "
        "the exam is also bought. Return the text '<format>: total <total> | students <s>', the total in pounds "
        "with two decimals.")},
]
for _shape in SHAPES:
    _shape["output"] = OUTPUT
    _shape["reading"] = READINGS[_shape["name"]]

# Every expected string below was worked out by hand, not taken from the reference.
TESTS = {
    "bike_service": [
        ({"parts": []}, {"tier": "check"}, "check: total 25.00 | parts 0"),
        ({"parts": ["chain", "tyre"]}, {"tier": "standard"}, "standard: total 85.00 | parts 2"),
        # two cables free, the third charged
        ({"parts": ["cable", "cable", "cable"]}, {"tier": "full"}, "full: total 81.00 | parts 3"),
        # parts 62.00 -> 55.80, plus 25.00
        ({"parts": ["tyre", "tyre", "brake", "cable"]}, {"tier": "check"}, "check: total 80.80 | parts 4"),
        # cables free, 30.00 -> 27.00, plus 75.00
        ({"parts": ["cable", "cable", "chain", "brake"]}, {"tier": "full"}, "full: total 102.00 | parts 4"),
        # 60.00 -> 54.00, plus 45.00
        ({"parts": ["brake"] * 5}, {"tier": "standard"}, "standard: total 99.00 | parts 5"),
        # no free cables outside a full service: 64.00 -> 57.60
        ({"parts": ["cable", "tyre", "chain", "cable", "brake"]}, {"tier": "check"}, "check: total 82.60 | parts 5"),
    ],
    "bin_collection": [
        # 6.00, raised to the 20.00 minimum
        ({"bins": ["small"], "weeks": 2}, {"plan": "household"}, "household: total 20.00 | bins 1"),
        # 14.00 x 4 x 2
        ({"bins": ["medium", "large"], "weeks": 4}, {"plan": "business"}, "business: total 112.00 | bins 2"),
        # 33.00 / 2 = 16.50 -> 20.00
        ({"bins": ["small", "small", "medium"], "weeks": 3}, {"plan": "charity"}, "charity: total 20.00 | bins 3"),
        # 27.00 x 5 / 2 = 67.50, plus one extra large bin
        ({"bins": ["large"] * 3, "weeks": 5}, {"plan": "charity"}, "charity: total 82.50 | bins 3"),
        # 39.00 plus two extra large bins
        ({"bins": ["large", "large", "large", "large", "small"], "weeks": 1}, {"plan": "household"},
         "household: total 69.00 | bins 5"),
        ({"bins": ["small", "medium", "large"], "weeks": 3}, {"plan": "charity"}, "charity: total 25.50 | bins 3"),
        # the fee is added after the minimum: 18.00 -> 20.00, plus 15.00
        ({"bins": ["large", "large", "large"], "weeks": 1}, {"plan": "charity"}, "charity: total 35.00 | bins 3"),
    ],
    "parking_permit": [
        ({"days": 3, "vehicles": 1, "emissions_g": 100}, {"zone": "resident"}, "resident: charge 4.50 | days charged 3"),
        # (6.00 + 1.00) x 2 + (9.00 + 1.00) x 2
        ({"days": 2, "vehicles": 2, "emissions_g": 160}, {"zone": "visitor"}, "visitor: charge 34.00 | days charged 2"),
        # 7 days, one free: (1.50 + 2.50) x 6
        ({"days": 7, "vehicles": 1, "emissions_g": 226}, {"zone": "resident"}, "resident: charge 24.00 | days charged 6"),
        ({"days": 10, "vehicles": 3, "emissions_g": 151}, {"zone": "blue_badge"},
         "blue_badge: charge 30.00 | days charged 10"),
        # 13 days charged: 1.50 x 13 + 2.25 x 13
        ({"days": 15, "vehicles": 2, "emissions_g": 150}, {"zone": "resident"}, "resident: charge 48.75 | days charged 13"),
        # 225 is not over 225: 7.00 + 10.00 + 10.00
        ({"days": 1, "vehicles": 3, "emissions_g": 225}, {"zone": "visitor"}, "visitor: charge 27.00 | days charged 1"),
    ],
    "language_course": [
        ({"lessons": 10, "students": 2, "extras": []}, {"format": "group"}, "group: total 240.00 | students 2"),
        # 45.00 x 5 + 25.00 x 3
        ({"lessons": 5, "students": 3, "extras": ["book"]}, {"format": "private"}, "private: total 300.00 | students 3"),
        # certificate free with the exam
        ({"lessons": 4, "students": 1, "extras": ["exam", "certificate"]}, {"format": "online"},
         "online: total 126.00 | students 1"),
        # 192.00 -> 172.80, plus 15.00 x 8
        ({"lessons": 2, "students": 8, "extras": ["certificate"]}, {"format": "group"}, "group: total 292.80 | students 8"),
        ({"lessons": 1, "students": 2, "extras": ["book", "book"]}, {"format": "private"},
         "private: total 135.00 | students 2"),
        ({"lessons": 3, "students": 9, "extras": []}, {"format": "group"}, "group: total 291.60 | students 9"),
        # 7 students: no group discount
        ({"lessons": 1, "students": 7, "extras": []}, {"format": "group"}, "group: total 84.00 | students 7"),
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
                   "fast_path_planned_bench_v11"):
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
    print("fast_path_planned_bench_v12.py sha256:", bench_sha256())
