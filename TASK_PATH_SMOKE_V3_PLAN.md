# Task-path smoke test V3: the product path over 40 jobs

**Status:** FROZEN 2026-12-11, before any provider call with this run.

**Scope:** a smoke test of the product path over a longer stream, not a test of the
claim. V2's code, driver and shape, with 40 jobs instead of 15. Nothing is planted.

## The question

V2 confirmed that probation now ends on `main.py --task-json`. Only 3 answers fell
after probation, though.

**Over a longer stream, does the path keep serving the program unheld, right, and with
the 1-in-4 audit sample, and how fast are those answers?**

## Code change since V2

None. `write_once.py`, the config and the driver are as frozen for V2. The full suite
passes (819).

## Bench and run

Bench V30, `car_valeting`: jobs 0 to 39 of V33's stream, one at a time. Jobs 0 to 14
are V1's and V2's. The driver `run_task_path_smoke_v1.py` is unchanged. V2's product
state was moved out of the repo root, so the path starts fresh.

```bash
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
  --output task_path_smoke_v3.jsonl --label task_path_smoke_v3 --jobs 40 --budget 0.50 --timeout 600
```

## Readings fixed in advance

1. **Runs cleanly.** WORKED if every job's process exits normally within 600 s and prints
   an answer. FAILED otherwise.
2. **Right answers,** against the bench's gold. WORKED if 40 of 40. Otherwise FAILED,
   with each wrong answer's cause (race or program).
3. **The program carries over.** As V1 and V2.
4. **The rule check.** As V1 and V2.
5. **Probation carries over.** As V2:
   - CARRIED OVER if the served count on disk rises by one with each program answer, the
     first 10 program answers are held, and every later one is served without a hold;
   - NOT CARRIED OVER otherwise, with what happened.
   - A program adopted after a drop starts its own probation, and is read the same way.
6. **Audit counts reach disk.** As V2: WORKED if the record's count of audits checked
   equals the number of program jobs that started an audit race.

**Descriptive (not criteria):**
- **Speed after probation:** the median answer time of unheld program answers, beside the
  run's race answers and held answers, and V33's race arm (1,187 ms). There is no race arm
  in this run, so this is not a paired comparison.
- **The audit sample after probation:** how many answers were audited (about 1 in 4 is
  expected), and the outcomes.
- Per job: route, answer time, held wait, process time and time after the answer; calls
  by purpose; cost.

## Expectation (stated before the run, not a criterion)

- **1 to 6 as hoped,** as in V2. The program is likely adopted in job 1's process.
- **About 28 unheld answers,** at about 750 ms (V2: 735 to 781 ms), with about 7 of them
  audited.
- **40 of 40 right, or nearly.** A race answer before adoption can be misread.

## Cost and stop rules

- **Estimate:** about 12 to 15 cents. V2 cost about 7 cents for 15 jobs. Each unheld
  program job makes about 5 calls, or 10 when audited.
- **Credit before the run:** about $24.96, after the owner's top-up, shared with other
  projects.
- **Stop rules,** in the driver:
  - a job whose process fails or runs past 600 s;
  - spend over $0.50, read from the credit counter between jobs.

## Result (2026-12-11): over 40 jobs, every reading as hoped; 40 of 40 right; unheld program answers a median 791 ms

The run completed with no stop: 40 jobs, 368 provider calls, no provider errors. All 23
frozen hashes were checked unchanged after the run.

**What happened:**
- **As in V1 and V2, jobs 0 and 1 raced, and job 1's process adopted the model's
  program.** It passed its trial (2 of 2) and agreed on all 6 probe jobs.
- **The rule check ran in the same process:** second program written in 7.2 s, 600 inputs
  compared, no disagreement. None was pending at job 2.
- **The program answered jobs 2 to 39.** Nothing was dropped.

**Readings:**
1. **Runs cleanly: WORKED.**
2. **Right answers: WORKED,** 40 of 40.
3. **The program carries over: WORKED.**
4. **The rule check: WORKED.**
5. **Probation: CARRIED OVER.**
   - The served count on disk rose 1 to 38.
   - The first 10 program answers (jobs 2 to 11) were held.
   - All 28 later answers were served without a hold.
6. **Audit counts reach disk: WORKED.** 19 program jobs started an audit race (10 on
   probation, 9 after), and the record counts 19 audits, none a mismatch.

**Descriptive:**

| | Answers | Median answer time | Range |
|---|---|---|---|
| Race (jobs 0, 1) | 2 | 1,578 ms | 1,442 and 1,713 |
| Program, held (jobs 2 to 11) | 10 | 1,272 ms | 972 to 2,295 |
| Program, unheld (jobs 12 to 39) | 28 | 791 ms | 674 to 1,207 |

- **Against V33's race arm on `car_valeting`** (1,334 ms on these same 40 jobs; 1,187 ms
  across its four shapes), unheld program answers took about 0.6 of the time. This is
  not a paired comparison: the race arm ran on another day.
- **The audit sample after probation:** 9 of 28 answers (32%, against the designed 25%).
  All agreed. An audited answer is not slower: 778 ms audited, 820 ms not, since the
  audit runs alongside the program and is not waited for.
- **Held wait:** a median of 250 ms (0 to 760).
- **Processes:**
  - Unheld jobs ran a median of 2.7 s in all. Every process stays until its last racer
    has answered.
  - **In job 8 one reading racer took 60.7 s** (it succeeded). The answer did not wait
    for it: 2.3 s, held 0 ms, since the audit had already agreed. But the process ran
    60.9 s before it exited.
  - Job 1's process ran 35.7 s (the adoption).
- **Calls:** 135 whole-task, 230 reading, 2 program writes and 1 probe proposal.
- **Cost:** the credit counter rose from $595.043 to $595.146, about 10 cents, against an
  estimate of 12 to 15. About $24.85 is left.

**Expectation:** right on every reading, and on about 28 unheld answers (28). Speed and
the sample were close to expectation: 791 ms against about 750, and 9 audits against
about 7.

**What this shows, and what it does not:**
1. **On a 40-job stream, the product path behaves as the research runner does.** A
   program is adopted after 2 jobs and checked. It is held for 10 answers and then
   served unheld, with about 1 in 4 audited in the background.
2. **Unheld, a program answer here takes about 0.8 s.** That is the reading's race: the
   program itself is instant. A whole-task race took 1.4 to 1.7 s here.
3. **A process does not exit until its slowest racer has answered,** which took 61 s
   once. A caller that waits for the process, rather than for the printed answer, waits
   that long. It does not affect the answer or its correctness.
4. **Not shown:**
   - any fault caught on this path (nothing was wrong);
   - other shapes;
   - jobs in parallel processes.
