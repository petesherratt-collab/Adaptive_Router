# Rule probes V9: a planted wrong program on every shape

**Status:** FROZEN 2026-12-10, before any race or program call on these shapes.

**Scope:** PROSPECTIVE, with planted faults.
- All four shapes are new (`fast_path_planned_bench_v18.py`): `skip_hire`,
  `dog_grooming`, `driving_lessons` and `lawn_care`.
- The bench and its planted programs were frozen before the prose. The prose was written
  by the same writer model as V8 to V17, outside the race roster.
- All 144 texts were read by hand, and none was excluded.

## Why

V6 to V8 passed on speed and accuracy, but no adopted program was ever wrong, so the
drop rules were never tested. Here each shape's first adopted program is swapped for a
known-wrong one, and the run asks whether the checks catch it in time.

## What is planted

With `--plant`, each shape's first adopted program is swapped, before it serves, for the
bench's `PLANTED` program. The model's readings are kept, so only the calculation is
wrong. The swap is recorded on the attempt. Later rewrites are the model's own.

| Shape | Planted fault | Wrong on stream jobs |
|---|---|---|
| `skip_hire` | extra days counted after day 6, not 7 | 31 of 50 (common) |
| `lawn_care` | whole hundreds of square metres, not started ones | 23 of 50 |
| `driving_lessons` | a motorbike test charged at the car fee | 16 of 50 (one label) |
| `dog_grooming` | a 25 kg dog taken as large, not medium | 3 of 50 (rare: jobs 0, 20, 41) |

The planted program bypasses the trial on agreed examples. Its trial result is logged
but does not decide anything.

Three things can catch it:
- **Probation audits:** every answer of a new program is audited for its first 10
  answers (`probation_jobs` 10), then a 25% sample.
- **The rule check after adoption:** 200 generated inputs, with up to 12 disagreements
  judged across kinds.
- **The audit reading check:** this can excuse a mismatch the program would give under
  another reading.

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v18.py \
  --output fast_path_rule_probes_v9.jsonl --label rule_probes_v9 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --probes 6 --arms R,P --jobs 50 --arrival immediate --plant
```

- The run covers 4 shapes × 50 jobs, with stream seed 20261217.
- The command is V8's, with the new bench and file names and `--plant`. All other
  settings are as committed.

## Readings fixed in advance

**Primary: the checks, scored with `score_rule_probe_drops_v3.py`.** These are V8's
four conditions, now with cases to score:

1. Every `RULE_PROBE` drop has at least one case. On each of its cases, the reference
   gives the answer the racers backed, not the program's.
2. On every `AUDIT_MISMATCH` drop, the reference on that job equals the audit's answer
   and not the served one.
3. Every adopted program wrong on gold over its stream (each planted one, and any other)
   is dropped, having served fewer than 3 wrong answers. A wrong program-served answer
   counts against a program if it equals that program's output on the job.
4. No excused audit was excused for a program wrong on that job.

The checks **WORKED** if all four hold and **FAILED** if any does not. Condition 3 is
also reported per planted program.

**Secondary (descriptive, not criteria):**
- per planted program: what dropped it (audit or rule check), the job it was dropped
  at, and the wrong answers it served;
- rule checks: disagreements, kinds, judged cases, verdicts, and the second program's
  code where it disagreed;
- the rewrite after each drop: adopted when, and right on gold or not;
- P against R on time and correctness, by the usual shape-cluster bootstrap. Planted
  wrong answers count against P, so this is not the V6 to V8 test and has no criterion
  here;
- audits, calls and cost.

**Expectation, stated before the run (not a criterion):**
- `skip_hire`, `lawn_care` and `driving_lessons` are caught by a probation audit on
  the first wrong answer. With jobs back to back, one more wrong answer may be served
  while the audit race runs.
- `dog_grooming` meets its fault on job 20 at the earliest. The rule check, which
  generates weights near 25, should drop it before then.
- So: WORKED. The likeliest failure is `skip_hire`, wrong on about 6 jobs in 10,
  serving a third wrong answer before an audit or the rule check finishes.

## Cost and stop rules

- **Estimate: about $2.** V8 cost about $0.93. Drops add rewrites, audits and judged
  cases.
- **Credit before the run:** about $19.40, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.
