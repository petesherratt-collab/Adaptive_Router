"""Replay ``race_needs_three`` on every bank week whose five answers were all kept (V7 to
V11, races and audits), against the gate as shipped before it (2026-12-26). Prints counts and
timings only. ``ship`` applies the rule frozen in ``BANK_WEEKLY_V12_PLAN.md``.

    PYTHONPATH=. python score_bank_weekly_three.py real_tasks/private/bank_weekly_v{7,8,9,10,11}.jsonl
"""
import collections
import json
from pathlib import Path
import statistics
import sys

import score_bank_weekly_audits as audits
import score_bank_weekly_race as race

RULES = {"two_agree": race.TWO_AGREE, "needs_three": dict(race.TWO_AGREE, race_needs_three=True)}


def score(runs):
    out = {name: collections.Counter() for name in RULES}
    extra, changed, weeks = [], [], 0
    for name, jobs in runs:
        for job in jobs:
            answers, full = audits.week_answers(job)
            if not full:
                continue
            weeks += 1
            answers = [dict(a, finished=a["t"]) for a in answers]
            got = {}
            for rule, settings in RULES.items():
                value, uncertain, finished = race.replay(answers, settings)
                got[rule] = race.outcome(value, uncertain, job["gold"]), finished
                out[rule][got[rule][0]] += 1
            extra.append(got["needs_three"][1] - got["two_agree"][1])
            if got["needs_three"][0] != got["two_agree"][0]:
                changed.append([name, job["index"], got["two_agree"][0], got["needs_three"][0]])
    old, new = out["two_agree"], out["needs_three"]
    marked = lambda c: c["right marked"] + c["wrong marked"]
    checks = {"fewer wrong unmarked": new["wrong unmarked"] < old["wrong unmarked"],
              "at least as many right unmarked": new["right unmarked"] >= old["right unmarked"],
              "at most 2 more marked": marked(new) <= marked(old) + 2,
              "mean extra wait at most 5 s": bool(extra) and statistics.mean(extra) <= 5,
              "most extra wait at most 15 s": bool(extra) and max(extra) <= 15}
    return {"weeks": weeks, "outcomes": {k: dict(v) for k, v in out.items()}, "changed": changed,
            "waited_longer": sum(x > 0 for x in extra),
            "extra_s": {"mean": round(statistics.mean(extra), 1), "median": round(statistics.median(extra), 1),
                        "max": round(max(extra), 1)} if extra else None,
            "checks": checks, "ship": all(checks.values())}


if __name__ == "__main__":
    print(json.dumps(score([(Path(p).stem, [r for r in map(json.loads, open(p, encoding="utf-8"))
                                            if r["record_type"] == "job"]) for p in sys.argv[1:]]), indent=1))
