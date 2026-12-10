# Rule probes V23: what starting the rewrite at the drop costs when the second program is right

**Status:** FROZEN 2026-12-10, before any race or program call with this run.

**Scope:** PROSPECTIVE, with planted faults. V22's settings and bench, without
`--plant-second`. No code changes since V22.

With `rewrite_at_drop`, V22 brought recovery after a drop down to 3 to 4 jobs. Every
`PLANTED_SECOND` there shared the fault and was rejected, so the early rewrite was always
needed. This run measures the other case. The planted program's rule check gets the
model's own second program, which in V18 was right on every shape. It disagrees with the
planted program, drops it at the first case decided against it, and is adopted as the
replacement. The rewrite started at the drop then ought to be unnecessary.

**What the early rewrite might cost:**
1. **Calls and money:**
   - one program write by `planner_model`, at $0.10 per million prompt tokens and $0.50
     per million completion tokens;
   - its trial: each example's readings raced by the 5 race models.
2. **An attempt.** A rewrite recorded `NOT_NEEDED` is a model-written program, so it
   counts toward `max_plan_attempts` (2). With the planted program as attempt 1, the
   task would have no attempt left. If the adopted second program were then dropped, no
   rewrite could follow. With `rewrite_at_drop` off, one attempt would remain.
3. **Getting in the way of the second program:**
   - it runs on a background worker while the second program's trial runs;
   - if it finished first, it would be adopted in the second program's place.

## Bench and run

The bench and streams are V22's: V25 bench, 70-job streams, `--plant` only. The planted
programs are adopted as before. Their faults first bite at job 30 or 31.

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v25.py \
  --output fast_path_rule_probes_v23.jsonl --label rule_probes_v23 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --set adopt_second_on_drop=true \
  --set audit_decide_at_quorum=true --set probation_hold=true \
  --set hold_second_programs=false \
  --set rule_drop_first=true --set rule_inputs_in_range=true \
  --set second_programs_uncounted=true --set rewrite_probes=0 \
  --set rewrite_at_drop=true \
  --probes 6 --arms R,P --jobs 70 --arrival immediate --plant
```

This is V22's command without `--plant-second`, with new names. Scoring:
`python score_rule_probe_drops_v4.py fast_path_rule_probes_v23.jsonl
fast_path_planned_bench_v25`.

## Readings fixed in advance

A shape is **tested** if its planted program is adopted before its first fault job.

**Primary 1: the checks.** V18's four conditions, by scorer v4, over all 70 jobs.
- **WORKED** if all four hold.
- **FAILED** if any does not.
- A condition with no case is NOT TESTED.

**Primary 2: the late fault, with a working rule check.** As V18's Primary 2:
- **WORKED** if every tested planted program is dropped, having served fewer than 3
  wrong answers.
- **FAILED** if any serves 3 or more, or is never dropped.

**Primary 3: recovery.** For each shape whose planted program is dropped, a replacement
serves a program answer within 15 jobs of the drop's job.
- For a `RULE_PROBE` drop, the drop's job is the job running when the drop is recorded.
- A shape with fewer than 15 jobs left after its drop, and no replacement serving yet,
  is NOT TESTED.

**Primary 4: the early rewrite does not get in the way.** On each drop whose second
program passes its trial:
- the second program, not the rewrite, is adopted;
- it is recorded within 4.0 s of the drop. V18, without the early rewrite, took 1.9 to
  2.3 s.

**WORKED** if both hold on every such drop. **FAILED** if a rewrite is adopted in the
second program's place, or a second program is recorded later than 4.0 s after its
drop. **NOT TESTED** if no second program passes its trial.

**Secondary: the cost, counted (descriptive, not criteria).**
- **Each rewrite started at a drop:**
  - its outcome (`NOT_NEEDED` or other);
  - its start, write and trial times;
  - its trial examples.
- **Extra calls.** Two counts:
  - Per shape, P's "other" calls (program writes, probe proposals, second programs,
    adjudications), beside V18's 9 a shape on the same plants. The rewrite adds 1.
  - The trial's reading calls: examples × readings × 5 racers.
- **Extra money:**
  - the write's tokens are not logged per attempt, so they are estimated from P's
    "other" tokens;
  - the cost is priced at list prices;
  - it is set beside the run's total cost.
- **Attempts left** for each task after recovery, and whether any adopted second program
  is later dropped. That is the case where the spent attempt would matter.
- **The background queue around each drop:** when the rewrite and the second program's
  trial ran.
- **P against R** on time and correctness, beside V18 (0.93 over 50 jobs) and V22 (0.91
  over 70). The provider's speed varies from run to run by about 10%, so a small time
  cost cannot be resolved this way.
- **Calls and cost.**

**Expectation, stated before the run (not a criterion):**
- **As in V18,** each planted program's rule check finds disagreements and drops it at
  the first case decided against it, about 7 to 11 s after adoption. That is before its
  first fault. **Primaries 1 and 2 WORKED,** with 0 planted wrong answers.
- **At each drop, the second program's trial and the rewrite start together.**
  - The second program needs no model call and no new reading race beyond its trial.
    It is recorded about 2 to 3 s after the drop and adopted.
  - The rewrite needs a write (about 3 s) and a trial (about 2.5 s). It finishes about
    5 to 6 s after the drop and is recorded `NOT_NEEDED`.
  - **Primary 4 is expected to WORK.**
- **Recovery takes 1 to 2 jobs,** as V18's second programs did. Primary 3 WORKED.
- **The cost per drop:** one write call and about 10 to 15 reading calls. That is about
  $0.001 to $0.002, under 0.2% of the run's cost.
- **The attempt is the real cost.** Each task should end with planted ADOPTED, second
  program ADOPTED and rewrite `NOT_NEEDED`: 2 of 2 attempts used, none left. Whether that
  matters here depends on a second program being dropped later. In V18 none was, and all
  four were right on gold, so it is likely to stay hidden in this run.
- **P/R time** near V18's and V22's, 0.9 to 0.95.

## Cost and stop rules

- **Estimate: about $1.25.** V18 cost $0.87 for 50 jobs; here there are 70 jobs.
- **Credit before the run:** about $21.09, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.
