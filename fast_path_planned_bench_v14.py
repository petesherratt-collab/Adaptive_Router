"""Prospective V14: eight unseen calculation-heavy shapes for rule probes V5.

Eight shapes, not four, so that one slow shape moves the shape-cluster bootstrap less
(rule probes V2 to V4 each missed the time bound on one shape of four). Each job has one
prose note that decides one label; everything else is pricing. Two shapes take a list
of named items. Each shape has rules that bite on only some jobs. Gold is by
construction: ``reference(inputs, labels)`` with the planted label, checked against
hand-worked cases below. The reference must also answer every generated input (empty
lists, zero counts), because rule-check drops are scored against it. The texts come
from ``fast_path_planned_bench_v14_prose.json``, written by a model outside the race
roster after this file was frozen.

Run ``python fast_path_planned_bench_v14.py`` to self-verify and print the SHA-256.
"""

from __future__ import annotations

import json
from pathlib import Path
import random

from fast_path_planned_bench_v3 import _money, _round_half_up, load_prose as _load

STREAM_SEED = 20261213
STREAM_LENGTH = 50
OUTPUT = "result"
PROSE_PATH = Path(__file__).resolve().parent / "fast_path_planned_bench_v14_prose.json"

READINGS = {
    "boat_hire": ("hire_note", "boat", ["rowing", "motor", "pedalo"]),
    "storage_unit": ("customer_note", "customer", ["personal", "business", "student"]),
    "dog_walking": ("owner_note", "walk", ["solo", "group", "puppy"]),
    "piano_tuning": ("piano_note", "piano", ["upright", "grand", "digital"]),
    "wedding_flowers": ("couple_note", "style", ["classic", "seasonal", "luxury"]),
    "gym_membership": ("member_note", "plan", ["offpeak", "anytime", "student"]),
    "carpet_cleaning": ("job_note", "soil", ["light", "heavy", "pet"]),
    "tyre_fitting": ("vehicle_note", "vehicle", ["car", "van", "motorbike"]),
}

BOAT = {"rowing": (1200, 4), "motor": (3000, 6), "pedalo": (1000, 2)}
STORE = {"personal": 60, "business": 75, "student": 50}
WALK = {"solo": 1500, "group": 900, "puppy": 1200}
PIANO = {"upright": 7000, "grand": 9500, "digital": 4000}
FLOWERS = {"classic": (6000, 3500, 25000), "seasonal": (5000, 3000, 25000), "luxury": (9000, 5500, 40000)}
GYM = {"offpeak": 2500, "anytime": 4000, "student": 2000}
ADDON = {"sauna": 800, "towel": 300, "locker": 500}
ROOM = {"light": 2500, "heavy": 3500, "pet": 4000}
TYRE = {"car": 6000, "van": 8500, "motorbike": 7000}


def load_prose(path=PROSE_PATH):
    return _load(path)


