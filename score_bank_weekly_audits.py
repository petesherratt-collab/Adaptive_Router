"""Replay audits on the bank weeks' kept racer answers (2026-12-24, after bank weekly V9).

Prints counts and timings only: no amounts and no category names.

For each week with kept answers, it replays the product's audit at quorum
(``WriteOnceRouter._quorum_verdict``) under four rules, on the answers in the order they
finished:

- ``before``: as V1 to V9 ran, with neither setting below;
- ``across``: ``audit_agree_across_providers``;
- ``split``: ``audit_split_needs_three``;
- ``across_split``: both.

Each is replayed against two programs:

- **a right program**, serving the week's right answer. A mismatch here would drop a right
  program: a false drop.
- **a wrong program**, serving a value no racer gives (a planted fault). A mismatch catches
  it. The audit's value is what a held answer would then serve, and what is recorded as
  the case the program got wrong, so it is scored right or wrong.

Weeks are taken in two sets:

- ``full``: every racer's answer was kept (``race_answers``: bank weekly V7, V8 and V9).
  The week's own answers only: each racer's earliest-started whole-task answer (V9's week 4
  also kept the races on made-up weeks that probed its first program).
- ``partial``: only some answers were kept. These are the answers the race gate read
  (``gate_answers``, V1 to V6), and V9's audits, whose calls still running when their
  process exited were not kept. A replay that would need answers past the kept ones
  (the all-racer rule) is counted ``cannot tell``.

Each decision's time is when the answer it acted on finished, counted from the week's
first call.

``decision`` applies the rule frozen in ``AUDIT_ACROSS_PROVIDERS_PLAN.md`` to the full set:
a rule passes if it drops no more right programs than ``before`` and catches at least as
many wrong programs with the right value. If ``across`` passes, it ships, and the split
rule ships with it only if ``across_split`` passes with more such catches than ``across``
and no more drops. If only ``across_split`` passes, both ship. If neither passes, neither
ships.

    PYTHONPATH=. python score_bank_weekly_audits.py real_tasks/private/bank_weekly_v*.jsonl
"""

from __future__ import annotations

import collections
import json
from pathlib import Path
import statistics
import sys

import sandbox
import write_once

CONFIG = json.loads((Path(__file__).resolve().parent / "config_fast_path.json").read_text(encoding="utf-8"))["fast_path"]
RACERS = len(CONFIG["race_models"])
BEFORE = {"agreement_quorum": CONFIG["agreement_quorum"], "job_agreement_min": CONFIG.get("job_agreement_min"),
          "audit_agree_across_providers": False, "audit_split_needs_three": False}
RULES = {"before": BEFORE,
         "across": dict(BEFORE, audit_agree_across_providers=True),
         "split": dict(BEFORE, audit_split_needs_three=True),
         "across_split": dict(BEFORE, audit_agree_across_providers=True, audit_split_needs_three=True)}
PLANTED = "a planted value no racer gives"


class CannotTell(Exception):
    """The replay needs answers that were not kept."""


def same(a, b):
    return sandbox.canonical(a) == sandbox.canonical(b)


def week_answers(job):
    """``(answers, full)``: the week's answers in the order they finished, each with ``t``
    (seconds from the week's first call), and whether every racer's answer is there."""
    kept = [a for a in job.get("race_answers") or [] if a.get("purpose") == "whole_task"]
    if kept:
        first = {}
        for answer in sorted(kept, key=lambda a: a["started"]):
            first.setdefault(answer["model"], answer)
        own = list(first.values())
        start = min(a["started"] for a in own)
        answers = sorted((dict(a, t=a["finished"] - start) for a in own), key=lambda a: a["t"])
        return answers, len(answers) == RACERS
    gate = job.get("gate_answers") or []
    return [dict(a, t=a["ms"] / 1000) for a in gate], False


