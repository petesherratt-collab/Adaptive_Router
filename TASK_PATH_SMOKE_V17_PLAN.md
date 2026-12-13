# Task-path smoke test V17: every car-valeting job as a race, with the third racer on

**Status:** FROZEN 2026-12-13, before any provider call with this run.

**Scope:** a smoke test of the product path, not a test of the claim. All 70 jobs of
bench V30's `car_valeting` stream, 3 at a time, with no program written, so every job
is answered by the race. The first live run of the third racer
(`race_third_on_disagree`, shipped on 2026-12-13).

## The question

When the race's first two answers differ, the product path now waits for a third. If
the third agrees with either earlier answer, that answer is served, not marked. If it
agrees with neither, the first answer is served and marked uncertain, as before.
**On the live path, does the third racer serve the right answer when the first two
differ, and does it leave no wrong answer unmarked?**

In task-path smoke tests V1 to V16, the first two answers differed in 4 of 205 races;
the answer served was wrong in 3 of them and right in 1. All 3 wrong answers in those
205 races came from such a split race, and all 3 were marked. Two splits were on this
task's stream job 37 (once in 4 races of it) and stream job 40 (both of its 2 races).
Both are in this run.

## Code change since V16

- **The third racer** (`race_third_on_disagree`, on by default): when the race's first
  two valid answers differ, wait for a third valid answer; serve the earlier answer it
  agrees with, unmarked; if it agrees with neither, serve the first, marked uncertain.
  A race settled this way is flagged `disagreed` in its result. Tests:
  `tests/test_race_third.py`.
- **A test-only switch in the smoke driver,** `--race-only`: no program is written
  (`max_plan_attempts` 0, through the planted-settings file), so every job races. It
  cannot be used with `--plant-fault`. The driver now keeps `disagreed` in each job's
  row and `race_only` in the header.

## Bench and run

Bench V30, `car_valeting`, jobs 0 to 69 of V33's stream (seed 20261209, length 70), 3 at
a time, no program written. V16's product state was moved out of the repo root.

```bash
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
  --output task_path_smoke_v17.jsonl --label task_path_smoke_v17 --shape car_valeting \
  --jobs 70 --first-job 0 --budget 0.40 --timeout 600 --parallel 3 --race-only
```

## Readings fixed in advance

A **split race** is a job whose row has `disagreed` true: its race's first two valid
answers differed. It is **settled** if it was not flagged uncertain (the third agreed
with one of them). A job is **right** if its answer matches the gold exactly, as before.

1. **The third racer (the primary):**
   - WORKED if at least one split race was settled, and every settled split race was
     right;
   - FAILED if any settled split race was wrong;
   - NOT TESTED if no split race was settled.
2. **Wrong answers unmarked:** NONE if every wrong answer was flagged uncertain; SOME
   otherwise.
3. **The mark:** WORKED if every answer flagged uncertain was printed with
   `| uncertain`, and no other was; NOT TESTED if no answer was flagged; FAILED
   otherwise, as in V11.
4. **No program written:** WORKED if, at the end, the record holds no program, no
   attempts, no demotions and no claim, no job took or was refused the claim, and every
   job's route was `race`; FAILED otherwise.
5. **Runs cleanly:** as before: all 70 processes exit normally and print an answer,
   within 600 s each.
6. **Right answers:** WORKED if 70 of 70; otherwise FAILED, with the count.
7. **Jobs overlapped:** MET if at least 3 processes ran at once.

**Descriptive (not criteria):** the number of split races, settled and marked, by stream
job; for each split race, the model served, its answer and the gold; the extra time a
split race took (its `total_ms` against the median of the others); the number of races
whose racers all agreed (the record's examples) and its `disagreements` count; the calls
made.

## Expectation (stated before the run, not a criterion)

- **The third racer: WORKED, most likely.** Stream job 40 split both times it raced: in
  V9 the answer served was right, in V10 it was wrong (an upper-case "SUV"). The logs
  keep only the answer served, so which of the other racers were right is not known.
  The slips seen so far were one racer's format or arithmetic, so a third answer will
  most likely agree with the right one.
- **Split races: 1 to 3.** Stream jobs 37 and 40 are the likeliest. At 4 in 205 races,
  70 races would give about 1.4.
- **NOT TESTED is possible** if no race splits (stream job 40 might not split this time),
  or if every split ends in three different answers.
- **Wrong answers unmarked: NONE.** Every wrong answer so far came from a split race. A
  wrong answer the first two racers agree on would be SOME, and would not be caught by
  any setting on the race.
- **The mark: NOT TESTED, most likely,** since a split race now marks only when the third
  answer agrees with neither.
- **No program written: WORKED; runs cleanly; right answers 70 of 70 likely; overlap
  MET.**
- **A settled split race takes longer:** about 0.02 to 0.3 s more than the second
  answer, since the third answer came 0.02 s after the second in V16.

## Cost and stop rules

- **Estimate:** about 10 to 15 cents, about 350 whole-task calls (5 a job), no writing
  and no probes.
- **Credit before the run:** about $19.95, shared with other projects.
- **Stop rules:** a job whose process fails or exceeds 600 s, or spend over $0.40. Jobs
  already running are let finish.
- **Time:** about 2 to 3 minutes.

## Result (2026-12-13): the third racer NOT TESTED, no race split; 70/70 right; no program written WORKED; no wrong answer unmarked

All 70 `car_valeting` jobs (stream jobs 0 to 69), 3 at a time, every job a race, no
stop, 350 calls (all whole-task, 5 a job), no provider errors, 102 s in all. All 33
frozen hashes were checked unchanged after the run.

**What happened:** no race split. In every race the racers gave one answer between them:
the record counted no disagreement and kept all 70 races as examples, each matching the
gold. Stream jobs 37 and 40, which split in V9 and V10, gave no split this time; both
were answered first by `anthropic/claude-haiku-5.5`, right, in 1.8 s and 1.5 s.

**Primary: the third racer: NOT TESTED.** No race's first two answers differed, so no
third answer was waited for.

**Wrong answers unmarked: NONE.** No answer was wrong.

**The mark: NOT TESTED.** No answer was flagged uncertain, and none was printed with
`| uncertain`.

**No program written: WORKED.** At the end the record held no program, no attempts, no
demotions and no claim; no job took or was refused the claim; all 70 routes were `race`.

**Runs cleanly: WORKED.** Every process exited normally and printed an answer.

**Right answers: WORKED,** 70 of 70.

**Jobs overlapped: MET** (3 at once).

**Descriptive:**
- **Split races:** none in 70. With V1 to V16, 4 in 275 races (about 1.5%).
- **The model served (the first to answer):** `anthropic/claude-haiku-5.5` 48 times,
  `deepseek/deepseek-v4.1-flash` 17, `openai/gpt-6-luna` 4, `openai/gpt-5.6-luna` 1.
- **Times:** answers a median 1,503 ms (1,139 to 2,435). A process ran a median 4.2 s,
  since it waits for every racer before it exits (open item 1).
- **Calls:** 350, all whole-task.

**Cost:** about 18 cents by the credit counter, settled (from $600.048 to $600.227; the
last 1.5 cents showed 5 minutes after the run, then no change for 25 minutes). That is
above the estimate of 10 to 15: 350 whole-task calls at about 0.05 cents each, where the
estimate scaled from V13 to V16, whose calls averaged about 0.035 cents. About $19.77 is
left.
