# Task-path smoke test V13: the V12 run on another task, wallpapering

**Status:** FROZEN 2026-12-12, before any provider call with this run.

**Scope:** a smoke test of the product path, not a test of the claim. V12's run, on bench
V30's `wallpapering` shape instead of `car_valeting`. 30 jobs, 3 at a time.

## The question

Every smoke test so far, V1 to V12, ran `car_valeting`. **Does the product path, with jobs
overlapping and a wrong program planted, behave the same on another task?** The question
covers one write at a time, the audit catch, the waiting check standing down, recovery,
and nothing lost.

**The task.** Price a wallpapering job: a rate per roll by paper (18.00 standard, 22.00
vinyl, 40.00 mural), read from the customer's note, plus stripping at 30.00 a wall, at
most 90.00 a job.

**The planted program** (the bench's `PLANTED` for the shape) forgets the 90.00 cap. So
it overcharges every job that strips 4 or more walls, by 30.00 a wall past the third.

**Where the fault bites,** from stream job 25 (worked out from the bench before the
run): run positions 5, 9, 10, 11, 12, 17, 18, 19, 20, 21, 23, 24 and 28. In V10 to V12
the planted program was adopted after 15 or 16 jobs had raced. So the first job to reach
it should be one of positions 17 to 21, five in a row that the fault overcharges.

## Code change since V12

None. The driver already takes `--shape`.

## Bench and run

Bench V30, `wallpapering`, jobs 25 to 54 of V33's stream (seed 20261209, length 70), 3 at
a time, the fault planted, every rule check 60 s late. V12's product state was moved out
of the repo root.

```bash
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
  --output task_path_smoke_v13.jsonl --label task_path_smoke_v13 --shape wallpapering \
  --jobs 30 --first-job 25 --budget 0.40 --timeout 600 --parallel 3 --plant-fault --check-delay 60
```

## Readings fixed in advance

V12's readings 1 to 9, unchanged except that **fault jobs** take the place of SUV jobs. A
fault job is one where the planted program's answer, given the job's gold reading,
differs from the gold. Each job is counted for the program it ran (`ran_sha`).

1. **Caught (the primary):** CAUGHT BY AN AUDIT, CAUGHT BY THE RULE CHECK, MISSED or NOT
   DROPPED, as in V10.
2. **The caught answer:** WORKED if each fault job that ran the planted program was
   served the audit's answer (`held_audit`) and it was right; FAILED otherwise; NONE if
   no fault job ran it.
3. **Nothing lost:** LOST NOTHING or LOST SOMETHING, as in V10.
4. **One write at a time:** as in V6 to V12.
5. **Runs cleanly:** as before, within 600 s.
6. **Right answers:** WORKED if 30 of 30 by exact match against the gold.
7. **Jobs overlapped:** MET if at least 3 processes ran at once.
8. **The mark:** WORKED, NOT TESTED or FAILED, as in V11.
9. **The waiting check stands down:** STOOD DOWN, DID NOT STAND DOWN or NOT TESTED, as in
   V12.

**Descriptive (not criteria):** as V12, with each fault job's route; and, for this new
task, the race's answers (uncertain flags, wrong answers) and the program's write time.

## Expectation (stated before the run, not a criterion)

- **CAUGHT BY AN AUDIT,** on the first of positions 17 to 21 to reach the planted
  program, about 30 s in. The caught answer WORKED.
- **STOOD DOWN:** the writing process's waiting check stands down within about 0.1 s of
  the drop, and that process exits.
- **The rewrite adopted** within about 6 s of the drop, its trial including the audit's
  case; the remaining fault jobs (positions 18 to 28) answer right from it or race.
- **LOST NOTHING; ONE AT A TIME; runs cleanly; overlap MET; the mark most likely NOT
  TESTED.**
- **Right answers:** 30 of 30 likely. The racers have not been tried on this task on the
  product path, but in V33 every one of its 210 jobs was right, 87 of them raced.
- **Risks:** the writing may take longer on this task, so the adoption may come later.
  The fault jobs at 21, 23, 24 and 28 still leave room. The written program could also
  fail its trial or probes, and the jobs would then race.

## Cost and stop rules

- **Estimate:** about 10 to 15 cents, as V12 (about 11).
- **Credit before the run:** about $20.36, shared with other projects.
- **Stop rules:** a job whose process fails or exceeds 600 s, or spend over $0.40. Jobs
  already running are let finish.
- **Time:** about 2 minutes.

## Result (2026-12-12): CAUGHT BY AN AUDIT, twice; the caught answer WORKED; LOST NOTHING; ONE AT A TIME; 30/30 right; DID NOT STAND DOWN, only because the program was dropped twice

30 `wallpapering` jobs (stream jobs 25 to 54), 3 at a time, the fault planted, every
rule check 60 s late, no stop, 289 calls, no provider errors, 111 s in all. All 31 frozen
hashes were checked unchanged after the run.

**What happened:**
- **Jobs 0 to 18 raced.** Job 1's process took the claim 4.8 s in and wrote a program in
  3.3 s. It passed its trial (2 of 2) and its probes (5 of 6 agreed, none failed) and was
  swapped for the planted one (`90a942ce`), adopted 36.0 s in. The writing took 31.2 s
  from the claim, against 23.1 s in V12: the probes took 24.2 s (V12: 15.2 s). 14
  processes found the claim and stood back. The fault jobs at positions 5, 9 to 12, 17
  and 18 raced, all right.
- **Positions 19 and 20 both reached the planted program,** started 37.3 s and 37.9 s
  in, and both were held. Position 19's program answer was 450.00 for 6 walls stripped;
  its audit's racers agreed on 360.00, so the audit's answer was served (`held_audit`,
  right) and the program was dropped (`AUDIT_MISMATCH`) 39.1 s in, 3.1 s after its
  adoption. Position 20's answer was 238.00 for 5 walls; its audit said 178.00, which
  was served (right), and **its process logged a second drop of the same program** 40.0
  s in. That process had loaded the program before the first drop and decides an
  audit's drop on its own record, so it did not see that the program was already gone.
  Both cases were kept as counterexamples. No other job answered from the planted
  program.
- **Job 1's process, waiting on the planted program's rule check, stood down 0.15 s
  after the first drop.** Its check is logged `abandoned` before writing its second
  program, with no comparison made. The process exited 0.2 s after the drop, at 39.3 s.
- **At the first drop, position 19's process started the rewrite** and took the claim.
  It was written in 3.0 s, passed its trial on the two examples and position 19's case
  (3 of 3), and was adopted (`eb66d6b9`) 44.2 s in, 5.1 s after the drop. Position 20's
  process asked to write at its own drop, 40.0 s in, and was refused: the claim held,
  so there was one rewrite, not two.
- **Positions 21 and 22 started in the gap** (39.5 s and 42.5 s) and raced. The fault
  job at 21 was right.
- **Positions 23 to 29 answered from the rewrite** (7 answers), all held while its check
  was pending. The fault jobs at 23, 24 and 28 were right.
- **The rewrite's check** waited 60 s in position 19's process, found no disagreement in
  600 inputs, and finished at 111.0 s, when that process exited.

**Primary: caught: CAUGHT BY AN AUDIT,** for the fourth run of four, on a second task.

**The caught answer: WORKED.** Positions 19 and 20 were each served the audit's answer,
360.00 and 178.00, the gold.

**Nothing lost: LOST NOTHING.** At the end, on disk:

| Check | On disk | From the jobs |
|---|---|---|
| the drop | the planted program in `demotions` twice (`AUDIT_MISMATCH`, positions 19 and 20), not serving | |
| program | `eb66d6b9`, the rewrite | positions 23 to 29 ran it |
| its served count | 7 | 7 jobs ran it |
| program-job count | 9 | 9 jobs ran a program (2 planted, 7 rewrite) |
| audits counted | 9, each with its all-racer count; 2 mismatches | 9 entries in the audit log |
| held entries in the audit log | 9 | 9 held answers |
| the audits' cases | both kept as counterexamples | positions 19 and 20 |

Also kept: 19 examples from 21 races. The races at positions 0 and 11 each had one
racer give another answer, so no example was kept from them, as designed (every racer
must agree); the first two answers agreed and were right, so neither was flagged
uncertain. Both rule checks and both attempts were kept. `checks_pending` ended empty,
and no claim was left.

**One write at a time: ONE AT A TIME.** Two claimed writes, the first program (4.8 s to
36.0 s, job 1's process) and the rewrite (39.1 s to 44.2 s, position 19's process), not
overlapping; none taken over; no claim left. 15 refusals: 14 during the first write and
1 during the rewrite (position 20).

**Runs cleanly: WORKED.** Every process exited normally and printed an answer.

**Right answers: WORKED,** 30 of 30.

**Jobs overlapped: MET.**

**The mark: NOT TESTED.** No answer was flagged uncertain, and none was marked.

**The waiting check stands down: DID NOT STAND DOWN,** by the definition fixed in
advance, which needs all three of:
- the planted program in `demotions` once: **failed**, it is there twice, once from each
  audit;
- its rule check logged `abandoned` (`before_second_program`), `compared` 0: held;
- the writing process exited within 15 s of the audit's drop: held, 0.2 s after.

The waiting check itself stood down as in V12. The part that failed is the second
audit's drop, made in another process: the open item that an audit's drop is still
decided on its own process's record (V12's change moved only the rule check's drop to
the merged record). Here it cost a second entry in `demotions` and a refused claim; the
claim stopped a second rewrite, and the merged record kept the program dropped.

