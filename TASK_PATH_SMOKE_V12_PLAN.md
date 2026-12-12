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

## Result (2026-12-12): STOOD DOWN; CAUGHT BY AN AUDIT; the caught answer WORKED; LOST NOTHING; ONE AT A TIME; 30/30 right

30 `car_valeting` jobs (stream jobs 25 to 54), 3 at a time, the fault planted, every
rule check 60 s late, no stop, 304 calls, no provider errors, 101 s in all. All 31 frozen
hashes were checked unchanged after the run.

**What happened:**
- **Jobs 0 to 14 raced.** Job 0's process took the claim 4.0 s in and wrote a program. It
  passed its trial (2 of 2) and probes and was swapped for the planted one
  (`2ce96173`), adopted 27.1 s in. 11 processes found the claim and stood back. The SUVs
  at positions 5, 7, 11 and 12 raced.
- **Position 15, the SUV at stream job 40** (as in V11), reached the planted program at
  27.9 s. The program said 80.00; the answer was held; the audit's racers agreed on
  70.00, so the audit's answer was served (`held_audit`, right) and the program was
  dropped (`AUDIT_MISMATCH`) 29.5 s in, 2.4 s after its adoption. The case was kept as a
  counterexample. No other job answered from the planted program.
- **Job 0's process, waiting on the planted program's rule check, stood down 0.09 s after
  the drop.** Its check is logged `abandoned` before writing its second program, with no
  comparison made. The process exited 0.1 s after the drop, at 29.6 s. In V10 and V11
  that process stayed up to about 100 s and logged a second drop.
- **At the drop, position 15's process started the rewrite** and took the claim. It was
  written in 3.0 s, passed its trial on the two examples and the audit's case (3 of 3),
  and was adopted (`ea89949b`) 34.8 s in, 5.4 s after the drop.
- **Positions 16 to 19 started in the gap** (29.8 s to 34.6 s) and raced: four, against
  one in V10 and V11, since job 0's process no longer held a place. Positions 16 and 17,
  and position 14, asked to write after their race and were refused: the rewrite held
  the claim.
- **Positions 20 to 29 answered from the rewrite** (10 answers), all held while its check
  was pending. The SUVs at positions 21 and 27 were right.
- **The rewrite's check** waited 60 s in position 15's process, found no disagreement in
  600 inputs, and finished at 100.7 s, when that process exited.

**Primary: caught: CAUGHT BY AN AUDIT,** for the third run of three.

**The caught answer: WORKED.** Position 15 was served the audit's answer, 70.00, the gold.

**Nothing lost: LOST NOTHING.** At the end, on disk:

| Check | On disk | From the jobs |
|---|---|---|
| the drop | the planted program once in `demotions` (`AUDIT_MISMATCH`), not serving | |
| program | `ea89949b`, the rewrite | positions 20 to 29 ran it |
| its served count | 10 | 10 jobs ran it |
| program-job count | 11 | 11 jobs ran a program (1 planted, 10 rewrite) |
| audits counted | 11, each with its all-racer count; 1 mismatch | 11 entries in the audit log |
| held entries in the audit log | 11 | 11 held answers |
| the audit's case | kept as a counterexample | position 15 |

Also kept: 19 examples, one from each race (no race disagreed); both rule checks; both
attempts. `checks_pending` ended empty, and no claim was left.

**One write at a time: ONE AT A TIME.** Two claimed writes, the first program (4.0 s to
27.1 s, job 0's process) and the rewrite (29.5 s to 34.8 s, position 15's process), not
overlapping; none taken over; no claim left. 14 refusals: 11 during the first write and
3 during the rewrite.

**Runs cleanly: WORKED.** Every process exited normally and printed an answer.

**Right answers: WORKED,** 30 of 30.

**Jobs overlapped: MET.**

**The mark: NOT TESTED.** No answer was flagged uncertain, and none was marked.

**The waiting check stands down: STOOD DOWN.**
- the planted program is in `demotions` once;
- its rule check is logged `abandoned` (`before_second_program`), `compared` 0;
- the writing process exited 0.1 s after the audit's drop, within 15 s.

**Descriptive:**
- **Each SUV job:** positions 5, 7, 11 and 12 raced; 15 was served from the audit; 21
  and 27 answered from the rewrite.
- **Calls:** 304, against 325 in V11. The writing process made 87 (V11: 93): no second
  program and no adjudication for the planted program. The run also had 3 more races
  and 3 fewer program answers than V11, from the gap.
- **Times:** held program answers a median 1,312 ms; race answers 1,483 ms. The last job
  finished at 61 s (V11: 94 s), as job 0's process no longer held a place.

**Cost:** about 12 cents by the credit counter, settled (from $599.525 to $599.640, no
change in the 17 minutes before V13 started), at the low end of the estimate of 10 to
15. About $20.36 was left.

**Expectation:**
- **Right:** STOOD DOWN, within about 0.1 s of the drop rather than 0.5, and the writing
  process exited at once; CAUGHT BY AN AUDIT on position 15; the caught answer WORKED;
  the rewrite adopted 5.4 s after the drop; the dropping process stayed up for the
  rewrite's check; LOST NOTHING; ONE AT A TIME; runs cleanly; overlap MET; 30 of 30
  right; the mark NOT TESTED.
- **Off:** more jobs raced in the gap after the drop (4, not 1), which the expectation
  did not foresee: freeing the writing process's place let jobs start sooner.

**What this shows, and what it does not:**
1. **A waiting rule check now notices a drop made in another process** and stands down
   at once, without a second drop and without the wasted check. The writing process
   exits instead of staying up for about a minute.
2. **The audit catch held in three runs of three** with jobs overlapping.
3. **Not shown:** a running check (not a waiting one) standing down mid-way; an
   uncertain answer marked on the live path.
