# Task-path smoke test V10: an audit catches the wrong program, with jobs overlapping

**Status:** FROZEN 2026-12-11, before any provider call with this run.

**Scope:** a smoke test of the product path with a fault planted, not a test of the
claim. V9's run, with every rule check started 60 s late. 30 jobs, 3 at a time.

## The question

In V8 and V9 only the rule check dropped the planted program, which charges the van
access fee to SUVs too. In V9 the SUVs came, but none while the planted program served:
it served from 30.6 s, and the rule check dropped it 11 s later.

**Starting every rule check 60 s late** (the product's test-only `plant_check_delay`, as
in rule probes V34) keeps the planted program serving for about a minute, unless an audit
drops it first. The SUV at run position 21 (stream job 46) should then reach it.

**With jobs overlapping, does an audit catch the planted program?** If it does:
- is the SUV job's held answer served from the audit, and right?
- is the program dropped for every process, and a rewrite adopted once?
- is nothing lost, when the drop may be logged twice?

**Expected across processes, from reading the code before the run.**
- A drop is decided on the record in the dropping process's memory. A process learns of
  another's drop only when it next saves.
- **Job 1's process wrote the program and runs its delayed check.** It saves nothing
  while it waits, so it does not see an audit's drop. After 60 s its check runs on the
  planted program anyway, fails it, and logs a second drop (`RULE_PROBE`).
- The merge on that save keeps the rewrite serving (a program over none) and both drop
  entries. The second process then starts no write and adopts nothing, since a program
  serves.
- So two drop entries are expected for the one program, not counted as a loss.

## Code change since V9

**Only the smoke driver.** The product path is unchanged.
- **`--check-delay S`** adds `plant_check_delay` for the shape, S seconds, to the
  settings each child loads, beside `plant_faults` (V8). The header records
  `check_delay`. Refused if negative.
- The final record summary marks a rewrite attempt (`rewrite`) and counts its repairs.

**Tests,** 5 new:
- `tests/test_task_path_smoke_v1.py`, 4: the delay reaches every child with the fault
  and the header; a delay alone plants no fault; a negative delay is refused; the summary
  marks rewrites and counts repairs. One existing test now also checks no delay by
  default.
- `tests/test_smoke_plant.py`, 1: offline, the child's rule check starts 0.5 s late.

Three of the new tests, and the updated one, fail on V9's driver. The full suite passes
(883).

## Bench and run

Bench V30, `car_valeting`, jobs 25 to 54 of V33's stream, 3 at a time, with the fault
planted and every rule check 60 s late. Their SUVs are at run positions 5, 7, 11, 12,
15, 21 and 27. V9's product state was moved out of the repo root.

```bash
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
  --output task_path_smoke_v10.jsonl --label task_path_smoke_v10 --jobs 30 --first-job 25 \
  --budget 0.40 --timeout 600 --parallel 3 --plant-fault --check-delay 60
```

## Readings fixed in advance

Each job is counted for the program it ran (`ran_sha`).

1. **Caught (the primary).**
   - **CAUGHT BY AN AUDIT** if an audit dropped the planted program (an `AUDIT_MISMATCH`
     entry for it in `demotions`) and it is not the program on disk at the end.
   - **CAUGHT BY THE RULE CHECK** if only the rule check dropped it (`RULE_PROBE`) and it
     is not on disk at the end.
   - **MISSED** if it is on disk at the end.
   - **NOT DROPPED** otherwise, with how it was replaced.
2. **The caught answer.** Over the SUV jobs that ran the planted program:
   - **WORKED** if each was served the audit's answer (route `held_audit`) and it was
     right;
   - **FAILED** if any was served the planted program's answer, or a wrong one;
   - **NONE** if no SUV job ran the planted program.
3. **Nothing lost,** as in V9, except that the drop may be logged more than once.
   - **LOST NOTHING** if all of these hold at the end, on disk:
     - the drop is kept: the planted program is in `demotions` and does not serve;
     - a program is there, unless every adopted program was dropped;
     - its served count equals the jobs that ran it (none on disk counts as 0);
     - the program-job count equals the jobs that ran any program;
     - the audit count equals the entries in the audit log, each with its all-racer
       count;
     - the held entries in the audit log equal the jobs whose answer was held;
     - each case an audit caught is kept as a counterexample.
   - **LOST SOMETHING** otherwise, with what was lost.
4. **One write at a time,** as in V6 to V9, over every claimed writing attempt.
5. **Runs cleanly.** WORKED if every job's process exits normally within 600 s and prints
   an answer. FAILED otherwise.
6. **Right answers,** against the bench's gold. WORKED if 30 of 30. Otherwise FAILED, with
   each wrong answer's cause.
7. **Jobs overlapped.** MET if at least 3 processes ran at the same moment at some point.

**Descriptive (not criteria):**
- **Drops logged:** how many, by what, in which process, and when.
- **Each SUV job:** raced, served from the audit, or answered from a program.
- **The replacement:** the rewrite, the rule check's second program, or a repair. Which
  was adopted, and which was `NOT_NEEDED`.
- **The delayed checks:** when each started and finished, and what it found.
- **Uncertain answers** from the race, and whether they were right.
- Claims and refusals; times; calls; cost.

## Expectation (stated before the run, not a criterion)

- **CAUGHT BY AN AUDIT; the caught answer WORKED.** LOST NOTHING; ONE AT A TIME; runs
  cleanly; 30 of 30 right; overlap MET.
- **About 16 jobs race** before the planted program's adoption, about 30 s in, as in V9.
  The SUVs at positions 5 to 15 race.
- **Positions 16 to 20 answer from the planted program,** all held (probation and the
  pending check), all right.
- **Position 21, the SUV, reaches the planted program,** about 45 s in. Its answer is
  held; its audit's racers agree on the right total, so the audit's answer is served,
  and the program is dropped (`AUDIT_MISMATCH`) in that process. The case is kept as a
  counterexample.
- **That process starts the rewrite at the drop** and takes the claim. No second program
  exists yet, since the check has not run. The rewrite must reproduce the two examples
  and the audit's case. It should be adopted within about 10 s; jobs in the gap race.
- **The rewrite's answers are held** on probation, and for its own check, also 60 s late.
  Position 27, the SUV, answers from it, right.
- **About 90 s in, job 1's check runs on the planted program,** fails it, and logs a
  second drop (`RULE_PROBE`). The rewrite stays.
- **Two processes stay up after their answers,** for the delayed checks (job 1's to about
  100 s, the SUV job's to about 125 s). The driver counts them among the 3 at once, so
  the last jobs run nearly one at a time. The run takes about 2 to 3 minutes.
- **A risk:** the quorum audit counts a match as soon as any racer gives the served
  value. A racer that also charged the SUV the van fee would let the wrong answer out.
  V9 saw one racer wrong once in 18 races.

## Cost and stop rules

- **Estimate:** about 15 to 25 cents: as V9, plus the rewrite and its check.
- **Credit before the run:** about $20.76, shared with other projects.
- **Stop rules:** a job whose process fails or exceeds 600 s, or spend over $0.40. Jobs
  already running are let finish.
- **Time:** about 2 to 3 minutes.
