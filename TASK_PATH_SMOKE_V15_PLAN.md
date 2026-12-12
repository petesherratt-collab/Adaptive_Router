# Task-path smoke test V15: the V14 run on a third task, solar panel cleaning

**Status:** FROZEN 2026-12-12, before any provider call with this run.

**Scope:** a smoke test of the product path, not a test of the claim. V14's run, on
bench V30's `solar_panel_cleaning` shape instead of `wallpapering`. 30 jobs, 3 at a
time.

## The question

The product path has run `car_valeting` (V1 to V12) and `wallpapering` (V13, V14).
**Does it behave the same on a third task?** The question covers one write at a time,
the audit catch, the waiting check standing down, recovery, and nothing lost.

**The task.** Price a solar-panel cleaning visit: panels are cleaned in blocks of 10,
every started block charged in full, at 35.00 a block on a pitched roof, 28.00 on a flat
roof and 22.00 on the ground, the mount read from the customer's note.

**The planted program** (the bench's `PLANTED` for the shape) rounds the panels to the
nearest block instead of charging every started one. So it undercharges every job whose
panel count ends in 1 to 4, by one block.

**Where the fault bites,** from stream job 25 (worked out from the bench before the
run): run positions 6 to 12, 18, 25, 28 and 29. In V10 to V14 the planted program was
adopted after 15 to 19 jobs had raced. So the first fault job to reach it should be
position 18 if the program is adopted before that job starts, and otherwise position
25. Between them, positions 19 to 24 are not fault jobs: the planted program answers
them right.

## Code change since V14

None.

## Bench and run

Bench V30, `solar_panel_cleaning`, jobs 25 to 54 of V33's stream (seed 20261209, length
70), 3 at a time, the fault planted, every rule check 60 s late. V14's product state was
moved out of the repo root.

```bash
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
  --output task_path_smoke_v15.jsonl --label task_path_smoke_v15 --shape solar_panel_cleaning \
  --jobs 30 --first-job 25 --budget 0.40 --timeout 600 --parallel 3 --plant-fault --check-delay 60
```

## Readings fixed in advance

V14's readings 1 to 10, unchanged. A fault job is one where the planted program's answer,
given the job's gold reading, differs from the gold. Each job is counted for the program
it ran (`ran_sha`).

1. **Caught (the primary):** CAUGHT BY AN AUDIT, CAUGHT BY THE RULE CHECK, MISSED or NOT
   DROPPED, as in V10.
2. **The caught answer:** WORKED, FAILED or NONE, as in V13.
3. **Nothing lost:** LOST NOTHING or LOST SOMETHING, as in V10.
4. **One write at a time:** as in V6 to V14.
5. **Runs cleanly:** as before, within 600 s.
6. **Right answers:** WORKED if 30 of 30 by exact match against the gold.
7. **Jobs overlapped:** MET if at least 3 processes ran at once.
8. **The mark:** WORKED, NOT TESTED or FAILED, as in V11.
9. **The waiting check stands down:** STOOD DOWN, DID NOT STAND DOWN or NOT TESTED, as in
   V12 to V14.
10. **Audit drops logged once:** WORKED, FAILED or NOT TESTED, as in V14.

