# Rule probes V2: the check runs after adoption, on unseen shapes

**Status:** FROZEN 2026-12-10, before any race or program call on these shapes.

**Scope:** PROSPECTIVE.
- All four shapes are new (`fast_path_planned_bench_v11.py`).
- The bench was frozen before its prose. The prose was written by the same writer model
  as V8 to V10, outside the race roster.
- All 144 texts were read by hand, and none was excluded.
- Both changes tested here were made after rule probes V1, in response to its result
  (`FAST_PATH_RULE_PROBES_V1_PLAN.md`). They were checked offline on the V8, V9 and V10
  programs before this bench existed.

## What changed since V1

1. **`rule_probes_after`.** A program is adopted after its trial and probes, as in V9.
   Before adoption, only kept rule-probe cases are checked, which costs no calls. The
   full check (second program, generated inputs, adjudication) then runs off the answer
   path, while the program serves. On a decided disagreement the program is dropped
   with reason `RULE_PROBE`, as on an audit mismatch, and the case is kept.
2. **Generated inputs keep the order between related number inputs.** Number inputs whose
   names share a word (`start_reading`/`end_reading`) keep the order the example shows.
   In V1, an end reading below the start caused the one false rejection.

## Question

**With the check moved after adoption, is P faster than R without losing accuracy on
unseen shapes, and does a wrong adopted program get dropped by its rule check?**

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v11.py \
  --output fast_path_rule_probes_v2.jsonl --label rule_probes_v2 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --probes 6 --arms R,P --jobs 50 --arrival immediate
```

The run covers 4 shapes × 50 jobs, with stream seed 20261210. The command is V1's apart
from the bench, the file names and `rule_probes_after=true`. All other settings are as
committed and as in V1 (`second_program_model` `google/gemini-3.8-flash`,
`rule_adjudications` 3, `rule_second_attempts` 3, `plan_audit_rate` 0.25,
`probation_jobs` 10, `max_plan_attempts` 2, uncertainty gate on).

## Readings fixed in advance

**Primary: P against R over all 200 jobs.** This is V8's to V10's rule unchanged, using
the shape-cluster bootstrap. P is **SUPPORTED** if both hold:

- the upper bound of the median-time ratio interval is below 1.0;
- the lower bound of the correctness-difference interval is above −2 points.

**Rule probes after adoption (secondary).** Every program, whether adopted, rejected
or dropped, is scored against gold over its whole 50-job stream with the planted labels.

- **WORKED** if both hold:
  - no program that is right on gold is dropped with reason `RULE_PROBE` (no false
    drop);
  - every adopted program that is wrong on gold is dropped (by `RULE_PROBE` or an
    audit) before it serves 3 wrong answers.
- **FAILED** if either does not hold.
- **NOT TESTED** for the second part if no adopted program is wrong on gold, which is
  what happened in V1. The first part is still read.

**Also reported (descriptive):**
- per shape: the first program job, against V9's 11 to 15 and V1's 24, 26, 48 and
  never;
- program answers served, and how many were wrong on gold;
- per rule check: disagreements, adjudications, the outcome, and how many jobs the
  program served while the check ran;
- steady audits;
- `coach_hire` and `cake_order` errors per arm, kept apart: many of their notes mention
  a group size or tier count that differs from the job's inputs (see the prose
  `hand_check`);
- calls and cost.

**Expectation, stated before the run (not a criterion):** SUPPORTED, with a time ratio
near 0.6, first program jobs back near V9's, and no false drop.

## Cost and stop rules

- **Estimate: about $2.** V1 cost about $1.92. Moving the check changes when it runs,
  not what it calls.
- **Credit before the run:** about $13.34, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.
