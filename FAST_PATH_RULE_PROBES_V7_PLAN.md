# Rule probes V7: a repeat of V6 on four fresh shapes

**Status:** FROZEN 2026-12-10, before any race or program call on these shapes.

**Scope:** PROSPECTIVE.
- All four shapes are new (`fast_path_planned_bench_v16.py`): `escape_room`,
  `hedge_trimming`, `music_lessons` and `furniture_delivery`.
- The bench was frozen before its prose. The prose was written by the same writer model
  as V8 to V15, outside the race roster.
- All 144 texts were read by hand, and none was excluded.

## What changed since V6

Nothing in the router, settings, criteria or scoring. Only the bench is new.
- V6 passed both criteria on one set of four shapes. This run asks whether that holds on
  four others.
- As in V15, every placeholder in each output template is defined in the description.

## Question

**On four more unseen shapes, with the V6 code and settings, is P again faster than R
without losing accuracy, and is every drop justified by the reference?**

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v16.py \
  --output fast_path_rule_probes_v7.jsonl --label rule_probes_v7 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --probes 6 --arms R,P --jobs 50 --arrival immediate
```

- The run covers 4 shapes × 50 jobs, with stream seed 20261215.
- The command is V6's apart from the bench and the file names. The settings are as
  committed.

## Readings fixed in advance

**Primary: P against R over all 200 jobs.** This is the same rule as V8 to V15, using
the shape-cluster bootstrap. P is **SUPPORTED** if both hold:

- the upper bound of the median-time ratio interval is below 1.0;
- the lower bound of the correctness-difference interval is above −2 points.

**Secondary: every drop is justified, and no fault is kept.** These are V6's four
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
near 0.75, if no shape's race fails to agree. These shapes have more arithmetic steps
than V15's (tiered rates, minimums, rounding), so a late or failed agreement on one
shape is the likeliest way to miss.

## Cost and stop rules

- **Estimate: about $1.50.** V6 cost about $1.13 for four shapes.
- **Credit before the run:** about $22.15, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.
