# Rule probes V26: repairing a calculation slip, not a '£' sign

**Status:** FROZEN 2026-12-10, before any race or program call with this run.

**Scope:** PROSPECTIVE, with planted faults. V25's settings and chain, with the planted
rewrite's '£' sign replaced by a calculation slip.

V25 repaired 8 of 8 planted rewrites in one try. But its fault was the easiest kind: a
'£' sign, wrong on every input and plain to see in any example. The question here is
whether one repair try also fixes a slip in the calculation, which:
- is wrong on only some inputs;
- may show on only one of the two trial examples;
- must be fixed for inputs the repair was not shown.

## Bench V28

V27's chain, with a new `PLANTED_REWRITE`: per shape, a program right in every way but
one slip. Each slip is wrong exactly on its set, `SLIP`. Self-verify checks this on all 70
stream jobs and on V25's grid.

| Shape | Slip | Wrong on | Shows on trial jobs | Wrong on stream jobs |
|---|---|---|---|---|
| `car_valeting` | van access charge once per visit, not per vehicle | vans with 2+ cars | 0 | 15 of 70 |
| `wallpapering` | first wall stripped not charged | 1 to 3 walls | 0 | 34 of 70 |
| `solar_panel_cleaning` | a block added when the panels fill their blocks exactly | multiples of 10 | 0 and 1 | 14 of 70 |
| `locksmith_callout` | per-lock prices of a lockout and a replacement swapped | lockouts and replacements | 0 | 45 of 70 |

The trial examples are the task's first two agreed jobs, normally stream jobs 0 and 1.
- On three shapes the repair sees one failing example.
- On `solar_panel_cleaning` it sees two, both multiples of 10. A repair that only takes
  off the extra block (`panels // 10`) passes that trial, but is wrong on every count of
  panels that is not a multiple of 10.

## Code change since V25

Each repair's log now keeps the repaired program and the cases shown (inputs, expected,
what was returned, the readings). That lets the repaired code of a rewrite recorded
`NOT_NEEDED`, which keeps no program, be scored on gold too. It is logging only. The
`RewriteRepairTests` cover it. The full suite passes (784).

## Bench and run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v28.py \
  --output fast_path_rule_probes_v26.jsonl --label rule_probes_v26 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --set adopt_second_on_drop=true \
  --set audit_decide_at_quorum=true --set probation_hold=true \
  --set hold_second_programs=false \
  --set rule_drop_first=true --set rule_inputs_in_range=true \
  --set second_programs_uncounted=true --set rewrite_probes=0 \
  --set rewrite_at_drop=true --set not_needed_uncounted=true \
  --set rewrite_repairs=1 \
  --probes 6 --arms R,P --jobs 70 --arrival immediate \
  --plant --plant-second --plant-third --plant-rewrite
```

This is V25's command, with the V28 bench and new names. Scoring:
`python score_rule_probe_drops_v4.py fast_path_rule_probes_v26.jsonl
fast_path_planned_bench_v28`.

## Readings fixed in advance

Terms as in V25. A **repaired program** is the program a repair wrote.

**Primary 1: the checks.** V18's four conditions, by scorer v4, over all 70 jobs. They
cover every adopted program, the repaired rewrites included. If a repaired program is
wrong on gold and adopted, it must be dropped having served fewer than 3 wrong answers.
- **WORKED** if all four hold.
- **FAILED** if any does not.
- A condition with no case is NOT TESTED.

**Primary 2: the repair passes its trial.** Every planted rewrite whose trial shows its
slip gets one repair, and every repair that is written passes its trial.
- **WORKED** if so.
- **FAILED** if a written repair fails its trial.
- A repair lost to a provider error or an invalid reply is reported, and is NOT TESTED
  for that rewrite.

**Primary 3: the repair fixes the rule, not the examples.** Every repaired program,
adopted or recorded `NOT_NEEDED`, is right on gold on all 70 jobs. That includes the
jobs where its slip bites and that the repair was not shown.
- **WORKED** if so.
- **FAILED** if any repaired program is wrong on gold on any job.
- The count of repaired programs right on all 70 jobs is reported either way.

**Primary 4: recovery after the second drop.** As V25's Primary 3: on each shape whose
`PLANTED_SECOND` is adopted and later dropped, a program serves within 15 jobs of the
second drop's job.

**Secondary (descriptive, not criteria):**
- For each repair:
  - the cases shown;
  - what the repaired code changed;
  - its write time;
  - its trial;
  - its gold score, with the stream jobs it gets wrong, if any.
- If a repaired program is wrong on gold and adopted: whether and how it was dropped,
  and what followed.
- Recovery in jobs, beside V25's 4 to 6.
- Attempts at the end.
- P against R, beside V25's 0.93.
- Calls and cost.

**Expectation, stated before the run (not a criterion):**
- **The drops go as in V24 and V25:**
  - first drops at about jobs 15 to 24;
  - second drops at jobs 25 to 31;
  - no wrong answers from the planted programs or `PLANTED_SECOND`;
  - `PLANTED_THIRD` rejected each time.
- **Each planted rewrite fails its trial** on job 0 (on both jobs for
  `solar_panel_cleaning`) and gets one repair.
- **`car_valeting`, `wallpapering` and `locksmith_callout`:** the description states the
  rule the slip breaks:
  - access "5.00 per vehicle";
  - "30.00 per wall";
  - per-lock prices "20.00, 35.00 or 45.00 respectively".

  The repair sees one example where the total is off by exactly the slip. Expected
  fixed in full, right on gold.
- **`solar_panel_cleaning` is the likeliest to go wrong.** Both examples it sees are
  multiples of 10, and taking off the extra block fits them. Its description says
  "every started block is charged in full", so a full fix (rounding up) is still the more
  likely.
- **Expected:** Primaries 2 and 3 WORKED, with 7 or 8 of 8 repaired programs right on
  gold.
  - If a repaired program comes out wrong and is adopted, its own rule check should drop
    it, with condition 3 holding. The task, with 2 of 2 attempts used, would then race to
    the end.
- **Repairs take one write of 2 to 4 s,** about as in V25. Recovery after the second
  drop takes 4 to 6 jobs. **Primary 4 WORKED.**
- **P/R time** about 0.9 to 1.0.

## Cost and stop rules

- **Estimate: about $1.60.** V25 cost about $1.65 by the credit counter.
- **Credit before the run:** about $16.67, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.
