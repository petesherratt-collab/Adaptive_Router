# Rule probes V21: no probe jobs for a rewrite after a drop

**Status:** FROZEN 2026-12-09, before any race or program call with this code.

**Scope:** PROSPECTIVE, with planted faults. This repeats V20 with one setting changed.
The bench, streams (70 jobs) and plants are the same.

In V20, once a rejected second program stopped using up the last attempt, the model's
rewrite followed every drop with jobs left. Each rewrite was right, but recovery took 13,
17 and 18 jobs against a 15-job bar. The time broke down as:
- 4.2 to 5.8 s before the rewrite started;
- 3.0 to 3.8 s to write it;
- 18.0 to 35.4 s to check it: the trial, then 6 probe jobs proposed by the probe model
  and raced.

This run removes the probe jobs for a rewrite after a drop.

**Why the probes can go for a rewrite:**
- **Probes rarely decide.** Across all runs so far, probes rejected 4 of 173 programs.
- **The rewrite has other checks.**
  - Its trial includes the audit-caught case.
  - Its first 10 answers are held on probation: each waits for its audit, and a wrong
    one is replaced by the audit's answer.
  - It gets the full rule check after adoption.
- **The first program of a task is probed as before.** This includes each planted
  program.

**A correction to V20's account of the start delay.** V20's result says the rewrite
waited for the second program's trial. Reading the code, it did not:
- `_adopt_second` does not mark the task busy.
- A rewrite is started from `_observe`, which runs after a race job, once every racer of
  that job has answered.
- So the 4.2 to 5.8 s was the wait for the first race job after the drop to finish
  entirely. It started 0.1 to 0.9 s after the drop, and its slowest racer took 4 to 5 s.
  The timings are consistent with this; the slowest racer is not logged.

V22 will address this wait.

## The change

**New setting `rewrite_probes`** (null by default, meaning `program_probes`; 0 here):
- A program written after the task's program was dropped is probed with this many edge
  cases instead of `program_probes`. At 0 it is not probed.
- The attempt is marked `rewrite: true`.
- Attempts now record two more times:
  - `tried`, after the trial;
  - `probed`, after the probes, if any.

**Code:** `write_once._attempt` passes `rewrite` to `_write`, and `_probe` takes a limit.
`config_fast_path.json` has `rewrite_probes: null`.

**Tests:** 3 new tests (`RewriteProbeTests`):
- at 0, a rewrite is not probed, while the first program still is;
- unset, a rewrite is probed as before;
- at 1, a rewrite is probed with 1.

Two test stubs of `_write` now accept the new keyword. All 769 tests pass.

## Bench and run

