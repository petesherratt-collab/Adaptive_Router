# Task-path smoke test V9: a wrong program the audits can see, with jobs overlapping

**Status:** FROZEN 2026-12-11, before any provider call with this run.

**Scope:** a smoke test of the product path with a fault planted, not a test of the
claim. V8's shape, plant and settings, with the jobs taken from later in the stream. 30
jobs, 3 at a time.

## The question

In V8 the planted program charges the van access fee to SUVs too, but jobs 0 to 29 of
the stream have no SUV. So no audit could see the fault, and only the rule check
dropped the program, 25 s after adoption. Meanwhile 11 answers came from it, right only
because no SUV came along.

**The stream's SUVs are jobs 30, 32, 36, 37, 40, 46, 52 and later.** Starting at job 25,
the planted program should meet an SUV soon after its adoption, while its answers are
held on probation. Its audit, a whole-task race, should then disagree.

**With jobs overlapping, does an audit catch the planted program?** If it does, is the
held answer served from the audit, the program dropped for every process, and one
replacement adopted, with nothing lost?

**Expected across processes, from reading the code before the run.** A drop is decided
on the record in the dropping process's memory. Each process that still holds the
planted program and sees it fail may therefore log its own drop of it:
- an audit in each process with an SUV job;
- the rule check, in the writing process.

The end state is still right: the merge of V5 keeps a program over none, and a drop over
the program dropped. So more than one drop entry is recorded here, not counted as a loss.

## Code change since V8

**Only the smoke driver.** The product path is unchanged.
- **`--first-job N`** starts at job N of the stream. Rows keep their place in the stream
  as `stream_index`, and the header records `first_job`. The default, 0, is as before.
- Refused if the jobs would run past `--stream-length`.

**Tests:** `tests/test_task_path_smoke_v1.py`, 3 new:
- documents from a later job are that part of the stream, with its gold;
- rows keep their place;
- jobs past the stream are refused.

The full suite passes (878).

## Bench and run

Bench V30, `car_valeting`, jobs 25 to 54 of V33's stream, 3 at a time, with the fault
planted. Their SUVs are at run positions 5, 7, 11, 12, 15, 21 and 27. V8's product state
was moved out of the repo root.

```bash
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
  --output task_path_smoke_v9.jsonl --label task_path_smoke_v9 --jobs 30 --first-job 25 \
  --budget 0.40 --timeout 600 --parallel 3 --plant-fault
```

## Readings fixed in advance

Each job is counted for the program it ran (`ran_sha`).

1. **Caught (the primary).**
   - **CAUGHT BY AN AUDIT** if an audit dropped the planted program (`AUDIT_MISMATCH`)
     and it is not the program on disk at the end.
   - **CAUGHT BY THE RULE CHECK** if only the rule check dropped it (`RULE_PROBE`) and it
     is not on disk at the end. No SUV reached it in time.
   - **MISSED** if it is on disk at the end.
   - **NOT DROPPED** otherwise, with how it was replaced.
2. **Nothing lost,** as in V8, except that the drop may be logged more than once.
   - **LOST NOTHING** if all of these hold at the end, on disk:
     - the drop is kept: the planted program is in `demotions` and does not serve;
     - a program is there, unless every adopted program was dropped;
     - its served count equals the jobs that ran it (none on disk counts as 0);
     - the program-job count equals the jobs that ran any program;
     - the audit count equals the entries in the audit log, each with its all-racer
       count;
     - the held entries in the audit log equal the jobs whose answer was held.
   - **LOST SOMETHING** otherwise, with what was lost.
3. **One write at a time,** as in V6 to V8, over every claimed writing attempt.
4. **Runs cleanly.** WORKED if every job's process exits normally within 600 s and prints
   an answer. FAILED otherwise.
5. **Right answers,** against the bench's gold. WORKED if 30 of 30. Otherwise FAILED, with
   each wrong answer's cause. A wrong answer would come from the planted program on an
   SUV job served without its audit, or from the race.
6. **Jobs overlapped.** MET if at least 3 processes ran at the same moment at some point.

**Descriptive (not criteria):**
- **Drops logged:** how many, by what, in which process.
- **Each SUV job:** raced, held and served from the audit, or answered from a program.
- **The replacement:** the rewrite started at a drop (claimed), or the rule check's
  second program. Which was adopted, and which was `NOT_NEEDED`.
- **Claims and refusals; counterexamples; rule checks.**
- Times, calls and cost.

## Expectation (stated before the run, not a criterion)

- **CAUGHT BY AN AUDIT.** LOST NOTHING; ONE AT A TIME; runs cleanly; 30 of 30 right;
  overlap MET.
- **About 11 jobs race** before the planted program's adoption, about 25 to 30 s in, the
  SUVs at positions 5 and 7 among them. The racers price SUVs right: every arm was right
  on all 280 jobs in V33.
- **The first SUV to reach the planted program** (position 11, 12 or 15) is held for its
  audit. The audit disagrees, the audit's answer is served, and the program is dropped,
  within a few seconds of that job. That is before the rule check would finish, 10 to 25
  s after the adoption.
- **The dropping process starts the rewrite and takes the claim.** Rewrites run no probes,
  so it should be adopted within about 10 s. The audit's case is among its trial cases.
- **The writing process's rule check may still finish later and log its own drop.** It
  may then try its second program. That would be recorded `NOT_NEEDED` if the rewrite
  serves by then.
- **Other processes holding the planted program on an SUV job** may each log a drop too.
- **The remaining jobs** answer from the replacement, held on probation, or race in a gap.

## Cost and stop rules

- **Estimate:** about 15 to 25 cents, as V8: a write, a rewrite, rule checks, and more
  audits.
- **Credit before the run:** about $20.89, shared with other projects.
- **Stop rules:** a job whose process fails or exceeds 600 s, or spend over $0.40. Jobs
  already running are let finish.
- **Time:** about 2 minutes.
