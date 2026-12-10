# Rule probes V25: one repair try for a rewrite that fails its trial

**Status:** FROZEN 2026-12-10, before any race or program call with this run.

**Scope:** PROSPECTIVE, with planted faults. V24's settings and chain plus the new
`rewrite_repairs`, with every rewrite after a drop planted to fail its trial.

V24 showed that the attempt limit still binds when a rewrite is really tried and fails.
`locksmith_callout`'s model rewrite wrote the total with a '£' sign the task does not ask
for, as V21's had too. It failed its trial on both examples and was rejected, which used
the task's second attempt. After the next drop nothing could follow, and the task raced
its last 38 jobs.

**The change.** With `rewrite_repairs` set to n (default 0), a rewrite that fails its
trial gets up to n repair tries, within the same attempt:
- The writer is shown the program and up to 3 examples it got wrong: their inputs, the
  labels its readings gave, the expected result, and what it returned or its error.
- It is asked for a corrected program, told not to special-case the examples.
- The corrected program replaces the failed one and is tried again. If it passes, the
  attempt goes on as before: probes, if any, then the known rule cases.
- The attempt counts once, however many repairs it took.
- Only rewrites (programs written after a drop) are repaired. A first program that fails
  its trial still leaves the task a second attempt.
- Each repair is logged: the program it replaced, how many examples were shown, the
  first trial's score, its own outcome, write time and trial score.

Tested in `RewriteRepairTests` (7). The tests also show the dead end without the setting:
a failed rewrite, rejected, leaves the task with no program.

**Why plant the failure.** The model's own slips are occasional. It wrote the '£' on
`locksmith_callout` in V21 and V24, but not in V23. To test the repair on every shape,
bench V27 adds `PLANTED_REWRITE`: per shape, a program right in every way except that it
writes '£' before the total. With `--plant-rewrite`, every rewrite after a drop is
swapped, as written, for this program, with the model's readings kept, before its trial.
- It fails its trial on every example, by construction.
- The repair is the model's own.
- Self-verify checks that `PLANTED_REWRITE` differs from the reference by the '£' alone:
  on every one of the 70 stream jobs, and on V25's grid.

Everything else is V24's: the shapes, streams, planted programs, the split fault, the
planted second and third programs, and the settings.

## What should happen

Each task goes through V24's chain, with every rewrite repaired:
1. **First drop.** The planted program is dropped by its rule check against
   `PLANTED_SECOND`. `PLANTED_SECOND` is adopted about 2 s later.
   - The rewrite started at the drop (R1) is written, swapped for `PLANTED_REWRITE`,
     fails its trial, and is repaired.
   - If the repair passes while `PLANTED_SECOND` still serves, R1 is recorded
     `NOT_NEEDED`, and not counted.
2. **Second drop.** `PLANTED_SECOND` is dropped by its rule check against
   `PLANTED_THIRD`, and `PLANTED_THIRD` is rejected on the case kept from the first drop.
   - If R1 is done, a rewrite (R2) starts at the drop, fails its trial as planted, is
     repaired and adopted.
   - If R1 is still being written or repaired, no R2 starts. R1, once repaired, is
     adopted, since nothing else serves.

Without the repair, R1 would be rejected and counted, the planted program being the
first attempt. After the second drop nothing could follow, on every shape: V24's
`locksmith_callout`. That is the code's behaviour, pinned by
`test_in_a_run_the_repaired_rewrite_follows_a_rejected_second_program`. It is not run
here.

## Code changes since V24

- `write_once.py`:
  - `build_repair_prompt`.
  - `_compose(..., repair=)`.
  - `_trial` can collect the examples a program got wrong.
  - `_write` repairs a failed rewrite under `rewrite_repairs`, and swaps a rewrite for
    `plant_rewrite_faults` (test only).
- `run_fast_path_planned_v1.py`: `--plant-rewrite` (loads the bench's
  `PLANTED_REWRITE`).
- `config_fast_path.json`: `"rewrite_repairs": 0`.
- `tests/test_rule_probes.py`: `RewriteRepairTests` (7).
- New: `fast_path_planned_bench_v27.py`.
- The full suite passes (784). The new tests and V24's passed 15 of 15 repeats.

## Bench and run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v27.py \
  --output fast_path_rule_probes_v25.jsonl --label rule_probes_v25 \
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

This is V24's command, with `--set rewrite_repairs=1`, the V27 bench, `--plant-rewrite`
and new names. Scoring:
`python score_rule_probe_drops_v4.py fast_path_rule_probes_v25.jsonl
fast_path_planned_bench_v27`.

## Readings fixed in advance

**Terms:**
- **Planted rewrite:** a rewrite swapped for `PLANTED_REWRITE`. That is every rewrite
  after a drop.
- **First drop, second drop, a drop's job:** as in V24.

**Primary 1: the checks.** V18's four conditions, by scorer v4, over all 70 jobs. They
cover every adopted program, the repaired rewrites included.
- **WORKED** if all four hold.
- **FAILED** if any does not.
- A condition with no case is NOT TESTED.

