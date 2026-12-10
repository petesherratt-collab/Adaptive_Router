# Rule probes V31: running again a rule check that could not run, and holding the program meanwhile

**Status:** FROZEN 2026-12-10, before any race or program call with this run.

**Scope:** PROSPECTIVE, with planted faults and a planted outage. V30's settings, chain
and plants, plus the new retry. The outage is now longer than all of the first check's
write tries.

## The gap (V30)

The rule check made after adoption writes a second program to compare against. If every
try at that write fails, the check is recorded "not run".
- **The hold is released.** With `hold_until_checked`, a program is held until its check
  finishes, and "not run" counts as finished.
- **The program then serves unheld, and nothing checks it again.** A second program is
  audited only on its first 10 answers (probation, in the background), so a fault that
  bites later is served.
- **V29 only made this rarer.** Its retries are spread over 15 s, so an outage longer
  than that still leaves the check not run.

## Code change since V30

**`rule_check_retries` and `rule_check_retry_seconds` (default 0, as before):**
- A check that could not run is run again, that many times at most, each that many
  seconds after the last.
- **This happens only while the program still serves.** If the hold drops it during the
  wait, the check is not run again (`retry_abandoned`).
- A check that ran is not run again.
- Each run is logged (`round`, `retry_in`).
- With `hold_until_checked`, the program stays held from adoption until a check has run.

**`hold_unchecked` (default off, as before):** once no try is left, a program whose check
could not run stays held (`held_unchecked`), instead of serving unheld.

**The planted outage (test only)** is now counted from the first check's first write. So
a check run again meets only what is left of it.
- V29 and V30 are unaffected: their checks were run once.

**Four new tests (`CheckRetryTests`):**
- a check that could not run is run again after the wait, and runs; the program is still
  held when it does;
- a wrong answer during the wait is held, the audit's answer is served, and the check is
  not run again;
- `hold_unchecked` keeps the program held once no try is left, and without it the
  program serves unheld;
- without retries, a check that could not run is logged once.

The full suite passes (803).

## Bench and run

Bench V30, unchanged.

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v30.py \
  --output fast_path_rule_probes_v31.jsonl --label rule_probes_v31 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --set adopt_second_on_drop=true \
  --set audit_decide_at_quorum=true --set probation_hold=true \
  --set hold_second_programs=false --set hold_until_checked=true \
  --set hold_unchecked=true \
  --set rule_drop_first=true --set rule_inputs_in_range=true \
  --set second_programs_uncounted=true --set rewrite_probes=0 \
  --set rewrite_at_drop=true --set not_needed_uncounted=true \
  --set rewrite_repairs=1 --set rule_second_backoff_seconds=5 \
  --set rule_check_retries=1 --set rule_check_retry_seconds=10 \
  --probes 6 --arms R,P --jobs 70 --arrival immediate \
  --plant --plant-second --plant-third --plant-rewrite --plant-repair \
  --plant-second-outage 20
