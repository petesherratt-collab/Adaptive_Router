# Task-path smoke test V5: do jobs running at the same time lose anything?

**Status:** FROZEN 2026-12-11, before any provider call with this run.

**Scope:** a smoke test of the product path after a fix, not a test of the claim. V2's
shape and jobs, run 3 at a time. Nothing is planted.

## The question

`main.py --task-json` runs each job in its own process.
- Each process loads the task record when its job starts, and saves the whole record as
  it goes.
- **A process that started earlier could overwrite what another saved meanwhile.**
- The smoke tests so far ran one job at a time, so this was never seen.

**Checked offline first, on V4's code.** Two routers sharing one store stood in for two
processes. All five tests failed:
- a process that started before an adoption undid it when it saved;
- a dropped program came back;
- served and audit counts from one process were lost;
- examples from one process were lost;
- two saves at the same moment crashed (both used the same temporary file).

**Six real processes at once** on a fake provider, all answering from one program, left a
served count of 5 where 9 was right.

**With saves now merged, do jobs run 3 at a time keep everything?**

## Code change since V4

**`write_once.py`:** a save now takes a lock between processes, reads the record on
disk, merges in only what this process changed since it last loaded or saved it, writes
it through a temporary file of its own, and keeps the result as its new base.

The merge (`merge_record`) is three-way:
- **A program** (a dict with a `sha256`) changed into another, or into none, by one side
  is taken from that side. So a drop or an adoption is never undone. If both changed it,
  a program is kept over none, and otherwise this process's.
- **Numbers changed by both** add both changes (counts).
- **Lists only grow,** so each side's new items are kept, the other's first, and an item
  both added is kept once. Lists of strings (`checks_pending`) take each side's
  additions and removals.
- **Anything else changed by both** is this process's.
- **Objects this process still holds stay in the record,** such as the program and an
  audit's log entry. A later change to them is saved too.

With no store, as in the research runner, nothing is saved, so earlier runs are
unaffected.

**Not changed:** a process that sees enough examples and no program writes one. Another
process may be writing one at the same time, since a write in progress is known only to
its own process. Several programs may then be adopted one after another, and the last
saved is kept. This wastes calls but loses nothing.

**The smoke driver** gains `--parallel N`: up to N jobs' processes at once, started in
order, as callers sending jobs at the same time would. Rows are written as jobs finish.
- The child also keeps which program its process held when it answered.

**Tests:**
- `tests/test_parallel_records.py` (new, 18 tests):
  - the five two-router tests above;
  - an object changed after a save;
  - six real `main.py --task-json` processes at once on a fake provider;
  - 11 on the merge rules.
- **The process tests fail on V4's code** (7 of 7), and pass now.
- `tests/test_task_path_smoke_v1.py`: 3 new, on `--parallel`.
- The full suite passes (862).

## Bench and run

As V2: bench V30, `car_valeting`, jobs 0 to 14 of V33's stream, now 3 at a time. V4's
product state was moved out of the repo root, so the path starts fresh.

```bash
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
  --output task_path_smoke_v5.jsonl --label task_path_smoke_v5 --jobs 15 --budget 0.25 --timeout 600 \
  --parallel 3
```

## Readings fixed in advance

1. **Nothing lost (the primary).**
   - **LOST NOTHING** if all of these hold at the end, on disk:
     - **a program is there,** unless every adopted program was dropped. It is one that
       a process adopted, and any drop is in `demotions`.
     - **its served count** equals the number of jobs that answered from it, by the
       program each process held when it answered;
     - **the program-job count** equals the number of jobs answered from any program;
     - **every audit is counted once:** the audit count equals the entries in the audit
       log, and each entry has its all-racer count;
     - **the held entries in the audit log** equal the jobs whose answer was held.
   - **LOST SOMETHING** otherwise, with what was lost.
2. **Runs cleanly.** WORKED if every job's process exits normally within 600 s and prints
   an answer. FAILED otherwise.
3. **Right answers,** against the bench's gold. WORKED if 15 of 15. Otherwise FAILED, with
   each wrong answer's cause.
4. **Jobs overlapped.** MET if at least 3 processes ran at the same moment at some point.
   Otherwise the run did not test what it meant to.

**Descriptive (not criteria):**
- **Programs written and adopted,** and which was kept.
- **Examples on disk** against the jobs that raced.
- **Held answers.** A process judges probation by the count it loads, so near the 10th
  answer a few more may be held than one at a time would hold.
- **Rule checks:** run, finished, dropped.
- Answer and process times beside V2's, calls and cost.

