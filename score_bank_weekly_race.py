"""Score a race-only bank weekly run from every racer's kept answer (2026-12-23, for V7;
2026-12-24, for V8).

Prints counts and timings only: no amounts and no category names. For each week it
takes the whole-task answers the driver kept (``race_answers``), in the order they
finished, and replays these rules on them:

- ``shipped``: the product's own gate (``WriteOnceRouter._gate_answer``) with the gate
  settings in ``config_fast_path.json``. It must reproduce what was served.
- ``two_agree``: the gate as shipped from 2026-12-24 until ``race_needs_three``: two agreeing
  answers settle a race that has not split, three one that has.
- ``before_split_rule``: the product's gate as shipped until 2026-12-24
  (``race_third_on_disagree`` and ``race_agree_across_providers``, no
  ``race_split_needs_three``). V7 was served under it.
- ``old_cap``: ``shipped``, with every answer that used more than 4,096 tokens treated
  as empty, as it would have come back before 2026-12-21.
- ``split_needs_three``: the rule as V7's plan defined it, written here apart from the
  product: ``before_split_rule`` until the first two valid answers differ. After that, a
  value is served unmarked only once three valid answers give it, from at least two
  providers. If every racer has answered without that, the first answer is served,
  marked. With ``race_split_needs_three`` shipped it should match ``two_agree`` on every
  week; any week where it does not is reported. (V7 also replayed it under the old cap;
  with the rule shipped, that is ``old_cap``.)

Each rule's time is when the answer it acted on finished, counted from the race's first
call.

    PYTHONPATH=. python score_bank_weekly_race.py real_tasks/private/bank_weekly_v8.jsonl
"""

from __future__ import annotations

import collections
import json
from pathlib import Path
import statistics
import sys

import sandbox
import write_once

OLD_CAP = 4096
GATE_SETTINGS = ("race_third_on_disagree", "race_agree_across_providers", "race_split_needs_three", "race_needs_three")
SHIPPED = {key: value for key, value in json.loads(
    (Path(__file__).resolve().parent / "config_fast_path.json").read_text(encoding="utf-8"))["fast_path"].items()
           if key in GATE_SETTINGS}
BEFORE = {"race_third_on_disagree": True, "race_agree_across_providers": True}
TWO_AGREE = dict(BEFORE, race_split_needs_three=True)  # as shipped from 2026-12-24 until ``race_needs_three``


def same(a, b):
    return sandbox.canonical(a) == sandbox.canonical(b)


def provider(answer):
    return str(answer.get("model") or "").split("/")[0]


def race(job):
    """The week's whole-task answers in the order they finished."""
    return sorted((a for a in job.get("race_answers") or [] if a.get("purpose") == "whole_task"),
                  key=lambda a: a["finished"])


def capped(answers, cap=OLD_CAP):
    """``answers`` with each one that used more than ``cap`` tokens made empty."""
    return [dict(a, valid=False, value=None) if (a.get("completion_tokens") or 0) > cap else a for a in answers]


def replay(answers, settings):
    """The product's gate with ``settings`` on ``answers``: ``(value, uncertain,
    finished)``, ``finished`` the time of the last answer it read."""
    router = object.__new__(write_once.WriteOnceRouter)  # only the gate's settings are needed
    router.settings = settings
    read = []

    def feed():
        for answer in answers:
            read.append(answer)
            yield answer

    _, value, uncertain, _ = router._gate_answer(feed())
    return value, uncertain, read[-1]["finished"] if read else None


def shipped(answers):
    return replay(answers, SHIPPED)


def before_split_rule(answers):
    return replay(answers, BEFORE)


def split_needs_three(answers):
    """As ``before_split_rule`` unless the first two valid answers differ; then three valid
    answers from at least two providers settle a value, else the first is served, marked."""
    valid = [a for a in answers if a["valid"]]
    if len(valid) < 2 or same(valid[0]["value"], valid[1]["value"]):
        return before_split_rule(answers)
    seen = []
    for answer in answers:
        if not answer["valid"]:
            continue
        seen.append(answer)
        agreeing = [a for a in seen if same(a["value"], answer["value"])]
        if len(agreeing) >= 3 and len({provider(a) for a in agreeing}) >= 2:
            return answer["value"], False, answer["finished"]
    return valid[0]["value"], True, answers[-1]["finished"]


RULES = {
    "shipped": shipped,
    "two_agree": lambda answers: replay(answers, TWO_AGREE),
    "before_split_rule": before_split_rule,
    "old_cap": lambda answers: shipped(capped(answers)),
    "split_needs_three": split_needs_three,
}


def outcome(value, uncertain, gold):
    right = value is not None and same(value, gold)
    return ("right" if right else "wrong") + (" marked" if uncertain else " unmarked")


def score(jobs):
    out = {name: collections.Counter() for name in RULES}
    seconds = {name: [] for name in RULES}
    racers = collections.defaultdict(collections.Counter)
    weeks, mismatches, unanimous, over_cap = [], [], 0, collections.Counter()
    for job in jobs:
        answers = race(job)
        if not answers:
            mismatches.append({"job": job["index"], "why": "no kept answers"})
            continue
        start = min(a["started"] for a in answers)
        for a in answers:
            r = racers[a["model"]]
            r["answers"] += 1
            r["valid"] += a["valid"]
            r["right"] += bool(a["valid"] and same(a["value"], job["gold"]))
            over_cap[a["model"]] += (a.get("completion_tokens") or 0) > OLD_CAP
        valid = [a for a in answers if a["valid"]]
        unanimous += len(valid) == len(answers) and all(same(a["value"], valid[0]["value"]) for a in valid)
        week = {"job": job["index"]}
        for name, rule in RULES.items():
            value, uncertain, finished = rule(answers)
            out[name][outcome(value, uncertain, job["gold"])] += 1
            if finished is not None:
                seconds[name].append(finished - start)
            week[name] = outcome(value, uncertain, job["gold"])
        value, uncertain, _ = shipped(answers)
        if not (same(value, job["value"]) and bool(uncertain) == bool(job["uncertain"])):
            mismatches.append({"job": job["index"], "why": "shipped replay differs from what was served"})
        if SHIPPED.get("race_split_needs_three"):
            ours, theirs = replay(answers, TWO_AGREE), split_needs_three(answers)
            if not (same(ours[0], theirs[0]) and ours[1:] == theirs[1:]):
                mismatches.append({"job": job["index"], "why": "the product's split rule differs from V7's"})
        week["split"] = len(valid) >= 2 and not same(valid[0]["value"], valid[1]["value"])
        weeks.append(week)

    def timing(xs):
        return {"median_s": round(statistics.median(xs), 1), "max_s": round(max(xs), 1)} if xs else None

    return {
        "weeks": len(jobs),
        "shipped_settings": SHIPPED,
        "splits": sum(w["split"] for w in weeks),
        "all_agreed": unanimous,
        "rules": {name: {"outcomes": dict(sorted(out[name].items())), "time": timing(seconds[name])}
                  for name in RULES},
        "racers": {m: dict(c, over_old_cap=over_cap[m]) for m, c in sorted(racers.items())},
        "changed": [w for w in weeks if len({w[name] for name in RULES}) > 1],
        "replay_mismatches": mismatches,
    }


def main(path):
    rows = [json.loads(line) for line in open(path, encoding="utf-8")]
    print(json.dumps(score([r for r in rows if r["record_type"] == "job"]), indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