def audit(answers, served, settings, full):
    """The product's audit at quorum on ``answers``: ``(kind, value, seconds)``, or
    ``("cannot tell", None, None)``."""
    router = object.__new__(write_once.WriteOnceRouter)  # the decision reads only settings
    router.settings = settings
    read = []

    def feed():
        for answer in answers:
            read.append(answer)
            yield answer

    def everything():
        if not full:
            raise CannotTell
        return list(answers)

    try:
        kind, _, value, _ = router._quorum_verdict(feed(), served, everything)
    except CannotTell:
        return "cannot tell", None, None
    return kind, value, read[-1]["t"] if read else None


def outcome(program, kind, value, gold):
    """What an audit's decision means for a right or a wrong program."""
    if kind == "cannot tell":
        return kind
    dropped = kind in ("mismatch", "all_racers_mismatch")
    if program == "right":
        return "dropped" if dropped else ("kept, matched" if kind == "match" else "kept, undecided")
    if not dropped:
        return "missed"
    return "caught, right value" if same(value, gold) else "caught, wrong value"


def seconds(values):
    values = [v for v in values if v is not None]
    return {"median": round(statistics.median(values), 1), "max": round(max(values), 1)} if values else None


def score(runs):
    """``runs``: ``[(name, jobs)]``. Returns the report as a dict."""
    sets = {"full": [], "partial": []}
    for name, jobs in runs:
        for job in jobs:
            answers, full = week_answers(job)
            if any(a["valid"] for a in answers):
                sets["full" if full else "partial"].append((name, job, answers, full))
    report = {}
    for label, weeks in sets.items():
        out = {"weeks": len(weeks), "by_run": dict(collections.Counter(name for name, *_ in weeks))}
        results = collections.defaultdict(list)  # (program, rule) -> [(name, week, outcome, seconds)]
        for name, job, answers, full in weeks:
            for program in ("right", "wrong"):
                served = job["gold"] if program == "right" else PLANTED
                for rule, settings in RULES.items():
                    kind, value, t = audit(answers, served, settings, full)
                    results[program, rule].append((name, job["index"], outcome(program, kind, value, job["gold"]), t))
        for (program, rule), rows in results.items():
            out[f"{program}_program_{rule}"] = {
                "outcomes": dict(sorted(collections.Counter(o for _, _, o, _ in rows).items())),
                "seconds": seconds(t for _, _, o, t in rows if o not in ("cannot tell", "missed"))}
        changed = []
        for program in ("right", "wrong"):
            for rule in RULES:
                if rule == "before":
                    continue
                for (name, week, was, t0), (_, _, now, t1) in zip(results[program, "before"], results[program, rule]):
                    if was != now or t0 != t1:
                        extra = None if None in (t0, t1) else round(t1 - t0, 1)
                        changed.append({"rule": rule, "program": program, "run": name, "week": week,
                                        "before": was, "now": now, "extra_seconds": extra})
        out["changed"] = changed
        report[label] = out
    report["decision"] = decide(report["full"])
    return report


def decide(full):
    """The frozen ship rule, on the full set (see the module docstring)."""
    def drops(rule):
        return full.get(f"right_program_{rule}", {}).get("outcomes", {}).get("dropped", 0)

    def catches(rule):
        return full.get(f"wrong_program_{rule}", {}).get("outcomes", {}).get("caught, right value", 0)

    def passes(rule):
        return drops(rule) <= drops("before") and catches(rule) >= catches("before")

    if passes("across"):
        both = passes("across_split") and catches("across_split") > catches("across") and drops("across_split") <= drops("across")
        return {"audit_agree_across_providers": True, "audit_split_needs_three": both}
    if passes("across_split"):
        return {"audit_agree_across_providers": True, "audit_split_needs_three": True}
    return {"audit_agree_across_providers": False, "audit_split_needs_three": False}


def main(paths):
    runs = []
    for path in paths:
        rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
        runs.append((Path(path).stem, [r for r in rows if r.get("record_type") == "job"]))
    print(json.dumps(score(runs), indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
