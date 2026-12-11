# Task-path smoke test V4: does a job's process now exit soon after its answer?

**Status:** FROZEN 2026-12-11, before any provider call with this run.

**Scope:** a smoke test of the product path after a fix, not a test of the claim. V2's
shape and jobs, with one racer model planted to answer 30 s late on every call.

## The question

In task-path smoke test V3, one reading racer took 60.7 s. Job 8's answer was printed in
2.3 s, but its `main.py --task-json` process ran 60.9 s. A caller reading the output to its
end waited that long.

**Why:**
- `main.py` prints the answer, then closes the router. Closing waits for every model call
  to finish, the slowest racer included.
- After a decision, the other racers' answers are mostly unused:
  - **A reading's race** takes the first two valid answers. Nothing uses the other three.
  - **A quorum audit** is decided as racers answer. The rest only feed the audit's
    all-racer count, which is a record, not a decision.
- **Some waits are needed and stay:**
  - learning from a raced job uses every racer's answer;
  - so do program writing, the trial and the rule check.
  - All of these are background work, and closing still waits for it.

**With the unneeded calls left behind after a short grace, does each job's process exit
soon after its answer, with nothing else lost?**

## Code change since V3

- **`fast_path.py`:** the model-call pools know which calls have not finished.
  - `wait_for_calls(seconds)` waits up to that long and returns the calls still running.
  - `close(leave_calls=True)` does not wait for them.
- **`write_once.py`:** `close(leave_calls_after=seconds)`:
  - finishes all background work as before;
  - then waits up to that long for model calls still running, and leaves the rest;
  - counts each quorum audit still waiting for racers over the racers that answered, its
    log entry noting `left_behind`;
  - saves every record and returns how many calls it left.
  - A racer that finishes later does not count the audit again.
  - Without the argument, closing waits for every call as before, so the research runner
    is unaffected.
- **`main.py --task-json`** passes the new setting `exit_grace_seconds`. If calls were
  left, it flushes its output and exits without joining their threads, which cannot be
  stopped.
- **`config_fast_path.json`:** `exit_grace_seconds: 5`. Only `main.py` reads it.
- **The smoke driver, `run_task_path_smoke_v1.py`:**
  - It logs each call as it starts as well as when it ends, so calls left unfinished at
    exit are counted by purpose and model.
  - It keeps what `close` returned and when.
  - The final record summary lists each audit's `left_behind`.
  - **Test only:** `--plant-slow-model MODEL --plant-slow-seconds S` makes every call to
    that model return S seconds after the provider has answered, as a slow racer would.
    The call is made and paid for as usual.
- **Tests (`tests/test_leave_calls.py`, new, 7 tests):**
  - the pools and `wait_for_calls`;
  - closing with and without leaving calls;
  - a late racer not counting an audit twice;
  - **end to end:** `main.py --task-json` in a child process with a fake provider, one
    racer 20 s late. It exits in about 1 s. With V3's `main.py` it took 20.2 s.
  - the driver's child doing the same, and recording what it left behind.
- **Elsewhere:** one driver test updated and one added; one config-defaults test updated
  and one added. The full suite passes (841).

## Bench and run

As V2: bench V30, `car_valeting`, jobs 0 to 14 of V33's stream, one at a time, each in a
new process. V3's product state was moved out of the repo root, so the path starts fresh.

The planted model is `deepseek/deepseek-v4.1-flash`. It is one of the 5 racers and plays
no other part: it does not write, probe or check programs.

```bash
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
  --output task_path_smoke_v4.jsonl --label task_path_smoke_v4 --jobs 15 --budget 0.25 --timeout 600 \
  --plant-slow-model deepseek/deepseek-v4.1-flash --plant-slow-seconds 30
```

## Readings fixed in advance

1. **The process exits soon after the answer (the primary).**
   - Over the jobs answered from a program after the job that adopted it:
     - **EXITS PROMPTLY** if every such process exits within 7 s of its answer (the grace,
       5 s, plus 2 s), and each left at least one call of the planted model behind.
     - **NOT PROMPT** otherwise, with what each slower process waited for.
     - **NOT TESTED** if no program is adopted.
   - Without the fix each would wait at least the planted 30 s.
2. **Runs cleanly.** WORKED if every job's process exits normally within 600 s and prints
   an answer. FAILED otherwise.
3. **Right answers,** against the bench's gold. WORKED if 15 of 15. Otherwise FAILED, with
   each wrong answer's cause.
4. **Nothing else lost.** WORKED if all of these hold, FAILED otherwise:
   - a program is adopted and answers every later job, unless dropped;
   - probation carries over as in V2: the served count on disk rises by one with each
     program answer, the first 10 program answers are held, and later ones are not;
   - **every audit is counted once:** the audit count on disk equals the audits in the
     log, and each log entry has its all-racer count;
   - the rule check runs and finishes before the next job, as in V2.

**Descriptive (not criteria):**
- **Jobs that raced** (expected: jobs 0 and 1). Learning from them waits for every racer,
  so these processes should still take at least 30 s.
- Per job: process time, time from answer to exit, calls left unfinished by purpose and
  model, and `close`'s count.
- Audits with racers left behind, and how they were counted.
- Answer times beside V2's (same jobs, no slow racer).

## Expectation (stated before the run, not a criterion)

- **As V2:** jobs 0 and 1 race, job 1's process adopts the program and runs its rule
  check, and every answer is right.
