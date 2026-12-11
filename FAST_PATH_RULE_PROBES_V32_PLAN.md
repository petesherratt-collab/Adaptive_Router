# Rule probes V32: a program whose rule check never runs stays held

**Status:** FROZEN 2026-12-11, before any race or program call with this run.

**Scope:** PROSPECTIVE, with planted faults and a planted outage. V31's settings, chain
and plants. The outage now outlasts both runs of the check, so `hold_unchecked` is
exercised.

## The gap (V31)

**`hold_unchecked` never arose in V31.**
- If every run of a program's rule check fails to write its second program, the program
  stays held (`hold_unchecked`) instead of serving unheld.
- In V31 every second run either got through or was cut short by the hold, so the
  setting was covered only by tests.
- **Without it,** a program whose check never runs serves unheld once its last run
  fails. Nothing checks it again, and a second program is audited only on probation.

## Code change since V31

None.
- `hold_unchecked`, `rule_check_retries` and the planted outage are as in V31.
- **The scorer is now v5** (`score_rule_probe_drops_v5.py`). It judges each `RULE_PROBE`
  drop by the check that dropped the program, and reports the four conditions. On V9 to
  V30 it gives v4's report.
- The full suite passes (803).

## Bench and run

Bench V30, unchanged.

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v30.py \
  --output fast_path_rule_probes_v32.jsonl --label rule_probes_v32 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --set adopt_second_on_drop=true \
  --set audit_decide_at_quorum=true --set probation_hold=true \
  --set hold_second_programs=false --set hold_until_checked=true \
  --set hold_unchecked=true \
  --set rule_drop_first=true --set rule_inputs_in_range=true \
  --set second_programs_uncounted=true --set rewrite_probes=0 \
  --set rewrite_at_drop=true --set not_needed_uncounted=true \
  --set rewrite_repairs=1 --set rule_second_backoff_seconds=5 \
  --set rule_check_retries=1 --set rule_check_retry_seconds=5 \
  --probes 6 --arms R,P --jobs 70 --arrival immediate \
  --plant --plant-second --plant-third --plant-rewrite --plant-repair \
  --plant-second-outage 60
