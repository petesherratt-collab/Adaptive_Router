# Task-path smoke test V11: V10 again, with uncertain answers marked

**Status:** FROZEN 2026-12-12, before any provider call with this run.

**Scope:** a smoke test of the product path, not a test of the claim. V10's run again,
unchanged, on the code that now marks uncertain answers. 30 jobs, 3 at a time.

## The questions

1. **Does V10's audit catch happen again?** V10 was one run. With every rule check 60 s
   late, the SUV at run position 21 reached the planted program, its audit served the
   right answer, and the program was dropped. The process waiting on the delayed check
   logged the drop a second time.
2. **Is an uncertain answer marked on the live path?** Since V10, `main.py --task-json`
   ends its route line with `| uncertain` when the answer it serves is flagged. In V9 and
   V10, stream jobs 37 and 40 (run positions 12 and 15) gave the only flagged answers, 3
   in all. In V33 none of 341 race answers was flagged.

## Code change since V10

**`main.py`:** the route line of `--task-json` ends `| uncertain` when the served answer
is flagged (`render_task_result`). Serving is unchanged.

**The smoke driver:** its route-line pattern accepts the mark, and each row records
`printed_uncertain`, read from what `main.py` printed, beside `uncertain`, from the
result itself.

**Tests:** `tests/test_uncertain_output.py`, 9 new, including `main.py` run offline in a
child process with racers that differ and that agree. The full suite passes (892).

## Bench and run

As V10: bench V30, `car_valeting`, jobs 25 to 54 of V33's stream, 3 at a time, the fault
planted, every rule check 60 s late. SUVs at run positions 5, 7, 11, 12, 15, 21 and 27.
V10's product state was moved out of the repo root.

```bash
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
  --output task_path_smoke_v11.jsonl --label task_path_smoke_v11 --jobs 30 --first-job 25 \
  --budget 0.40 --timeout 600 --parallel 3 --plant-fault --check-delay 60
```

## Readings fixed in advance

Readings 1 to 7 are V10's, unchanged: caught (the primary), the caught answer, nothing
lost (the drop may be logged more than once; each audit-caught case kept as a
counterexample), one write at a time, runs cleanly, right answers against the bench's
gold by exact match, and jobs overlapped. Each job is counted for the program it ran
(`ran_sha`).

8. **The mark.**
   - **WORKED** if at least one answer was flagged uncertain, and for every job the mark
     printed equals the flag (`printed_uncertain` equals `uncertain`).
   - **NOT TESTED** if no answer was flagged and none was marked.
   - **FAILED** if any job's mark and flag differ.

**Descriptive (not criteria):** as V10, plus each flagged answer: its job, route, first
racer, and whether it was right.

## Expectation (stated before the run, not a criterion)

- **As V10:** CAUGHT BY AN AUDIT on position 21, about 44 s in; the caught answer WORKED;
  the rewrite adopted within about 6 s of the drop; a second drop logged by job 1's
  delayed check about 100 s in; LOST NOTHING; ONE AT A TIME; runs cleanly; overlap MET.
  The adoption may fall a job or two earlier or later, which could move which SUV
  reaches the planted program first.
- **The mark:** about even odds of WORKED or NOT TESTED. Positions 12 and 15 were flagged
  in two runs of two, but how often racers disagree has varied (none in V33).
- **Right answers:** 29 or 30 of 30. Any wrong answer most likely comes from a flagged
  race answer, now marked.

## Cost and stop rules

- **Estimate:** about 15 to 20 cents, as V10 (about 16).
- **Credit before the run:** about $20.60, shared with other projects.
- **Stop rules:** a job whose process fails or exceeds 600 s, or spend over $0.40. Jobs
  already running are let finish.
- **Time:** about 2 minutes.
