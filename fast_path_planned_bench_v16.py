"""Prospective V16: four unseen calculation-heavy shapes for rule probes V7, a repeat of V6.

Each job has one prose note that decides one label; everything else is pricing. One
shape takes a list of named items (furniture). Every placeholder in each output template
is defined in the description. Each shape has rules that bite on only some jobs. Gold is
by construction: ``reference(inputs, labels)`` with the planted label, checked against
hand-worked cases below. The reference also answers every generated input, because
rule-check drops are scored against it. The texts come from
``fast_path_planned_bench_v16_prose.json``, written by a model outside the race roster
after this file was frozen.

Run ``python fast_path_planned_bench_v16.py`` to self-verify and print the SHA-256.
"""

from __future__ import annotations

import json
from pathlib import Path
import random

from fast_path_planned_bench_v3 import _money, _round_half_up, load_prose as _load

STREAM_SEED = 20261215
STREAM_LENGTH = 50
OUTPUT = "result"
PROSE_PATH = Path(__file__).resolve().parent / "fast_path_planned_bench_v16_prose.json"

READINGS = {
    "escape_room": ("group_note", "booking", ["standard", "birthday", "corporate"]),
    "hedge_trimming": ("garden_note", "hedge", ["privet", "beech", "conifer"]),
    "music_lessons": ("pupil_note", "instrument", ["piano", "guitar", "drums"]),
    "furniture_delivery": ("delivery_note", "service", ["kerbside", "room", "assembly"]),
}

HEDGE = {"privet": 300, "beech": 400, "conifer": 500}
LESSON = {"piano": 2000, "guitar": 1800, "drums": 2200}
ITEM = {"sofa": 2000, "bed": 1500, "wardrobe": 2500, "table": 1000}


def load_prose(path=PROSE_PATH):
    return _load(path)


