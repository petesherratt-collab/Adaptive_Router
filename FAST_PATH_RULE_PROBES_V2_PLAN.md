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

## Result (2026-12-10): NOT SUPPORTED (both bounds just missed); rule probes: no false drop, fault part NOT TESTED

The run completed with no stop. All frozen hashes were checked unchanged after the run.

| | R (race) | P (write once, rule probes after adoption) |
|---|---|---|
| Right | 197/200 | 197/200 |
| Median time | 1,668 ms | 1,091 ms |

- **Time:** P took **0.65 of R's time (0.55 to 1.04)**. The upper bound is just above 1.0,
  so the time criterion was not met.
- **Correctness:** **0.0 points (−4.0 to +3.0)**. The lower bound is below −2, so this
  criterion was not met either. With 4 shape clusters the interval follows the worst
  shape: P lost 3 `car_wash` jobs and R lost 2 `tutor_fees` jobs and 1 `coach_hire` job.
- **Decision: NOT SUPPORTED.**

**Rule probes after adoption (secondary):**
- **No false drop: met.** No program was dropped with reason `RULE_PROBE`. All five
  rule checks found 0 disagreements.
- **Wrong program dropped before 3 wrong answers: NOT TESTED.** No adopted program was
  wrong on gold. The four final programs are right on all 50 jobs of their streams. The
  first `car_wash` program is not kept (the runner keeps no store for arm P), but all 8
  answers it served match the reference under the label it was given.
- **The `car_wash` check was blind.** Its only input besides the note is a list of
  vehicle types, and the generator only reuses strings seen in the example. The example
  held two cars, so all 21 generated cases were lists of cars: no suv, no van, and never
  the three-van discount. The other three shapes got 600 cases each.

**Speed came back, as intended:**

| Shape | First program job (V9: 11 to 15; V1: 24, 26, 48, never) | Program answers |
|---|---|---|
| car_wash | 16 | 19 |
| tutor_fees | 17 | 33 |
| coach_hire | 20 | 30 |
| cake_order | 16 | 34 |

- 116 of 200 jobs were served by a program, against 55 in V1. Their median was 887 ms,
  and 114 of 116 were right.
- From each shape's first program job on, P's median was 920 ms against R's 1,674 ms.
- The jobs served while each rule check ran were not recorded.

**Why accuracy missed: readings, not programs.**
- Both of P's program-served errors (`car_wash` jobs 17 and 20) were reading errors.
  Notes asking for "a full interior clean and vacuum" and "full detailing" were read as
  `deluxe`, not `valet`. The program priced the label it was given correctly.
- An audit then caught the mismatch and dropped the first `car_wash` program
  (`AUDIT_MISMATCH`) for a reading error, not a program error. The rewrite came at job
  39, so jobs 24 to 38 went back to the race.
- P's third error (job 36) was race-served.
- R's errors: two `tutor_fees` fees ending in half a penny were rounded down (455.62,
  not 455.63). Its `coach_hire` error used the note's "30 members" in place of the
  passengers input (16), the confound named in the plan. P's programs made neither
  mistake. `cake_order`: no errors in either arm.

**Descriptive:**
- Attempts: 5 adopted, 1 rejected (the first `coach_hire` program failed its trial).
- Audits: checked 66, inconclusive 14, mismatches 1 (the reading error above).
- Flag: unflagged 193/193 right; flagged 4/7.
- Calls: P 1,661, R 1,000.
- **Cost:** credit fell from $13.34 to $11.67, about $1.67, against an estimate of $2.

**Expectation:** roughly right on speed (it predicted 0.6, and adoption near V9's) and
on no false drop. It did not foresee that both bounds would miss.

**What this shows:**
1. Moving the check after adoption restored most of V9's speed (0.65 against 1.22),
   and the order fix removed the false rejection.
2. The rule check still has not met a real fault prospectively.
3. It is blind on list-of-string inputs. Generated lists should draw on every value
   the task description names (here car, suv and van), not only those in the example.
4. An audit mismatch drops the program even when the cause is the reading step. A
   mismatch whose program answer equals the reference under the audited label is a
   reading disagreement, and could be kept apart from a program fault.

Neither 3 nor 4 is tested here.

Files: `fast_path_rule_probes_v2.jsonl` (`9fdae3580a5df503002e900756c1500a3f04ee695e50f4b7271bf037785c4f48`) and
`fast_path_rule_probes_v2_analysis.json` (`537652f3994a0a4d0f9fc0c68031da70095688cbf592f17188a1fd12885dcc4c`).
