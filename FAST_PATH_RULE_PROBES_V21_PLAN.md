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
