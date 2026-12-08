# Rule probes V6: a missing second program no longer drops a serving program

**Status:** FROZEN 2026-12-10, before any race or program call on these shapes.

**Scope:** PROSPECTIVE.
- All four shapes are new (`fast_path_planned_bench_v15.py`).
- The bench was frozen before its prose. The prose was written by the same writer model
  as V8 to V14, outside the race roster.
- All 144 texts were read by hand, and none was excluded.

## What changed since V5

1. **Fix 1 (router).** After adoption, a rule check that cannot get a second program
   (`NO_SECOND_PROGRAM`) is logged as not run (`not_run`, `failed` 0). The program keeps
   serving.
   - In V5 such a check dropped a `storage_unit` program that was right on all its jobs.
   - Before adoption the earlier rule stands: with no second program, a program is not
     adopted unchecked. That path is not used with `rule_probes_after`.
2. **Bench.** Every placeholder in each output template is defined in the description.
   In V14, an undefined "<r>" kept the racers from ever agreeing on `carpet_cleaning`,
   which set V5's time bound.
3. **Scoring.** `score_rule_probe_drops_v2.py` replaces v1. A rule-probe drop with no
   cases is counted as not justified; v1 passed it vacuously.

## Question

**On four unseen shapes, with fix 1 in place, is P faster than R without losing
accuracy, and is every drop justified by the reference?**

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v15.py \
  --output fast_path_rule_probes_v6.jsonl --label rule_probes_v6 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --probes 6 --arms R,P --jobs 50 --arrival immediate
```

- The run covers 4 shapes × 50 jobs, with stream seed 20261214.
- The command is V4's apart from the bench and the file names. The settings are as
  committed.

## Readings fixed in advance

**Primary: P against R over all 200 jobs.** This is the same rule as V8 to V14, using
the shape-cluster bootstrap. P is **SUPPORTED** if both hold:

- the upper bound of the median-time ratio interval is below 1.0;
- the lower bound of the correctness-difference interval is above −2 points.

**Secondary: every drop is justified, and no fault is kept.** These are V4's four
conditions, scored with `score_rule_probe_drops_v2.py`:

1. Every `RULE_PROBE` drop has at least one case. On each of its cases, the reference
   gives the answer the racers backed, not the program's.
2. On every `AUDIT_MISMATCH` drop, the reference on that job equals the audit's answer.
3. Every adopted program wrong on gold over its stream is dropped before it serves 3
   wrong answers.
4. No excused audit was excused for a program wrong on that job.

The checks **WORKED** if all four hold and **FAILED** if any does not. A condition with
no case to score is **NOT TESTED**. A rule check that did not run (`not_run`) is
reported, but is not a drop.

**Also reported (descriptive):**
- per shape: the first program job, race disagreements before adoption, program
  answers, and P and R medians;
- the slowest shape, and the time ratio with it left out (descriptive only);
- rule checks: generated cases, outcomes, and any `not_run`;
- audit outcomes;
- calls and cost.

**Expectation, stated before the run (not a criterion):** SUPPORTED, with a time ratio
near 0.75, if no shape's race fails to agree.

## Cost and stop rules

- **Estimate: about $2.** V4 cost about $1.37 for four shapes.
- **Credit before the run:** about $23.47, shared with other projects. $20 was added
  before this run.
- **Stop rules:** the runner's provider-failure monitor.