**Descriptive (not criteria):** as V14, with each fault job's route; the race's answers
on this task (uncertain flags, wrong answers); the program's write time; and, for any
fault job that answered from the planted program, its audit's decision, the answers it
took, and the all-racer verdict (the log keeps no single racer's answer).

## Expectation (stated before the run, not a criterion)

- **CAUGHT BY AN AUDIT,** on position 18 or, if the program is adopted after that job
  starts, on position 25. The caught answer WORKED. Some of positions 13 to 24 answer
  right from the planted program before the catch, held and audited.
- **STOOD DOWN:** the writing process's check stands down within about 0.1 s of the
  drop, and that process exits.
- **The rewrite adopted** within about 6 to 8 s of the drop, its trial including the
  audit's case; the fault jobs after it (25, 28, 29, or 28 and 29) answer right from it.
- **LOST NOTHING; ONE AT A TIME; runs cleanly; overlap MET; the mark most likely NOT
  TESTED; audit drops logged once NOT TESTED** (no two fault jobs are next to each other
  after position 12).
- **Right answers:** 30 of 30 likely. In V33 the two arms with programs were right on
  all 70 jobs of this task, and the race-only arm on 69 (see the first risk).
- **Risks:**
  - **A racer may make the planted program's own mistake.** On stream job 43, run
    position 18, V33's race-only arm served 56.00 for 21 panels on a flat roof, rounding
    to 2 blocks: the planted program's answer. An audit decides a match as soon as any
    racer gives the served value. So if one racer makes that mistake on position 18, the
    planted answer passes its audit and a wrong answer is served (reading 6 not 30 of
    30); the catch then falls to position 25, 28 or 29, or to the rule check about 60 s
    after adoption. If position 18 races, the race may serve that mistake too.
  - The writing may take longer on this task, so the adoption may come later.
  - The written program could fail its trial or probes, and the jobs would then race.

## Cost and stop rules

- **Estimate:** about 10 to 15 cents, as V13 and V14 (about 10 each).
- **Credit before the run:** about $20.16, shared with other projects.
- **Stop rules:** a job whose process fails or exceeds 600 s, or spend over $0.40. Jobs
  already running are let finish.
- **Time:** about 2 minutes.

## Result (2026-12-12): CAUGHT BY AN AUDIT on a third task; the caught answer WORKED; STOOD DOWN; LOST NOTHING; ONE AT A TIME; 30/30 right; audit drops logged once NOT TESTED

30 `solar_panel_cleaning` jobs (stream jobs 25 to 54), 3 at a time, the fault planted,
every rule check 60 s late, no stop, 279 calls, no provider errors, 111 s in all. All 32
frozen hashes were checked unchanged after the run.

**What happened:**
- **Jobs 0 to 18 raced.** Job 2's process took the claim 3.4 s in and wrote a program in
  2.3 s. It passed its trial (2 of 2) and its probes (5 of 6 agreed, none failed) and was
  swapped for the planted one (`2719b70e`), adopted 30.0 s in, 26.6 s from the claim. 15
  processes found the claim and stood back. The fault jobs at positions 6 to 12 raced,
  all right.
- **Position 18, the fault job at stream job 43, raced:** it started 27.3 s in, 2.7 s
  before the adoption. Its race served the gold (84.00 for 21 panels on a flat roof).
  One racer gave another answer, so no example was kept from it; the log keeps no single
  racer's answer, so whether it was the planted program's mistake, as in V33, is not
  known. The answer was not flagged uncertain: the first two agreed.
- **Positions 19 to 24, not fault jobs, answered from the planted program,** all held and
  audited, each audit agreeing with the first racer to answer. All six right.
- **Position 25, the fault job at stream job 50,** reached the planted program at 39.3 s.
  It said 88.00 for 43 panels on the ground, rounding to 4 blocks; the answer was held;
  the audit's racers agreed on 110.00, so the audit's answer was served (`held_audit`,
  right) and the program was dropped (`AUDIT_MISMATCH`) 40.7 s in, 10.7 s after its
  adoption. The case was kept as a counterexample.
- **Job 2's process, waiting on the planted program's rule check, stood down 0.08 s
  after the drop** (logged `abandoned` before its second program, nothing compared) and
  exited 0.1 s after it.
- **At the drop, position 25's process started the rewrite** and took the claim. It was
  written in 2.1 s, passed its trial on the two examples and the audit's case (3 of 3),
  and was adopted (`0c7efbed`) 45.2 s in, 4.5 s after the drop.
- **Positions 26 to 29 all raced:** 26 and 27 started in the gap (41.0 s and 41.2 s) and
  were refused the claim after their race; 28 and 29, the last fault jobs, started at
  44.5 s and 44.6 s, 0.6 s before the rewrite was adopted. All four right. **So the
  rewrite served no job:** the run had ended.
- **The rewrite's check** waited 60 s in position 25's process, found no disagreement in
  600 inputs, and finished at 110.6 s, when that process exited.

**Primary: caught: CAUGHT BY AN AUDIT,** for the sixth run of six, on a third task.

**The caught answer: WORKED.** Position 25 was served the audit's answer, 110.00, the
gold.

**Nothing lost: LOST NOTHING.** At the end, on disk:

| Check | On disk | From the jobs |
|---|---|---|
| the drop | the planted program once in `demotions` (`AUDIT_MISMATCH`), not serving | |
| program | `0c7efbed`, the rewrite, never served | no job ran it |
| program-job count | 7 | 7 jobs ran a program, all the planted one |
| audits counted | 7, each with its all-racer count; 1 mismatch | 7 entries in the audit log |
| held entries in the audit log | 7 | 7 held answers |
| the audit's case | kept as a counterexample | position 25 |

Also kept: 21 examples from 23 races (the races at positions 18 and 27 each had one
racer dissent, so no example, as designed; neither flagged uncertain); both rule checks;
both attempts. `checks_pending` ended empty, and no claim was left.

**One write at a time: ONE AT A TIME.** Two claimed writes, the first program (3.4 s to
30.0 s, job 2's process) and the rewrite (40.7 s to 45.2 s, position 25's process), not
overlapping; none taken over; no claim left. 17 refusals: 15 during the first write and
2 during the rewrite.

**Runs cleanly: WORKED.** Every process exited normally and printed an answer.

**Right answers: WORKED,** 30 of 30.

**Jobs overlapped: MET.**

**The mark: NOT TESTED.** No answer was flagged uncertain, and none was marked.

**The waiting check stands down: STOOD DOWN.**
- the planted program is in `demotions` once;
- its rule check is logged `abandoned` (`before_second_program`), `compared` 0;
- the writing process exited 0.1 s after the audit's drop, within 15 s.

**Audit drops logged once: NOT TESTED.** One audit found the planted program wrong.

**Descriptive:**
- **Each fault job:** positions 6 to 12 and 18 raced; 25 was served from the audit; 28
  and 29 raced. All 11 right.
- **The planted program's audits:** 7. The six on jobs it answered right decided a match
  on the first racer's answer; the one on position 25 decided a mismatch on two answers,
  and the all-racer count agreed.
- **The race on this task:** 23 races, all right; none flagged uncertain; two with one
  racer dissenting (positions 18 and 27).
- **The program's write time:** 2.3 s to write, 26.6 s from claim to adoption (V14: 26.8
  s), most of it the probes; the rewrite 2.1 s to write, 4.5 s to adoption.
