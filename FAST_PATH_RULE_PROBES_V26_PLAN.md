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

## Result (2026-12-10): all four primaries WORKED; 8 of 8 calculation slips repaired in one try, every repaired program right on gold

The run completed with no stop. There were 65 rate-limit retries (HTTP 429), below the
stop rule. All frozen hashes were checked unchanged after the run.
- P was right on 280 of 280 jobs, and R on 280 of 280.

**Each task went as built, with both rewrites repaired:**

| Shape | First drop | R1 (from the first drop) | Second drop | R2 (from the second drop) | Recovery |
|---|---|---|---|---|---|
| `car_valeting` | job 17 | failed 1/2, repaired, passed 2/2; `NOT_NEEDED` +10.2 s | job 26, +20.2 s | failed 1/2, repaired, **adopted +10.4 s** | 4 jobs |
| `wallpapering` | job 14 | failed 1/2, same; `NOT_NEEDED` +10.2 s | job 19, +12.4 s | failed 1/2, same, **adopted +10.8 s** | 5 jobs |
| `solar_panel_cleaning` | job 20 | failed 0/2, same; `NOT_NEEDED` +9.2 s | job 25, +10.0 s | failed 0/2, same, **adopted +8.3 s** | 4 jobs |
| `locksmith_callout` | job 20 | failed 1/2, same; `NOT_NEEDED` +9.3 s | job 26, +13.7 s | failed 1/2, same, **adopted +9.2 s** | 5 jobs |

Times for R1 and for the second drop are from the first drop. Times for R2 are from the
second drop.

- **The drops went as in V25,** a little earlier.
  - Programs were first adopted before jobs 11 to 16 (V25: 13 to 17).
  - Both drops on every shape were made by rule check.
  - `PLANTED_SECOND` was recorded 2.1 to 2.5 s after the first drop.
  - **No planted program or second program served a wrong answer.**
  - `PLANTED_THIRD` was rejected on the known case, 1.6 to 2.4 s after the second drop.
- **Every R1 finished before its task's second drop,** 9.2 to 10.2 s after the first
  drop, and was recorded `NOT_NEEDED`. On `solar_panel_cleaning` the margin was 0.8 s.
- **At each second drop:**
  - 1 attempt was counted.
  - R2 started at +0.00 s and was written at +2.8 to +3.9 s. It failed its trial as
    planted.
  - Its repair was written at +6.7 to +8.8 s and passed its trial 2 of 2.
  - R2 was adopted at +8.3 to +10.8 s. The rule check on each adopted R2 found no
    disagreement in 600 probes.

**Primary 1: the checks WORKED.**
- Condition 1 held: all 8 `RULE_PROBE` drops are justified by their case.
- Condition 3 held: each planted program and planted second program was dropped
  having served no wrong answer. Of the 12 adopted programs, the 4 repaired rewrites are
  right on gold on all 70 jobs.
- Conditions 2 and 4 had no case.

**Primary 2: the repair passes its trial WORKED, 8 of 8.**
- Every planted rewrite failed its trial and got one repair:
  - on job 0 for three shapes;
  - on both jobs for `solar_panel_cleaning`.
- Each repair was written in 2.3 to 3.2 s and passed its trial 2 of 2.
- No repair was lost to a provider error or an invalid reply.

**Primary 3: the repair fixes the rule, not the examples, WORKED, 8 of 8.**
- Every repaired program, the four recorded `NOT_NEEDED` included, is right on gold on
  all 70 jobs. That covers the 14 to 45 jobs per shape where its slip bites.

| Shape | Shown | The repair's change to the calculation | Slip jobs | Wrong on gold |
|---|---|---|---|---|
| `car_valeting` | job 0: van, 3 cars; expected 90.80, got 80.80 | `cars * per + access` → `cars * (per + access)` | 15 | 0 (both repairs) |
| `wallpapering` | job 0: 1 wall; expected 360.00, got 330.00 | `3000 * max(0, walls - 1)` → `3000 * walls` | 34 | 0 (both) |
| `solar_panel_cleaning` | jobs 0, 1: 40 and 30 panels; expected 140.00 and 105.00, got 175.00 and 140.00 | `panels // 10 + 1` → `(panels + 9) // 10` | 14 | 0 (both) |
| `locksmith_callout` | job 0: replace; expected 85.00, got 70.00 | per-lock prices of lockout and replace both swapped back | 45 | 0 (both) |

Two of these fixed more than they were shown:
- **`solar_panel_cleaning`:** the repair rounded up, as the description says ("every
  started block is charged in full"). It did not just take off the extra block, which
  would have passed both examples it saw but been wrong on every count of panels not a
  multiple of 10.
- **`locksmith_callout`:** the repair saw only a replacement, yet put back the lockout's
  per-lock price too. It fixed the swap, not the one example.

**Primary 4: recovery after the second drop WORKED.** The repaired R2 first served 4 to
5 jobs after the drop's job, within 15 on every shape (V25: 4 to 6).

**What else the repairs changed.**
- Seven of the eight read the label by the reading's id (`readings['mount']`), as in V25;
  `car_valeting`'s R1 repair changed only the one line.
- `locksmith_callout`'s R2 repair rounded the out-of-hours fee as `callout * 3 // 2`,
  the same for its three fees, as in V25.
- `solar_panel_cleaning`'s named its intermediate values.

**Secondary (descriptive):**
- **Attempts at the end:** 2 of 2 counted on every task (the planted program and R2),
  plus R1 uncounted as `NOT_NEEDED`.
- **P against R:**
  - time 0.96 (0.86 to 0.995), beside V25's 0.93;
  - correctness difference 0.0.
- **Routes:** race 71 jobs (median 1,486 ms), program 209 (median 957 ms). In V25 these
  were 81 and 199.
- **Calls:** 3,995. Logged tokens are within about 4% of V25's.
- **Cost:** the credit counter rose $0.77 during the run, from $583.90 to $584.67.
  - It had also risen $0.57 between V25's end and this run's start, with no run of
    this project in between. So the counter likely lags, though the account is shared.
  - Over V25 and V26 together it rose $2.98, about $1.49 a run, against an estimate of
    $1.60.
  - About $15.33 is left.

**Expectation:**
- Right on the mechanism and the outcome: every repair passed, recovery took 4 to 5
  jobs, and P/R was 0.96.
- Wrong on `solar_panel_cleaning`, which was expected to be the likeliest miss. Both
  its repairs rounded up correctly.
- The drops came a little earlier than expected on `wallpapering` (jobs 14 and 19),
  because its first program was adopted earlier.

**What this shows, and what it does not:**
1. **One repair try fixed every calculation slip, 8 of 8, for the rule and not only
   for the examples shown.**
   - Every repaired program is right on gold on all 70 jobs.
   - Twice the repair fixed more than its examples called for:
     - on `solar_panel_cleaning`, where the obvious edit would have passed the trial
       and been wrong;
     - on `locksmith_callout`, where only one of the two swapped prices was shown.
2. **With V25, the repair has now fixed both kinds of slip.** The visible formatting
   slip and the partial calculation slip took the same one write of 2 to 3 s.
3. **What it does not show:**
   - Each slip broke a rule the description states plainly, and the planted code was
     otherwise close to right. A rule the description leaves vague, or a program wrong
     in more than one place, may be harder to repair.
   - The repair may have rewritten from the description rather than reasoned from the
     example; the log cannot tell these apart.
   - A slip that neither trial example shows is not repaired at all. It passes the
     trial, and only the rule check can catch it.
   - First programs, and rewrites that fail a known rule case rather than the trial,
     are not covered.
   - This is one run.
