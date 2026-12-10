# Rule probes V30: holding a program's answers until its rule check has finished

**Status:** FROZEN 2026-12-10, before any race or program call with this run.

**Scope:** PROSPECTIVE, with planted faults and a planted outage. V29's settings, chain
and plants, plus the hold, and a longer planted outage so that the fault bites while the
check is still waiting.

## The gap (V29)

A rule check runs after a program is adopted. Until it finishes, nothing has checked the
program's rules.
- **A first program or a rewrite is held for its first 10 answers.** Each waits for its
  audit (`probation_hold`).
- **A second program, adopted on a drop, is not held.** That has been the setting since
  V15 (`hold_second_programs` off): holding second programs cost time, and every one
  adopted up to V14 was right.
- **V29's retry makes the check later.** It waits 5 s after a provider error. On
  `locksmith_callout` the check dropped `PLANTED_SECOND` at job 33, and its fault first
  bites at job 34. That left one job to spare.
- **So the later the check, the more answers a wrong second program serves
  unchecked.**

## Code change since V29

**`hold_until_checked` (default off, as before):**
- From adoption until its rule check has finished, each answer of the program waits for
  its audit, whatever the program's source. This is the hold that probation already uses.
- If the audit disagrees, the audit's answer is served and the program is dropped
  (`AUDIT_MISMATCH`).
- A check is pending from the moment of adoption (`checks_pending`). It stops being
  pending when the check finishes, however it ends: run, abandoned, not run, or an error.
- **A check that could not run (`NO_SECOND_PROGRAM`) releases the hold.** The program
  then serves unheld, as before. This run does not test that case.
- Each answer held for a pending check is logged (`check_holds`: program, time, wait,
  outcome). The answer carries `check_pending`.

**Six new tests (`HoldUntilCheckedTests`):**
- a check is pending from adoption until it finishes;
- a check that could not run is no longer pending, and the program serves unheld;
- a second program is held while its check is pending, only when the setting is on;
- in a run, a wrong answer that comes while the check is pending is held, and the audit's
  answer is served;
- without the setting, the same answer is served wrong;
- a right answer is held until the check finishes, and is not held after it.

The full suite passes (799).

## Bench and run

Bench V30, unchanged.

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v30.py \
  --output fast_path_rule_probes_v30.jsonl --label rule_probes_v30 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --set adopt_second_on_drop=true \
  --set audit_decide_at_quorum=true --set probation_hold=true \
  --set hold_second_programs=false --set hold_until_checked=true \
  --set rule_drop_first=true --set rule_inputs_in_range=true \
  --set second_programs_uncounted=true --set rewrite_probes=0 \
  --set rewrite_at_drop=true --set not_needed_uncounted=true \
  --set rewrite_repairs=1 --set rule_second_backoff_seconds=5 \
  --set rule_second_attempts=5 \
  --probes 6 --arms R,P --jobs 70 --arrival immediate \
  --plant --plant-second --plant-third --plant-rewrite --plant-repair \
  --plant-second-outage 45
```

This is V29's command, with three changes:
- new names;
- `hold_until_checked=true`;
- `rule_second_attempts=5`, with a 45 s outage in place of 4 s.

**Why the longer outage.** The hold matters only if the fault bites while the check is
still pending.
- **In V29 that never happened.** The checks finished 16 to 28.5 s after adoption, which
  was 1 to 21 jobs before the fault.
- **With 5 tries and the 5 s backoff:** the tries come at 0, +5, +15, +30 and +50 s. The
  outage fails the first four, and the fifth gets through.
- **From V29's write and check times:** the check would finish about 56 to 80 s after
  adoption. That is about 20 to 28 jobs later, at V29's pace, with held answers about
  0.3 to 0.5 s slower.

Scoring: `python score_rule_probe_drops_v4.py fast_path_rule_probes_v30.jsonl
fast_path_planned_bench_v30`.

**Where `PLANTED_SECOND` first serves a wrong answer if unheld:**

| Shape | First wrong job | Adopted in V29 before job |
|---|---|---|
| `car_valeting` | 37 | 19 |
| `wallpapering` | 42 | 19 |
| `solar_panel_cleaning` | 50 | 23 |
| `locksmith_callout` | 34 | 25 |

## Readings fixed in advance

**Primary 1: the checks.** V18's four conditions, by scorer v4, over all 70 jobs.
- **WORKED** if all four hold.
- **FAILED** if any does not.
- A condition with no case is NOT TESTED.

**Primary 2: the hold.** Take each shape where `PLANTED_SECOND`'s first fault job comes
while its rule check is still pending. On that job:
- the answer is held;
- the audit's answer is served (route `held_audit`);
- `PLANTED_SECOND` is dropped (`AUDIT_MISMATCH`).

Readings:
- **WORKED** if that happens on every such shape.
- **FAILED** if, on any such shape, `PLANTED_SECOND` serves a wrong answer while its
  check is pending.
- **NOT TESTED** if no check is still pending when the fault comes. Those shapes count
  under primary 3 only.

**Primary 3: `PLANTED_SECOND` serves no wrong answer,** on any shape, by whatever drops
it.
- **WORKED** if it serves none.
- **FAILED** if it serves one.

**Secondary (descriptive, not criteria):**
- **For each check on `PLANTED_SECOND`:**
  - its tries, with times;
  - how it ended: run, or abandoned when the hold dropped its program;
  - the job its program was dropped at, by what, and the margin to the first fault job.
- **Answers held for a pending check:**
  - how many, by kind of program: first, second, rewrite, repair;
  - how many of those were past probation, or from second programs (answers that would
    have gone unheld without the setting);
  - their outcomes;
  - the extra wait.
- **Any program answer served unheld while its check was pending.** Expected: none.
- **What followed each drop by the hold.** No second program was written by then, so
  there is no third.
- **The planted repairs, as in V28 and V29.**
- Provider errors met by other second-program writes.
- Attempts at the end.
- P against R, beside V29's 0.99.
- Routes, calls and cost.

**Expectation, stated before the run (not a criterion):**
- **On `car_valeting`, `wallpapering` and `locksmith_callout`,** the fault comes while
  the check is waiting (its fifth try is at +50 s).
  - The held audit catches `PLANTED_SECOND` at its first fault job (37, 42 and 34) and
    serves the audit's answer.
  - Its check stops at its next retry (`abandoned`, before its second program).
  - The task goes on with the rewrite started at the drop, or races.
- **On `solar_panel_cleaning`** the check finishes first (about job 45 against 50), and
  drops the program by rule check, as in V29.
- **Primaries 2 and 3 WORKED,** primary 2 on about three shapes.
- **The planted repairs are stopped as in V28 and V29,** with no wrong answer served.
  **Primary 1 WORKED.**
- **Held answers:**
  - all of `PLANTED_SECOND`'s from adoption to its drop: about 15 to 20 a shape;
  - those of each recovery second program while its check runs: about 5 to 10.
- **P/R time:** slightly above V29's 0.99, about 1.00 to 1.08.

## Cost and stop rules

- **Estimate: about $1.50.** V29 cost about $1.39. The extra audits of held answers
  past probation add a few hundred calls.
- **Credit before the run:** about $11.17, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.
