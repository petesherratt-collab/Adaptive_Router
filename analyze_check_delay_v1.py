"""Rule probes V34: what the holds cost when every rule check starts late (a slow provider).

``analyze_write_once_v1.py`` compares arms by the ratio of their median answer times. A
median moves only once held answers pass half of an arm's answers, so it can hide holds
that cover a third of them. This reports, by the same shape-cluster bootstrap:
- the ratio of MEAN answer times, P against U (the holds' cost), over the jobs both arms
  answered from a program. Jobs either arm raced are left out: race times vary from
  run to run, and the two arms adopt at different jobs (in V33, P's race answers before
  adoption were 13% slower than U's, with no hold involved). Over all jobs, P against U,
  P against R and U against R are reported too;
- P's held answers: on probation (each program's first ``probation_jobs`` program
  answers, as the router counts them) and for a pending rule check (the shape summary's
  ``check_holds``, matched to job rows by time);
- whether the delay did its job: on each shape, the check on P's first program finished
  after its program's answer number ``probation_jobs + 1`` began, so answers after
  probation waited for the check;
- (rule probes V35) P's program answers after probation that began while its check was
  pending and were not held for it: with ``hold_until_checked`` off, these were served
  before the check could catch a wrong program.

``--line`` sets the line P/U is read against (default 1.10, V34's; V35 reads it against
1.0925, half of V34's measured cost).

Usage: python analyze_check_delay_v1.py run.jsonl --output analysis.json [--line 1.0925]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import random
import statistics

from analyze_fast_path_timing_v1 import BOOTSTRAP_REPLICATES, BOOTSTRAP_SEED, percentile

LINE = 1.10  # rule probes V34: the holds cost LARGE if P's program answers take over 10% longer than U's
HOLD_MATCH_SLACK = 0.05  # s: a check hold is logged just after its job's answer is timed


def load(path):
    kinds = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            kinds.setdefault(row["record_type"], []).append(row)
    return kinds


def paired(jobs, first, second, program_only=False):
    """``{shape: [(first_ms, second_ms), ...]}`` over the jobs both arms answered (from a
    program, with ``program_only``)."""
    by = {}
    for row in jobs:
        by.setdefault((row["shape"], row["index"]), {})[row["arm"]] = row
    out = {}
    for (shape, _index), arms in sorted(by.items()):
        if first in arms and second in arms:
            if program_only and not (arms[first]["route"] == arms[second]["route"] == "program"):
                continue
            out.setdefault(shape, []).append((arms[first]["answer_ms"], arms[second]["answer_ms"]))
    return out


def mean_ratio(pairs, shapes):
    rows = [p for shape in shapes for p in pairs[shape]]
    return sum(a for a, _ in rows) / sum(b for _, b in rows)


def compare(jobs, first, second, replicates=BOOTSTRAP_REPLICATES, seed=BOOTSTRAP_SEED, program_only=False):
    pairs = paired(jobs, first, second, program_only)
    names = sorted(pairs)
    if not names:
        return None
    rng = random.Random(seed)
    ratios = [mean_ratio(pairs, [rng.choice(names) for _ in names]) for _ in range(replicates)]
    return {"mean_ratio": mean_ratio(pairs, names),
            "mean_ratio_interval_95": [percentile(ratios, 0.025), percentile(ratios, 0.975)],
            "jobs": sum(len(v) for v in pairs.values()),
            "per_shape": {s: mean_ratio(pairs, [s]) for s in names}}


def reading(comparison, line):
    if comparison is None:
        return None
    low, high = comparison["mean_ratio_interval_95"]
    return "SMALL" if high < line else "LARGE" if low > line else "UNDECIDED"


def holds(jobs, summary, probation_jobs):
    """P's held answers on one shape. Probation: the first ``probation_jobs`` program
    answers of the first program; exact only while no program was dropped, which
    ``approximate`` flags. Check holds: each matched to the P row it was logged in."""
    rows = sorted((r for r in jobs if r["arm"] == "P"), key=lambda r: r["index"])
    program_rows = [r for r in rows if r["route"] == "program"]
    probation = {r["index"] for r in program_rows[:probation_jobs]}
    matched, unmatched = [], 0
    for hold in summary.get("check_holds", []):
        row = next((r for r in rows if r["started_at"] <= hold["at"]
                    <= r["started_at"] + r["answer_ms"] / 1000 + HOLD_MATCH_SLACK), None)
        if row is None:
            unmatched += 1
        else:
            matched.append((row["index"], hold))
    check_indexes = {i for i, _ in matched}
    after = sorted(i for i in check_indexes if i not in probation)
    held = probation | check_indexes
    return {"program_answers": len(program_rows), "probation_held": len(probation),
            "check_holds": len(summary.get("check_holds", [])), "check_holds_unmatched": unmatched,
            "check_holds_on_probation": len(check_indexes & probation),
            "check_holds_after_probation": len(after), "held_after_probation_indexes": after,
            "held_answers": len(held), "held_indexes": sorted(held),
            "check_hold_median_ms": (statistics.median(h["held_ms"] for _, h in matched) if matched else None),
            "approximate": bool(summary.get("demotions"))}


def check_timing(jobs, summary, probation_jobs):
    """When the first program's rule check ran, against that program's answers."""
    program_rows = sorted((r for r in jobs if r["arm"] == "P" and r["route"] == "program"),
                          key=lambda r: r["index"])
    checks = summary.get("rule_checks", [])
    if not checks or not program_rows:
        return None
    check = checks[0]
    finished = check["times"]["finished"]
    started_before = sum(1 for r in program_rows if r["started_at"] < finished)
    after_probation = (program_rows[probation_jobs]["started_at"] if len(program_rows) > probation_jobs else None)
    return {"planted_delay": check.get("planted_delay"), "started": check["times"]["started"],
            "finished": finished, "failed": check.get("failed"), "not_run": check.get("not_run", False),
            "first_program_answer_at": program_rows[0]["started_at"],
            "finished_after_first_program_answer_s": round(finished - program_rows[0]["started_at"], 3),
            "program_answers_begun_before_finish": started_before,
            "outlasted_probation": after_probation is not None and finished > after_probation}


def unheld_while_pending(jobs, timing, held, probation_jobs):
    """Indexes of P's program answers after probation that began before its first
    check finished and were not held: served while the check was pending."""
    if timing is None:
        return []
    program_rows = sorted((r for r in jobs if r["arm"] == "P" and r["route"] == "program"),
                          key=lambda r: r["index"])
    return [r["index"] for r in program_rows[probation_jobs:]
            if r["started_at"] < timing["finished"] and r["index"] not in held]


def extra_wait(jobs, held_by_shape):
    """P minus U on the same job, for P's held and unheld program answers."""
    by = {}
    for row in jobs:
        by.setdefault((row["shape"], row["index"]), {})[row["arm"]] = row
    held, unheld = [], []
    for (shape, index), arms in by.items():
        p, u = arms.get("P"), arms.get("U")
        if p is None or u is None or p["route"] != "program":
            continue
        (held if index in held_by_shape.get(shape, ()) else unheld).append(p["answer_ms"] - u["answer_ms"])
    return {"held": {"answers": len(held), "median_p_minus_u_ms": statistics.median(held) if held else None,
                     "mean_p_minus_u_ms": statistics.mean(held) if held else None},
            "unheld": {"answers": len(unheld), "median_p_minus_u_ms": statistics.median(unheld) if unheld else None,
                       "mean_p_minus_u_ms": statistics.mean(unheld) if unheld else None}}


