# Task-path smoke test V9: a wrong program the audits can see, with jobs overlapping

**Status:** FROZEN 2026-12-11, before any provider call with this run.

**Scope:** a smoke test of the product path with a fault planted, not a test of the
claim. V8's shape, plant and settings, with the jobs taken from later in the stream. 30
jobs, 3 at a time.

## The question

In V8 the planted program charges the van access fee to SUVs too, but jobs 0 to 29 of
the stream have no SUV. So no audit could see the fault, and only the rule check
dropped the program, 25 s after adoption. Meanwhile 11 answers came from it, right only
because no SUV came along.

**The stream's SUVs are jobs 30, 32, 36, 37, 40, 46, 52 and later.** Starting at job 25,
the planted program should meet an SUV soon after its adoption, while its answers are
held on probation. Its audit, a whole-task race, should then disagree.

**With jobs overlapping, does an audit catch the planted program?** If it does, is the
held answer served from the audit, the program dropped for every process, and one
replacement adopted, with nothing lost?

**Expected across processes, from reading the code before the run.** A drop is decided
on the record in the dropping process's memory. Each process that still holds the
planted program and sees it fail may therefore log its own drop of it:
- an audit in each process with an SUV job;
- the rule check, in the writing process.

The end state is still right: the merge of V5 keeps a program over none, and a drop over
the program dropped. So more than one drop entry is recorded here, not counted as a loss.

## Code change since V8

**Only the smoke driver.** The product path is unchanged.
- **`--first-job N`** starts at job N of the stream. Rows keep their place in the stream
  as `stream_index`, and the header records `first_job`. The default, 0, is as before.
- Refused if the jobs would run past `--stream-length`.

**Tests:** `tests/test_task_path_smoke_v1.py`, 3 new:
- documents from a later job are that part of the stream, with its gold;
- rows keep their place;
- jobs past the stream are refused.

The full suite passes (878).

## Bench and run

Bench V30, `car_valeting`, jobs 25 to 54 of V33's stream, 3 at a time, with the fault
planted. Their SUVs are at run positions 5, 7, 11, 12, 15, 21 and 27. V8's product state
was moved out of the repo root.

```bash
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
  --output task_path_smoke_v9.jsonl --label task_path_smoke_v9 --jobs 30 --first-job 25 \
  --budget 0.40 --timeout 600 --parallel 3 --plant-fault
```

## Readings fixed in advance

Each job is counted for the program it ran (`ran_sha`).

1. **Caught (the primary).**
   - **CAUGHT BY AN AUDIT** if an audit dropped the planted program (`AUDIT_MISMATCH`)
     and it is not the program on disk at the end.
   - **CAUGHT BY THE RULE CHECK** if only the rule check dropped it (`RULE_PROBE`) and it
     is not on disk at the end. No SUV reached it in time.
   - **MISSED** if it is on disk at the end.
   - **NOT DROPPED** otherwise, with how it was replaced.
2. **Nothing lost,** as in V8, except that the drop may be logged more than once.
   - **LOST NOTHING** if all of these hold at the end, on disk:
     - the drop is kept: the planted program is in `demotions` and does not serve;
     - a program is there, unless every adopted program was dropped;
     - its served count equals the jobs that ran it (none on disk counts as 0);
     - the program-job count equals the jobs that ran any program;
     - the audit count equals the entries in the audit log, each with its all-racer
       count;
     - the held entries in the audit log equal the jobs whose answer was held.
   - **LOST SOMETHING** otherwise, with what was lost.
3. **One write at a time,** as in V6 to V8, over every claimed writing attempt.
4. **Runs cleanly.** WORKED if every job's process exits normally within 600 s and prints
   an answer. FAILED otherwise.
5. **Right answers,** against the bench's gold. WORKED if 30 of 30. Otherwise FAILED, with
   each wrong answer's cause. A wrong answer would come from the planted program on an
   SUV job served without its audit, or from the race.
6. **Jobs overlapped.** MET if at least 3 processes ran at the same moment at some point.

**Descriptive (not criteria):**
- **Drops logged:** how many, by what, in which process.
- **Each SUV job:** raced, held and served from the audit, or answered from a program.
- **The replacement:** the rewrite started at a drop (claimed), or the rule check's
  second program. Which was adopted, and which was `NOT_NEEDED`.