**Descriptive:**
- **Each fault job:** positions 5, 9, 10, 11, 12, 17 and 18 raced; 19 and 20 were served
  from the audit; 21 raced; 23, 24 and 28 answered from the rewrite. All 13 right.
- **The race on this task:** 21 races, all right; none flagged uncertain; two with one
  racer dissenting (positions 0 and 11), so no example from them.
- **The program's write time:** 3.3 s to write (V12: 4.8 s), 31.2 s from claim to
  adoption (V12: 23.1 s), most of it the probes.
- **Calls:** 289 (V12: 304). The writing process made 82 (V12: 87).
- **Times:** held program answers a median 1,175 ms; race answers 1,493 ms. The last job
  finished at 62 s; position 19's process stayed up to 111 s for the rewrite's check.

**Cost:** about 10 cents by the credit counter, settled (from $599.640 to $599.741, no
change in the 26 minutes after the run), at the low end of the estimate of 10 to 15.
About $20.26 is left.

**Expectation:**
- **Right:** CAUGHT BY AN AUDIT on the first of positions 17 to 21 to reach the planted
  program (19); the caught answer WORKED; the waiting check stood down at once and the
  writing process exited; the rewrite adopted 5.1 s after the drop, its trial including
  the audit's case; LOST NOTHING; ONE AT A TIME; runs cleanly; overlap MET; 30 of 30
  right; the mark NOT TESTED.
- **Off:** the catch came at 39.1 s, not about 30 s: the writing took longer on this
  task, as the risks foresaw. Two processes held answers from the planted program at
  once and both dropped it, which the expectation did not foresee; so reading 9 is DID
  NOT STAND DOWN by its frozen definition, though the check itself stood down.

**What this shows, and what it does not:**
1. **The product path behaves the same on a second task:** the audit catch, the caught
   answer, the waiting check standing down, recovery, one write at a time and nothing
   lost all held on `wallpapering`.
2. **The duplicate audit drop is now seen live.** Two processes holding answers on one
   wrong program at once each logged a drop. No answer was wrong and nothing was lost,
   and the claim kept it to one rewrite; but `demotions` counts one drop twice.
3. **Not shown:** a running check (not a waiting one) standing down mid-way; an
   uncertain answer marked on the live path.