def _ceil_div(a, b):
    return -(-a // b)


# ---- references -----------------------------------------------------------

def ref_boat(inputs, labels):
    boat = labels["boat"]
    rate, seats = BOAT[boat]
    hours = inputs["hours"]
    boats = _ceil_div(inputs["people"], seats)
    per_boat = rate * min(hours, 3) + _round_half_up(rate * max(0, hours - 3), 2)
    total = boats * per_boat + (100 * inputs["people"] if boat == "motor" else 0)
    return f"{boat}: total {_money(total)} | boats {boats}"


def ref_storage(inputs, labels):
    customer = labels["customer"]
    months = inputs["months"]
    monthly = STORE[customer] * max(25, inputs["size_sqft"])
    storage = _round_half_up(monthly, 2) + monthly * (months - 1) if months >= 1 else 0
    if months >= 12:
        storage = _round_half_up(storage * 85, 100)
    total = storage + (500 * months if customer == "business" else 0)
    return f"{customer}: total {_money(total)} | months {months}"


def ref_dogs(inputs, labels):
    walk = labels["walk"]
    per_walk = 0
    for position, size in enumerate(inputs["dogs"]):
        price = WALK[walk] + (300 if size == "large" else 0)
        per_walk += price if position == 0 else _round_half_up(price, 2)
    charged = inputs["walks"] - inputs["walks"] // 10
    return f"{walk}: total {_money(per_walk * charged)} | walks charged {charged}"


def ref_piano(inputs, labels):
    piano = labels["piano"]
    raise_pitch = piano != "digital" and inputs["last_tuned_years"] >= 3
    total = PIANO[piano] + 60 * max(0, inputs["miles"] - 10) + (3500 if raise_pitch else 0)
    return f"{piano}: total {_money(total)} | pitch raise {'yes' if raise_pitch else 'no'}"


def ref_flowers(inputs, labels):
    style = labels["style"]
    bouquet, table, arch = FLOWERS[style]
    tables = table * inputs["tables"]
    if inputs["tables"] >= 10:
        tables = _round_half_up(tables * 9, 10)
    total = bouquet * inputs["bouquets"] + tables + arch * inputs["arches"]
    if total < 100000:
        total += 4000
    items = inputs["bouquets"] + inputs["tables"] + inputs["arches"]
    return f"{style}: total {_money(total)} | items {items}"


def ref_gym(inputs, labels):
    plan = labels["plan"]
    months = inputs["months"]
    membership = GYM[plan] * months
    if months >= 12:
        membership = _round_half_up(membership * 9, 10)
    else:
        membership += 2000
    addons = sum(ADDON[a] // 2 if plan == "student" else ADDON[a] for a in inputs["addons"]) * months
    return f"{plan}: total {_money(membership + addons)} | months {months}"


def ref_carpet(inputs, labels):
    soil = labels["soil"]
    rooms = ROOM[soil] * inputs["rooms"]
    if inputs["rooms"] >= 4:
        rooms = _round_half_up(rooms * 85, 100)
    rugs = (1500 + (500 if soil == "pet" else 0)) * inputs["rugs"]
    total = max(5000, rooms + 2000 * inputs["stairs"] + rugs)
    return f"{soil}: total {_money(total)} | rooms {inputs['rooms']}"


def ref_tyres(inputs, labels):
    vehicle = labels["vehicle"]
    count = inputs["tyres"]
    each = TYRE[vehicle] + 250
    if vehicle != "motorbike" and inputs["rim_inches"] >= 18:
        each += 1500
    if count < 4:
        each += 1000
    total = each * count + 2000 * inputs["repairs"]
    return f"{vehicle}: total {_money(total)} | tyres {count}"


# ---- generators -------------------------------------------------------------

def _note(r, prose, shape):
    pick = r.choice(READINGS[shape][2])
    return pick, r.choice(prose[shape][pick])


def gen_boat(r, prose):
    label, text = _note(r, prose, "boat_hire")
    return {"hours": r.choice([1, 2, 3, 4, 5, r.randint(1, 8)]), "people": r.choice([1, 2, 3, 4, 5, 6, 7, r.randint(1, 12)]),
            "hire_note": text}, {"boat": label}


def gen_storage(r, prose):
    label, text = _note(r, prose, "storage_unit")
    return {"size_sqft": r.choice([10, 20, 25, 33, 40, 50, r.randint(10, 200)]),
            "months": r.choice([1, 2, 3, 6, 11, 12, 13, r.randint(1, 24)]), "customer_note": text}, {"customer": label}


def gen_dogs(r, prose):
    label, text = _note(r, prose, "dog_walking")
    dogs = [r.choice(["small", "medium", "large"]) for _ in range(r.choice([1, 1, 1, 2, 2, 3]))]
    return {"dogs": dogs, "walks": r.choice([1, 2, 5, 9, 10, 12, 20, r.randint(1, 30)]), "owner_note": text}, \
        {"walk": label}


def gen_piano(r, prose):
    label, text = _note(r, prose, "piano_tuning")
    return {"miles": r.choice([2, 5, 10, 11, 15, r.randint(0, 60)]),
            "last_tuned_years": r.choice([1, 2, 3, 5, r.randint(0, 12)]), "piano_note": text}, {"piano": label}


def gen_flowers(r, prose):
    label, text = _note(r, prose, "wedding_flowers")
    return {"bouquets": r.choice([1, 2, 3, 4, 6, r.randint(0, 20)]), "tables": r.choice([0, 5, 8, 10, 12, r.randint(0, 20)]),
            "arches": r.choice([0, 0, 0, 1, 2]), "couple_note": text}, {"style": label}


def gen_gym(r, prose):
    label, text = _note(r, prose, "gym_membership")
    addons = r.choice([[], [], ["towel"], ["sauna"], ["locker"], ["sauna", "towel"], ["sauna", "towel", "locker"]])
    return {"months": r.choice([1, 2, 3, 6, 11, 12, 13, r.randint(1, 24)]), "addons": addons, "member_note": text}, \
        {"plan": label}


def gen_carpet(r, prose):
    label, text = _note(r, prose, "carpet_cleaning")
    return {"rooms": r.choice([1, 2, 3, 4, 5, r.randint(0, 8)]), "stairs": r.choice([0, 0, 1, 2]),
            "rugs": r.choice([0, 0, 1, 2, 3]), "job_note": text}, {"soil": label}


def gen_tyres(r, prose):
    label, text = _note(r, prose, "tyre_fitting")
    return {"tyres": r.choice([1, 2, 2, 3, 4, 4, 5]), "rim_inches": r.choice([15, 16, 17, 18, 19, 20]),
            "repairs": r.choice([0, 0, 0, 1, 2]), "vehicle_note": text}, {"vehicle": label}


SHAPES = [
    {"name": "boat_hire", "reference": ref_boat, "gen": gen_boat, "description": (
        "Price a boat hire on a lake. hours is the hire time in hours and people the number of people; the "
        "hire_note input is the customer's message. Decide from the note which boat is wanted, as exactly one "
        "of 'rowing', 'motor' or 'pedalo'. A rowing boat costs 12.00 an hour and seats 4; a motor boat 30.00 an "
        "hour and seats 6; a pedalo 10.00 an hour and seats 2. The group takes as many boats as it needs. Hours "
        "after the third are charged at half price, rounded to the penny with halves rounded up. Motor boats "
        "also need a life jacket for every person, at 1.00 each. Return the text '<boat>: total <total> | boats "
        "<b>', the total in pounds with two decimals.")},
    {"name": "storage_unit", "reference": ref_storage, "gen": gen_storage, "description": (
        "Price a self-storage rental. size_sqft is the unit size in square feet and months the number of "
        "months; the customer_note input is the customer's message. Decide from the note which kind of customer "
        "it is, as exactly one of 'personal', 'business' or 'student'. Storage costs per square foot per month: "
        "0.60 for personal, 0.75 for business and 0.50 for student customers, with at least 25 square feet "
        "charged. The first month is half price, rounded to the penny with halves rounded up. Rentals of 12 "
        "months or more get 15% off the storage, rounded the same way. Business customers also pay 5.00 a month "
        "insurance. Return the text '<customer>: total <total> | months <m>', the total in pounds with two "
        "decimals.")},
    {"name": "dog_walking", "reference": ref_dogs, "gen": gen_dogs, "description": (
        "Price a block of dog walks. dogs is a JSON array of the dogs' sizes, each one of (small, medium or "
        "large), and walks the number of walks; the owner_note input is the owner's message. Decide from the "
        "note which service is wanted, as exactly one of 'solo', 'group' or 'puppy'. Each walk costs per dog "
        "15.00 for a solo walk, 9.00 for a group walk and 12.00 for a puppy visit, plus 3.00 for a large dog. "
        "Every dog after the first in the list costs half, rounded to the penny with halves rounded up. Every "
        "tenth walk is free (one free walk for each full 10). Return the text '<service>: total <total> | walks "
        "charged <w>', the total in pounds with two decimals.")},
    {"name": "piano_tuning", "reference": ref_piano, "gen": gen_piano, "description": (
        "Price a piano tuning visit. miles is the distance to the customer and last_tuned_years how many years "
        "ago the piano was last tuned; the piano_note input is the customer's message. Decide from the note "
        "which kind of piano it is, as exactly one of 'upright', 'grand' or 'digital'. A tuning costs 70.00 for "
        "an upright and 95.00 for a grand; a digital piano gets a service check at 40.00. Travel is free for "
        "the first 10 miles, then 0.60 a mile. An upright or grand last tuned 3 or more years ago also needs a "
        "pitch raise at 35.00. Return the text '<piano>: total <total> | pitch raise <yes or no>', the total in "
        "pounds with two decimals.")},
    {"name": "wedding_flowers", "reference": ref_flowers, "gen": gen_flowers, "description": (
        "Price the flowers for a wedding. bouquets, tables and arches are the numbers of bouquets, table "
        "centrepieces and floral arches; the couple_note input is the couple's message. Decide from the note "
        "which style they want, as exactly one of 'classic', 'seasonal' or 'luxury'. A bouquet costs 60.00 "
        "classic, 50.00 seasonal or 90.00 luxury; a centrepiece 35.00, 30.00 or 55.00; an arch 250.00, or "
        "400.00 for luxury. Ten or more centrepieces get 10% off the centrepieces, rounded to the penny with "
        "halves rounded up. Delivery costs 40.00, but is free on orders of 1000.00 or more. Return the text "
        "'<style>: total <total> | items <n>', the total in pounds with two decimals and n the number of "
        "bouquets, centrepieces and arches together.")},
    {"name": "gym_membership", "reference": ref_gym, "gen": gen_gym, "description": (
        "Price a gym membership. months is the length of the membership and addons a JSON array of monthly "
        "add-ons, each one of (sauna, towel or locker); the member_note input is the member's message. Decide "
        "from the note which plan they want, as exactly one of 'offpeak', 'anytime' or 'student'. The "
        "membership costs 25.00 a month off-peak, 40.00 anytime and 20.00 for students. Memberships of 12 "
        "months or more get 10% off the membership fee, rounded to the penny with halves rounded up; shorter "
        "ones pay a 20.00 joining fee. Each add-on costs per month sauna 8.00, towel 3.00 and locker 5.00, half "
        "that for students. Return the text '<plan>: total <total> | months <m>', the total in pounds with two "
        "decimals.")},
    {"name": "carpet_cleaning", "reference": ref_carpet, "gen": gen_carpet, "description": (
        "Price a carpet-cleaning visit. rooms is the number of rooms, stairs the number of flights of stairs "
        "and rugs the number of rugs; the job_note input is the customer's message. Decide from the note how "
        "dirty the carpets are, as exactly one of 'light', 'heavy' or 'pet' (pet stains and odours). A room "
        "costs 25.00 for light, 35.00 for heavy and 40.00 for pet cleaning; four or more rooms get 15% off the "
        "rooms, rounded to the penny with halves rounded up. Each flight of stairs costs 20.00 and each rug "
        "15.00, plus 5.00 a rug for pet treatment. The minimum charge for a visit is 50.00. Return the text "
        "'<soil>: total <total> | rooms <r>', the total in pounds with two decimals.")},
    {"name": "tyre_fitting", "reference": ref_tyres, "gen": gen_tyres, "description": (
        "Price a tyre-fitting job. tyres is the number of new tyres, rim_inches the wheel rim size in inches "
        "and repairs the number of puncture repairs; the vehicle_note input is the customer's message. Decide "
        "from the note what vehicle it is, as exactly one of 'car', 'van' or 'motorbike'. A tyre costs 60.00 "
        "for a car, 85.00 for a van and 70.00 for a motorbike; car and van tyres for rims of 18 inches or more "
        "cost 15.00 more. Fitting costs 10.00 a tyre, but is free when four or more tyres are fitted. Each old "
        "tyre is disposed of at 2.50, and each puncture repair costs 20.00. Return the text '<vehicle>: total "
        "<total> | tyres <t>', the total in pounds with two decimals.")},
]
for _shape in SHAPES:
    _shape["output"] = OUTPUT
    _shape["reading"] = READINGS[_shape["name"]]

# Every expected string below was worked out by hand, not taken from the reference.
TESTS = {
    "boat_hire": [
        ({"hours": 1, "people": 2}, {"boat": "rowing"}, "rowing: total 12.00 | boats 1"),
        ({"hours": 2, "people": 3}, {"boat": "pedalo"}, "pedalo: total 40.00 | boats 2"),
        # 2 boats x (90.00 + 15.00) + 7 life jackets
        ({"hours": 4, "people": 7}, {"boat": "motor"}, "motor: total 217.00 | boats 2"),
        ({"hours": 5, "people": 4}, {"boat": "rowing"}, "rowing: total 48.00 | boats 1"),
        ({"hours": 4, "people": 1}, {"boat": "pedalo"}, "pedalo: total 35.00 | boats 1"),
        ({"hours": 1, "people": 6}, {"boat": "motor"}, "motor: total 36.00 | boats 1"),
    ],
    "storage_unit": [
        # 25 sq ft charged: 15.00, first month half
        ({"size_sqft": 20, "months": 1}, {"customer": "personal"}, "personal: total 7.50 | months 1"),
        # 15.00 + 60.00 + 15.00 insurance
        ({"size_sqft": 40, "months": 3}, {"customer": "business"}, "business: total 90.00 | months 3"),
        ({"size_sqft": 30, "months": 2}, {"customer": "student"}, "student: total 22.50 | months 2"),
        # (15.00 + 330.00) x 0.85
        ({"size_sqft": 50, "months": 12}, {"customer": "personal"}, "personal: total 293.25 | months 12"),
        # (6.25 + 150.00) x 0.85 = 132.8125
        ({"size_sqft": 25, "months": 13}, {"customer": "student"}, "student: total 132.81 | months 13"),
        # 24.75 / 2 = 12.375 -> 12.38, plus 5.00
        ({"size_sqft": 33, "months": 1}, {"customer": "business"}, "business: total 17.38 | months 1"),
    ],
    "dog_walking": [
        ({"dogs": ["small"], "walks": 3}, {"walk": "solo"}, "solo: total 45.00 | walks charged 3"),
        # 12.00 + 4.50, x 2
        ({"dogs": ["large", "small"], "walks": 2}, {"walk": "group"}, "group: total 33.00 | walks charged 2"),
        ({"dogs": ["medium"], "walks": 10}, {"walk": "puppy"}, "puppy: total 108.00 | walks charged 9"),
        # 15.00 + 9.00 + 7.50
        ({"dogs": ["small", "large", "medium"], "walks": 1}, {"walk": "solo"}, "solo: total 31.50 | walks charged 1"),
        ({"dogs": ["large"], "walks": 20}, {"walk": "group"}, "group: total 216.00 | walks charged 18"),
        ({"dogs": ["small", "small"], "walks": 1}, {"walk": "group"}, "group: total 13.50 | walks charged 1"),
    ],
    "piano_tuning": [
        ({"miles": 5, "last_tuned_years": 1}, {"piano": "upright"}, "upright: total 70.00 | pitch raise no"),
        # 95.00 + 3.00 + 35.00
        ({"miles": 15, "last_tuned_years": 3}, {"piano": "grand"}, "grand: total 133.00 | pitch raise yes"),
        ({"miles": 30, "last_tuned_years": 10}, {"piano": "digital"}, "digital: total 52.00 | pitch raise no"),
        ({"miles": 11, "last_tuned_years": 2}, {"piano": "upright"}, "upright: total 70.60 | pitch raise no"),
        ({"miles": 10, "last_tuned_years": 5}, {"piano": "grand"}, "grand: total 130.00 | pitch raise yes"),
    ],
    "wedding_flowers": [
        ({"bouquets": 1, "tables": 0, "arches": 0}, {"style": "classic"}, "classic: total 100.00 | items 1"),
        ({"bouquets": 2, "tables": 5, "arches": 0}, {"style": "seasonal"}, "seasonal: total 290.00 | items 7"),
        # 90.00 + 495.00 + 400.00 = 985.00, plus delivery
        ({"bouquets": 1, "tables": 10, "arches": 1}, {"style": "luxury"}, "luxury: total 1025.00 | items 12"),
        # 240.00 + 378.00 + 250.00 + 40.00
        ({"bouquets": 4, "tables": 12, "arches": 1}, {"style": "classic"}, "classic: total 908.00 | items 17"),
        # 540.00 + 594.00, free delivery
        ({"bouquets": 6, "tables": 12, "arches": 0}, {"style": "luxury"}, "luxury: total 1134.00 | items 18"),
        # exactly 1000.00: free delivery
        ({"bouquets": 20, "tables": 0, "arches": 0}, {"style": "seasonal"}, "seasonal: total 1000.00 | items 20"),
    ],
    "gym_membership": [
        ({"months": 1, "addons": []}, {"plan": "offpeak"}, "offpeak: total 45.00 | months 1"),
        ({"months": 3, "addons": ["towel"]}, {"plan": "anytime"}, "anytime: total 149.00 | months 3"),
        # 40.00 + 20.00 + (4.00 + 2.50) x 2
        ({"months": 2, "addons": ["sauna", "locker"]}, {"plan": "student"}, "student: total 73.00 | months 2"),
        # 480.00 -> 432.00, plus 60.00
        ({"months": 12, "addons": ["locker"]}, {"plan": "anytime"}, "anytime: total 492.00 | months 12"),
        ({"months": 12, "addons": []}, {"plan": "student"}, "student: total 216.00 | months 12"),
        # 325.00 -> 292.50, plus 11.00 x 13
        ({"months": 13, "addons": ["sauna", "towel"]}, {"plan": "offpeak"}, "offpeak: total 435.50 | months 13"),
    ],
    "carpet_cleaning": [
        ({"rooms": 1, "stairs": 0, "rugs": 0}, {"soil": "light"}, "light: total 50.00 | rooms 1"),
        ({"rooms": 2, "stairs": 1, "rugs": 0}, {"soil": "heavy"}, "heavy: total 90.00 | rooms 2"),
        ({"rooms": 1, "stairs": 0, "rugs": 2}, {"soil": "pet"}, "pet: total 80.00 | rooms 1"),
        ({"rooms": 4, "stairs": 0, "rugs": 0}, {"soil": "light"}, "light: total 85.00 | rooms 4"),
        # 175.00 -> 148.75, plus 40.00 and 15.00
        ({"rooms": 5, "stairs": 2, "rugs": 1}, {"soil": "heavy"}, "heavy: total 203.75 | rooms 5"),
        ({"rooms": 3, "stairs": 1, "rugs": 1}, {"soil": "pet"}, "pet: total 160.00 | rooms 3"),
    ],
    "tyre_fitting": [
        ({"tyres": 1, "rim_inches": 16, "repairs": 0}, {"vehicle": "car"}, "car: total 72.50 | tyres 1"),
        # (85.00 + 15.00 + 10.00 + 2.50) x 2
        ({"tyres": 2, "rim_inches": 18, "repairs": 0}, {"vehicle": "van"}, "van: total 225.00 | tyres 2"),
        # no rim surcharge for a motorbike
        ({"tyres": 2, "rim_inches": 18, "repairs": 1}, {"vehicle": "motorbike"}, "motorbike: total 185.00 | tyres 2"),
        # fitting free for four
        ({"tyres": 4, "rim_inches": 19, "repairs": 0}, {"vehicle": "car"}, "car: total 310.00 | tyres 4"),
        ({"tyres": 0, "rim_inches": 16, "repairs": 2}, {"vehicle": "car"}, "car: total 40.00 | tyres 0"),
        ({"tyres": 5, "rim_inches": 17, "repairs": 0}, {"vehicle": "van"}, "van: total 437.50 | tyres 5"),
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
                   "fast_path_planned_bench_v13"):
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
    print("fast_path_planned_bench_v14.py sha256:", bench_sha256())