- **Primary EXITS PROMPTLY:**
  - jobs 2 to 14 exit about 5 to 6 s after their answer;
  - each leaves 1 to 2 calls of the planted model: its reading racer, and its audit racer
    when audited.
- **Jobs 0 and 1:** at least 30 s, job 1 more for the adoption.
- **Answer times close to V2's.** The planted racer never decides anything, so held
  audits are decided by the other 4.
- **Every audit counted once.** Those with the planted racer left behind are counted over
  4 racers.

## Cost and stop rules

- **Estimate:** about 7 to 9 cents, as V1 and V2. The planted delay adds no calls.
- **Credit before the run:** about $21.40, shared with other projects.
- **Stop rules:** a job whose process fails or exceeds 600 s, or spend over $0.25.
- **Time:** about 4 minutes.

## Result (2026-12-11): EXITS PROMPTLY; every other reading WORKED; 15/15 right

15 `car_valeting` jobs, each in a new process, no stop, 168 finished calls, no provider
errors. All 25 frozen hashes were checked unchanged after the run.

**What happened:**
- **Jobs 0 and 1 raced.** Job 1's process adopted the model's program: trial 2 of 2, and
  6 of 6 probes agreed.
- **It ran the rule check before exiting:** the second program was written in 8.5 s, 600
  inputs compared, no disagreement.
- **The program answered jobs 2 to 14.** Nothing was dropped.

**Primary: the process exits soon after the answer: EXITS PROMPTLY.**
- **Jobs 2 to 14 each exited 5.0 to 5.01 s after their answer** (the grace), against the
  7 s line. Their processes ran 5.9 to 6.8 s in all.
- **Each left 1 to 3 calls unfinished,** at least one of them the planted model's:
  - jobs 2 to 11, held on probation: its reading racer and its audit racer;
  - jobs 12 to 14, unheld and not audited: its reading racer;
  - job 4 also left a real slow racer, `google/gemini-3.8-flash`, on its audit.
- **Without the fix each would have waited at least the planted 30 s.**

**Runs cleanly: WORKED.** Every process exited normally and printed an answer.

**Right answers: WORKED,** 15 of 15.

**Nothing else lost: WORKED.**
- **The program carried over** from job 1 to every later job.
- **Probation carried over as in V2:**
  - the served count on disk rose by one with each program answer, 1 to 13;
  - jobs 2 to 11 were held for their audit;
  - jobs 12 to 14 were not.
- **Every audit was counted once:** 10 on disk, 10 in the log, each with its all-racer
  count. Each was counted over the racers that had answered: 4 of 5, or 3 for job 4.
  None was a mismatch.
- **The rule check ran in job 1's process** and finished before job 2.

**Jobs that raced (descriptive):** they still wait for every racer, as planned.
- Job 0 ran 32.0 s for a 3.1 s answer. Learning from its race waited for the planted
  racer, and nothing was left behind.
- **Job 1 ran 96.8 s for a 1.6 s answer.** Its call log shows two 30 s waits:
  - learning from its race (0 to 31.7 s);
  - the 6 probe races before adoption (46.0 to 81.0 s).
- **Job 1 also ran** the program write (5.5 s), the trial, the probe proposal (6.7 s) and
  the rule check (8.5 s). It then left 6 of the planted model's reading calls after the
  grace.
- **So a slow racer still delays adoption,** in the background after the answer. Both
  waits use every racer's answer.

**Against V2 (same jobs, no slow racer):**

| | V2 | V4 |
|---|---|---|
| held program answers (jobs 2 to 11), median | 1,294 ms | 1,384 ms |
| unheld program answers (jobs 12 to 14) | 735, 781, 742 ms | 784, 774, 1,151 ms |
| held wait, median | 388 ms | 442 ms |
| process, jobs 2 to 14, median | 4.4 s | 6.5 s |
| answer to exit, jobs 2 to 14, longest | 4.0 s | 5.0 s |
| process, jobs 0 and 1 | 6.7 s and 38.0 s | 32.0 s and 96.8 s |

- **Answer times are close to V2's.** The planted racer never decided anything.
- **In V2 the last racers ended within 4 s of the answer.** So the 5 s grace waited out
  every V2 racer, and here it cut off only the slow ones.

**Cost:** the credit counter rose from $598.599 to $598.668, about 7 cents, against an
estimate of 7 to 9. Read again half an hour later, it had not moved. About $21.33 is
left.

**Expectation:** right throughout.
- Jobs 2 to 14 exited 5 s after their answer (expected 5 to 6 s). Each left the planted
  model's calls, 1 to 2 as expected, plus one real slow racer.
- Jobs 0 and 1 took at least 30 s.
- Answer times were close to V2's, and every audit was counted once.

**What this shows, and what it does not:**
1. **A slow racer no longer keeps a job's process alive once its answer is out,** past
   a 5 s grace. In V3 that was 61 s once.
2. **Nothing the router uses was lost:** the program, probation, the audit counts and the
   rule check all carried over as in V2.
3. **A slow racer still delays a raced job's process:** learning from the race waits for
   every racer. So do the probe races before adoption. Both use those answers, so this
   fix leaves them. A raced job's answer is not delayed, only its exit.
4. **Not shown:**
   - other shapes;
   - a fault caught on this path;
   - jobs in parallel processes;
   - the `--job-json` path, which closes the same way and was not changed.
