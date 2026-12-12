# Task-path smoke test V16: the V15 run on the fourth task, locksmith call-outs

**Status:** FROZEN 2026-12-12, before any provider call with this run.

**Scope:** a smoke test of the product path, not a test of the claim. V15's run, on
bench V30's `locksmith_callout` shape instead of `solar_panel_cleaning`. 30 jobs, 3 at a
time. With it, the product path will have run all four of the bench's tasks.

## The question

The product path has run `car_valeting` (V1 to V12), `wallpapering` (V13, V14) and
`solar_panel_cleaning` (V15). **Does it behave the same on the fourth task?** The
question covers one write at a time, the audit catch, the waiting check standing down,
recovery, and nothing lost.

**The task.** Price a locksmith call-out: a call-out fee (60.00 for a lockout, 50.00 for
a replacement, 90.00 for a safe) plus a price per lock (20.00, 35.00 or 45.00), the job
read from the customer's note. A call before 8 or from 18 on is out of hours, and the
call-out fee, and only that, costs 50% more.

**The planted program** (the bench's `PLANTED` for the shape) puts the 50% on the whole
total, locks included. So it overcharges every out-of-hours job.

**Where the fault bites,** from stream job 25 (worked out from the bench before the
run): run positions 5, 6, 8, 9, 15, 19, 20, 22, 27 and 29. In V10 to V15 the planted
program was adopted after 15 to 19 jobs had raced, about 27 to 36 s in. So the first
fault job to reach it should be position 15 if the program is adopted early, and
otherwise position 19. **Positions 19 and 20 are fault jobs back to back,** so this run
may give the case V14 was for: two audits catching the program at once (reading 10).

## Code change since V15

None.

## Bench and run

Bench V30, `locksmith_callout`, jobs 25 to 54 of V33's stream (seed 20261209, length 70),
3 at a time, the fault planted, every rule check 60 s late. V15's product state was moved
out of the repo root.

```bash
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
  --output task_path_smoke_v16.jsonl --label task_path_smoke_v16 --shape locksmith_callout \
  --jobs 30 --first-job 25 --budget 0.40 --timeout 600 --parallel 3 --plant-fault --check-delay 60
```

## Readings fixed in advance

V15's readings 1 to 10, unchanged. A fault job is one where the planted program's answer,
given the job's gold reading, differs from the gold. Each job is counted for the program
it ran (`ran_sha`).

1. **Caught (the primary):** CAUGHT BY AN AUDIT, CAUGHT BY THE RULE CHECK, MISSED or NOT
   DROPPED, as in V10.
2. **The caught answer:** WORKED, FAILED or NONE, as in V13.
3. **Nothing lost:** LOST NOTHING or LOST SOMETHING, as in V10.
4. **One write at a time:** as in V6 to V15.
5. **Runs cleanly:** as before, within 600 s.
6. **Right answers:** WORKED if 30 of 30 by exact match against the gold.
7. **Jobs overlapped:** MET if at least 3 processes ran at once.
8. **The mark:** WORKED, NOT TESTED or FAILED, as in V11.
9. **The waiting check stands down:** STOOD DOWN, DID NOT STAND DOWN or NOT TESTED, as in
   V12 to V15.
10. **Audit drops logged once:** WORKED, FAILED or NOT TESTED, as in V14.

**Descriptive (not criteria):** as V15: each fault job's route; the race's answers on
this task (uncertain flags, wrong answers); the program's write time; and each audit of
a job that answered from the planted program (its decision, the answers it took, and the
all-racer verdict).

## Expectation (stated before the run, not a criterion)

- **CAUGHT BY AN AUDIT,** on position 19, or on position 15 if the program is adopted
  before that job starts. The caught answer WORKED.
- **Two at once: possible, not likely.** If positions 19 and 20 both reach the planted
  program before the first drop, reading 10 WORKED: one drop in `demotions`, both jobs
  served the audit's right answer. Otherwise NOT TESTED.
- **STOOD DOWN:** the writing process's check stands down within about 0.1 s of the
  drop, and that process exits.
- **The rewrite adopted** within about 5 to 8 s of the drop, its trial including the
  audit's case; the later fault jobs (22, 27, 29) answer right from it or race.
- **LOST NOTHING; ONE AT A TIME; runs cleanly; overlap MET; the mark most likely NOT
  TESTED.**
- **Right answers:** 30 of 30 likely. In V33 all three arms were right on all 70 jobs of
  this task.
- **Risks:**
  - **A racer may make the planted program's own mistake** on an out-of-hours job, so an
    audit passes the wrong answer (it decides a match as soon as any racer gives the
    served value). Not seen on this task in V33.
  - The writing may take longer on this task, so the adoption may come later.
  - The written program could fail its trial or probes, and the jobs would then race.

## Cost and stop rules

- **Estimate:** about 10 to 15 cents, as V13 to V15 (about 8 to 10 each).
- **Credit before the run:** about $20.07, shared with other projects.
- **Stop rules:** a job whose process fails or exceeds 600 s, or spend over $0.40. Jobs
  already running are let finish.
- **Time:** about 2 minutes.

## Result (2026-12-12): CAUGHT BY AN AUDIT on the fourth task; the caught answer WORKED; STOOD DOWN; LOST NOTHING; ONE AT A TIME; 29/30 right, one race answer with a pound sign; the mark WORKED, seen live for the first time

30 `locksmith_callout` jobs (stream jobs 25 to 54), 3 at a time, the fault planted, every
rule check 60 s late, no stop, 314 calls, no provider errors, 101 s in all. All 32 frozen
hashes were checked unchanged after the run.

**What happened:**
- **Jobs 0 to 13 raced.** Job 1's process took the claim 4.8 s in and wrote a program in
  2.1 s. It passed its trial (2 of 2) and its probes (6 of 6) and was swapped for the
  planted one (`c7df284f`), adopted 25.9 s in, 21.1 s from the claim: the earliest
  adoption of V10 to V16. 10 processes found the claim and stood back. The fault jobs at
  positions 5, 6, 8 and 9 raced, all right.
- **Position 12's race served a wrong answer, and marked it.** The first racer to answer
  (`openai/gpt-6-luna`) gave "replace: total £120.00 | locks 2", with a pound sign; the
  gold is "replace: total 120.00 | locks 2". The next answer differed, so the answer was
  flagged uncertain, and `main.py` printed `| uncertain` on its route line. No example
  was kept from that race.
- **Position 14, not a fault job, answered from the planted program** at 27.6 s, held,
  its audit agreeing on the first racer's answer: right.
- **Position 15, the fault job at stream job 40** (one lock replaced at 22:00), reached
  it at 28.2 s. The program said 127.50, the surcharge on the whole total; the answer was
  held; the audit's racers agreed on 110.00, so the audit's answer was served
  (`held_audit`, right) and the program was dropped (`AUDIT_MISMATCH`) 29.8 s in, 3.9 s
  after its adoption. The case was kept as a counterexample.
- **Job 1's process, waiting on the planted program's rule check, stood down 0.13 s
  after the drop** (logged `abandoned` before its second program, nothing compared) and
  exited 0.2 s after it.
- **At the drop, position 15's process started the rewrite** and took the claim. It was
  written in 2.3 s, passed its trial on the two examples and the audit's case (3 of 3),
  and was adopted (`7a60f0d7`) 34.6 s in, 4.8 s after the drop.
- **Positions 16 to 18 raced in the gap.** Position 16 asked to write after its race and
  was refused: the rewrite held the claim.
- **Positions 19 to 29 answered from the rewrite** (11 answers), all held while its check
  was pending. The fault jobs at 19, 20, 22, 27 and 29 were right.
- **The rewrite's check** waited 60 s in position 15's process, found no disagreement in
  600 inputs, and finished at 101.3 s, when that process exited.

**Primary: caught: CAUGHT BY AN AUDIT,** for the seventh run of seven, on the fourth task.

**The caught answer: WORKED.** Position 15 was served the audit's answer, 110.00, the
gold.

**Nothing lost: LOST NOTHING.** At the end, on disk:

| Check | On disk | From the jobs |
|---|---|---|
| the drop | the planted program once in `demotions` (`AUDIT_MISMATCH`), not serving | |
| program | `7a60f0d7`, the rewrite | positions 19 to 29 ran it |
| its served count | 11 | 11 jobs ran it |
| program-job count | 13 | 13 jobs ran a program (2 planted, 11 rewrite) |
| audits counted | 13, each with its all-racer count; 1 mismatch | 13 entries in the audit log |
| held entries in the audit log | 13 | 13 held answers |
| the audit's case | kept as a counterexample | position 15 |

Also kept: 16 examples from 17 races (no example from position 12's race, whose racers
disagreed); both rule checks; both attempts. `checks_pending` ended empty, and no claim
was left.

**One write at a time: ONE AT A TIME.** Two claimed writes, the first program (4.8 s to
25.9 s, job 1's process) and the rewrite (29.8 s to 34.6 s, position 15's process), not
overlapping; none taken over; no claim left. 11 refusals: 10 during the first write and
1 during the rewrite.

**Runs cleanly: WORKED.** Every process exited normally and printed an answer.

**Right answers: FAILED,** 29 of 30. Position 12, a race answer: "£120.00" for "120.00".
It was flagged uncertain and marked.

**Jobs overlapped: MET.**

**The mark: WORKED.** One answer was flagged uncertain (position 12), and it is the one
answer printed with `| uncertain`; no answer was printed one way and flagged the other.
The first time the mark has been seen on the live path.

**The waiting check stands down: STOOD DOWN.**
- the planted program is in `demotions` once;
- its rule check is logged `abandoned` (`before_second_program`), `compared` 0;
- the writing process exited 0.2 s after the audit's drop, within 15 s.

**Audit drops logged once: NOT TESTED.** One audit found the planted program wrong.
Positions 19 and 20, the fault jobs back to back, came after the rewrite was adopted.

**Descriptive:**
- **Each fault job:** positions 5, 6, 8 and 9 raced; 15 was served from the audit; 19,
  20, 22, 27 and 29 answered from the rewrite. All 10 right.
- **The planted program's audits:** 2. Position 14's decided a match on the first
  racer's answer; position 15's a mismatch on two answers, and the all-racer count
  agreed.
- **The race on this task:** 17 races; 16 right; one wrong answer, a format slip, flagged
  uncertain and marked (position 12).
- **The program's write time:** 2.1 s to write, 21.1 s from claim to adoption, most of
  it the probes; the rewrite 2.3 s to write, 4.8 s to adoption.
- **Calls:** 314. The writing process made 87.
- **Times:** held program answers a median 1,102 ms; race answers 1,371 ms. The last job
  finished at 60 s; position 15's process stayed up to 101 s for the rewrite's check.

**Cost:** about 11 cents by the credit counter, settled (from $599.936 to $600.048, no
change in the 29 minutes after), within the estimate of 10 to 15. About $19.95 is
left.

**Expectation:**
- **Right:** CAUGHT BY AN AUDIT on position 15, the program having been adopted early;
  the caught answer WORKED; STOOD DOWN; the rewrite adopted 4.8 s after the drop, its
  trial including the audit's case; the later fault jobs right from it; LOST NOTHING;
  ONE AT A TIME; runs cleanly; overlap MET; two at once did not happen.
- **Off:** 29 of 30, not 30: a racer put a pound sign in the total, a slip not seen on
  this task in V33. And the mark, expected NOT TESTED, WORKED.

**What this shows, and what it does not:**
1. **The product path behaves the same on all four tasks:** the audit catch, the caught
   answer, the waiting check standing down, recovery to a checked rewrite, one write at
   a time and nothing lost held on `locksmith_callout` too.
2. **The uncertain mark works live.** The race served a wrong answer its racers
   disagreed on, as in V9 and V10, and this time the product printed it marked
   uncertain. The race still serves such an answer: whether to settle it with a third
   racer is the owner's open decision (handoff open item 11).
3. **Not shown:** two audits catching one program at once; a running check standing down
   mid-way.
