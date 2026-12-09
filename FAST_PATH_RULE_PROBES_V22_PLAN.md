# Rule probes V22: the rewrite starts at the drop

**Status:** FROZEN 2026-12-09, before any race or program call with this code.

**Scope:** PROSPECTIVE, with planted faults. This repeats V21 with one setting changed.
The bench, streams (70 jobs) and plants are the same.

In V21, with no probes for a rewrite after a drop, recovery took 5 to 6 jobs. Of the 10.7
to 11.9 s from drop to adoption:
- 4.1 to 6.4 s passed before the rewrite started;
- writing took about 3 s;
- the trial took about 3 s.

The first part was waiting. A rewrite was started only from `_observe`, which runs after
a race job once every racer of that job has answered. The background queue log shows the
first `_observe` after each drop queued 2.3 to 3.5 s after it. This run starts the
rewrite at the drop.

## The change

**New setting `rewrite_at_drop`** (off by default; on here):
- When a program is dropped, the model's rewrite is queued at once in the background,
  alongside the second program's trial. Before, it waited for the first race job after
  the drop.
- It is started only if a new program could be written anyway: none serving, none being
  written, enough examples, and attempts left.
- **If the second program is adopted first,** the rewrite is recorded `NOT_NEEDED`, as
  happened in V12 to V16.
  - That costs a write and a trial.
  - Under `max_plan_attempts`, that `NOT_NEEDED` attempt counts.
  - This run cannot measure that cost, because every `PLANTED_SECOND` is rejected.

**Code:** the readiness check and start of a write move from `_observe` into
`_start_write`. `_observe` calls it as before, writing on its own thread. `_adopt_second`
calls it at the drop when the setting is on, queuing the write in the background.
`config_fast_path.json` has `rewrite_at_drop: false`.

**Tests:** 3 new tests (`RewriteAtDropTests`), all passing 15 of 15 times:
- **Without the setting:** after a drop with no race job after it, no rewrite has
  started.
- **With it, and a shared-fault second program:** the rewrite follows the drop at once
  and is adopted.
- **With it, and a right second program:** the second program and the rewrite both
  follow the drop. One is adopted and the other is recorded `NOT_NEEDED`.

All 772 tests pass.

## Bench and run