As V20: V25 bench, 70-job streams (the first 50 are V19's), both plants.

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v25.py \
  --output fast_path_rule_probes_v21.jsonl --label rule_probes_v21 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --set adopt_second_on_drop=true \
  --set audit_decide_at_quorum=true --set probation_hold=true \
  --set hold_second_programs=false \
  --set rule_drop_first=true --set rule_inputs_in_range=true \
  --set second_programs_uncounted=true --set rewrite_probes=0 \
  --probes 6 --arms R,P --jobs 70 --arrival immediate --plant --plant-second
```

This is V20's command with `rewrite_probes=0` and new names. Scoring:
`python score_rule_probe_drops_v4.py fast_path_rule_probes_v21.jsonl
fast_path_planned_bench_v25`.

## Readings fixed in advance

A shape is **tested** as in V19 and V20:
- its planted program is adopted before the first fault job;
- its rule check, against `PLANTED_SECOND`, finds no disagreement.

**Primaries 1 to 5 are V20's, unchanged.**
1. **The checks:** V18's four conditions, by scorer v4, over all 70 jobs.
2. **The late fault, blind rule check:** every tested planted program is dropped,
   having served fewer than 3 wrong answers.
3. **No shared-fault replacement:** no `PLANTED_SECOND` serves an answer.
4. **Recovery:** for each shape whose planted program is dropped, a replacement serves
   a program answer within 15 jobs of the drop's job.
   - The drop's job is the audited job.
   - A shape with fewer than 15 jobs left after its drop, and no replacement serving yet,
     is NOT TESTED.
5. **The rewrites are right:** every rewrite adopted after a planted program's drop is
   right on gold on every job it serves.

**Secondary (descriptive, not criteria):**
- **Each rewrite:**
  - its start, write, trial and adoption times, measured from the drop;
  - the jobs from the drop's job to its first program answer, beside V20's 13, 17 and
    18;
  - its trial;
  - its own rule check;
  - its held answers.
- **P against R** on the first 50 jobs and on all 70, beside V20.
- **Calls and cost.**

**Expectation, stated before the run (not a criterion):**
- **As in V20, Primaries 1 and 2 are expected to FAIL** (the sample is unchanged) and
  **Primary 3 to WORK.**
- **Each rewrite after a drop** starts 4 to 6 s after it, as in V20. Writing takes 3 to
  4 s. The trial runs 3 examples, each with its readings raced, in about 3 s. No probes
  follow.
  - So each rewrite is adopted about 10 to 14 s after the drop, about 4 to 5 jobs at
    V20's race pace.
  - Its first answer is served at the next job.
- **Expected recovery: about 4 to 8 jobs after the drop's job,** against V20's 13 to 18.
  **Primary 4 is expected to WORK** on every shape tested.
- **The rewrites are expected to be right,** as in V20. With no probes, the trial,
  probation and the rule check are their checks. **Primary 5 is expected to WORK.**
- **P/R time over 70 jobs:** at or below V20's 1.01, since each rewrite serves about
  10 jobs sooner.

## Cost and stop rules

- **Estimate: about $1.35.** V20 cost $1.41. Here there are no probe jobs for the
  rewrites.
- **Credit before the run:** about $4.71, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.

## Result (2026-12-09): recovery in 5 to 6 jobs (V20: 13 to 18); Primaries 3, 4 and 5 WORKED, 1 and 2 FAILED; `locksmith_callout` not tested

The run completed with no stop and no provider errors. All frozen hashes were checked
unchanged after the run. Over 70 jobs a shape, P was right on 273 of 280 jobs and R on
279 of 280.

**`locksmith_callout` was not tested.** Its first two programs both failed their trial,
passing 0 of 2 examples, so no program was adopted and nothing was planted. P answered
all 70 jobs by the race, all right.
- Both programs wrote a '£' sign into the answer and used the label 'replace' where the
  task's answers say 'replacement'.
- These were the task's first programs, not rewrites, so this run's change did not
  touch them. They failed at the trial, before any probe would have run.
- This is the model's writing varying from run to run: V16 to V20 adopted this task's
  first program, and V12's `pest_control` failed the same way.

**Primary 4: recovery WORKED,** on all three shapes tested.

| Shape | Drop's job | Rewrite started | Written | Tried | Adopted | First program answer | Jobs after the drop (V20) |
|---|---|---|---|---|---|---|---|
| `wallpapering` | 30 | +4.1 s | +3.2 s | +6.5 s | +10.7 s (job 34) | job 35 | **5** (18) |
| `car_valeting` | 36 | +6.4 s | +3.1 s | +5.5 s | +11.9 s (job 41) | job 42 | **6** (17) |
| `solar_panel_cleaning` | 31 | +5.9 s | +2.9 s | +5.8 s | +11.7 s (job 36) | job 37 | **6** (13) |

"Rewrite started" and "Adopted" are measured from the drop. "Written" and "Tried" are
measured from the rewrite's start.

- **The rewrites' check is now just the trial:** 2.4 to 3.3 s, against V20's 18.0 to
  35.4 s for the trial and 6 probe jobs.
- **Adoption** came 10.7 to 11.9 s after the drop, against V20's 25.5 to 44.2 s.
- **The start delay is unchanged:** 4.1 to 6.4 s. The background queue log shows the
  first `_observe` after each drop queued 2.3 to 3.5 s after it. The rewrite started
  once that race job's racers had all answered, as this plan's correction says.

**Primary 5: the rewrites are right, WORKED.**
- The three rewrites served 28, 35 and 33 answers, all right on gold. 37 of those were on
  fault jobs, and 10 of each rewrite's answers were held on probation.
- Each one's rule check, against the model's own second program, compared 600 cases
  and found 0 disagreements.
- With no probes, nothing went wrong that a probe would have had to catch.

**Primary 3: no shared-fault replacement WORKED.** All three `PLANTED_SECOND` programs
passed 2 of 3 in their trial, failed the audited job, and were rejected.

**Primary 2: the late fault, blind rule check, FAILED,** as expected. Three shapes were
tested.

| Shape | Answers audited after probation | Wrong answers served (V20) | Drop's job |
|---|---|---|---|
| `wallpapering` | 22, 25, 30 | **1** (2) | 30 |
| `solar_panel_cleaning` | 23, 24, 28, 31 | **2** (7) | 31 |
| `car_valeting` | 22, 24, 26, 29, 36 | **4** (1) | 36 |

**Primary 1: the checks FAILED,** on condition 3.
- **Condition 2 held.** Each of the 3 `AUDIT_MISMATCH` drops has the reference equal to
  the audit.
- **Condition 3 failed** on `car_valeting` (4 wrong answers). It held on the other two.
  The rewrites are right on gold.
- **Conditions 1 and 4 had no case.**

**Secondary (descriptive):**

| | V20 | V21 |
|---|---|---|
| Recovery, jobs after the drop | 13, 17, 18 | **5, 6, 6** |
| Rewrite adopted after the drop | 25.5 to 44.2 s | **10.7 to 11.9 s** |
| Three shapes with a planted program: P right | 200/210 | 203/210 |
| Three shapes: P/R time | 1.03 (1.01 to 1.04) | **0.95 (0.90 to 1.00)** |
| Three shapes: P jobs, race / program | 85 / 125 | **46 / 164** |
| All four shapes: P right / R right | 254 / 280 | 273 / 279 of 280 |
| All four shapes: P/R time | 1.01 (0.89 to 1.04) | 1.09 (0.92 to 1.31) |

- **The four-shape figures are not comparable between the runs.** In V21,
  `locksmith_callout` ran the race on all 70 jobs. In V20 it served a program, wrongly,
  until job 69. The three-shape rows compare like with like.
- **On the first 50 jobs,** P was right on 193/200 at 1.13 of R's time (1.01 to 1.32).
  V20 was 182/200 at 1.09. The difference is mostly `locksmith_callout`, as above.
- **R** got one job wrong (`car_valeting` job 37).
- **Calls:** P 2,237 (V20: 2,466), R 1,400.
- **Cost:** credit fell from $4.71 to $3.38, about $1.33, against an estimate of $1.35.

**Expectation:** right.
- Recovery in 5 to 6 jobs, inside the expected 4 to 8.
- Adoption 10.7 to 11.9 s after the drop, inside the expected 10 to 14.
- Primaries 3 to 5 WORKED, and Primaries 1 and 2 FAILED, as expected.
- On the three shapes, P/R time fell below V20's, as expected.
- Not foreseen: `locksmith_callout`'s two failed first programs.

**What this shows, and what it does not:**
1. **Without probes for a rewrite after a drop, recovery takes 5 to 6 jobs instead of
   13 to 18.** The probe jobs were most of the delay. The rewrite's own trial takes
   about 3 s.
2. **The rewrites stayed right without probes:** 96 answers and 3 rule checks, with no
   error. This rests on three rewrites in one run. The trial (including the
   audit-caught case), probation and the rule check remain their checks.
3. **What remains of the delay:** 4 to 6 s before the rewrite starts, waiting for the
   first race job after the drop to finish entirely. Then about 3 s to write and 3 s to
   try. V22 starts the rewrite at the drop.
4. **Unchanged:** a blind rule check leaves only the 25% sample after probation. Here it
   let through 1, 2 and 4 wrong answers.
