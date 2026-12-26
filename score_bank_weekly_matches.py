"""Replay ``audit_match_needs_two`` on the bank weeks' kept answers (2026-12-26, after V10).

Prints counts and timings only: no amounts and no category names.

Runs the product's audit decision (``WriteOnceRouter._quorum_verdict``, through
``score_bank_weekly_audits``) as shipped (``today``: the provider and split rules) and with
``audit_match_needs_two`` as well (``two``), on weeks where every racer's answer was kept,
against three programs:

- ``right``: serves the week's right answer;
- ``planted``: serves a value no racer gives;
- ``shared``: serves a wrong answer a racer gave that week. One case for each distinct
  wrong answer, split by how many racers gave it.

``ship`` applies the rule frozen in ``AUDIT_MATCH_TWO_PLAN.md``.

    PYTHONPATH=. python score_bank_weekly_matches.py real_tasks/private/bank_weekly_v{7,8,9,10}.jsonl
"""

from __future__ import annotations

import collections
import json
from pathlib import Path
import statistics
import sys

import sandbox
import score_bank_weekly_audits as audits

RULES = {"today": audits.RULES["across_split"],
         "two": dict(audits.RULES["across_split"], audit_match_needs_two=True)}
MAX_MEDIAN_EXTRA_SECONDS = 5.0
MIN_RIGHT_MATCHED = 0.9


def outcome(program, kind, value, gold):
    if program == "right":
        return audits.outcome("right", kind, value, gold)
    if kind == "match":
        return "passed"
    return {"missed": "undecided"}.get(o := audits.outcome("wrong", kind, value, gold), o)


def cases(job, answers):
    """``[(program, served value, racers that gave it)]`` for one week."""
    wrong = collections.OrderedDict()
    for a in answers:
        if a["valid"] and not audits.same(a["value"], job["gold"]):
            wrong.setdefault(sandbox.canonical(a["value"]), []).append(a["value"])
    return ([("right", job["gold"], None), ("planted", audits.PLANTED, 0)]
            + [("shared", values[0], len(values)) for values in wrong.values()])


def score(runs):
    weeks, tally, extra = collections.Counter(), collections.defaultdict(collections.Counter), []
    times = collections.defaultdict(list)
    for name, jobs in runs:
        for job in jobs:
            answers, full = audits.week_answers(job)
            if not full:
                continue
            weeks[name] += 1
            for program, served, racers in cases(job, answers):
                label = program if program != "shared" else f"shared by {racers}"
                t = {}
                for rule, settings in RULES.items():
                    kind, value, t[rule] = audits.audit(answers, served, settings, True)
                    tally[label, rule][outcome(program, kind, value, job["gold"])] += 1
                    times[label, rule].append(t[rule])
                if program == "right":
                    extra.append(t["two"] - t["today"])
    out = {"weeks": sum(weeks.values()), "by_run": dict(weeks),
           "outcomes": {f"{label} / {rule}": dict(sorted(c.items())) for (label, rule), c in sorted(tally.items())},
           "seconds": {f"{label} / {rule}": audits.seconds(v) for (label, rule), v in sorted(times.items())},
           "right_extra_seconds": audits.seconds(extra)}

    def count(prefix, rule, what):
        return sum(c[what] for (label, r), c in tally.items() if r == rule and label.startswith(prefix))

    caught = "caught, right value"
    checks = {
        "no more right programs dropped": count("right", "two", "dropped") <= count("right", "today", "dropped"),
        "planted caught at least as often": count("planted", "two", caught) >= count("planted", "today", caught),
        "shared slips caught more often": count("shared", "two", caught) > count("shared", "today", caught),
        "right programs matched on 90% of weeks":
            count("right", "two", "kept, matched") >= MIN_RIGHT_MATCHED * sum(weeks.values()),
        "median extra wait at most 5 s": bool(extra) and statistics.median(extra) <= MAX_MEDIAN_EXTRA_SECONDS}
    return {**out, "checks": checks, "ship": all(checks.values())}


def main(paths):
    runs = []
    for path in paths:
        rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
        runs.append((Path(path).stem, [r for r in rows if r.get("record_type") == "job"]))
    print(json.dumps(score(runs), indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
