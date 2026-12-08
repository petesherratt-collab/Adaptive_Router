# Rule probes V11: adopt the rule check's second program on a drop, with timing logs

**Status:** FROZEN 2026-12-10, before any race or program call on these shapes.

**Scope:** PROSPECTIVE, with planted faults.
- All four shapes are new (`fast_path_planned_bench_v20.py`): `gutter_cleaning`,
  `oven_cleaning`, `fence_painting` and `aquarium_cleaning`.
- The bench and its planted programs were frozen before the prose. The prose was written
  by the same writer model as V8 to V19, outside the race roster.
- All 144 texts were read by hand, and none was excluded.

## What changed since V10

1. **`adopt_second_on_drop` (on for this run).** When a program is dropped, the second
   program its rule check wrote is adopted at once if it passes three checks:
   - for an audit drop, it reproduces the audit's answer on the dropped job;
   - it passes every trial example and counterexample;
   - it passes every known rule case.

   If the second program is written only after the drop, it is tried then. It is then
   on probation and rule-checked like any adopted program. A model rewrite that finishes
   after another program was adopted is logged `NOT_NEEDED`. In V10 a rewrite took 14
   to 24 jobs after a drop to serve.
2. **Timing logs.** Each attempt records `started`, `written`, `checked` and
   `recorded`. Each drop records `at`, and each rule check records `started`,
   `second_written` and `finished`. Background tasks record when they were submitted,
   started and finished, and job rows record `started_at`.
3. **Bench.** Built as V19, with the fault jobs fixed before the prose:

| Shape | Planted fault | Fault jobs |
|---|---|---|
| `oven_cleaning` | with several ovens, 25% off every oven | 31 of 50, from job 7 |
| `gutter_cleaning` | only the first downpipe free, not two | 23 of 50, from job 8 |
| `fence_painting` | discount from the twentieth panel, not after it | 12 of 50, from job 12 |
| `aquarium_cleaning` | marine water test charged once, not per tank | 7 of 50, from job 14 |

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v20.py \
  --output fast_path_rule_probes_v11.jsonl --label rule_probes_v11 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --set adopt_second_on_drop=true \
  --probes 6 --arms R,P --jobs 50 --arrival immediate --plant
```

- The run covers 4 shapes × 50 jobs, with stream seed 20269693.
- The command is V10's, with the new bench and file names and
  `--set adopt_second_on_drop=true`. All other settings are as committed.

## Readings fixed in advance

**Primary 1: the checks**, scored with `score_rule_probe_drops_v3.py`. These are V10's
four conditions:

1. Every `RULE_PROBE` drop has at least one case. On each of its cases, the reference
   gives the answer the racers backed, not the program's.
2. On every `AUDIT_MISMATCH` drop, the reference on that job equals the audit's answer
   and not the served one.
3. Every adopted program wrong on gold over its stream is dropped, having served fewer
   than 3 wrong answers. This includes any adopted second program.
4. No excused audit was excused for a program wrong on that job.

The checks **WORKED** if all four hold and **FAILED** if any does not. A condition with
no case is **NOT TESTED**.

**Primary 2: recovery.** This is V10's fix criterion: for each shape whose planted
program is dropped, a replacement must serve a program answer within 15 jobs of the
drop. The drop's job is the audited job for an audit drop, or the last program-served
job before the drop for a rule-check drop. Recovery **WORKED** if every such shape meets
this, and **FAILED** if any does not.

**Secondary (descriptive, not criteria):**
- per shape: the replacement's source (second program or model rewrite), its jobs from
  the drop to first serving, and whether it is right on gold;
- from the timing logs: for each drop, the time from the drop to the replacement being
  recorded, and what it was spent on;
- any `NOT_NEEDED` or rejected second program;
- P against R on time and correctness. Planted wrong answers count against P;
- audits, calls and cost.

**Expectation, stated before the run (not a criterion):**
- Each planted program passes its trial and is dropped on an early fault job by a
  probation audit, with 1 or 2 wrong answers served.
- The second program is usually written within about 5 to 10 s of adoption. So it is
  ready at the drop, or adopted when written, and serves within about 1 to 7 jobs.
- So: checks WORKED and recovery WORKED. The likeliest failure is a second program that
  fails its gate, leaving the slow model rewrite.

## Cost and stop rules

- **Estimate: about $1.50.** V10 cost about $1.29.
- **Credit before the run:** about $16.61, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.
