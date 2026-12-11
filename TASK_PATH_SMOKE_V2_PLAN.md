# Task-path smoke test V2: does probation now end on the product path?

**Status:** FROZEN 2026-12-11, before any provider call with this run.

**Scope:** a smoke test of the product path after a fix, not a test of the claim. V1's
shape and jobs, with `write_once.py` changed. Nothing is planted.

## The question

Task-path smoke test V1 found that on `main.py --task-json` probation never ends.
- Each job runs in a new process, and a program's served count was never saved: an agreed
  audit does not save the task record.
- So all 13 program answers were held for an audit race, the last three included. Each
  cost twice a race's calls and about 300 ms more than an unheld answer.
- The audit counts were not saved either.

**With the counts now saved, does probation end after the 10th answer, and do the audit
counts reach disk?**

## Code change since V1

`write_once.py`:
- **`close()` saves every task record** once its own background work has finished. That
  covers the served count, the count of program jobs, the probation and check holds, and
  the audit log.
- **A quorum audit's all-racer count saves the record when it lands.** It runs on the
  inner router's race threads, which can finish after `close()` has returned. (`main.py`
  closes the inner router next, which waits for those threads, so the save happens before
  the process exits.)
- Nothing is added to answer time.
- With no store, as in the research runner, the saves do nothing, so earlier runs are
  unaffected.

A first version made `close()` wait for the all-racer counts. That hung a test whose race
results never finish, so it was replaced by the save in the callback before this freeze.

Tests (`tests/test_task_path_smoke_v1.py`):
- V1's pinned test, one router per job, is no longer marked as an expected failure. It
  passes.
- A new test checks that the served count, the program-job count, the audit counts and
  the audit log reach disk.
- Both fail on V1's `write_once.py`.

The full suite passes: 819.

## Bench and run

As V1: bench V30, `car_valeting`, jobs 0 to 14 of V33's stream, one at a time. The driver
`run_task_path_smoke_v1.py` is unchanged. V1's product state was moved out of the repo
root, so the path starts fresh.

```bash
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
  --output task_path_smoke_v2.jsonl --label task_path_smoke_v2 --jobs 15 --budget 0.25 --timeout 600
```

## Readings fixed in advance

1. **Runs cleanly.** WORKED if every job's process exits normally within 600 s and prints
   an answer. FAILED otherwise.
2. **Right answers,** against the bench's gold. WORKED if 15 of 15. Otherwise FAILED, with
   each wrong answer's cause.
3. **The program carries over.** As V1: WORKED if a program is adopted and answers every
   later job, unless dropped. FAILED if a later job races while a program is saved. NOT
   TESTED if none is adopted.
4. **The rule check.** As V1: WORKED if it runs, finishes before the next job and drops no
   program that is right on gold. FAILED otherwise. NOT TESTED if none is adopted.
5. **Probation carries over (the primary).**
   - CARRIED OVER if:
     - the served count on disk rises by one with each program answer;
     - the program's first 10 answers are held;
     - and every later answer is served without a hold.
   - NOT CARRIED OVER otherwise, with what happened.
   - NOT TESTED if the program serves fewer than 11 answers.
6. **Audit counts reach disk.**
   - WORKED if the final record's count of audits checked equals the number of program
     jobs that started an audit race. That number comes from the driver's call log: an
     audit is a whole-task race of 5 calls in a program job.
   - FAILED otherwise.
   - NOT TESTED if no program is adopted.

**Descriptive:** per job, the route, answer time, held wait, process time and time after
the answer; calls by purpose; cost. Held and unheld program answers are compared.

## Expectation (stated before the run, not a criterion)

- **1 to 4 WORKED,** as in V1. The program is likely adopted in job 1's process again,
  but the model's writing varies.
- **5 CARRIED OVER.** If adoption is in job 1's process:
  - jobs 2 to 11 held, at about V1's 1,250 ms;
  - jobs 12 to 14 unheld, at about a reading race's time, about 900 ms (V33's unheld
    program answers: 876 to 891 ms);
  - each of those three has about a 1 in 4 chance of a background audit.
- **6 WORKED,** with 10 to 13 audits checked.
- Only three answers fall after probation, so the speed after probation is not measured
  here, only whether the holds stop.

## Cost and stop rules

- **Estimate:** about 7 cents (V1: about 8 by the counter). There are fewer audits after
  probation.
- **Credit before the run:** about $5.03, shared with other projects.
- **Stop rules,** in the driver: a job whose process fails or runs past 600 s, or spend
  over $0.25.