def analyse(kinds, replicates=BOOTSTRAP_REPLICATES, line=LINE):
    jobs = kinds.get("job", [])
    footer = (kinds.get("footer") or [{}])[0]
    header = (kinds.get("header") or [{}])[0]
    probation_jobs = (header.get("settings") or {}).get("probation_jobs", 10)
    result = {"status": footer.get("status", "INCOMPLETE"), "label": header.get("label"),
              "probation_jobs": probation_jobs,
              "plant_check_delay": (header.get("settings") or {}).get("plant_check_delay"),
              "hold_until_checked": (header.get("settings") or {}).get("hold_until_checked"), "line": line}
    p_vs_u = compare(jobs, "P", "U", replicates, program_only=True)
    result.update({"p_vs_u_program_mean": p_vs_u, "p_vs_u_program_mean_reading": reading(p_vs_u, line),
                   "p_vs_u_mean": compare(jobs, "P", "U", replicates),
                   "p_vs_r_mean": compare(jobs, "P", "R", replicates),
                   "u_vs_r_mean": compare(jobs, "U", "R", replicates)})
    per_shape, held_by_shape = {}, {}
    for summary in kinds.get("shape", []):
        shape = summary["shape"]
        mine = [r for r in jobs if r["shape"] == shape]
        probed = summary.get("write_once_probed") or {}
        h = holds(mine, probed, probation_jobs)
        held_by_shape[shape] = set(h["held_indexes"])
        timing = check_timing(mine, probed, probation_jobs)
        pending = unheld_while_pending(mine, timing, held_by_shape[shape], probation_jobs)
        per_shape[shape] = {"holds": h, "check": timing,
                            "unheld_while_check_pending": len(pending),
                            "unheld_while_check_pending_indexes": pending,
                            "unheld_arm_checks": [c.get("planted_delay") is not None
                                                  for c in (summary.get("write_once_unheld") or {}).get("rule_checks", [])]}
    result["per_shape"] = per_shape
    result["delay_outlasted_probation"] = {s: (v["check"] or {}).get("outlasted_probation", False)
                                           for s, v in per_shape.items()}
    result["delay_reading"] = ("MET" if per_shape and all(result["delay_outlasted_probation"].values())
                               else "NOT MET")
    result["held_answers"] = sum(v["holds"]["held_answers"] for v in per_shape.values())
    result["held_after_probation"] = sum(v["holds"]["check_holds_after_probation"] for v in per_shape.values())
    result["check_holds"] = sum(v["holds"]["check_holds"] for v in per_shape.values())
    result["unheld_while_check_pending"] = sum(v["unheld_while_check_pending"] for v in per_shape.values())
    result["extra_wait"] = extra_wait(jobs, held_by_shape)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run")
    parser.add_argument("--output", required=True)
    parser.add_argument("--line", type=float, default=LINE, help="the line P/U by means is read against")
    args = parser.parse_args()
    result = analyse(load(args.run), line=args.line)
    Path(args.output).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("status", "p_vs_u_program_mean_reading", "delay_reading",
                                               "held_answers", "held_after_probation", "check_holds",
                                               "unheld_while_check_pending")}))
    for key in ("p_vs_u_program_mean", "p_vs_u_mean", "p_vs_r_mean", "u_vs_r_mean"):
        if result[key]:
            print(key, round(result[key]["mean_ratio"], 4),
                  [round(x, 4) for x in result[key]["mean_ratio_interval_95"]], result[key]["jobs"], "jobs")


if __name__ == "__main__":
    main()
