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

## Result (2026-12-11): CAUGHT BY AN AUDIT; the caught answer WORKED; LOST NOTHING; ONE AT A TIME; 29/30 right

30 `car_valeting` jobs (stream jobs 25 to 54), 3 at a time, the fault planted, every
rule check 60 s late, no stop, 320 calls, no provider errors, 117 s in all. All 29 frozen
hashes were checked unchanged after the run.

**What happened:**
- **Jobs 0 to 15 raced.** Job 1's process took the claim 3.8 s in and wrote a program. It
  passed its trial (2 of 2) and probes (6 of 6) and was swapped for the planted one
  (`2ce96173`), adopted 29.2 s in. 12 processes found the claim and stood back. The SUVs
  at positions 5 to 15 raced.
- **The planted program's rule check waited 60 s,** from 29.2 s to 89.2 s, in job 1's
  process.
- **Positions 16 to 20 answered from the planted program** (no SUV), all held, all
  audits matching, all right.
- **Position 21, the SUV at stream job 46** (a BMW X5, 2 cars, interior, 22 miles),
  reached the planted program at 41.9 s. The program said 82.80: the van fee on both
  cars, 10.00 too much. The answer was held; the audit's racers agreed on 72.80, so the audit's answer
  was served (route `held_audit`, right), and the planted program was dropped
  (`AUDIT_MISMATCH`) 43.7 s in, in that process. The case was kept as a counterexample.
  The hold cost that job 827 ms.
- **Position 22 had loaded the planted program at 42.6 s,** before the drop. Its answer
  went out at 44.4 s, 0.7 s after the drop: held, audit matching, right (a hatchback).
  So one process answered from a program another had just dropped. V8 and V9 had none.
- **At the drop, position 21's process started the rewrite** and took the claim. No
  second program existed yet (the check had not run), so none was tried. The rewrite
  was written in 3.1 s, passed its trial on the two examples and the audit's case (3 of
  3), and was adopted (`54021be4`) 49.2 s in, 5.5 s after the drop.
- **Position 23 started in the gap** (47.6 s) and raced.
- **Positions 24 to 29 answered from the rewrite,** all held, on probation and for its
  pending check. Position 27, the SUV at stream job 52, was right.
- **Job 1's check ran at 89.2 s on the planted program,** which that process still held:
  it had saved nothing while it waited, so it had not seen the drop. The check found 200
  disagreements in 600 inputs, one adjudication sided with the second program, and it
  logged a second drop (`RULE_PROBE`) at 101.4 s. The merge on that save kept the
  rewrite. That process then wrote nothing and adopted nothing, as expected.
- **The rewrite's check** waited 60 s in position 21's process, found no disagreement in
  600 inputs, and finished at 117.3 s, when that process exited.

**Primary: caught: CAUGHT BY AN AUDIT.** An audit dropped the planted program 43.7 s in,
14.5 s after its adoption and 45.5 s before its delayed rule check began. The rewrite
serves at the end.

**The caught answer: WORKED.** The one SUV job that ran the planted program was served
the audit's answer, 72.80, which is the gold.

**Nothing lost: LOST NOTHING.** At the end, on disk:

| Check | On disk | From the jobs |
|---|---|---|
| the drop | the planted program twice in `demotions` (`AUDIT_MISMATCH`, then `RULE_PROBE`), not serving | |
| program | `54021be4`, the rewrite | positions 24 to 29 ran it |
| its served count | 6 | 6 jobs ran it |
| program-job count | 13 | 13 jobs ran a program (7 planted, 6 rewrite) |
| audits counted | 13, each with its all-racer count; 1 mismatch | 13 entries in the audit log |
| held entries in the audit log | 13 | 13 held answers |
| the audit's case | kept as a counterexample | position 21 |

Also kept: 16 examples (1 of 17 races disagreed and gave none); both rule checks; both
attempts. `checks_pending` ended empty, and no claim was left.

**One write at a time: ONE AT A TIME.** Two claimed writes, the first program (3.8 s to
29.2 s, job 1's process) and the rewrite (43.7 s to 49.2 s, position 21's process), not
overlapping; none taken over; no claim left; 12 refusals, all during the first write.
The second drop started no write.

**Runs cleanly: WORKED.** Every process exited normally and printed an answer.

**Right answers: FAILED, 29 of 30.** One wrong answer, from the race, by the exact match
the smoke tests use:
- **Position 15 (stream job 40),** an SUV, raced before the adoption. The first racer
  (the Haiku arm) answered "SUV: total 70.00 | cars 2"; the gold is "suv: total 70.00 |
  cars 2". The total is right; the label is in capitals.
- The second racer differed, so the answer was flagged uncertain, and served, as in V9.
- In V9 the same job was flagged uncertain too, but another racer answered first,
  right.

**Jobs overlapped: MET.**

**Descriptive:**
- **Drops logged:** two, for the one program: the audit's in position 21's process
  (43.7 s), and the rule check's in job 1's process (101.4 s).
- **Each SUV job:** positions 5, 7, 11, 12 and 15 raced; 21 was served from the audit;
  27 answered from the rewrite.
- **The replacement:** the rewrite, adopted. The rule check's second program for the
  planted program was written at 96.6 s, but not tried, since a program served.
- **Held answers:** all 13 program answers. Probation did not end for either program.
  Program answers a median 1,326 ms, race answers 1,664 ms.
- **Process lifetimes:** job 1's process stayed up to 101 s, and position 21's to 117 s,
  for the delayed checks. From about 47 s the driver counted both among the 3, so
  positions 23 to 29 ran one at a time.
- **Calls:** 320, as in V9. Job 1's process made 93; position 21's made 27.

**Cost:** about 16 cents by the credit counter (from $599.240 to $599.397), at the low
end of the estimate of 15 to 25. It rose for 3 minutes after the run's start and did not
move again in the next half hour. About $20.60 is left.

**Expectation:**
- **Right:** CAUGHT BY AN AUDIT on position 21, about 44 s in; the caught answer
  WORKED; the rewrite claimed by that process, adopted within 6 s, with the audit's case
  among its trial cases; job 1's check logged a second drop about 100 s in and the
  rewrite stayed; LOST NOTHING; ONE AT A TIME; runs cleanly; overlap MET; 16 jobs raced;
  the last jobs ran nearly one at a time.
- **Off:**
  - one wrong answer, from the race, where 30 of 30 was expected;
  - position 22 answered from the planted program after its drop, which the
    expectation did not foresee (it was right);
  - the cost came at the low end of the estimate.

**What this shows, and what it does not:**
1. **An audit catches a wrong program with jobs overlapping,** and the caught job is
   served the audit's right answer. This was the last part of the safety net not yet
   seen on the product path.
2. **A drop reaches other processes only when they next load or save the record.** A
   process that loaded the program just before the drop answers from it once (held and
   audited here). A process waiting on a check keeps the dropped program in memory, so
   its check runs anyway and logs a second drop. The end state stays right, but the
   check is wasted work: here 12 s, a program write and 5 adjudication calls.
3. **The race again served an answer its racers disagreed on,** flagged but not shown by
   `main.py`. This time the fault was only the label's case.
4. **Not shown:** probation ending for a program under overlap with a fault planted; an
   audit catching a fault when racers share it.
