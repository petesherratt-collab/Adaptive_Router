# Rule probes V8: the second program's code kept, and 12 disagreements judged across kinds

**Status:** FROZEN 2026-12-10, before any race or program call on these shapes.

**Scope:** PROSPECTIVE.
- All four shapes are new (`fast_path_planned_bench_v17.py`): `chimney_sweep`,
  `marquee_hire`, `pet_sitting` and `tile_fitting`.
- The bench was frozen before its prose. The prose was written by the same writer model
  as V8 to V16, outside the race roster.
- All 144 texts were read by hand, and none was excluded.

## What changed since V7

1. **The second program's code is kept.** Each rule check's record now includes
   `second_code`. In V7 a faulty second program disagreed on 423 cases, and only its
   hash was kept.
2. **More disagreements are judged, spread across kinds.** `rule_adjudications` is
   raised from 3 to 12. Cases are picked one kind at a time, where a kind is the label
   set plus which fields of the two answers differ. A rare kind of disagreement is
   therefore judged before more of a common one. The number of kinds is logged
   (`disagreement_kinds`).
   - The decision rule is unchanged: the program is dropped if the roster backs the
     second program on any judged case.
3. **Bench.** As in V16, every placeholder in each output template is defined.

## Question

**With these changes, on four more unseen shapes, is P again faster than R without
losing accuracy, and is every drop justified by the reference?**

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v17.py \
  --output fast_path_rule_probes_v8.jsonl --label rule_probes_v8 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --probes 6 --arms R,P --jobs 50 --arrival immediate
```

- The run covers 4 shapes × 50 jobs, with stream seed 20261216.
- The command is V7's apart from the bench and the file names. The settings are as
  committed, which now includes `rule_adjudications` 12.

## Readings fixed in advance

**Primary: P against R over all 200 jobs.** This is the same rule as V8 to V16, using
the shape-cluster bootstrap. P is **SUPPORTED** if both hold:

- the upper bound of the median-time ratio interval is below 1.0;
- the lower bound of the correctness-difference interval is above −2 points.

**Secondary: every drop is justified, and no fault is kept.** These are V7's four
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
- rule checks: generated cases, disagreements, kinds, judged cases and verdicts, any
  `not_run`;
- for any check with disagreements: what the second program got wrong (or right), read
  from its kept code against the reference;
- audit outcomes;
- calls and cost.

**Expectation, stated before the run (not a criterion):** SUPPORTED, with a time ratio
near 0.7. Judging more cases happens after adoption, off the serving path, so it should
not slow P. The risk it adds is a wrong verdict on one of 12 cases dropping a right
program.

## Cost and stop rules

- **Estimate: about $1.80.** V7 cost about $1.48. More judged cases add calls only
  where checks disagree.
- **Credit before the run:** about $20.43, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.
