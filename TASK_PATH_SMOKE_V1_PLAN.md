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

## Result (2026-12-11): the path works and is right, but probation never ends (NOT CARRIED OVER), so every program answer waits for an audit

The run completed with no stop: 15 jobs, 213 provider calls, no provider errors (not even
a 429). All 23 frozen hashes were checked unchanged after the run.

**What happened:**
- **Jobs 0 and 1 raced.** Job 1's process adopted the model's program: it passed its
  2-example trial and agreed on all 6 probe jobs.
- **Its rule check ran in the same process,** before it exited. The second program was
  written in 8.2 s, 600 generated inputs were compared, and there was no disagreement.
  The check finished 8.3 s after it started, and none was pending when job 2 began.
- **Jobs 2 to 14 were all answered by that program.** Nothing was dropped.
- **Job 1's process ran 37.6 s,** 36.0 s of it after the answer was printed (the write,
  the probes and the check).

**Readings:**
1. **Runs cleanly: WORKED.** Every process exited normally and printed an answer.
2. **Right answers: WORKED,** 15 of 15. The adopted program is right on the stated rules.
3. **The program carries over: WORKED.** Adopted in job 1's process, it answered all 13
   later jobs, each in a new process.
4. **The rule check: WORKED.** It ran, finished before the next job, and dropped nothing.
5. **Probation: NOT CARRIED OVER,** as found offline.
   - All 13 program answers were held for their audit, including the 11th to 13th (jobs
     12 to 14), which come after a 10-answer probation.
   - The served count on disk stayed unset throughout, and the record's count of program
     jobs stayed 0.
   - **The record also kept no audit counts at all** (no `audits` entry), for the same
     reason: an agreed audit does not save the record. So the 13 audits left no trace on
     disk.

**Descriptive:**

| | Answers | Median answer time | Calls a job |
|---|---|---|---|
| Race (jobs 0, 1) | 2 | 1,639 ms (1,441 and 1,837) | 5 for the answer |
| Program, held (jobs 2 to 14) | 13 | 1,246 ms (1,016 to 1,377) | 10: a reading race and an audit race |

- **Held wait:** a median of 299 ms beyond the program's own answer (77 to 531 ms). V33's
  held probation answers were 1,191 ms, and its unheld answers after probation 876 to
  891 ms.
- **After the answer,** each process ran a median of 3.3 s more before it exited,
  finishing the audit's and the reading's slower racers.
- **Calls:** 105 whole-task (race answers, probe jobs and audits), 105 reading, 2 program
  writes (the program and the check's second program) and 1 probe proposal.
- **Cost:** the credit counter rose from $594.885 to $594.967, about 8 cents, against an
  estimate of 5 to 10 cents. The driver's own reading at the run's end was 6 cents; the
  counter lags. About $5.03 is left.

**Expectation:** right on every reading, including adoption after the second job and the
check finishing inside the adopting process.

**What this shows, and what it does not:**
1. **The product path works with the new defaults.** It adopts, checks and serves across
   processes, and every answer was right.
2. **As shipped, it gives a held answer on every job for good.**
   - Each program answer costs an audit race on top of its reading race: twice the
     calls of racing.
   - Each takes about 300 ms longer than an unheld program answer, so the speed gain of
     V33 (P/R 0.78) is not what this path delivers.
   - The cause is in `write_once.py`: the served count and the audit counts are saved
     only when something else saves the record.
3. **The fix is small:** save the record after a program answer and after an audit. The
   expected-failure test in `tests/test_task_path_smoke_v1.py` should then pass.
4. **Not shown:**
   - any fault caught on this path (nothing was wrong);
   - jobs arriving in parallel processes. Two processes saving the same record could
     overwrite each other's counts; the path does not guard against that.