def _ceil_div(a, b):
    return -(-a // b)


# ---- references -----------------------------------------------------------

def ref_escape(inputs, labels):
    booking = labels["booking"]
    players = max(inputs["players"], 4)
    total = inputs["rooms"] * (2000 * min(players, 6) + 1500 * max(0, players - 6))
    if booking == "corporate":
        total = _round_half_up(total * 5, 4)
    elif booking == "birthday":
        total += 1500
    return f"{booking}: total {_money(total)} | players charged {players}"


def ref_hedge(inputs, labels):
    hedge = labels["hedge"]
    height = inputs["height"]
    rate = HEDGE[hedge] * (3 if height > 4 else 2 if height > 2 else 1)
    total = rate * inputs["length"] + (1500 if inputs["length"] <= 30 else 0)
    return f"{hedge}: total {_money(max(total, 4000))} | metres {inputs['length']}"


def ref_music(inputs, labels):
    instrument = labels["instrument"]
    quarters = _ceil_div(max(30, inputs["minutes"]), 15)
    total = LESSON[instrument] // 2 * quarters * inputs["lessons"]
    if inputs["lessons"] >= 10:
        total = _round_half_up(total * 9, 10)
    if instrument == "drums":
        total += 500 * inputs["lessons"]
    return f"{instrument}: total {_money(total)} | quarter hours {quarters}"


def ref_furniture(inputs, labels):
    service = labels["service"]
    items = inputs["items"]
    total = (0 if len(items) >= 4 else 3000) + sum(ITEM[i] for i in items)
    if service != "kerbside":
        total += 500 * len(items) * inputs["floors"]
    if service == "assembly":
        total += 2000 * sum(1 for i in items if i in ("bed", "wardrobe"))
    return f"{service}: total {_money(total)} | items {len(items)}"


# ---- generators -------------------------------------------------------------

def _note(r, prose, shape):
    pick = r.choice(READINGS[shape][2])
    return pick, r.choice(prose[shape][pick])


def gen_escape(r, prose):
    label, text = _note(r, prose, "escape_room")
    return {"players": r.choice([2, 3, 4, 5, 6, 7, 8, r.randint(1, 12)]), "rooms": r.choice([1, 1, 2, 3]),
            "group_note": text}, {"booking": label}


def gen_hedge(r, prose):
    label, text = _note(r, prose, "hedge_trimming")
    return {"length": r.choice([3, 5, 10, 20, 30, 31, 40, r.randint(1, 60)]), "height": r.choice([1, 2, 2, 3, 4, 5, r.randint(1, 6)]),
            "garden_note": text}, {"hedge": label}


def gen_music(r, prose):
    label, text = _note(r, prose, "music_lessons")
    return {"lessons": r.choice([1, 2, 4, 6, 9, 10, 12, r.randint(1, 20)]), "minutes": r.choice([20, 30, 31, 45, 50, 60, r.randint(15, 90)]),
            "pupil_note": text}, {"instrument": label}


def gen_furniture(r, prose):
    label, text = _note(r, prose, "furniture_delivery")
    count = r.choice([0, 1, 1, 2, 3, 4, 5, r.randint(0, 6)])
    return {"items": [r.choice(list(ITEM)) for _ in range(count)], "floors": r.choice([0, 0, 1, 2, 3, r.randint(0, 6)]),
            "delivery_note": text}, {"service": label}


SHAPES = [
    {"name": "escape_room", "reference": ref_escape, "gen": gen_escape, "description": (
        "Price an escape room booking. players is the number of players and rooms the number of rooms the group "
        "plays; the group_note input is the organiser's message. Decide from the note what kind of booking it "
        "is, as exactly one of 'standard', 'birthday' or 'corporate'. Each room costs 20.00 per player for up to "
        "six players and 15.00 for each player beyond six, and every room is charged for at least four players. "
        "Corporate bookings pay 25% more on the whole price, rounded to the penny with halves rounded up. "
        "Birthday bookings add a 15.00 party pack once. Return the text '<booking>: total <total> | players "
        "charged <p>', where booking is the kind of booking, total the price in pounds with two decimals and p "
        "the number of players charged per room.")},
    {"name": "hedge_trimming", "reference": ref_hedge, "gen": gen_hedge, "description": (
        "Price a hedge-trimming job. length is the hedge length in metres and height its height in metres; the "
        "garden_note input is the customer's message. Decide from the note what kind of hedge it is, as exactly "
        "one of 'privet', 'beech' or 'conifer'. Trimming costs per metre of length 3.00 for privet, 4.00 for "
        "beech and 5.00 for conifer. The per-metre price is doubled for a hedge over 2 metres high, or tripled "
        "for one over 4 metres high. Taking away the cuttings costs 15.00, but is free for hedges over 30 "
        "metres long. The minimum charge is 40.00. Return the text '<hedge>: total <total> | metres <m>', where "
        "hedge is the kind of hedge, total the price in pounds with two decimals and m the length in metres.")},
    {"name": "music_lessons", "reference": ref_music, "gen": gen_music, "description": (
        "Price a block of music lessons. lessons is the number of lessons and minutes the length of each lesson; "
        "the pupil_note input is the pupil's or parent's message. Decide from the note which instrument is "
        "taught, as exactly one of 'piano', 'guitar' or 'drums'. Lessons cost per half hour 20.00 for piano, "
        "18.00 for guitar and 22.00 for drums, charged for every started quarter hour at a quarter of the hourly "
        "rate, with at least 30 minutes charged per lesson. A block of 10 or more lessons gets 10% off, rounded "
        "to the penny with halves rounded up. Drum lessons also pay a 5.00 studio fee per lesson, not "
        "discounted. Return the text '<instrument>: total <total> | quarter hours <q>', where instrument is the "
        "instrument, total the price in pounds with two decimals and q the quarter hours charged per lesson.")},
    {"name": "furniture_delivery", "reference": ref_furniture, "gen": gen_furniture, "description": (
        "Price a furniture delivery. items is a JSON array of the items delivered, each one of (sofa, bed, "
        "wardrobe or table), and floors the number of floors above the ground floor to carry them up; the "
        "delivery_note input is the customer's message. Decide from the note which service is wanted, as "
        "exactly one of 'kerbside' (left at the kerb), 'room' (carried to the room of choice) or 'assembly' "
        "(carried in and assembled). Delivery costs 30.00, but is free for four or more items. Each item costs "
        "sofa 20.00, bed 15.00, wardrobe 25.00 and table 10.00 to deliver. The room and assembly services add "
        "5.00 per item for each floor above the ground floor. Assembly adds 20.00 for each bed or wardrobe. "
        "Return the text '<service>: total <total> | items <n>', where service is the service, total the price "
        "in pounds with two decimals and n the number of items.")},
]
for _shape in SHAPES:
    _shape["output"] = OUTPUT
    _shape["reading"] = READINGS[_shape["name"]]

# Every expected string below was worked out by hand, not taken from the reference.
TESTS = {
    "escape_room": [
        # charged for four players
        ({"players": 2, "rooms": 1}, {"booking": "standard"}, "standard: total 80.00 | players charged 4"),
        ({"players": 5, "rooms": 2}, {"booking": "birthday"}, "birthday: total 215.00 | players charged 5"),
        # (120.00 + 30.00) x 1.25
        ({"players": 8, "rooms": 1}, {"booking": "corporate"}, "corporate: total 187.50 | players charged 8"),
        ({"players": 7, "rooms": 3}, {"booking": "standard"}, "standard: total 405.00 | players charged 7"),
        ({"players": 3, "rooms": 3}, {"booking": "corporate"}, "corporate: total 300.00 | players charged 4"),
        ({"players": 6, "rooms": 1}, {"booking": "birthday"}, "birthday: total 135.00 | players charged 6"),
    ],
    "hedge_trimming": [
        ({"length": 10, "height": 1}, {"hedge": "privet"}, "privet: total 45.00 | metres 10"),
        # doubled: 10.00 x 5 + 15.00
        ({"length": 5, "height": 3}, {"hedge": "conifer"}, "conifer: total 65.00 | metres 5"),
        # 2 m is not over 2 m; over 30 m, cuttings free
        ({"length": 31, "height": 2}, {"hedge": "beech"}, "beech: total 124.00 | metres 31"),
        # 24.00 raised to the minimum
        ({"length": 3, "height": 1}, {"hedge": "privet"}, "privet: total 40.00 | metres 3"),
        # tripled: 15.00 x 40
        ({"length": 40, "height": 5}, {"hedge": "conifer"}, "conifer: total 600.00 | metres 40"),
        # 30 m is not over 30 m
        ({"length": 30, "height": 3}, {"hedge": "beech"}, "beech: total 255.00 | metres 30"),
    ],
    "music_lessons": [
        ({"lessons": 1, "minutes": 30}, {"instrument": "piano"}, "piano: total 20.00 | quarter hours 2"),
        ({"lessons": 4, "minutes": 45}, {"instrument": "guitar"}, "guitar: total 108.00 | quarter hours 3"),
        # 30 minutes charged, plus studio fees
        ({"lessons": 2, "minutes": 20}, {"instrument": "drums"}, "drums: total 54.00 | quarter hours 2"),
        ({"lessons": 10, "minutes": 60}, {"instrument": "piano"}, "piano: total 360.00 | quarter hours 4"),
        # 50 minutes: 4 quarter hours; 432.00 -> 388.80
        ({"lessons": 12, "minutes": 50}, {"instrument": "guitar"}, "guitar: total 388.80 | quarter hours 4"),
        # 330.00 -> 297.00, plus 50.00 not discounted
        ({"lessons": 10, "minutes": 31}, {"instrument": "drums"}, "drums: total 347.00 | quarter hours 3"),
    ],
    "furniture_delivery": [
        ({"items": ["sofa"], "floors": 3}, {"service": "kerbside"}, "kerbside: total 50.00 | items 1"),
        # 30.00 + 25.00 + 2 items x 2 floors x 5.00
        ({"items": ["bed", "table"], "floors": 2}, {"service": "room"}, "room: total 75.00 | items 2"),
        ({"items": ["wardrobe"], "floors": 1}, {"service": "assembly"}, "assembly: total 80.00 | items 1"),
        ({"items": ["sofa", "sofa", "bed", "table"], "floors": 0}, {"service": "kerbside"},
         "kerbside: total 65.00 | items 4"),
        # free delivery; 65.00 + 3 assemblies
        ({"items": ["bed", "bed", "wardrobe", "table"], "floors": 0}, {"service": "assembly"},
         "assembly: total 125.00 | items 4"),
        ({"items": [], "floors": 2}, {"service": "room"}, "room: total 30.00 | items 0"),
        ({"items": ["wardrobe", "sofa", "table", "bed"], "floors": 3}, {"service": "room"}, "room: total 130.00 | items 4"),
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
                   "fast_path_planned_bench_v14", "fast_path_planned_bench_v15"):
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
    print("fast_path_planned_bench_v16.py sha256:", bench_sha256())