- **Claims and refusals; counterexamples; rule checks.**
- Times, calls and cost.

## Expectation (stated before the run, not a criterion)

- **CAUGHT BY AN AUDIT.** LOST NOTHING; ONE AT A TIME; runs cleanly; 30 of 30 right;
  overlap MET.
- **About 11 jobs race** before the planted program's adoption, about 25 to 30 s in, the
  SUVs at positions 5 and 7 among them. The racers price SUVs right: every arm was right
  on all 280 jobs in V33.
- **The first SUV to reach the planted program** (position 11, 12 or 15) is held for its
  audit. The audit disagrees, the audit's answer is served, and the program is dropped,
  within a few seconds of that job. That is before the rule check would finish, 10 to 25
  s after the adoption.
- **The dropping process starts the rewrite and takes the claim.** Rewrites run no probes,
  so it should be adopted within about 10 s. The audit's case is among its trial cases.
- **The writing process's rule check may still finish later and log its own drop.** It
  may then try its second program. That would be recorded `NOT_NEEDED` if the rewrite
  serves by then.
- **Other processes holding the planted program on an SUV job** may each log a drop too.
- **The remaining jobs** answer from the replacement, held on probation, or race in a gap.

## Cost and stop rules

- **Estimate:** about 15 to 25 cents, as V8: a write, a rewrite, rule checks, and more
  audits.
- **Credit before the run:** about $20.89, shared with other projects.
- **Stop rules:** a job whose process fails or exceeds 600 s, or spend over $0.40. Jobs
  already running are let finish.
- **Time:** about 2 minutes.

## Result (2026-12-11): CAUGHT BY THE RULE CHECK; LOST NOTHING; ONE AT A TIME; 29/30 right

30 `car_valeting` jobs (stream jobs 25 to 54), 3 at a time, the fault planted, no stop,
320 calls, no provider errors, 60 s in all. All 29 frozen hashes were checked unchanged
after the run.

**What happened:**
- **Jobs 0 to 15 raced.** Job 1's process took the claim 4.2 s in and wrote a program. It
  passed its trial (2 of 2) and probes (6 of 6, which took 20 s) and was swapped for the
  planted one (`2ce96173`), adopted 30.6 s in. 12 processes found the claim and stood
  back.
- **The SUVs at positions 5, 7, 11, 12 and 15 all started before the adoption,** so they
  raced. Position 15 started at 28.5 s, 2 s before it. The expectation was wrong here:
  the program took longer to write and probe than the expectation assumed, so the first
  SUVs did not reach it.
- **The planted program's rule check started at once** and took 11.3 s. The second model
  wrote its program in 6.8 s (V8: 20.7 s). The two disagreed on 200 of 600 inputs (one
  kind of disagreement). One adjudication sided with the second program, and the check
  failed the planted one.
- **The planted program was dropped 41.9 s in,** by the rule check, in job 1's process.
  It was dropped once: no other process logged a drop.
- **Jobs 16 to 20 answered from the planted program** (5 answers). None is an SUV. All
  were held for the pending check; every audit agreed and every answer was right. The
  last went out at 41.2 s, before the drop. None went out after it.
- **At the drop, two things started in job 1's process:**
  - **the rule check's second program (`a0cb25ab`)** passed its trial (2 of 2) and the
    one known rule case, and was adopted 43.7 s in, 1.9 s after the drop;
  - **the rewrite** took the claim at the drop, was written by 45.1 s and passed its
    trial. It was recorded `NOT_NEEDED` at 46.6 s, since the second program was serving.
- **Jobs 21 and 22 started in the gap** (42.6 s and 43.6 s) and raced. Job 21 is the SUV
  at stream job 46; the racers priced it right.
- **Jobs 23 to 29 answered from the second program.** Jobs 23 to 26 were held while its
  rule check was pending; that check found no disagreement on 600 inputs and finished at
  52.8 s. Jobs 27 to 29 started after that and were not held: a second program is not
  held on probation (`hold_second_programs` off), as shipped. Their audits ran in the
  background and agreed. Job 27 is the SUV at stream job 52, answered right.

**Primary: caught: CAUGHT BY THE RULE CHECK.** Only the rule check dropped the planted
program (41.9 s) and the rule check's second program serves at the end. No SUV reached
the planted program, so no audit could see the fault.

