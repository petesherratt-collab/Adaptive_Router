# Task-path smoke test V8: a wrong program caught while jobs overlap

**Status:** FROZEN 2026-12-11, before any provider call with this run.

**Scope:** a smoke test of the product path with a fault planted, not a test of the
claim. V7's shape and 30 jobs, 3 at a time.

## The question

V5 to V7 ran jobs 3 at a time with nothing wrong, so no check ever dropped a program
while other processes were using it. The offline tests cover drops between processes
(V5). Live, the drop must reach the other processes through the saved record:
- **the drop must not be undone** by a process that loaded the program before it;
- **the replacement must be adopted once,** and its rewrite written once;
- **and nothing else lost.**

**The plant:** the first program adopted is swapped for the bench's `PLANTED` program for
`car_valeting`, as research runs did with `--plant-faults`.
- It charges the van access fee to SUVs too.
- **The first 30 jobs of the stream have no SUV** (18 hatchbacks, 12 vans). So its
  answers to them are right, and no audit can see the fault.
- **Only the rule check can catch it,** because it compares the program with a second
  one on 600 generated inputs, SUVs among them. In rule probes V30 to V32 such a check
  failed this program in about 12 s, with one adjudication.

**With jobs overlapping, is the planted program caught and replaced, with nothing lost?**

## Code change since V7

**Only the smoke driver** (`run_task_path_smoke_v1.py`). The product path is unchanged.
- **`--plant-fault`** (test only): the driver writes `{"plant_faults": {description:
  PLANTED code}}` to a file in its work folder and passes its path to each child in
  `SMOKE_PLANT_SETTINGS`. The child adds it to the settings `main` loads. Without the
  flag, nothing is passed and nothing changes. The header records the plant.
- **The child keeps which program its job ran** (`ran_sha`), from the one program run in
  the foreground. The program its process holds after answering, kept since V5, can
  differ if a save merged in a drop or an adoption meanwhile.
- The final record summary keeps each attempt's `planted` and `replaces`.

**Tests:**
- `tests/test_smoke_plant.py` (new, 1 test): the driver's child, offline, swaps the first
  adopted program for the planted one, and a later job names the planted program as the
  one it ran.
- `tests/test_task_path_smoke_v1.py`: 2 new. `--plant-fault` reaches every child and the
  header; by default nothing is planted.
- The full suite passes (875).

## Bench and run

As V7: bench V30, `car_valeting`, jobs 0 to 29 of V33's stream, 3 at a time, with the
fault planted. V7's product state was moved out of the repo root.

```bash
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
  --output task_path_smoke_v8.jsonl --label task_path_smoke_v8 --jobs 30 --budget 0.40 --timeout 600 \
  --parallel 3 --plant-fault
```

## Readings fixed in advance

Each job is counted for the program it ran (`ran_sha`).

1. **Caught (the primary).**
   - **CAUGHT** if the planted program was dropped, and is not the program on disk at the
     end.
   - **MISSED** if the planted program is still on disk at the end.
   - **NOT DROPPED** otherwise (it was replaced some other way), with how.
2. **Nothing lost.**
   - **LOST NOTHING** if all of these hold at the end, on disk:
     - **the drop is kept:** the planted program appears once in `demotions` and does
       not serve;
     - a program is there, unless every adopted program was dropped;
     - its served count equals the jobs that ran it (none on disk counts as 0);
     - the program-job count equals the jobs that ran any program;
     - the audit count equals the entries in the audit log, each with its all-racer
       count;
     - the held entries in the audit log equal the jobs whose answer was held.
   - **LOST SOMETHING** otherwise, with what was lost.
3. **One write at a time,** as in V6 and V7, over every claimed writing attempt.
   ONE AT A TIME, NOT MET or NOT TESTED as there defined.
4. **Runs cleanly.** WORKED if every job's process exits normally within 600 s and prints
   an answer. FAILED otherwise.
5. **Right answers,** against the bench's gold. WORKED if 30 of 30. Otherwise FAILED, with
   each wrong answer's cause. The planted program is right on these 30 jobs, so a wrong
   answer here would come from something else.
6. **Jobs overlapped.** MET if at least 3 processes ran at the same moment at some point.

**Descriptive (not criteria):**
- **When:** the planted program's adoption, its drop, and the replacement's adoption.
- **Jobs by program:** raced, from the planted program (before and after its drop), from
  the replacement; held and why.
- **The replacement:** the rule check's second program, or the rewrite. The rewrite's
  outcome, and any process refused while it was written.
- **Rule checks:** each one's disagreements, adjudications and outcome.
- Times, calls and cost.

## Expectation (stated before the run, not a criterion)

- **CAUGHT by the rule check,** about 10 to 15 s after the planted program's adoption.
- **LOST NOTHING; ONE AT A TIME;** runs cleanly; 30 of 30 right; overlap MET.
- **About 11 jobs race** before the adoption, about 25 to 30 s in, as in V7.
- **About 5 to 9 jobs answer from the planted program,** all held: on probation, and for
  the pending check. Some may come from processes that loaded it before its drop.
- **At the drop, the rule check's second program is tried and adopted** within a few
  seconds. The rewrite started at the drop takes the claim, and is recorded
  `NOT_NEEDED` once the second program serves.
  - 0 to 2 jobs may race in the gap. Their processes would find the rewrite's claim.
- **About 10 to 14 jobs answer from the second program.** It is not held on probation
  (`hold_second_programs` off), but it is held while its own rule check is pending,
  about 10 to 15 s. Its first 10 answers are audited.

## Cost and stop rules

- **Estimate:** about 15 to 25 cents. V7's 11 cents, plus the adjudications, the
  rewrite with its probes, the second program's rule check, and more audits.
- **Credit before the run:** about $21.02, shared with other projects.
- **Stop rules:** a job whose process fails or exceeds 600 s, or spend over $0.40. Jobs
  already running are let finish.
- **Time:** about 2 minutes.
