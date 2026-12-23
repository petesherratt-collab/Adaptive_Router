"""Score a race-only bank weekly run from every racer's kept answer (2026-12-23, for V7).

Prints counts and timings only: no amounts and no category names. For each week it
takes the whole-task answers the driver kept (``race_answers``), in the order they
finished, and replays three rules on them:

- ``shipped``: the gate as shipped (``race_third_on_disagree`` and
  ``race_agree_across_providers``). It must reproduce what was served.
- ``old_cap``: the shipped gate, with every answer that used more than 4,096 tokens
  treated as empty, as it would have come back before 2026-12-21.
- ``split_needs_three``: the shipped gate until the first two valid answers differ.
  After that, a value is served unmarked only once three valid answers give it, from at
  least two providers. If every racer has answered without that, the first answer is
  served, marked.

``old_cap`` and ``split_needs_three`` are also combined. Each rule's time is when the
answer it acted on finished, counted from the race's first call.

    PYTHONPATH=. python score_bank_weekly_race.py real_tasks/private/bank_weekly_v7.jsonl
"""

from __future__ import annotations

import collections
import json
import statistics
import sys
import types

import sandbox
import write_once

OLD_CAP = 4096
SHIPPED = types.SimpleNamespace(settings={"race_third_on_disagree": True, "race_agree_across_providers": True})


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


def shipped(answers):
    """The shipped gate on ``answers``: ``(value, uncertain, finished)``, ``finished`` the
    time of the last answer it read."""
    read = []

    def feed():
        for answer in answers:
            read.append(answer)
            yield answer

    # ``_gate_answer`` hands this setting to ``_gate_across``
    _, value, uncertain, _ = write_once.WriteOnceRouter._gate_across(SHIPPED, feed())
    return value, uncertain, read[-1]["finished"] if read else None


def split_needs_three(answers):
    """As ``shipped`` unless the first two valid answers differ; then three valid answers
    from at least two providers settle a value, else the first is served, marked."""
    valid = [a for a in answers if a["valid"]]
    if len(valid) < 2 or same(valid[0]["value"], valid[1]["value"]):
        return shipped(answers)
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
    "old_cap": lambda answers: shipped(capped(answers)),
    "split_needs_three": split_needs_three,
    "old_cap_split_needs_three": lambda answers: split_needs_three(capped(answers)),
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
        week["split"] = len(valid) >= 2 and not same(valid[0]["value"], valid[1]["value"])
        weeks.append(week)

    def timing(xs):
        return {"median_s": round(statistics.median(xs), 1), "max_s": round(max(xs), 1)} if xs else None

    return {
        "weeks": len(jobs),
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
