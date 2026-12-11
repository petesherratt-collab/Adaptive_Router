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