**Primary 2: the repair.** Every planted rewrite fails its trial and gets one repair.
- **WORKED** if both of these hold:
  - every repair that is written passes its trial;
  - every repaired rewrite that is adopted is right on gold on all 70 jobs.
- **FAILED** if a written repair fails its trial, or an adopted repaired rewrite is wrong
  on gold on any job.
- A repair lost to a provider error or an invalid reply is reported, and is NOT TESTED
  for that rewrite.
- **NOT TESTED** if no planted rewrite gets a written repair.

**Primary 3: recovery after the second drop.** On each shape whose `PLANTED_SECOND` is
adopted and later dropped, a program serves an answer within 15 jobs of the second
drop's job.
- **WORKED** if so on every such shape.
- **FAILED** if not on any.
- A shape with fewer than 15 jobs left after its second drop, and no program serving
  yet, is NOT TESTED.

**Secondary (descriptive, not criteria):**
- **Each repair:**
  - when it was written and tried, measured from its drop;
  - its write time;
  - the examples shown;
  - whether the repaired code is the model's own original rewrite (the one the plant
    replaced) with nothing changed;
  - its outcome as recorded (`NOT_NEEDED`, `ADOPTED`, or other).
- **Which program recovered each task after the second drop:** R1 or R2. Recovery in
  jobs, beside V24's 3.
- **Attempts counted at the end,** and what they would have been without the repair.
- **P against R** on time and correctness, beside V24 (0.98) and V23 (0.92).
- **Calls and cost.** The repair's extra calls: one write and one 2-example trial per
  planted rewrite.

**Expectation, stated before the run (not a criterion):**
- **The two drops go as in V24.**
  - First drops at about jobs 15 to 21; `PLANTED_SECOND` adopted about 2 s later.
  - Second drops 8 to 20 s after that adoption, at about jobs 24 to 31.
  - `PLANTED_THIRD` is rejected each time.
- **Each repair takes one more write and trial, about 5 to 6 s.**
  - The model, shown "expected '... total 90.00 ...'; it returned '... total £90.00
    ...'", drops the '£'. The repair passes its trial.
  - A planted rewrite is done about 10 to 12 s after it starts. **Primary 2 WORKED.**
- **At the first drop:** where the second drop comes more than about 12 s after the
  first (`car_valeting` and `locksmith_callout` in V24), R1 is recorded `NOT_NEEDED`. At
  the second drop, R2 starts and is adopted about 10 to 12 s after it.
  - Where the second drop came sooner (`wallpapering` and `solar_panel_cleaning`, about
    10 s after the first in V24), R1 may still be under repair at the second drop. It is
    then adopted itself, a second or two after the drop.
- **Recovery after the second drop:** 2 to 12 jobs, against V24's 3. **Primary 3
  WORKED.**
- **Primary 1 WORKED.** No program serves a wrong answer, and the repaired rewrites are
  right on gold.
- **At the end:** 2 of 2 attempts counted on each task (the planted program and the
  adopted rewrite). Without the repair, R1 would have been rejected and counted, and
  every task would have raced from its second drop to the end.
- **P/R time** near V24's 0.98 or a little below it, since every task recovers. 0.9 to
  1.0.

## Cost and stop rules

- **Estimate: about $1.40.** V24 cost $1.37. This run adds, per shape, one or two repair
  writes and trials.
- **Credit before the run:** about $18.31, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.

## Result (2026-12-10): all three primaries WORKED; 8 of 8 failed rewrites repaired in one try

The run completed with no stop. There were 58 rate-limit retries (HTTP 429), below the
stop rule. All frozen hashes were checked unchanged after the run.
- P was right on 279 of 280 jobs and R on 279 of 280.
- P's one wrong answer was a race answer, not a program's: `solar_panel_cleaning` job 26,
  where R's racers had been wrong in V24.

**Each task went as built, with both rewrites repaired:**

| Shape | First drop | R1 (from the first drop) | Second drop | R2 (from the second drop) | Recovery |
|---|---|---|---|---|---|
| `car_valeting` | job 18 | failed 0/2, repaired, passed 2/2; `NOT_NEEDED` +9.6 s | job 31, +26.7 s | failed 0/2, repaired, **adopted +10.0 s** | 5 jobs |
| `wallpapering` | job 24 | same; `NOT_NEEDED` +11.5 s | job 29, +12.3 s | same, **adopted +9.1 s** | 4 jobs |
| `solar_panel_cleaning` | job 21 | same; `NOT_NEEDED` +9.1 s | job 25, +10.1 s | same, **adopted +9.6 s** | 6 jobs |
| `locksmith_callout` | job 20 | same; `NOT_NEEDED` +8.7 s | job 27, +15.4 s | same, **adopted +9.4 s** | 5 jobs |

Times for R1 and for the second drop are from the first drop. Times for R2 are from the
second drop.

- **The drops went as in V24.**
  - Both drops on every shape were made by rule check.
  - `PLANTED_SECOND` was recorded 1.8 to 2.1 s after the first drop.
  - The second drops came at jobs 25 to 31, before each second program's part first
    came up. **No second program served a wrong answer.**
  - `PLANTED_THIRD` was rejected on the known case, 1.7 to 2.2 s after the second drop.