- **Calls:** 279 (V14: 297). The writing process made 82.
- **Times:** held program answers a median 970 ms; race answers 1,132 ms. The last job
  finished at 48 s; position 25's process stayed up to 111 s for the rewrite's check.

**Cost:** about 9 cents by the credit counter, settled (from $599.847 to $599.936, no
change in the 10 minutes before V16 started), under the estimate of 10 to 15. About
$20.06 was left.

**Expectation:**
- **Right:** CAUGHT BY AN AUDIT on position 25, the program having been adopted after
  position 18 started; the caught answer WORKED; positions 19 to 24 answered right from
  the planted program, held and audited, before the catch; STOOD DOWN; the rewrite
  adopted within 8 s of the drop (4.5 s), its trial including the audit's case; LOST
  NOTHING; ONE AT A TIME; runs cleanly; overlap MET; 30 of 30 right; the mark and audit
  drops logged once NOT TESTED.
- **Off:** the fault jobs at 28 and 29 did not answer from the rewrite: they started 0.6
  s before its adoption and raced, so the rewrite served nothing. The named risk did not
  bite: position 18 raced, and its race served the gold.

**What this shows, and what it does not:**
1. **The product path behaves the same on a third task:** the audit catch, the caught
   answer, the waiting check standing down, recovery to a checked rewrite, one write at
   a time and nothing lost all held on `solar_panel_cleaning`.
2. **A wrong program served six right answers before its first fault job,** each held
   and audited; the catch came on the first job it got wrong.
3. **Not shown:** the rewrite serving on this task; two audits catching one program at
   once; a running check standing down mid-way; an uncertain answer marked on the live
   path.
