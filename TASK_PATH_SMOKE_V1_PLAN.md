# Task-path smoke test V1: `main.py --task-json` with the shipped defaults

**Status:** FROZEN 2026-12-11, before any provider call with this run.

**Scope:** a smoke test of the product path, not a test of the claim. One bench shape, 15
jobs, one at a time. Nothing is planted.

## The question

**Does the product path work with the defaults V33 shipped?**
- Every rule-probes run (V1 to V33) went through `run_fast_path_planned_v1.py`, which keeps
  one router in one process for a whole stream.
- `main.py --task-json` starts a new process for every job. So whatever must carry over
  from one job to the next has to go through the saved task record. That covers the
  program, its rule check and its probation count.
- The product path has not been run live since the defaults changed.

**Found before the run, offline (no provider calls):** the probation count does not carry
over.
- A program's count of served answers is kept in memory. The record is saved only when
  something else saves it, and an agreed audit does not.
- So with one router per job, every job starts with the count at zero. Probation never
  ends, and every program answer waits for its audit, that is for a race.
- With one router for all jobs, as in the research runs, the holds stop at the end of
  probation.
- `tests/test_task_path_smoke_v1.py` pins this: one test is marked as an expected failure
  until the count is saved, beside a control that passes.

This run checks that live, and checks everything else the path needs. The router is not
changed here.

## Code change

None to the router or the config. New:
- **`run_task_path_smoke_v1.py`:** the driver. It answers each job by running `main.py
  --task-json` in a fresh Python process, with `config_fast_path.json` as shipped.
  - To observe without changing the path, the child process wraps two functions before
    `main` is imported:
    - `remote.generate`, to log every provider call (purpose, model, times, error);
    - `WriteOnceRouter.handle`, to keep what `main.py` does not print (`held_ms`,
      `check_pending`).
  - It scores each answer against the bench's gold.
  - It reads the saved task record before every job and at the end.
- **`examples/fast_path_task_car_valeting.json`:** job 0 as a task document, the example
  the handoff noted was missing.
- **`tests/test_task_path_smoke_v1.py`:** 11 tests, one an expected failure (above).

The full suite passes: 817, and 1 expected failure.

## Bench and run

Bench V30, shape `car_valeting`: jobs 0 to 14 of the stream V33 used (`--jobs 70`). It
needs one reading per job (the vehicle kind, from the customer's note).

The product state (`fast_path_programs/`, `fast_path_store/`, `fast_path_runs.jsonl`) does
not exist before the run; the driver refuses to start otherwise.

```bash
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
  --output task_path_smoke_v1.jsonl --jobs 15 --budget 0.25 --timeout 600
```

## Readings fixed in advance

1. **Runs cleanly.** WORKED if every job's process exits normally within 600 s and prints
   an answer. FAILED otherwise.
2. **Right answers,** against the bench's gold. WORKED if 15 of 15. Otherwise FAILED, with
   each wrong answer's cause (race or program).
3. **The program carries over.**
   - WORKED if a program is adopted, and every later job is answered from it (route
     `program`, or `held_audit` if an audit overruled it), unless it is dropped.
   - FAILED if a later job races while a program is saved.
   - NOT TESTED if no program is adopted.
4. **The rule check.**
   - WORKED if the adopted program's check runs (logged, and not "not run"), has
     finished before the next job starts (no check pending in the record), and drops no
     program that is right on gold.
   - FAILED otherwise.
   - NOT TESTED if no program is adopted.
5. **Probation carries over.**
   - CARRIED OVER if the served count on disk rises with each program answer, and program
     answers after the 10th are served without a hold.
   - NOT CARRIED OVER if the count on disk stays unset and every program answer is held.
   - Anything else is reported as it is.

**Descriptive:**
- per job: route, answer time, held wait, process time, and time spent after the answer
  (the background work the process finishes before it exits);
- provider calls by purpose, and errors;
- cost.

## Expectation (stated before the run, not a criterion)

- **1 to 4 WORKED.** A program is adopted in the process of job 2 or 3, which writes,
  tries and probes it, then runs its rule check before exiting. That process may take 30
  to 60 s after its answer.
- **5 NOT CARRIED OVER,** from the offline finding: all 12 or so program answers held,
  each at about race time (about 1.2 s, as V33's held answers), and the count on disk
  unset throughout.
- So on this path, as shipped, the program gives no speed gain over racing.

## Cost and stop rules

- **Estimate:** about 5 to 10 cents. Roughly 15 races of 5 calls for the answers and the
  held audits, 15 reading races, the program write and its probes, and the rule check.
- **Credit before the run:** about $5.12, shared with other projects.
- **Stop rules,** in the driver:
  - a job whose process fails or runs past 600 s;
  - spend over $0.25, read from the credit counter between jobs.