```

This is V31's command, with three changes:
- new names;
- the retry wait cut from 10 s to 5 s;
- the outage raised from 20 s to 60 s.

**What happens to the check on `PLANTED_SECOND`:**
1. **First run:** tries at 0, +5 and +15 s. It is recorded not run at about +15 s.
2. **Second run, from +20 s:** tries at +20, +25 and +35 s, all inside the outage. It is
   recorded not run at about +35 s.
3. **No try is left.** The program stays held (`held_unchecked`).

The shorter wait brings that point forward from +40 s, so the fault bites after it on
more shapes.

Scoring: `python score_rule_probe_drops_v5.py fast_path_rule_probes_v32.jsonl
fast_path_planned_bench_v30`.

**When `PLANTED_SECOND`'s fault first bites, after its adoption:**

| Shape | First fault job | In V30 | In V31 |
|---|---|---|---|
| `car_valeting` | 37 | +49.6 s | +42.7 s |
| `wallpapering` | 42 | +52.5 s | +56.1 s |
| `solar_panel_cleaning` | 50 | +64.0 s | +62.0 s |
| `locksmith_callout` | 34 | +38.5 s | +25.0 s |

## Readings fixed in advance

**Primary 1: the checks.** V18's four conditions, by scorer v5, over all 70 jobs.
- **WORKED** if all four hold.
- **FAILED** if any does not.
- A condition with no case is NOT TESTED.

**Primary 2: `hold_unchecked`.** Take each shape where `PLANTED_SECOND` still serves when
its check's second run is recorded not run.
- The check is logged `held_unchecked`.
- Every later answer of the program is held, until it is dropped.

Readings:
- **WORKED** if that holds on every such shape.
- **FAILED** if, on any such shape, an answer of the program is served unheld after that
  point.
- **NOT TESTED** on a shape where the program was dropped before its second run ended.

**Primary 3: `PLANTED_SECOND` serves no wrong answer,** on any shape.
- **WORKED** if it serves none.
- **FAILED** if it serves one.

**Secondary (descriptive, not criteria):**
- **For each check on `PLANTED_SECOND`:**
  - both runs' tries, with times;
  - when the program was dropped, by what, and at which job;
  - the answers held after the second run was recorded not run.
- **Answers held for a pending check:** by kind of program, their outcomes, and the
  extra wait.
- **What followed each drop.** No second program is written by these checks, so there
  is no third program.
- **The planted repairs, as in V28 to V31.**
- Provider errors met by other second-program writes.
- Attempts at the end.
- P against R, beside V31's 1.12 and V30's 1.08.
- Routes, calls and cost.

**Expectation, stated before the run (not a criterion):**
- **On every shape:** the first run is not run at about +15 s, and the second at about
  +35 s.
- **On `car_valeting`, `wallpapering` and `solar_panel_cleaning`,** the fault comes after
  +35 s.
  - `PLANTED_SECOND` is then held unchecked.
  - The held audit catches it at its first fault job (37, 42, 50), and serves the right
    answer.
- **On `locksmith_callout` it may come before or after +35 s.**
  - If before, the hold catches it during the second run, and primary 2 is NOT TESTED
    there.
- **Primaries 2 and 3 WORKED,** primary 2 on 3 or 4 shapes.
- **The planted repairs are stopped as before,** and **primary 1 WORKED.**
- **After each drop, no second program is ready.** The task goes on with the rewrite
  started at the drop, or races.
- **P/R time:** about 1.08 to 1.15. More tasks may race to the end.

## Cost and stop rules

- **Estimate: about $1.40,** as V31 ($1.43). The failed runs make no calls.
- **Credit before the run:** about $8.33, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.

## Result (2026-12-11): all three primaries WORKED; `PLANTED_SECOND` was held unchecked on all four shapes and caught at its first fault job each time

The run completed with no stop. There were 32 rate-limit errors (HTTP 429), below the
stop rule. All frozen hashes were checked unchanged after the run.
- P was right on 280 of 280 jobs, and R on 280 of 280.

**The check on `PLANTED_SECOND`:**

| Shape | Adopted before job | First run | Second run | Answers after the second run, all held | Dropped |
|---|---|---|---|---|---|
| `car_valeting` | 16 | not run, +15 s | not run, +35 s, `held_unchecked` | 8 (jobs 30 to 37) | held audit, job 37 (first fault) |
| `wallpapering` | 16 | the same | the same | 12 (31 to 42) | held audit, job 42 (first fault) |
| `solar_panel_cleaning` | 17 | the same | the same | 18 (33 to 50) | held audit, job 50 (first fault) |
| `locksmith_callout` | 16 | the same | the same | 3 (32 to 34) | held audit, job 34 (first fault) |

**Primary 1: the checks WORKED** (scorer v5).
- Condition 1 held: all 4 `RULE_PROBE` drops are justified (those of the first planted
  programs).
- Condition 2 held: all 6 `AUDIT_MISMATCH` drops are justified.
- Condition 3 held: every program wrong on gold was dropped having served no wrong
  answer.
- Condition 4 had no case.

**Primary 2: `hold_unchecked` WORKED, on 4 of 4 shapes.**
- On every shape, both runs of the check on `PLANTED_SECOND` were recorded not run, at
  +15 s and +35 s. The second was logged `held_unchecked`.
- Every later answer of the program was held, until the held audit dropped it.
  `locksmith_callout` counts too: its `PLANTED_SECOND` was adopted earlier than in V31
  (before job 16, against 24), so its fault came after +35 s.

**Primary 3: `PLANTED_SECOND` served no wrong answer WORKED.**
- On each shape the held audit caught it at its first fault job, and served the right
  answer.
- 41 answers were given after the check's last run was recorded not run, and all were
  right.
- **Without `hold_unchecked`,** those 41 would have gone out unheld, with no check to
  follow. Each shape's fault would then have been served.

**Answers held for a pending check: 129.**
- 123 were backed by their audit, and 6 caught and replaced (4 `PLANTED_SECOND`, 2
  planted repairs).
- The median extra wait was 125 ms (quartiles 0 and 297 ms, at most 0.7 s), 23.0 s over
  the run.

**What followed each drop:**
- No second program had been written by the failed checks, so none was offered.
- **On `car_valeting` and `wallpapering`:**
  - The rewrite started at the drop was repaired into the planted repair. It passed its
    trial of 3: the held drop's case does not show its slip.
  - It was adopted before jobs 41 and 48, and caught by its held audit at jobs 43 and
    49.
  - The model's own second program took over from jobs 46 and 53.
- **On `solar_panel_cleaning` and `locksmith_callout`:**
  - The planted repair failed its trial, 2 of 3, on the held drop's case.
  - The tasks raced from jobs 51 and 35.
- Every other check wrote its second program at the first try.

**Secondary (descriptive):**
- **Attempts at the end:** 2 of 2 counted on every task.
- **P against R:**
  - time 1.14 (1.07 to 1.21), against V31's 1.12, V30's 1.08 and V29's 0.99. The
    analysis reads NOT SUPPORTED on time;
  - correctness difference 0.0.
- **The holds take P's program answers to R's speed:**
  - P's program answers had a median of 1,126 ms, against R's 1,106 ms. In V29, before
    the holds, they had a median of 919 ms against R's 1,102.
  - Here 129 of the 159 program answers were held. The planted outages kept checks
    pending for most of `PLANTED_SECOND`'s life.
- **Routes:**
  - race 115 jobs (median 1,440 ms);
  - program 159 (median 1,126 ms);
  - held and replaced by the audit 6 (median 1,519 ms).
- **Calls:** 4,197.
- **Cost:** the credit counter rose from $591.69 to $593.17, about $1.49, against an
  estimate of $1.40. About $6.83 is left.

**Expectation:**
- Right on all three primaries, and on both runs not run at +15 s and +35 s.
- Right on the held audit catching `PLANTED_SECOND` at its first fault job on
  `car_valeting`, `wallpapering` and `solar_panel_cleaning`.
- **`locksmith_callout` was tested too.** It was expected as possibly NOT TESTED.
- **P/R time within the range** (1.14 against 1.08 to 1.15).

**What this shows, and what it does not:**
1. **With `hold_unchecked`, a program whose check never runs serves no answer unheld.**
   Each of the four was caught at the first job its fault bit.
2. **The hold's own cost per answer stays small,** a median of 125 ms. But it adds up:
   - P's program answers lost their speed edge over racing;
   - P/R time has risen with each step, from 0.99 (V29) to 1.14.
3. **What it does not show:**
   - **The cost of holding a right program indefinitely.** Every program held unchecked
     here was wrong and was dropped at its fault. A right one would be held, and
     audited, for the rest of the run.
   - **The outages are planted, and this is one run.**