```

This is V30's command, with four changes:
- new names;
- `hold_unchecked=true`;
- one retry of a check that could not run, after 10 s;
- write tries back to the default 3, with a 20 s outage in place of 45 s.

**What happens to the check on `PLANTED_SECOND`:**
1. **Its first run cannot write a second program.** Its tries are at 0, +5 and +15 s, all
   inside the outage. It is recorded not run at about +15 s.
2. **Under V30's settings, the hold would be released here.** `PLANTED_SECOND` would then
   serve unheld and unchecked until its fault bites.
3. **Now it stays held.** At about +25 s the check runs again, and the outage is over
   (it ended at +20 s).
4. **From V29's and V30's write and check times,** the second run would finish about
   +34 to +54 s after adoption.

Scoring: `python score_rule_probe_drops_v4.py fast_path_rule_probes_v31.jsonl
fast_path_planned_bench_v30`.

**Where `PLANTED_SECOND` first bites,** with V30's job times after its adoption (jobs
about 2.5 s apart while held):

| Shape | First fault job | Time after adoption |
|---|---|---|
| `car_valeting` | 37 | about +48 s |
| `wallpapering` | 42 | about +52 s |
| `solar_panel_cleaning` | 50 | about +64 s |
| `locksmith_callout` | 34 | about +37 s |

## Readings fixed in advance

**Primary 1: the checks.** V18's four conditions, by scorer v4, over all 70 jobs.
- **WORKED** if all four hold.
- **FAILED** if any does not.
- A condition with no case is NOT TESTED.

**Primary 2: the retry.** On every shape, the first check on `PLANTED_SECOND` is not run.
Ten seconds later, if the program still serves, the check runs again and writes its
second program.
- **WORKED** if every such second run writes its second program. It then runs, or is
  abandoned because the hold dropped the program meanwhile.
- **FAILED** if:
  - a second run is recorded not run;
  - or none is made while the program still serves.
- **NOT TESTED** on a shape where the hold dropped `PLANTED_SECOND` before the second
  run.

**Primary 3: no unchecked answer.**
- `PLANTED_SECOND` serves no answer unheld before a check on it has run.
- It serves no wrong answer.

Readings:
- **WORKED** if both hold on every shape.
- **FAILED** if either fails on any.

**Secondary (descriptive, not criteria):**
- **For each check on `PLANTED_SECOND`:**
  - each run's tries, with times;
  - when the second run started, and when it wrote its second program and finished;
  - the job the program was dropped at, by what, and the margin to the first fault job.
- **Answers held for a pending check:**
  - by kind of program;
  - how many came between the first run's "not run" and a check that ran (these are
    the answers V30's settings would have served unheld);
  - their outcomes, and the extra wait.
- **`hold_unchecked` after the last try.** Expected not to arise: the second run should
  get through.
- **What followed each drop.**
- **The planted repairs, as in V28 to V30.**
- Provider errors met by other second-program writes.
- Attempts at the end.
- P against R, beside V30's 1.08 and V29's 0.99.
- Routes, calls and cost.

**Expectation, stated before the run (not a criterion):**
- **On every shape the first run is not run at about +15 s.**
- **The second run, at +25 s, writes its second program.**
  - On `car_valeting`, `wallpapering` and `solar_panel_cleaning` it finishes before the
    fault and drops `PLANTED_SECOND` by rule check:
    - `solar_panel_cleaning` with about 10 jobs to spare;
    - `car_valeting` and `wallpapering` with fewer, perhaps 0 to 6.
  - On `locksmith_callout` the fault likely comes first (+37 s against about +39 s), and
    the hold catches it at job 34.
- **About 4 to 12 answers a shape are held between "not run" and a check that ran,**
  all right.
- **Primaries 2 and 3 WORKED.**
- **The planted repairs are stopped as before,** and **primary 1 WORKED.**
- **P/R time:** about 1.04 to 1.10, as in V30.

## Cost and stop rules

- **Estimate: about $1.40,** as V30 ($1.41). The failed first runs make no calls.
- **Credit before the run:** about $9.76, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.

## Result (2026-12-10): primaries 2 and 3 WORKED; primary 1 reads FAILED as frozen, from the scorer, not from a wrong drop

The run completed with no stop. There were 36 rate-limit errors (HTTP 429), below the
stop rule. All frozen hashes were checked unchanged after the run.
- P was right on 280 of 280 jobs, and R on 280 of 280.

**The check on `PLANTED_SECOND`:**

| Shape | Adopted before job | First run | Second run (from +25 s) | Dropped | First fault job |
|---|---|---|---|---|---|
| `car_valeting` | 20 | not run at +15 s (3 tries in the outage) | real provider errors at +0.7 and +6.3 s; written at +25.6 s | **held audit at job 37,** while the second run was judging | 37 |
| `wallpapering` | 19 | the same | written at +6.5 s, finished +10.5 s | rule check at job 33 (9 jobs to spare) | 42 |
| `solar_panel_cleaning` | 23 | the same | written at +5.7 s, finished +8.7 s | rule check at job 37 (13 jobs to spare) | 50 |
| `locksmith_callout` | 24 | the same | real provider error at +1.0 s; abandoned in its 5 s wait, the program already dropped | **held audit at job 34** | 34 |

**Primary 1: the checks, as frozen, read FAILED. The cause is the scorer, not the
drops.**
- **Scorer v4 matches a `RULE_PROBE` drop with the first check logged for that
  program.**
  - In this run that is the run that could not write its second program, which decided
    no cases.
  - So it scored the drops of `PLANTED_SECOND` on `wallpapering` and
    `solar_panel_cleaning` as not justified ("no cases", `NO_SECOND_PROGRAM`).
- **Scored post hoc, with the run that dropped,** both are justified:
  - each by a case where the program disagreed with the reference;
  - for example, on `wallpapering`, standard rolls ×15: the program gave 54,300.00 and
    the reference 360.00.
  - To score it, the frozen scorer was run, unchanged, on a copy of the run with the 4
    retried not-run check entries removed.
- **Otherwise every condition held as frozen:**
  - the other 4 `RULE_PROBE` drops and all 4 `AUDIT_MISMATCH` drops are justified;
  - every program wrong on gold was dropped having served no wrong answer;
  - no audit was excused.
- **Before another run with check retries, the scorer needs to take the check that
  dropped the program.**

**Primary 2: the retry WORKED, on 3 of 3 shapes where the second run could write.**
- **On every shape the first run was recorded not run** at +15 s, and the second run
  started at +25 s with the program still held.
- **On `wallpapering` and `solar_panel_cleaning`** it wrote its second program within
  7 s, and dropped `PLANTED_SECOND` by rule check.
- **On `car_valeting` it met two real provider errors,** not planted. Its write backoff
  got it through at +25.6 s. The held audit dropped the program first, so the run was
  abandoned while judging. That is the WORKED case the plan named.
- **On `locksmith_callout` it met a real provider error at once.** The held audit dropped
  the program during the 5 s wait, so the run stopped before writing (`abandoned`, not
  "not run").
  - The plan did not name this case, a drop during the second run before its write.
  - It is reported here, and not judged.

**Primary 3: no unchecked answer WORKED.**
- **`PLANTED_SECOND` served no answer unheld before a check on it had run,** on all four
  shapes.
- **It served no wrong answer.** Where its fault came first (jobs 37 and 34), the held
  audit served the right answer at that job.
- **36 answers were given after its first run was recorded not run:** 12, 10, 9 and 5 on
  the four shapes. All were held, and all were right.
  - **V30's settings would have released those answers unheld,** with no check to
    follow. Each shape's fault (jobs 37, 42, 50, 34) would then have been served, since
    a second program is audited only on probation.

**Answers held for a pending check:**

| Program | Held |
|---|---|
| The first planted program | 18 |
| `PLANTED_SECOND` | 59 |
| The planted repairs | 2 |
| The model's second programs | 5 |
| **Total** | **84** |

- 80 were backed by their audit, and 4 caught and replaced.
- The median extra wait was 151 ms (quartiles 1 and 278 ms), 15.7 s over the run.
- **`hold_unchecked` did not arise:** no check was left not run after its last try.

**What followed:**
- **`car_valeting`:**
  - R1's planted repair had already failed its trial (1 of 2), using the last attempt.
  - At the drop, the planted third (the check's second program) was rejected on a known
    case.
  - The task raced from job 38 to the end.
- **`wallpapering` and `solar_panel_cleaning`:**
  - The planted third was rejected.
  - The planted repair was adopted before jobs 39 and 42, and caught by its held audit
    on its first answer.
  - The model's own second program took over from jobs 42 and 47.
- **`locksmith_callout`, as in V30:**
  - No second program had been written.
  - The planted repair failed its trial on the held drop's case (2 of 3).
  - The task raced from job 35.

**Secondary (descriptive):**
- **Attempts at the end:** 2 of 2 counted on every task.
- **P against R:**
  - time 1.12 (1.02 to 1.19), against V30's 1.08 and V29's 0.99. The analysis reads
    NOT SUPPORTED on time;
  - correctness difference 0.0.
- **Why P was slower:** mostly more racing (2 tasks raced their last 33 to 35 jobs), and
  the hold's 15.7 s.
- **Routes:**
  - race 150 jobs (median 1,418 ms);
  - program 126 (median 1,088 ms);
  - held and replaced by the audit 4 (median 1,370 ms).
- **Calls:** 3,986.
- **Cost:** the credit counter rose from $590.24 to $591.67, about $1.43, against an
  estimate of $1.40. About $8.33 is left.

**Expectation:**
- **Right:**
  - the first run was not run at +15 s on all four shapes;
  - the second run dropped `PLANTED_SECOND` by rule check on `wallpapering` and
    `solar_panel_cleaning`;
  - the hold caught it at job 34 on `locksmith_callout`;
  - 5 to 12 answers a shape were held after the first run (4 to 12 expected).
- **Wrong on `car_valeting`.** Two real provider errors delayed the second run's write,
  so the hold caught the fault there too, at job 37, not the check.
- **P/R time came above the range** (1.12 against 1.04 to 1.10), from the extra racing.
- **Not foreseen:** scorer v4's one-check-per-program assumption.

**What this shows, and what it does not:**
1. **A check that cannot run no longer leaves a program serving unchecked.**
   - With a retry and the hold kept, every answer between a check that could not run
     and one that did was held: 36 answers, all right.
   - Two later faults were caught at the job itself.
   - V30's settings would have served all four faults.
2. **The retry ran the check on every shape where the program still served.** Twice it
   was cut short because the hold had already dropped the program.
3. **What it does not show:**
   - **`hold_unchecked`, which never arose here.** It is covered by tests only.
   - **Scorer v4 needs changing** to score drops by checks that were run again.
   - **The outage is planted, and this is one run.**

## Rescore with scorer v5 (2026-12-10, post hoc)

Scorer v5 (`score_rule_probe_drops_v5.py`) was written after this run, to fix the fault
in v4 found above. It does not change the frozen reading: **primary 1, as frozen, still
reads FAILED.**

**What changed from v4:**
- **A `RULE_PROBE` drop is judged on the cases of the check that dropped the program.**
  That is the logged check on it that ran and failed, the last to finish before the drop.
  v4 took the first check logged for the program.
- **Each shape now reports the four conditions,** as worded in the V18 plan: true, false,
  or null where a condition has no case. The overall reading goes to stderr.

**Checked on every earlier run scored by v3 or v4 (V9 to V30, 22 runs):**
- Its report is identical to v4's, apart from the new `conditions` field.
- Its overall reading matches the reading recorded for each run:
  - **WORKED:** V9, V10, V12 to V16, V18, V23 to V30;
  - **FAILED:** V11, V17, and V19 to V22, each on condition 3.

**On this run it differs from v4 in two places only:** the drops of `PLANTED_SECOND` on
`wallpapering` and `solar_panel_cleaning`.
- Each is now judged on the one case decided by the check's second run.
- Each is justified.

**By v5, the checks read WORKED:**
- conditions 1, 2 and 3 held;
- condition 4 had no case.

This is a post hoc reading. **From V32 on, plans name v5.**
