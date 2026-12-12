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
