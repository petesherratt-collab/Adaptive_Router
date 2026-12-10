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
