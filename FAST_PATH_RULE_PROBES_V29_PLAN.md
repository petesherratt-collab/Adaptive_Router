# Rule probes V29: retrying the second program's write after a provider error

**Status:** FROZEN 2026-12-10, before any race or program call with this run.

**Scope:** PROSPECTIVE, with planted faults and a planted outage. V28's settings, chain
and plants, plus the retry, and a test-only provider outage on the check it should fix.

## The gap (V28)

A rule check made after adoption writes its own second program to compare against. If
three tries in a row all fail, the check is recorded "not run", and the program keeps
serving. That rule dates from V5, where dropping instead threw out a right program.
- **The tries do not wait.** The provider layer makes one attempt per call
  (`maximum_attempts` 1), so a burst of rate limits takes all three.
- **In V28, on `wallpapering`:** the check on `PLANTED_SECOND` got three provider errors
  in 2 s. The program served 22 answers unchecked and unheld (second programs are not
  held). It gave a wrong answer at job 42, where its fault first bit, before a background
  audit caught it.

## Code change since V28

**`rule_second_backoff_seconds` (default 0, as before):**
- After a provider error (`REMOTE_ERROR`), the next write of the second program waits
  this many seconds times the tries so far. With 5 and 3 tries, the waits are 5 s, then
  10 s.
- After an invalid reply, the next try is at once, as before. The provider answered.
- Before each retry the check asks whether the program still serves. If it does not,
  the check stops (`abandoned`), as it does before the first write.
- Each try is logged (`second_tries`: when, and the outcome).

**`plant_second_write_outage` (test only, default unset):** in the check on the planted
second program, writes of its own second program fail, as a provider error would and
without a call, for this many seconds from the first write.
- Runner flag: `--plant-second-outage SECONDS` (needs `--plant-second`).
- A plain rerun would likely not meet a provider error where it matters: one check of
  about ten in V28 did. The outage makes every shape meet one.

**Five new tests (`SecondWriteRetryTests`):**
- without backoff, a short outage leaves no second program;
- with backoff, the write is retried after the outage, the waits growing;
- an invalid reply is retried at once;
- a program dropped during the wait is not checked;
- in a run, without backoff the outage leaves the check not run, and with backoff the
  check runs.

The full suite passes (793).

## Bench and run

Bench V30, unchanged.

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v30.py \
  --output fast_path_rule_probes_v29.jsonl --label rule_probes_v29 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --set adopt_second_on_drop=true \
  --set audit_decide_at_quorum=true --set probation_hold=true \
  --set hold_second_programs=false \
  --set rule_drop_first=true --set rule_inputs_in_range=true \
  --set second_programs_uncounted=true --set rewrite_probes=0 \
  --set rewrite_at_drop=true --set not_needed_uncounted=true \
  --set rewrite_repairs=1 --set rule_second_backoff_seconds=5 \
  --probes 6 --arms R,P --jobs 70 --arrival immediate \
  --plant --plant-second --plant-third --plant-rewrite --plant-repair \
  --plant-second-outage 4
