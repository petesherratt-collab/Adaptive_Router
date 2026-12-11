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
