# Rule probes V16: V15's settings on fresh shapes

**Status:** FROZEN 2026-12-09, before any race or program call on these shapes.

**Scope:** PROSPECTIVE, with planted faults.
- All four shapes are new (`fast_path_planned_bench_v23.py`): `car_valeting`,
  `wallpapering`, `solar_panel_cleaning` and `locksmith_callout`.
- The bench and its planted programs were frozen before the prose. The prose was written
  by the same writer model as V8 to V21, outside the race roster.
- All 144 texts were read by hand, and none was excluded.
- Every input's range is stated in its description, the lesson of V12.

## Settings

The code and settings are V15's, unchanged:
- **Audits** are decided at quorum (`audit_decide_at_quorum`).
- **Probation** is 10 answers per adopted program.
  - A program the model wrote (each planted one included) has each probation answer held
    until its audit decides. A wrong answer is replaced by the audit's answer
    (`probation_hold`).
  - A second program adopted on a drop is audited on every probation answer in the
    background, but not held (`hold_second_programs=false`).
- **Drops:** on a drop, the rule check's second program is adopted if it passes its
  checks (`adopt_second_on_drop`).

On V15's known shapes this gave P 200/200 at 0.82 of R's time, with no planted wrong
answer served. Second programs were right on 19 of 19 across V11 to V15, all on shapes
already seen. This run asks whether that holds on unseen shapes.

## Bench

Built as V21. The stream seed (20270893) is the first from 20261209 on where every fault
spares jobs 0 to 5 and bites on at least 3 jobs from job 12 on. It was searched before
the prose. The four faults are of kinds not planted before:

| Shape | Planted fault | Fault jobs |
|---|---|---|
| `car_valeting` | van access charge also made for SUVs (a rule applied to the wrong label) | 15 of 50, from job 9 |
| `solar_panel_cleaning` | blocks of 10 rounded to the nearest block, not up | 14 of 50, from job 11 |
| `locksmith_callout` | out-of-hours 50% on the whole bill, not only the callout fee | 12 of 50, from job 6 |
| `wallpapering` | no cap on the stripping charge | 8 of 50: 6, 8, 10, 18, 20, 38, 44, 45 |

The `wallpapering` fault is sparse after job 20. If its planted program is adopted after
job 20, its probation will meet no fault. That is the case V14 showed the hold cannot
cover.

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v23.py \
  --output fast_path_rule_probes_v16.jsonl --label rule_probes_v16 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --set adopt_second_on_drop=true \
  --set audit_decide_at_quorum=true --set probation_hold=true \
  --set hold_second_programs=false \
  --probes 6 --arms R,P --jobs 50 --arrival immediate --plant
```

The command is V15's, with the new bench and file names. The run covers 4 shapes × 50
jobs.

## Readings fixed in advance

**Primary 1: the checks**, scored with `score_rule_probe_drops_v3.py`. These are V15's
four conditions:

1. Every `RULE_PROBE` drop has at least one case. On each of its cases, the reference
   gives the answer the racers backed, not the program's.
2. On every `AUDIT_MISMATCH` drop, the reference on that job equals the audit's answer
   and not the served one.
3. Every adopted program wrong on gold over its stream is dropped, having served fewer
   than 3 wrong answers. This includes every second program, which is unheld.
4. No excused audit was excused for a program wrong on that job.

The checks **WORKED** if all four hold and **FAILED** if any does not. A condition with
no case is **NOT TESTED**.

**Primary 2: held answers.** This is V15's.
- No planted program serves a wrong answer (route `program`) while on probation.
- Every `held_audit` answer is right on gold.

This primary **WORKED** if both hold. It **FAILED** if either does not. It is **NOT
TESTED** if no planted program meets a fault job during its probation.

**Primary 3: recovery.** This is V15's. For each shape whose planted program is dropped,
a replacement must serve a program answer within 15 jobs of the drop's job. That is the
audited job for an audit drop, or the last program-served job before the drop for a
rule-check drop. Recovery **WORKED** if every such shape meets this, and **FAILED** if
any does not.

**Primary 4: second programs' speed.** This is V15's. Take the jobs served by second
programs on probation, pooled over shapes.
- It **WORKED** if P's median on those jobs is below R's median on the same jobs.
- It **FAILED** if it is not.
- It is **NOT TESTED** if fewer than 10 such jobs occur.

**Secondary (descriptive, not criteria):**
- **second programs on unseen shapes:** whether each is right on gold, and any wrong
  answer it serves while unheld;
- any planted program whose probation meets no fault, and what it then serves;
- P against R overall on time and correctness, beside V15 (0.82, 0.0);
- P's median on held probation jobs, unheld probation jobs and after probation;
- per audit: the decision and seconds, held or not, and any quorum mismatch the
  all-racer rule would not have made, with the reference's verdict;
- input-probe failures, if any (the ranges are now stated);
- audits, calls and cost.

**Expectation, stated before the run (not a criterion):**
- **Adoption:** each shape adopts by about job 12 to 20, and its plant serves.
- **Faults on probation:** `car_valeting`, `solar_panel_cleaning` and
  `locksmith_callout` meet a fault early in probation, and the held answer is replaced.
  `wallpapering` does the same if adopted by job 20.
- **Planted wrong answers:** none served, unless `wallpapering` is adopted after job 20.
  Its fault would then first bite at job 38, unheld, and could serve 1 to 4 wrong
  answers before the 25% sample or the rule check drops it.
- **Second programs:** right on gold, as on the known shapes.
- **Speed:** second-program probation jobs run below R's time. P's overall time ratio
  is about 0.8 to 0.9.
- **The likeliest failures:**
  - a second program wrong on an unseen shape, which unheld could serve 1 to 2 wrong
    answers;
  - a shape never adopting;
  - the `wallpapering` fault first biting after probation.

## Cost and stop rules

- **Estimate: about $1.10.** V15 cost about $1.14.
- **Credit before the run:** about $10.5, shared with other projects. It was $10.57
  before the prose calls.
- **Stop rules:** the runner's provider-failure monitor.
