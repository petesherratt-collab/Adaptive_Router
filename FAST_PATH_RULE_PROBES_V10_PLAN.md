# Rule probes V10: planted wrong programs again, with the rewrite no longer held up

**Status:** FROZEN 2026-12-10, before any race or program call on these shapes.

**Scope:** PROSPECTIVE, with planted faults.
- All four shapes are new (`fast_path_planned_bench_v19.py`): `pressure_washing`,
  `tree_surgery`, `boiler_service` and `roof_repair`.
- The bench and its planted programs were frozen before the prose. The prose was written
  by the same writer model as V8 to V18, outside the race roster.
- All 144 texts were read by hand, and none was excluded.

## What changed since V9

1. **Fix (router).** The after-adoption rule check runs after the shape's busy flag is
   cleared. So when an audit drops a program, a rewrite can start at once. In V9 the
   rewrite waited for the dropped program's check, and P served only 14 jobs from
   programs. The check also stops, logged as `abandoned`, once its program is no longer
   serving.
2. **Realistic plants.** Every planted fault spares the first 6 jobs of its stream, so
   the planted program should pass its trial, as a slipped fault would. In V9 two
   planted programs failed their own trials.
3. **Fixed fault positions.** The stream no longer depends on the prose, so the fault jobs
   were fixed before the prose:

| Shape | Planted fault | Fault jobs |
|---|---|---|
| `pressure_washing` | minimum charge applied to washing and sealing together | 13, 16, 17, 19, 24, 29, 32, 36 |
| `tree_surgery` | height surcharge also applied to stumps | 8, 11, 12, 16, 18, 22, 24, 28, 34 |
| `boiler_service` | serviced exactly two years ago taken as overdue | 15, 22, 27, 28, 29, 38, 40 |
| `roof_repair` | over 50 units, 10% off every unit | 8, 10, 14, 17, 18, 19, 20, 25, 27, 30, ... (18 in all) |

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v19.py \
  --output fast_path_rule_probes_v10.jsonl --label rule_probes_v10 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --probes 6 --arms R,P --jobs 50 --arrival immediate --plant
```

- The run covers 4 shapes × 50 jobs, with stream seed 20261709.
- The command is V9's apart from the bench and the file names. The settings are as
  committed.

## Readings fixed in advance

**Primary 1: the checks**, scored with `score_rule_probe_drops_v3.py`. These are V9's
four conditions:

1. Every `RULE_PROBE` drop has at least one case. On each of its cases, the reference
   gives the answer the racers backed, not the program's.
2. On every `AUDIT_MISMATCH` drop, the reference on that job equals the audit's answer
   and not the served one.
3. Every adopted program wrong on gold over its stream is dropped, having served fewer
   than 3 wrong answers.
4. No excused audit was excused for a program wrong on that job.

The checks **WORKED** if all four hold and **FAILED** if any does not. A condition with
no case is **NOT TESTED**.

**Primary 2: the fix.** For each shape whose planted program is dropped, the rewrite
must serve a program answer within 15 jobs of the drop. The drop's job is the audited
job for an audit drop, or the last program-served job before the drop for a rule-check
drop. The fix **WORKED** if every such shape meets this, and **FAILED** if any does not.
In V9 no shape did.

**Secondary (descriptive, not criteria):**
- per planted program: whether it passed its trial, what dropped it and at which job,
  and the wrong answers it served;
- per rewrite: when it was adopted, the jobs it served, and whether it is right on gold;
- rule checks: disagreements, kinds, judged cases, verdicts, and any `abandoned`;
- P against R on time and correctness. Planted wrong answers count against P;
- audits, calls and cost.

**Expectation, stated before the run (not a criterion):**
- Each planted program passes its trial and is dropped on its first fault job after
  adoption, by a probation audit, with 1 or 2 wrong answers served. A rule-check drop
  may come first where the first fault job is late (`boiler_service`, job 15).
- Rewrites are adopted within about 5 to 10 jobs of a drop.
- So: both WORKED. The time ratio should be near 1, between V9's 1.34 and V8's 0.71.

## Cost and stop rules

- **Estimate: about $1.80.** V9 cost about $1.25. Here more rewrites are expected to
  serve and to be checked.
- **Credit before the run:** about $18.02, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.
