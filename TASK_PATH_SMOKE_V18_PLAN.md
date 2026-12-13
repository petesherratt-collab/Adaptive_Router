# Task-path smoke test V18: a slip planted in every other race, for the third racer to settle

**Status:** FROZEN 2026-12-13, before any provider call with this run.

**Scope:** a smoke test of the product path, not a test of the claim. 30 jobs of bench
V30's `car_valeting` stream, 3 at a time, every job a race (as V17), with a slip planted
in every other race so that its first two answers differ. The live run of the third
racer (`race_third_on_disagree`) that V17 could not give.

## The question

V17 ran 70 races and none split by itself: in every race the racers gave one answer.
Split races are about 1.5% of races (4 in 275 in V1 to V17), too rare to wait for. So
this run makes them: on every other job the first answer the race reads is spoiled,
its label put in capitals, as a racer gave it in V10. The race's first two answers then
differ, and the race waits for a third. **When it does, with live racers, does the
third answer settle the race on the right answer, and what does the wait cost?**

## Code change since V17

Test only, in the smoke driver (`run_task_path_smoke_v1.py`); no product code changed.
- **`--plant-slip`,** with `--race-only` only: on jobs at even positions (0, 2, ..., 28)
  the child process wraps the race's gate (`WriteOnceRouter._gate_answer`) so the first
  valid answer it reads has the label before its first colon in capitals
  (`suv: total 70.00 | cars 2` becomes `SUV: total 70.00 | cars 2`). Only the gate's
  copy is spoiled: learning reads the racers' own answers.
