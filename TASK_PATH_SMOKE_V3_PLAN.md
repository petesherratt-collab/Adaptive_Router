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
