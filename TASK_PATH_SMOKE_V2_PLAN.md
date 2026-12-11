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

## Result (2026-12-11): probation now ends on the product path (CARRIED OVER); every reading as hoped, 15 of 15 right

The run completed with no stop: 15 jobs, 203 provider calls, no provider errors. All 23
frozen hashes were checked unchanged after the run.

**What happened:**
- **As in V1, jobs 0 and 1 raced, and job 1's process adopted the model's program.** It
  passed its trial (2 of 2) and agreed on all 6 probe jobs.
- **The rule check ran in the same process:** second program written in 7.2 s, 600 inputs
  compared, no disagreement, finished 7.3 s after it started. None was pending at job 2.
- **The program answered jobs 2 to 14.** Nothing was dropped.

**Readings:**
1. **Runs cleanly: WORKED.**
2. **Right answers: WORKED,** 15 of 15.
3. **The program carries over: WORKED.**
4. **The rule check: WORKED.**
5. **Probation: CARRIED OVER.**
   - The served count on disk after each program job ran 1, 2, 3 and so on up to 13.
   - The first 10 program answers (jobs 2 to 11) were held for their audit.
   - The 11th to 13th (jobs 12 to 14) were served without a hold.
6. **Audit counts reach disk: WORKED.**
   - 11 program jobs started an audit race: the 10 on probation, and job 12, picked by
     the 1-in-4 sample.
   - The record counts 11 audits checked, with no mismatch and none inconclusive.
   - All 11 audit-log entries carry their all-racer result, which is saved by the
     callback after the process's `close()`.

**Descriptive:**

| | Answers | Median answer time | Calls a job |
|---|---|---|---|
| Race (jobs 0, 1) | 2 | 2,236 ms (1,429 and 3,043) | 5 for the answer |
| Program, held (jobs 2 to 11) | 10 | 1,294 ms (1,142 to 1,489) | 10 |
| Program, unheld (jobs 12 to 14) | 3 | 742 ms (735 to 781) | 5, or 10 with a sampled audit (job 12) |

- **Held wait:** a median of 388 ms beyond the program's own answer (166 to 530 ms).
- **Processes:**
  - Unheld jobs with no audit ran 2.2 and 2.7 s in all, 1.3 and 1.9 s after the answer.
    That time is the reading's slower racers.
  - Job 1's process ran 38.0 s, 36.4 s after its answer (the write, the probes and the
    check).
- **Calls:** 95 whole-task, 105 reading, 2 program writes and 1 probe proposal. That is
  10 fewer than V1, from the two jobs after probation with no audit.
- **Cost:** the credit counter rose from $594.967 to $595.033, about 7 cents, against an
  estimate of about 7. About $4.97 is left.

**Expectation:** right on every reading, including adoption in job 1's process, jobs 12 to
14 unheld at about 900 ms (they were faster, about 740 ms), and 10 to 13 audits (11).

**What this shows, and what it does not:**
1. **The fix works on the product path.** Probation ends after 10 answers, as it does in
   the research runner. The audit counts and log now reach disk.
2. **After probation, a program answer here took about 740 ms,** against about 1,290 ms
   held and 1,430 to 3,040 ms raced. On a longer stream nearly every answer would be
   unheld, as in V33.
3. **Not shown:**
   - speed over a long stream: only 3 answers fell after probation;
   - any fault caught on this path: nothing was wrong;
   - jobs in parallel processes, which could still overwrite each other's saved counts.
