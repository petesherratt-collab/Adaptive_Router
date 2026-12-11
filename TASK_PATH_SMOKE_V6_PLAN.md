# Task-path smoke test V6: does a claim on writing stop jobs at the same time writing several programs?

**Status:** FROZEN 2026-12-11, before any provider call with this run.

**Scope:** a smoke test of the product path after a fix, not a test of the claim. V5's
shape and jobs, run 3 at a time again. Nothing is planted.

## The question

In V5, jobs run 3 at a time lost nothing, but **3 processes each wrote and adopted a
program within 3.2 s.** One was needed.
- A write in progress was known only to its own process (`_busy`).
- So every process that saw enough examples and no program wrote one.
- Each write cost about 73 calls: the program, its probes, and its rule check with a
  second program.

**Checked offline first, on V5's code.** Routers sharing one store stood in for processes.
- While one process was writing, a second that reached a write wrote too (2 writes).
- A claim left by a process that had died was not seen, and could not be.
- When two processes each adopted a program, the second to save replaced the first.
- **Six real `main.py --task-json` processes** started together on a fresh store, with a
  fake provider whose program writing takes 2 s: **5 of the 6 wrote a program.**

**With a claim on writing kept in the task record, does only one process write at a
time?**

## Code change since V5

**`write_once.py`:**
- **A claim on writing** (`write_claim`) in the task record: who holds it, when it was
  taken, and when it expires.
  - A process takes it before it writes, under the lock between processes that saves
    already use, on the record as merged with the disk.
  - A process that finds another's live claim does not write. It records that in
    `write_claim_skips`.
  - The claim is cleared when the write ends, whatever its outcome. A process clears
    only its own claim, so not one another process has taken over.
  - **It expires after `write_claim_seconds`** (shipped: 120 s, about 5 times a write's
    24 s in V5), in case its process dies. Another process may then take it over; the
    claim it took over is kept on its attempt.
  - The claim on disk is never merged: it changes only under the lock, so the disk's is
    the current one.
- **An adoption is decided on the record as merged with the disk.** If another process
  adopted a program meanwhile, it is kept, and this attempt is recorded `NOT_NEEDED`. In
  V5 the last saved replaced the others.
- **Each attempt keeps its claim.**
- **With no store, as in the research runner,** nothing is claimed and nothing changes.
  An adoption is decided on the record in memory, as before.

**Not changed:**
- A program written early (`write_early`, off) is judged without a claim.
- A second program tried at a drop is written by the process whose rule check wrote it.
  Neither takes a claim. The adoption rule above still keeps the first adopted.

**`config_fast_path.json`:** `"write_claim_seconds": 120`.

**The smoke driver:**
- The child keeps each claim its process asked for (claimed, refused, or none needed),
  and its process's holder name.
- The final record summary keeps the claims, the refusals, and the attempts' times.

**Tests:**
- `tests/test_write_claims.py` (new, 8 tests):
  - a process does not write while another holds the claim;
  - an adoption by another process is kept, with the claim off;
  - a claim left by a process that died expires and is taken over;
  - a release does not clear a claim another process took over;
  - no claim is taken once a program is on disk;
  - with no store, or no claim time, nothing is recorded;
  - six real `main.py --task-json` processes at once write one program;
  - the driver's child records each claim.
- **On V5's code,** 6 of the 8 fail (2 of them because the claim does not exist). They
  pass now.
- Two older tests stubbed out the save of routers that keep no store. The stubs were
  removed: the save now takes a choice to make, and with no store it makes it in memory.
- **One V5 driver test was flaky:** it required jobs 0, 1 and 2 to start in that order,
  but threads started together can start in any order. It now checks that those three
  start first.
- The full suite passes (872).

## Bench and run

As V5: bench V30, `car_valeting`, jobs 0 to 14 of V33's stream, 3 at a time. V5's product
state was moved out of the repo root, so the path starts fresh.

```bash
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
  --output task_path_smoke_v6.jsonl --label task_path_smoke_v6 --jobs 15 --budget 0.25 --timeout 600 \
  --parallel 3
```

## Readings fixed in advance

1. **One write at a time (the primary).** From the final record:
   - **ONE AT A TIME** if all of these hold:
     - no two program-writing attempts overlap, each from its claim to its recording;
     - no claim was taken over;
     - no claim is left on disk at the end;
     - and at least one process was refused a claim because another was writing.
   - **NOT MET** if any of the first three fails, with which.
   - **NOT TESTED** if the first three hold but no process was refused: no job reached a
     write while another was writing.
2. **Nothing lost,** as in V5.
   - **LOST NOTHING** if all of these hold at the end, on disk:
     - a program is there, unless every adopted program was dropped;
     - its served count equals the jobs that answered from it;
     - the program-job count equals the jobs answered from any program;
     - the audit count equals the entries in the audit log, each with its all-racer
       count;
     - the held entries in the audit log equal the jobs whose answer was held.
   - **LOST SOMETHING** otherwise, with what was lost.
3. **Runs cleanly.** WORKED if every job's process exits normally within 600 s and prints
   an answer. FAILED otherwise.
4. **Right answers,** against the bench's gold. WORKED if 15 of 15. Otherwise FAILED, with
   each wrong answer's cause.
5. **Jobs overlapped.** MET if at least 3 processes ran at the same moment at some point.
   Otherwise the run did not test what it meant to.

**Descriptive (not criteria):**
- Programs written and adopted.
- Refusals, by job and time.
- Jobs raced and jobs answered from a program, beside V5's 4 and 11.
- Process times, calls and cost, beside V5's 349 calls and about 13 cents.

