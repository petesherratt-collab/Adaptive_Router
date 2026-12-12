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