**Nothing lost: LOST NOTHING.** At the end, on disk:

| Check | On disk | From the jobs |
|---|---|---|
| the drop | the planted program once in `demotions` (`RULE_PROBE`), not serving | |
| program | `a0cb25ab`, the second program | jobs 23 to 29 ran it |
| its served count | 7 | 7 jobs ran it |
| program-job count | 12 | 12 jobs ran a program (5 planted, 7 second) |
| audits counted | 12, each with its all-racer count | 12 entries in the audit log |
| held entries in the audit log | 9 | 9 held answers |

Also kept: 16 examples, one from each raced job whose racers agreed (2 of 18 races
disagreed and gave none); the one known rule case; both rule checks; all three
attempts. `checks_pending` ended empty, and no claim was left.

**One write at a time: ONE AT A TIME.** Two claimed writes, the first program (4.2 s to
30.6 s) and the rewrite (41.9 s to 46.6 s), not overlapping; none taken over; no claim
left; 12 refusals, all during the first write.

**Runs cleanly: WORKED.** Every process exited normally and printed an answer.

**Right answers: FAILED, 29 of 30.** One wrong answer, from the race, not the program:
- **Position 12 (stream job 37),** an SUV, 1 car, interior, 12 miles. It raced, before the
  adoption. The first racer to answer (the Haiku arm) gave a total of 35.60; the gold is
  34.80 (0.80 more, as if 2 more miles were charged).
- The second racer's answer differed, so the answer was flagged uncertain. The
  uncertainty gate, as shipped, serves the first answer and flags it; it does not wait
  for a third. The record keeps only that the racers disagreed, not their answers.
- `main.py` prints the answer but not the flag, so a caller cannot see it.
- Position 15 (stream job 40) was also flagged uncertain, and its first answer was right.
- V5 to V8 (90 jobs) had no uncertain answer and no wrong one.

**Jobs overlapped: MET.**

**Descriptive:**
- **Drops logged:** one, by the rule check, in the writing process.
- **Each SUV job:** positions 5, 7, 11, 12 and 15 raced before the adoption; 21 raced in
  the gap after the drop; 27 answered from the second program. None reached the planted
  program, and none was held for an audit.
- **The replacement:** the rule check's second program, adopted; the rewrite,
  `NOT_NEEDED`, as in V8.
- **Jobs by program:** 18 raced (0 to 15, 21, 22), 5 from the planted program, 7 from
  the second.
- **Held answers:** 9, each for a pending check. Probation did not end for either
  program in this run.
- **Times:** held program answers a median 1,226 ms; unheld 882 ms; race answers 1,544
  ms.
- **Calls:** 320. Job 1's process made 115.

**Cost:** about 13 cents by the credit counter (from $599.111 to $599.240), under the
estimate of 15 to 25. It had not moved by the run's end and rose within a minute. About
$20.76 is left.

**Expectation:**
- **Right:** LOST NOTHING, ONE AT A TIME, runs cleanly, overlap MET; the planted program
  dropped and replaced, with nothing served from it after the drop; the rule check's
  second program adopted within 2 s of the drop and the rewrite `NOT_NEEDED`.
- **Off:**
  - CAUGHT BY THE RULE CHECK, not by an audit: 16 jobs raced, not about 11, and every SUV
    before position 21 started before the adoption;
  - the rule check took 11 s, not 25 s as in V8, so the planted program served 5 jobs,
    and no SUV;
  - one wrong answer, from the race, where 30 of 30 was expected;
  - only one drop was logged, so the duplicate drops that the code allows did not occur;
  - the cost, about 13 cents, came in under the estimate.

**What this shows, and what it does not:**
1. **The rule check again dropped the planted program before it served a wrong answer,**
   this time in 11 s. A drop by an audit is still not tested live with jobs overlapping.
   To test it, the SUVs must come after the adoption, which this stream and start did
   not give.
2. **The race can serve a wrong answer.** The uncertainty gate saw the disagreement and
   flagged it, but the answer was served, and `main.py` does not show the flag. In V33
   every arm was right on all 280 jobs; here one arm was wrong once in 18 races.
3. **A drop made in one process held for all of them,** as in V8: no planted answer went
   out after it.
4. **Not shown:** a drop by an audit; duplicate drops across processes; probation ending
   for a second program under overlap.