- **The gate's answers kept:** for every job, the answers the gate read, in order, with
  their model, value and when each came (`gate_answers`, in ms from the gate's start),
  and the slip if any (`slip`: the model, its own answer, the spoiled one).
- Tests: `tests/test_plant_slip.py` (the slip splits a race and the third settles it;
  learning keeps the racers' own answer; with the third racer off the spoiled answer is
  served marked; no slip on the other jobs; the spoiled value) and 4 new tests in
  `tests/test_task_path_smoke_v1.py` (even positions only; refused without
  `--race-only`; none by default; kept in the row).

## Bench and run

Bench V30, `car_valeting`, jobs 0 to 29 of V33's stream (seed 20261209, length 70), 3 at
a time, no program written, the slip on positions 0, 2, ..., 28 (15 jobs). V17's product
state was moved out of the repo root.

```bash
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
  --output task_path_smoke_v18.jsonl --label task_path_smoke_v18 --shape car_valeting \
  --jobs 30 --first-job 0 --budget 0.30 --timeout 600 --parallel 3 --race-only --plant-slip
```

## Readings fixed in advance

A **spoiled race** is a job whose row has a `slip`. It is **settled** if its row has
`disagreed` and is not flagged uncertain (the third answer agreed with one of the first
two). A job is **right** if its answer matches the gold exactly, as before.

1. **The third racer (the primary):** over the spoiled races:
   - WORKED if every spoiled race was settled and right;
   - FAILED if any spoiled race was served a wrong answer not flagged uncertain (the
     spoiled one included);
   - PARTLY if none failed but some ended flagged (no third answer agreed with either);
   - NOT TESTED if no race was spoiled.
2. **The slip planted:** WORKED if every job at an even position has a `slip`, the first
   answer its gate read is the spoiled value, and no job at an odd position has a slip;
   FAILED otherwise.
3. **Wrong answers unmarked:** NONE if every wrong answer of the 30 was flagged
   uncertain; SOME otherwise.
4. **The mark:** WORKED if every answer flagged uncertain was printed with
   `| uncertain`, and no other was; NOT TESTED if no answer was flagged; FAILED
   otherwise, as in V11.
5. **The slip stays out of learning:** WORKED if every example in the record matches
   its job's gold (no spoiled value kept); FAILED otherwise.
6. **No program written:** as V17.
7. **Runs cleanly:** as before, within 600 s each.
8. **Right answers:** WORKED if 30 of 30; otherwise FAILED, with the count.
9. **Jobs overlapped:** MET if at least 3 processes ran at once.

**Descriptive (not criteria):** the wait: for each spoiled race, the time from the second
answer the gate read to the third, and the median answer time of spoiled races against
the others; the model the slip hit, the model served and the third answer's model;
splits on unspoiled races, if any; the record's examples and `disagreements`; the calls.

## Expectation (stated before the run, not a criterion)

- **The third racer: WORKED.** In V17 the racers agreed on the gold in all 70 races, so
  the second and third answers should be right and agree.
- **Risk: a racer puts the label in capitals by itself,** as `claude-haiku` did once in
  V10. If it is the second or third answer of a spoiled race, it agrees with the spoiled
  answer and the race serves a wrong answer unmarked: FAILED, and a real limit of a
  two-of-three vote. Not seen in V17's 350 answers.
- **The slip planted WORKED; wrong answers unmarked NONE; the mark NOT TESTED, most
  likely; the slip stays out of learning WORKED; no program written WORKED; runs
  cleanly; 30 of 30; overlap MET.**
- **The wait:** a spoiled race is served at its third answer instead of its second.
  How long that is on live racers is what this run measures: V16's one split race had
  the third answer 0.02 s after the second, and the five racers' answers there spread
  over 0.9 to 3.5 s. A guess: a median of about 0.1 to 0.5 s more for spoiled races.

## Cost and stop rules

- **Estimate:** about 8 to 10 cents: about 150 whole-task calls at about 0.05 cents each
  (V17).
- **Credit before the run:** about $19.77, shared with other projects.
- **Stop rules:** a job whose process fails or exceeds 600 s, or spend over $0.30. Jobs
  already running are let finish.
- **Time:** about 1 minute.

## Result (2026-12-13): the third racer WORKED, 15 of 15 spoiled races settled on the right answer; a split race costs about 0.4 s; 30/30 right

30 `car_valeting` jobs (stream jobs 0 to 29), 3 at a time, every job a race, the slip on
the 15 even positions, no stop, 150 calls (all whole-task), no provider errors, 43 s in
all. All 34 frozen hashes were checked unchanged after the run.

**What happened:** on each of the 15 spoiled races, the gate read the spoiled first answer
(its label in capitals), then a second answer, right, that differed from it, and waited
for a third. Every third answer was right and agreed with the second, so the second was
served, unflagged, and the row shows `disagreed`. The slip fell on
`anthropic/claude-haiku-5.5` 12 times (the racer that most often answers first),
`deepseek/deepseek-v4.1-flash` twice and `openai/gpt-6-luna` once. The third answer came
from `openai/gpt-6-luna` 12 times. On the 15 other races the gate read two answers, both
right and the same, and served the first, as before. No race split by itself.

**Primary: the third racer: WORKED.** 15 spoiled races, 15 settled by the third answer,
15 right; none flagged.

**The slip planted: WORKED.** Every even position had a slip, its gate's first answer was
the spoiled value, and no odd position had one.

**Wrong answers unmarked: NONE.** No answer was wrong.

**The mark: NOT TESTED.** No answer was flagged uncertain, and none was printed with
`| uncertain`.

**The slip stays out of learning: WORKED.** The record kept 30 examples, one from every
race, the 15 spoiled ones included, each matching its job's gold; it counted no
disagreement. Learning read the racers' own answers.

**No program written: WORKED.** No program, attempts, demotions or claim in the record;
no job took or was refused the claim; every route `race`.

**Runs cleanly: WORKED.** **Right answers: WORKED,** 30 of 30. **Jobs overlapped: MET.**

**Descriptive:**
- **The wait:** from the second answer the gate read to the third, a median 400 ms
  (5 to 801 ms over the 15). The answer was served 3 to 20 ms after the third came.
- **Answer times:** spoiled races a median 1,956 ms (1,126 to 2,350); the others 1,559
  ms (1,187 to 1,832). So a split race was served about 0.4 s later, about a quarter
  more. At about 1.5% of races splitting by themselves, that is about 6 ms a race on
  average.
- **Splits on unspoiled races:** none.
- **Calls:** 150, all whole-task. A process ran a median 4.1 s, waiting for every racer.

**Cost:** about 8 cents by the credit counter, settled (from $600.227 to $600.304; the
last 1.7 cents showed 5 minutes after the run, then no change for 25 minutes), within
the estimate of 8 to 10. About $19.70 is left.