## Expectation (stated before the run, not a criterion)

- **LOST NOTHING;** runs cleanly; 15 of 15 right; overlap MET.
- **Jobs 0 to 2 race together.** Their saves merge, so the second or third to save sees 2
  examples and writes a program.
- **More races start while that write runs** (about 35 s). Those processes may write
  programs of their own.
- **So 1 to 4 programs adopted,** each checked, with the last saved kept.
- **About 8 to 11 jobs answered from a program,** most or all held on probation. Probation
  may not end in 15 jobs. That is not read here; V2 and V3 covered it one job at a time.

## Cost and stop rules

- **Estimate:** about 10 to 15 cents. That is V2's 7 cents, plus the extra programs
  written while jobs overlap, each about 2 to 3 cents.
- **Credit before the run:** about $21.33, shared with other projects.
- **Stop rules:** a job whose process fails or exceeds 600 s, or spend over $0.25. Jobs
  already running are let finish.
- **Time:** about 2 to 3 minutes.

## Result (2026-12-11): LOST NOTHING; every other reading WORKED; 15/15 right; 3 programs adopted at once

15 `car_valeting` jobs, 3 at a time, no stop, 349 calls, no provider errors. All 26 frozen
hashes were checked unchanged after the run.

**What happened:**
- **Jobs 0, 1 and 2 started together and raced.** Job 3 started 4 s later, when job 1's
  process ended, and raced too.
- **Three processes each wrote and adopted a program** within 3.2 s of each other: those
  of jobs 0, 2 and 3.
  - Each passed its trial (2 of 2) and its probes (6 of 6).
  - Each ran its own rule check: 600 inputs compared, no disagreement.
  - The last one saved, `4f350a1f`, is the one on disk.
- **Jobs 4 to 14 started from 35 s on** and answered from `4f350a1f`. Nothing was dropped.
- **Jobs 4 and 5 were also held for a check still pending.**
- **At most 3 processes ran at once.** The whole run took 55 s.

**Primary: nothing lost: LOST NOTHING.** At the end, on disk:

| Check | On disk | From the jobs |
|---|---|---|
| program | `4f350a1f`, one of the three adopted; no demotions | jobs 4 to 14 answered from it |
| its served count | 11 | 11 jobs answered from it |
| program-job count | 11 | 11 program answers |
| audits counted | 11, each with its all-racer count | 11 entries in the audit log |
| held entries in the audit log | 11 | 11 held answers |

- **Also kept:** 4 examples, one from each raced job, and all 3 adoptions and 3 rule
  checks.
- `checks_pending` ended empty. Job 4 had loaded two checks pending; each process's
  removal was merged.

**Runs cleanly: WORKED.** Every process exited normally and printed an answer. No two saves
failed.

**Right answers: WORKED,** 15 of 15.

**Jobs overlapped: MET.** Jobs 0 to 2 ran at the same time.

**Descriptive:**
- **Programs:** 3 written and adopted where 1 was needed. Each process that saw 2 examples
  and no program wrote one, since a write in progress is known only to its own process.
  This wasted about 2 extra adoptions' calls (6 program-writing calls in all, against 2
  one at a time) and lost nothing.
- **Held answers:** all 11 program answers were held on probation. Probation did not end
  in 15 jobs, as expected.
- **Times:**
  - program answers a median 1,258 ms (V2's held answers: 1,294 ms);
  - race answers 1.7 to 2.6 s;
  - program jobs' processes a median 4.0 s;
  - the three adopting processes 35 to 37 s.

**Cost:** the credit counter rose from $598.668 to $598.800, about 13 cents, against an
estimate of 10 to 15. At the run's end it showed only 6 cents; it caught up over the next
half hour. About $21.20 is left.

**Expectation:** right throughout.
- LOST NOTHING, runs cleanly, 15 of 15, overlap MET.
- 3 programs adopted, within the expected 1 to 4.
- 11 program answers (expected 8 to 11), all held.
- The cost was within the estimate.

**What this shows, and what it does not:**
1. **Jobs running at the same time now keep everything they save:** the adoption, counts,
   audits, examples and pending checks. Without the merge the same 15 jobs could have
   lost served counts and adoptions, as the offline tests show.
2. **Overlapping jobs can write the same program more than once,** a few cents each
   time. A shared claim on writing would stop that.
3. **Not shown:**
   - a drop while jobs overlap (nothing was wrong; the offline tests cover it);
   - probation ending under overlap;
   - more than 3 at once;
   - other shapes.