## Expectation (stated before the run, not a criterion)

- **ONE AT A TIME;** LOST NOTHING; runs cleanly; 15 of 15 right; overlap MET.
- **One program written and adopted,** unless its trial or probes fail. A second would
  then follow the first, not run beside it.
- **Most jobs race.** In V5 a race job's process took about 4 s, and a writing process
  about 35 s. Now only one process writes, so the others free their place after about
  4 s. Two places then take about 2 new jobs every 4 s, and the write takes about 24 s.
  - So most or all of the 15 jobs may start before the program is adopted: about 10 to
    14 jobs raced, most of them refused a claim, and 0 to 5 answered from the program.
  - The path after adoption is then barely exercised here. V5 covered it with jobs
    overlapping, and V2 and V3 one at a time.
- **Fewer calls than V5:** about 150 to 200.

## Cost and stop rules

- **Estimate:** about 6 to 10 cents. One write with its rule check, about 3 cents, and
  about 14 races at about a quarter of a cent each.
- **Credit before the run:** about $21.20, shared with other projects.
- **Stop rules:** a job whose process fails or exceeds 600 s, or spend over $0.25. Jobs
  already running are let finish.
- **Time:** about 1 to 2 minutes.

## Result (2026-12-11): ONE AT A TIME; every other reading WORKED; 15/15 right; 1 program written, 11 processes stood back

15 `car_valeting` jobs, 3 at a time, no stop, 148 calls, no provider errors. All 28 frozen
hashes were checked unchanged after the run.

**What happened:**
- **Jobs 0, 1 and 2 started together and raced.** Job 0's process saved first, with 1
  example. Job 1's process saw 2 examples, took the claim 5.1 s in, and wrote a program.
- **Job 2's process reached a write within a millisecond, found the claim, and stood back.** So did
  the processes of jobs 3 to 12, each after its race: 11 refusals in all, from 5.1 s to
  31.7 s.
- **Each refused process ended about 4.6 s after it started** (median; 3.4 to 9.8 s), so
  new jobs started every few seconds while the one program was written.
- **The program `5243a407` was adopted 34.4 s in.** The claim was cleared as its attempt
  was recorded.
  - It passed its trial (2 of 2) and its probes (6 of 6). The probes took 23 s of the
    29.3 s from claim to adoption.
  - Its rule check: 600 inputs compared, no disagreement, finished 43.0 s in.
- **Jobs 13 and 14 started at 30.7 s and 31.9 s,** before the adoption, so they raced. By
  the time each had its example, the program was on disk, so neither asked for a claim.
- **No job answered from the program:** all 15 had started before it was adopted.
- **At most 3 processes ran at once.** The whole run took 43 s, the last 9 s being the
  writer's rule check.

**Primary: one write at a time: ONE AT A TIME.**

| Check | Result |
|---|---|
| writing attempts overlapping | none: 1 attempt, claimed at 5.1 s, recorded at 34.4 s |
| claims taken over | none |
| claim left on disk at the end | none (cleared) |
| processes refused because another was writing | 11 (jobs 2 to 12) |

**Nothing lost: LOST NOTHING.** At the end, on disk: the program adopted, no demotions; 15
examples, one from each raced job; no program answers, and a program-job count of 0; no
audits, and an empty audit log; `checks_pending` empty.
- The scoring script first read this as LOST SOMETHING. It compared the program's served
  count with 0 jobs, but a program that has served nothing has no served count on disk
  yet. The code counts a missing one as 0 (`program.get("served", 0)`). The script was
  corrected to do the same before this write-up. Nothing in the run changed.
- With no program answers, this reading checks only the examples and the adoption here.
  V5 checked the rest with 11 program answers.

**Runs cleanly: WORKED.** Every process exited normally and printed an answer.

**Right answers: WORKED,** 15 of 15, all from the race.

**Jobs overlapped: MET.** Jobs 0 to 2 ran at the same time, and 3 at once often after.

**Descriptive:**
- **Programs:** 1 written and adopted. 2 program-writing calls in all: the program, and
  its rule check's second program. V5 made 6.
- **Calls:** 148, against V5's 349. The writer's process made 78; each other process 5.
- **Times:**
  - race answers a median 1,850 ms (1,095 to 3,688), against V5's 2,313;
  - non-writing processes a median 4.6 s;
  - the writer's process 43.0 s.

**Cost:** the credit counter rose from $598.803 to $598.849 by the run's end, and to
$598.872 a minute later. It did not move again in the next half hour (V7 started at
$598.872). So about 7 cents, against an estimate of 6 to 10.

**Expectation:**
- **Right:** ONE AT A TIME, LOST NOTHING, runs cleanly, 15 of 15, overlap MET, and one
  program written.
- **Slightly beyond the range:** 15 jobs raced and 0 answered from the program, against
  10 to 14 and 0 to 5. The write took 29 s, not about 24, so all 15 jobs had started
  before the adoption.
- **Fewer calls than the 150 to 200 expected:** 148.
- **Cost** within the estimate.

**What this shows, and what it does not:**
1. **Jobs running at the same time now write a program once.** The 11 processes that
   would have written in V5's way stood back, and the claim was cleared when the write
   ended.
2. **While the program is written, callers get race answers,** each process ending in
   about 4.6 s instead of staying 35 s to write.
3. **Not shown:**
   - answering from the program while jobs overlap, in this run (V5 showed it);
   - a claim expiring and taken over (the offline tests cover it);
   - a write rejected, then the next one claimed;
   - more than 3 at once, or other shapes.