```

This is V28's command, with new names, `rule_second_backoff_seconds=5` and a 4 s outage.
The outage is twice the 2 s that V28's three failed tries took.
- **Without the backoff:** all three tries fall inside the outage, and every
  `PLANTED_SECOND` check is not run. The new run-level test shows this.
- **With it:** the second try comes at +5 s, after the outage.

Scoring: `python score_rule_probe_drops_v4.py fast_path_rule_probes_v29.jsonl
fast_path_planned_bench_v30`.

**Where `PLANTED_SECOND` first serves a wrong answer if unchecked:** at jobs 37, 42, 50
and 34 (`car_valeting`, `wallpapering`, `solar_panel_cleaning`, `locksmith_callout`).
In V27 and V28 its check:
- wrote its second program 6 to 18 s after starting;
- finished 8.5 to 25 s after starting;
- dropped it at jobs 19 to 31.

## Readings fixed in advance

**Primary 1: the checks.** V18's four conditions, by scorer v4, over all 70 jobs.
- **WORKED** if all four hold.
- **FAILED** if any does not.
- A condition with no case is NOT TESTED.

**Primary 2: the retry.** On every shape, the rule check on `PLANTED_SECOND` meets the
planted outage. It retries its write after the wait, gets its second program, and runs.
- **WORKED** if all four run.
- **FAILED** if any is recorded "not run" while its program still serves.
- A check abandoned because its program was dropped first is reported, and NOT TESTED
  for that shape.

**Primary 3: `PLANTED_SECOND` serves no wrong answer.** On every shape it is dropped
before its fault first bites, as in V24 to V27.
- **WORKED** if it serves no wrong answer on any shape.
- **FAILED** if it serves one on any.

**Secondary (descriptive, not criteria):**
- **For each check on `PLANTED_SECOND`:**
  - its tries, with times and outcomes;
  - when its second program was written and when it finished, beside V27 and V28;
  - the job it dropped the program at, and the margin to the first job its fault bites.
- **Provider errors met by any other second-program write,** and whether the backoff
  got past them.
- **The planted repairs, as in V28:** what stopped each one, and what followed.
- Attempts at the end.
- P against R, beside V28's 1.00 and V27's 0.93.
- Calls and cost.

**Expectation, stated before the run (not a criterion):**
- **On every shape the first try meets the outage, and the second, at +5 s, gets
  through.**
  - The second program is written about 5 s later than in V27 and V28 (at about +11 to
    +23 s).
  - `PLANTED_SECOND` is dropped about 2 jobs later than there, at about jobs 21 to 33,
    still before its fault first bites (jobs 34 to 50).
  - **Primaries 2 and 3 WORKED.**
- **The planted repairs are stopped as in V28,** by the held audit or the trial, with no
  wrong answer served. Which, depends on the trial examples. **Primary 1 WORKED.**
- **P/R time:** about 0.95 to 1.05, depending on how many tasks race to the end.

## Cost and stop rules

- **Estimate: about $1.45.** V28 cost about $1.39. The retry adds no calls (the planted
  failures make none), and the check that runs adds about 20 calls on one shape.
- **Credit before the run:** about $12.58, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.

## Result (2026-12-10): all three primaries WORKED; every check outlasted its outage, but one dropped `PLANTED_SECOND` a single job before its fault

The run completed with no stop. There were 37 rate-limit errors (HTTP 429), below the
stop rule. All frozen hashes were checked unchanged after the run.
- P was right on 280 of 280 jobs, and R on 280 of 280.

**Each check on `PLANTED_SECOND`:**

| Shape | First try | Retry (from +5 s) written | Check finished | Disagreements | Dropped at job | First wrong job | Margin |
|---|---|---|---|---|---|---|---|
| `car_valeting` | outage | +14.7 s | +26.8 s | 200 | 28 | 37 | 9 jobs |
| `wallpapering` | outage | +22.1 s | +28.5 s | 423 | 32 | 42 | 10 jobs |
| `solar_panel_cleaning` | outage | +13.3 s | +16.1 s | 246 | 29 | 50 | 21 jobs |
| `locksmith_callout` | outage | +11.4 s | +19.0 s | 210 | 33 | 34 | **1 job** |

Times are from the check's start, made when `PLANTED_SECOND` was adopted. In V27 and V28
these checks wrote their second program at +5.6 to +17.7 s and finished at +8.5 to
+25.0 s.

**Primary 1: the checks WORKED.**
- Condition 1 held: all 8 `RULE_PROBE` drops are justified by their case.
- Condition 2 held: all 3 `AUDIT_MISMATCH` drops are justified. All three are of planted
  repairs.
- Condition 3 held: every program wrong on gold was dropped having served no wrong
  answer.
- Condition 4 held: no audit was excused.

**Primary 2: the retry WORKED, 4 of 4.**
- Every check on `PLANTED_SECOND` met the outage on its first write.
- It waited 5 s, and its second try wrote the second program, at +11.4 to +22.1 s. That
  write took 6.4 to 17.1 s, as `wallpapering`'s always do (+17.7 s in V27).
- Every check then ran: 200 to 423 disagreements, and a drop by rule check.
- **None was recorded not run.**

**Primary 3: `PLANTED_SECOND` served no wrong answer WORKED,** on all four shapes. It
was dropped at jobs 28 to 33, before its fault first bit at jobs 34 to 50.

**But `locksmith_callout`'s margin was one job.** The retry delays a check by at least
its wait, and a second program is not held meanwhile.
- `PLANTED_SECOND` was adopted later than in V28 (its first drop came at job 23, against
  17).
- Its check, written about 5 s late, finished at +19.0 s, and dropped it at job 33. Its
  fault first bites at job 34.
- One job later, it would have served a wrong answer before its background audit caught
  it (within condition 3, as in V28).

**Real provider errors, not planted, also met the retry.**
- Three more checks got a provider error on their first write, at +0.6 to +0.9 s and
  about the same moment (jobs 37 to 41): `car_valeting`, `wallpapering` and
  `locksmith_callout`.
- These were the checks on the second programs adopted after the planted repairs were
  dropped.
- Each retried after 5 s, wrote its second program at +15.4 to +16.3 s, and ran
  (0 disagreements: those programs are right).
- Without the backoff, their three tries would have come within a second or two, the
  same burst. That is how V28's check was lost.

**The planted repairs (secondary), as in V28:**
- **Adopted and caught by the held audit,** on `car_valeting`, `wallpapering` and
  `locksmith_callout`:
  - at its 1st, 2nd and 1st answer (jobs 34, 39 and 38), the first job its slip bit;
  - 2.7, 6.2 and 2.3 s after adoption;
  - the audit's answer served, no wrong answer.
- **What followed:** each time the rule check's second program took over, 3 to 4 jobs
  after the drop. It is right on gold.
- **`locksmith_callout` differed from V28.** Its trial examples were jobs 0 and 1 this
  time, so R1 passed and was overtaken, and R2 was adopted.
- **`solar_panel_cleaning`, as in V28:** R1's planted repair failed its trial (1 of 2).
  The rejection used the last attempt, and the task raced from job 30.
- **The model's own repairs:** all 7 are right on gold.

**Secondary (descriptive):**
- **Attempts at the end:** 2 of 2 counted on every task.
- **P against R:**
  - time 0.99 (0.94 to 1.06). The analysis reads NOT SUPPORTED on time, as in V28's
    1.00;
  - correctness difference 0.0.
- **Routes:**
  - race 132 jobs (median 1,278 ms);
  - program 145 (median 919 ms);
  - held and replaced by the audit 3 (median 1,677 ms).
- **Calls:** 3,979.
- **Cost:** the credit counter rose from $587.42 to $588.81, about $1.39, against an
  estimate of $1.45. About $11.19 is left.

**Expectation:**
- Right on all three primaries.
- Right on the delay: second programs written at +11.4 to +22.1 s, drops at jobs 28 to
  33.
- Right on the planted repairs.
- **Not foreseen:**
  - the real provider errors the retry also got past;
  - how small the margin was on `locksmith_callout`.

**What this shows, and what it does not:**
1. **Waiting before retrying the write closes V28's gap.**
   - Four planted outages, twice as long as V28's, and three real provider errors all
     ended in a check that ran.
   - No check was recorded not run, and no `PLANTED_SECOND` served a wrong answer.
2. **The retry costs the check time, and an unheld second program serves unchecked
   meanwhile.** On `locksmith_callout` that left one job to spare.
   - The backoff fixes a check that never ran, but it cannot make a late check early.
   - If that exposure matters, the remedy is the other one named in V28: hold a
     program's answers while its check is waiting on a retry, or until a check has
     run.
3. **What it does not show:**
   - An outage longer than the retries' 15 s. Then the check is still not run, as
     before.
   - This is one run.
