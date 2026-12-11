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

## Result (2026-12-11): CAUGHT; LOST NOTHING; ONE AT A TIME; 30/30 right

30 `car_valeting` jobs, 3 at a time, the fault planted, no stop, 327 calls, no provider
errors, 66 s in all. All 29 frozen hashes were checked unchanged after the run.

**What happened:**
- **Jobs 0 to 14 raced.** Job 1's process took the claim 4.3 s in and wrote a program. It
  passed its trial (2 of 2) and probes (6 of 6) and was swapped for the planted one
  (`2ce96173`), adopted 30.1 s in. 12 processes found the claim and stood back.
- **The planted program's rule check started at once** and took 25.2 s.
  - The second model took 20.7 s to write its program, about twice as long as in rule
    probes V30 to V32.
  - The two disagreed on 200 of 600 inputs (one kind of disagreement). One adjudication
    sided with the second program, and the check failed the planted one.
- **The planted program was dropped 55.3 s in,** by the rule check, in job 1's process.
- **Jobs 15 to 25 answered from the planted program** (11 answers).
  - All were held: on probation, and for the pending check.
  - Every audit agreed and every answer was right, since none of these jobs is an SUV.
  - The last went out at 54.8 s, before the drop. None went out after it.
- **At the drop, two things started in job 1's process:**
  - **the rule check's second program (`2ec57d98`)** was tried: trial 2 of 2, and the
    one known rule case. It was adopted 57.1 s in, 1.8 s after the drop;
  - **the rewrite** took the claim at the drop, was written by 61.8 s and passed its
    trial. It was recorded `NOT_NEEDED` at 63.5 s, since the second program was
    serving. Rewrites run no probes, as shipped (`rewrite_probes` 0).
- **Job 26 started in the 1.8 s gap,** with no program on disk, and raced. By the time it
  had its example, the second program was on disk, so it asked for no claim.
- **Jobs 27 to 29 answered from the second program,** each held while its own rule check
  was pending. That check found no disagreement on 600 inputs and finished 65.9 s in.

**Primary: caught: CAUGHT.** The planted program was dropped by its rule check (55.3 s)
and the rule check's second program serves at the end.

**Nothing lost: LOST NOTHING.** At the end, on disk:

| Check | On disk | From the jobs |
|---|---|---|
| the drop | the planted program once in `demotions` (`RULE_PROBE`), not serving | |
| program | `2ec57d98`, the second program | jobs 27 to 29 ran it |
| its served count | 3 | 3 jobs ran it |
| program-job count | 14 | 14 jobs ran a program (11 planted, 3 second) |
| audits counted | 14, each with its all-racer count | 14 entries in the audit log |
| held entries in the audit log | 14 | 14 held answers |

Also kept: 16 examples, one from each raced job; the one known rule case; both rule
checks; all three attempts. `checks_pending` ended empty, and no claim was left.

**One write at a time: ONE AT A TIME.** Two claimed writes, the first program (4.3 s to
30.1 s) and the rewrite (55.3 s to 63.5 s), not overlapping; none taken over; no claim
left; 12 refusals, all during the first write. The second program takes no claim (it
was written by the rule check), as planned.

**Runs cleanly: WORKED.** Every process exited normally and printed an answer.

**Right answers: WORKED,** 30 of 30.

**Jobs overlapped: MET.**

**Descriptive:**
- **Jobs by program:** 16 raced (0 to 14 and 26), 11 from the planted program, 3 from the
  second.
- **Held answers:** all 14 program answers, each for a pending check. Probation did not end
  for either program in this run.
- **Times:** held program answers a median 1,297 ms (V7: 1,351); race answers 1,771 ms.
- **Calls:** 327. Job 1's process made 115: the program, the planted program's rule check
  with 5 adjudication calls, the second program's trial, the rewrite, and the second
  program's rule check.

**Cost:** the credit counter had not moved by the run's end. It rose from $598.979 to
$599.111 within 3 minutes, and did not move again in the next half hour. So about 13
cents, under the estimate of 15 to 25. About $20.89 is left.

**Expectation:**
- **Right:** CAUGHT by the rule check, LOST NOTHING, ONE AT A TIME, runs cleanly, 30 of 30,
  overlap MET; the second program adopted at the drop within a few seconds; the rewrite
  claimed and `NOT_NEEDED`; the second program held while its check was pending.
- **Off:**
  - the check took 25 s, not 10 to 15, because the second model wrote slowly;
  - so 11 answers came from the planted program, not 5 to 9, and 3 from the second
    program, not 10 to 14;
  - 1 job raced in the gap, as allowed, and no process was refused during the rewrite;
  - the cost, about 13 cents, came in under the estimate.

**What this shows, and what it does not:**
1. **A drop made in one process holds for all of them.** No process undid it, and the
   next jobs answered from the replacement or raced.
2. **The replacement was adopted once, and the rewrite was written once,** under the
   claim, and then not used. When the second program is adopted first, the rewrite
   costs one program-writing call and a trial each time a program is dropped.
3. **The answers given while the check ran were right only because no SUV came along.**
   They were held for their audit, but an audit is a whole-task race. It would have
   caught an SUV answer only if the racers priced SUVs right. The check hold does not
   wait for the check itself.
4. **Not shown:** a fault that the audits can see; a drop by an audit; probation ending
   for a second program under overlap.