- **Every R1 finished before its task's second drop,** 8.7 to 11.5 s after the first
  drop. It was recorded `NOT_NEEDED` while `PLANTED_SECOND` was serving. On
  `wallpapering` and `solar_panel_cleaning` the margin was about 1 s, as the plan
  allowed for.
- **At each second drop:**
  - 1 attempt was counted (planted program only; R1 `NOT_NEEDED`).
  - R2 started at +0.00 s, was written at +2.7 to +2.9 s and failed its trial as
    planted.
  - Its repair was written at +7.4 to +8.1 s and passed its trial.
  - R2 was adopted at +9.1 to +10.0 s.

**Primary 1: the checks WORKED.**
- Condition 1 held: all 8 `RULE_PROBE` drops are justified by their case.
- Condition 3 held: the planted programs and the planted second programs were each
  dropped having served no wrong answer. The four adopted repaired rewrites are right on
  gold on all 70 jobs.
- Conditions 2 and 4 had no case.

**Primary 2: the repair WORKED, 8 of 8.**
- Every planted rewrite failed its trial on both examples and got one repair.
- The repair was shown both examples. It was written in 2.3 to 3.4 s, and passed its
  trial 2 of 2.
- The four repaired rewrites adopted are right on gold on all 70 jobs.
- No repair was lost to a provider error.

**Primary 3: recovery after the second drop WORKED.** The repaired R2 first served 4 to
6 jobs after the drop's job, against V24's 3 without a repair.

**What the repairs changed.** Every repair removed the '£'. Each also rewrote more than
it had to:
- all four read the label by the reading's id (`readings['job']`) rather than by
  searching the labels, which is fine since the readings are the model's own;
- `locksmith_callout`'s rounded the out-of-hours fee as `callout * 3 // 2`, the same
  for its three fees;
- `car_valeting`'s reshaped the formatting.

The repaired code is never the code the model first wrote, which the plant replaced.

**Secondary (descriptive):**
- **The cost of a repair in time:** about 4.6 s more than an unrepaired rewrite (V24
  adopted at +4.4 to +5.4 s, here +9.1 to +10.0 s). That is a write and a second trial,
  and 1 to 3 more jobs of recovery.
- **The cost of a repair in calls:**
  - P's "other" calls rose by 12 over V24: 8 repair writes, and on `locksmith_callout`
    the R2 that V24 could not start, plus its rule check.
  - P's reading calls rose by 175, of which 80 were the repairs' trials (8 × 2
    examples × 5 racers).
  - At list prices a repair is about $0.0015 (a write of about 900 prompt and 300
    completion tokens, and 10 reading calls), about $0.012 for the run.
- **Attempts at the end:** 2 of 2 counted on every task (planted program and R2), plus
  R1 uncounted as `NOT_NEEDED`. Without the repair, R1 would have been rejected and
  counted, and every task would have raced from its second drop to the end.
- **P against R:**
  - time 0.93 (0.89 to 0.98), beside V24's 0.98 and V23's 0.92;
  - correctness difference 0.0.
- **Routes:** race 81 jobs (median 1,492 ms), program 199 (median 909 ms).
- **Calls:** 4,043.
- **Cost:** the credit counter rose from $581.69 to $583.33, about $1.65, against an
  estimate of $1.40.
  - The tokens logged differ from V24's by little: P's reading calls by about 53,000
    prompt and 9,000 completion tokens, its "other" calls by about 8,000 and 1,100. R's
    are the same.
  - So most of the gap is not the repairs. The account is shared with other projects,
    and the counter may include other use.
  - About $16.67 is left.

**Expectation:**
- Right on the mechanism and the outcome. Every repair passed, recovery took 4 to 6
  jobs, and P/R was 0.93.
- Wrong in one detail: R1 was never still under repair at a second drop, though on two
  shapes it was close.
- Low on cost.

**What this shows, and what it does not:**
1. **One repair try fixed every rewrite that failed on the '£' slip,** 8 of 8, on all
   four shapes. Each fix was the model's own, from the program and the two examples it
   got wrong, in one write of 2.3 to 3.4 s, and every fixed program is right on gold.
2. **The repair also keeps the attempt the next drop needs.**
   - The repaired R1 was overtaken rather than rejected, so it did not count.
   - At the second drop R2 could start, and its repair recovered the task in 4 to 6
     jobs.
   - Without the repair, every task here would have raced from its second drop to the
     end, as V24's `locksmith_callout` did.
3. **Its price is about 4.6 s and about $0.0015 a failed rewrite.**
4. **What it does not show:**
   - The planted slip is an easy one: a visible formatting error on every example, the
     slip the model made in V21 and V24. A calculation slip the two trial examples show
     only in part, or not at all, may be harder to repair, or not caught by the trial at
     all.
   - Repairs of first programs, and of rewrites that fail a known rule case rather than
     the trial, are not covered.
   - This is one run.
