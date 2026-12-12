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