As V20 and V21: V25 bench, 70-job streams (the first 50 are V19's), both plants.

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v25.py \
  --output fast_path_rule_probes_v22.jsonl --label rule_probes_v22 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --set adopt_second_on_drop=true \
  --set audit_decide_at_quorum=true --set probation_hold=true \
  --set hold_second_programs=false \
  --set rule_drop_first=true --set rule_inputs_in_range=true \
  --set second_programs_uncounted=true --set rewrite_probes=0 \
  --set rewrite_at_drop=true \
  --probes 6 --arms R,P --jobs 70 --arrival immediate --plant --plant-second
```

This is V21's command with `rewrite_at_drop=true` and new names. Scoring:
`python score_rule_probe_drops_v4.py fast_path_rule_probes_v22.jsonl
fast_path_planned_bench_v25`.

## Readings fixed in advance

A shape is **tested** as in V19 to V21:
- its planted program is adopted before the first fault job;
- its rule check, against `PLANTED_SECOND`, finds no disagreement.

A shape whose first programs all fail, as `locksmith_callout`'s did in V21, has nothing
planted and is not tested.

**Primaries 1 to 5 are V21's, unchanged.**
1. **The checks:** V18's four conditions, by scorer v4, over all 70 jobs.
2. **The late fault, blind rule check:** every tested planted program is dropped,
   having served fewer than 3 wrong answers.
3. **No shared-fault replacement:** no `PLANTED_SECOND` serves an answer.
4. **Recovery:** for each shape whose planted program is dropped, a replacement serves
   a program answer within 15 jobs of the drop's job.
   - The drop's job is the audited job.
   - A shape with fewer than 15 jobs left after its drop, and no replacement serving
     yet, is NOT TESTED.
5. **The rewrites are right:** every rewrite adopted after a planted program's drop is
   right on gold on every job it serves.

**Primary 6: the rewrite starts at the drop.**
- **WORKED** if every rewrite after a planted program's drop starts within 1.0 s of the
  drop: from the demotion's `at` to the attempt's `times.started`.
- **FAILED** if any starts later.
- **NOT TESTED** if no planted program is dropped with attempts left.

**Secondary (descriptive, not criteria):**
- **Each rewrite:** its start, write, trial and adoption times, measured from the drop;
  the jobs to its first program answer, beside V21's 5, 6 and 6; its own rule check;
  its held answers.
- **The background queue around each drop:** when the rewrite was queued and when it
  started.
- **P against R** on the shapes tested and on all four, beside V21.
- **Calls and cost.**

**Expectation, stated before the run (not a criterion):**
- **Each rewrite starts within about 0.1 s of the drop.** The background pool has 4
  workers. At a drop, one is running the audit that dropped the program, and usually one
  or two are observing race jobs. Primary 6 is expected to WORK.
- **Writing (about 3 s) and the trial (about 3 s) are as in V21.** So each rewrite is
  adopted about 6 to 7 s after the drop, against V21's 10.7 to 11.9 s. At about 2.5 to
  3 s a job, that is 2 to 3 jobs. The first program answer follows at the next job.
- **Expected recovery: about 2 to 5 jobs after the drop's job,** against V21's 5 to 6.
  Primary 4 WORKED.
- **As in V21:** Primaries 3 and 5 are expected to WORK, and Primaries 1 and 2 to FAIL
  (the sample is unchanged).
- **P/R time on the tested shapes:** at or a little below V21's 0.95. About 2 to 3 fewer
  race jobs a shape is a small change over 70 jobs.

## Cost and stop rules

- **Estimate: about $1.35,** as V21 ($1.33).
- **Credit before the run:** about $3.38, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.

## Result (2026-12-09): STOPPED by the provider-failure rule after 402 of 560 jobs; on the jobs recorded, every rewrite started at its drop and served 4 to 5 jobs after it

**The run did not complete.**
- An `OPENROUTER_HTTP_402` (insufficient credits) tripped the runner's stop rule, which
  stops at once on an account-level error.
- By then it had recorded 45, 52, 55 and 49 jobs a shape in each arm.
- The key's own limit was far from reached ($838 left). The account balance, shared with
  other projects, was about $2.46.
- A likely cause, not confirmed: the run keeps many requests in flight. If each one's
  worst-case cost is set aside against the balance, they can exceed what is left.
- The output is kept as `fast_path_rule_probes_v22_stopped.jsonl` (the runner's
  `.partial` file, renamed, unchanged). All frozen hashes were checked unchanged
  afterwards.

**Per the stop rule, no verdicts are claimed.** Everything below is descriptive. The
events Primaries 3, 4 and 6 measure all happened before the stop:
- the four drops, at audited jobs 30 to 36;
- the four rewrites;
- each rewrite's first program answer, by job 41.

Readings that need all 70 jobs (Primaries 1, 2 and 5) are on the recorded jobs only.

**The rewrite now starts at the drop (Primary 6's event: 4 of 4 within 1.0 s).**

| Shape | Drop's job | Rewrite started | Written | Tried | Adopted | First program answer | Jobs after the drop (V21) |
|---|---|---|---|---|---|---|---|
| `car_valeting` | 30 | +0.0 s | +3.0 s | +5.8 s | +5.8 s (job 33) | job 34 | **4** (6) |
| `wallpapering` | 30 | +0.0 s | +2.8 s | +5.9 s | +5.9 s (job 33) | job 34 | **4** (5) |
| `locksmith_callout` | 30 | +0.0 s | +3.7 s | +6.2 s | +6.2 s (job 33) | job 34 | **4** (not tested) |
| `solar_panel_cleaning` | 36 | +0.0 s | +3.7 s | +6.2 s | +6.2 s (job 40) | job 41 | **5** (6) |

"Rewrite started" and "Adopted" are measured from the drop. "Written" and "Tried" are
measured from the rewrite's start.

- **The queue log shows each rewrite (`_attempt`) queued and started at +0.0 s.** The
  first `_observe` after the drop came 1.9 to 3.8 s later, which is when V21's rewrites
  would have started.
- **The second program's trial ran alongside** and was recorded REJECTED at +2.7 to
  +3.3 s, as before.
- **Adoption came 5.8 to 6.2 s after the drop,** against V21's 10.7 to 11.9 s and V20's
  25.5 to 44.2 s. That is within the expected 6 to 7 s.
- **Recovery took 4 to 5 jobs after the drop's job,** against V21's 5 to 6. The expected
  range was 2 to 5. The audited answer is recorded a job later than the job itself on 2
  shapes, and the first program answer is held for its audit. That leaves 2 to 3 race
  jobs after each drop (V21: 4).

**The rewrites were right.**
- They served 11, 18, 14 and 15 answers before the stop (10 held each), all right.
- Each one's rule check found 0 disagreements in 600 cases.
- The scorer runs each adopted program offline over all 70 stream jobs, with the true
  labels: all four rewrites are right on every job. That is the code, not the served
  answers; the rest of the run was not recorded.

**No shared-fault replacement:** all four `PLANTED_SECOND` programs were rejected on the
audited job (2 of 3) and served nothing.

**Planted wrong answers:** 1, 1, 7 and 2, from the 25% sample as before.
- `solar_panel_cleaning` again served 7 before its first sampled fault answer, job 36.
- So on the recorded jobs, Primary 2 and condition 3 would read FAILED whatever the rest
  of the run did. Condition 2 held on all 4 drops.

**P against R, recorded jobs only:** P right on 190 of 201, R on 201 of 201. P served 145
program answers and 56 race answers. The time ratio from the analysis script is not
computed for a stopped run.

**Cost:** about $0.92 to the stop. The account balance afterwards was about $2.46.

**What this shows, and what it does not:**
1. **Starting the rewrite at the drop removes the 4 to 6 s wait.** On all four shapes
   the rewrite was queued and started at the drop. It was adopted about 6 s later and
   served 4 to 5 jobs after the drop's job.
2. **With V21's change, recovery is now about 4 jobs:**
   - about 3 s to write;
   - about 3 s to try;
   - the held first answer;
   - the job or so between the audited answer and its verdict.
3. **Not shown:** the run's full 70 jobs. That includes P/R time over the run, and any
   late drop of a rewrite (none happened before the stop).
4. **Not measured:** the cost of the setting when the second program is right. The
   rewrite then ends `NOT_NEEDED`, costing a write, a trial and an attempt. Here every
   `PLANTED_SECOND` was rejected.
5. **A complete rerun needs more account credit.** At about $2.46, the same stop is
   likely.
