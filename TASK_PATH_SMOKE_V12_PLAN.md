# Task-path smoke test V12: does a waiting rule check stand down after another process's drop?

**Status:** FROZEN 2026-12-12, before any provider call with this run.

**Scope:** a smoke test of the product path, not a test of the claim. V11's run again,
unchanged, on the code that lets a rule check notice a drop made in another process. 30
jobs, 3 at a time.

## The question

In V10 and V11 an audit in one process dropped the planted program while its rule check
waited, 60 s late, in the writing process. That process saved nothing while it waited,
so it never saw the drop. 60 s after adoption its check ran on the dropped program
anyway (12 to 15 s, a program write and 5 adjudications) and logged a second drop. The
writing process stayed up until then, about 100 s.

**Since V11,** the check's test of whether its program still serves also reads the task
record on disk, polled every 0.25 s while it waits. Its drop is decided on the record as
merged with the disk.

**Does the waiting check now stand down soon after the audit's drop,** with the drop
logged once, and the writing process exiting soon after?

## Code change since V11

**`write_once.py`:**
- `_dropped_elsewhere`: the record on disk shows the program no longer serving (no
  program there, or another).
- The rule check's `serving` test uses it, so a waiting or running check stands down at
  its next step, logged `abandoned`.
- `_record_check` decides the drop on the merged record.
- A second program the check wrote is still tried after such a drop; the rewrite is
  left to the process that dropped the program.

**Tests:** `tests/test_check_stands_down.py`, 6 new; 5 fail on the previous code. The
full suite passes (898).

## Bench and run

As V10 and V11: bench V30, `car_valeting`, jobs 25 to 54 of V33's stream, 3 at a time,
the fault planted, every rule check 60 s late. SUVs at run positions 5, 7, 11, 12, 15, 21
and 27. V11's product state was moved out of the repo root.

```bash
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
  --output task_path_smoke_v12.jsonl --label task_path_smoke_v12 --jobs 30 --first-job 25 \
  --budget 0.40 --timeout 600 --parallel 3 --plant-fault --check-delay 60
```

## Readings fixed in advance

Readings 1 to 8 are V11's, unchanged: caught (the primary), the caught answer, nothing
lost (each audit-caught case kept as a counterexample), one write at a time, runs
cleanly, right answers by exact match against the bench's gold, jobs overlapped, and the
uncertain mark. Each job is counted for the program it ran (`ran_sha`).

9. **The waiting check stands down.** Only if an audit dropped the planted program
   (`AUDIT_MISMATCH`); otherwise NOT TESTED.
   - **STOOD DOWN** if all of these hold:
     - the planted program is in `demotions` once;
     - the rule check on it is logged `abandoned`, with no comparison made (`compared`
       0);
     - the writing process exited within 15 s of the audit's drop.
   - **DID NOT STAND DOWN** otherwise, with which part failed.

**Descriptive (not criteria):** as V10 and V11, plus when the writing process's check
stood down and when that process exited, relative to the drop.

## Expectation (stated before the run, not a criterion)

- **As V10 and V11:** CAUGHT BY AN AUDIT on whichever SUV reaches the planted program
  first (position 15 or 21); the caught answer WORKED; the rewrite adopted within about
  6 s of the drop; LOST NOTHING; ONE AT A TIME; runs cleanly; overlap MET.
- **STOOD DOWN:** the check stands down within about 0.5 s of the drop. The writing
  process exits within about 6 s after, its job's answer long given (`exit_grace_seconds`
  5 bounds any calls left).
- **The dropping process stays up** for the rewrite's own check, 60 s late, as before.
- **Fewer calls in the writing process:** no second program and no adjudication for the
  planted program (V11: that process made 93 calls in all, some of them for the check).
- **Right answers:** 29 or 30 of 30. **The mark:** most likely NOT TESTED.

## Cost and stop rules

- **Estimate:** about 10 to 15 cents, a little under V11 (about 13).
- **Credit before the run:** about $20.47, shared with other projects.
- **Stop rules:** a job whose process fails or exceeds 600 s, or spend over $0.40. Jobs
  already running are let finish.
- **Time:** about 2 minutes.
