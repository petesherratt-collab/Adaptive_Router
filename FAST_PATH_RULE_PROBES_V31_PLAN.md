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
