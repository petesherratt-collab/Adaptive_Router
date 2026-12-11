# Task-path smoke test V7: both phases with jobs overlapping, one write then probation

**Status:** FROZEN 2026-12-11, before any provider call with this run.

**Scope:** a smoke test of the product path, not a test of the claim. No code change since
V6. V6's shape and jobs, now 30 of them, 3 at a time. Nothing is planted.

## The question

V5 and V6 each ran 15 jobs 3 at a time, and each showed half of the picture:
- **V5:** jobs answered from a program while overlapping, and nothing was lost. But 3
  processes each wrote a program.
- **V6:** with a claim on writing, one process wrote the program and 11 stood back. But
  all 15 jobs started before the adoption, so none answered from it.
- **Probation was never seen to end with jobs overlapping.** A process judges probation by
  the served count it loads, so near the 10th answer a few more may be held than one at
  a time would hold (handoff open item 5).

**Over 30 jobs 3 at a time: one write, then answers from the program through probation
and past it, with nothing lost?**

## Code

None changed since V6 (`10ba578`, recorded in `59aa2bb`). The frozen files are V6's, with
this plan.

## Bench and run

As V6: bench V30, `car_valeting`, now jobs 0 to 29 of V33's stream, 3 at a time. V6's
product state was moved out of the repo root, so the path starts fresh.

```bash
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
  --output task_path_smoke_v7.jsonl --label task_path_smoke_v7 --jobs 30 --budget 0.35 --timeout 600 \
  --parallel 3
```

## Readings fixed in advance

1. **Nothing lost (the primary),** as in V5 and V6.
   - **LOST NOTHING** if all of these hold at the end, on disk:
     - a program is there, unless every adopted program was dropped, and any drop is in
       `demotions`;
     - its served count equals the jobs that answered from it, by the program each
       process held when it answered (no served count on disk counts as 0, as in the
       code);
     - the program-job count equals the jobs answered from any program;
     - the audit count equals the entries in the audit log, each with its all-racer
       count;
     - the held entries in the audit log equal the jobs whose answer was held.
   - **LOST SOMETHING** otherwise, with what was lost.
2. **One write at a time,** as in V6.
   - **ONE AT A TIME** if all of these hold:
     - no two program-writing attempts overlap, each from its claim to its recording;
     - no claim was taken over;
     - no claim is left on disk at the end;
     - and at least one process was refused a claim because another was writing.
   - **NOT MET** if any of the first three fails. **NOT TESTED** if they hold but none
     was refused.
3. **Probation ends with jobs overlapping.**
   - **ENDED** if at least 10 program answers were held and a later program answer was
     served without being held.
   - **NOT ENDED** if more than 10 program answers were served and every one was held.
   - **NOT TESTED** if 10 or fewer program answers were served.
4. **Runs cleanly.** WORKED if every job's process exits normally within 600 s and prints
   an answer. FAILED otherwise.
5. **Right answers,** against the bench's gold. WORKED if 30 of 30. Otherwise FAILED, with
   each wrong answer's cause.
6. **Jobs overlapped.** MET if at least 3 processes ran at the same moment at some point.

**Descriptive (not criteria):**
- **Held answers,** against the 10 probation holds one job at a time would give. Those
  held only because a check was pending are counted apart.
- **Audits after probation:** how many answers the 25% sample audited.
- **Times:** held and unheld program answers, beside V3's (one at a time: unheld a median
  791 ms) and V5's (held a median 1,258 ms). Race answers beside V6's 1,850 ms.
- **Jobs raced and jobs answered from a program,** refusals, calls and cost.

## Expectation (stated before the run, not a criterion)

- **LOST NOTHING; ONE AT A TIME; ENDED;** runs cleanly; 30 of 30 right; overlap MET.
- **About 13 to 16 jobs race,** as in V6: every job that starts before the adoption,
  about 30 to 35 s in, races.
- **About 14 to 17 jobs answer from the program.**
  - The first 10 to 12 are held. More than 10 is possible, since processes running
    together may each load a served count below 10.
  - One or two of the first may also be held for the rule check, pending for about 9 s
    after the adoption.
  - The rest are served unheld, about a quarter of them audited.
- **Times:** held program answers about 1.2 to 1.5 s; unheld about 0.8 to 1.0 s.

## Cost and stop rules

- **Estimate:** about 12 to 18 cents. V6's 7 to 10 cents for the write and 15 races, plus
  about 15 program answers at about a third of a cent each.
- **Credit before the run:** about $21.10, shared with other projects. It is read once
  V6's charges have settled, so V6's are not counted here.
- **Stop rules:** a job whose process fails or exceeds 600 s, or spend over $0.35. Jobs
  already running are let finish.
- **Time:** about 1.5 to 2 minutes.

## Result (2026-12-11): LOST NOTHING; ONE AT A TIME; probation ENDED; 30/30 right

30 `car_valeting` jobs, 3 at a time, no stop, 292 calls, no provider errors, 62 s in all.
All 28 frozen hashes were checked unchanged after the run.

**What happened:**
- **Jobs 0 to 2 started together and raced.** Job 2's process saved first, with 1 example.
  Job 1's saw 2, took the claim, and wrote program `e340e1f1`.
  - It passed its trial (2 of 2) and probes (6 of 6), and was adopted 26.7 s in, 22.8 s
    after its claim.
  - Its rule check compared 600 inputs with no disagreement, and finished 33.8 s in.
- **The processes of jobs 0, 3, 4, 5, 6, 7 and 8 found the claim and stood back** (7
  refusals, 4.1 s to 26.4 s). Jobs 9 and 10 raced and found the program on disk by the
  time they had their examples.
- **Jobs 11 to 29 answered from the program,** starting 29.3 s in.
  - **Jobs 11 to 22 were held** (12 answers). Jobs 11 to 13 were also held because the
    rule check was still pending.
  - **Jobs 23 to 29 were served unheld** (7 answers). Jobs 24 and 29 were audited by the
    25% sample.
- Every audit agreed with the program. Nothing was dropped.

**Primary: nothing lost: LOST NOTHING.** At the end, on disk:

| Check | On disk | From the jobs |
|---|---|---|
| program | `e340e1f1`, the one adopted; no demotions | jobs 11 to 29 answered from it |
| its served count | 19 | 19 jobs answered from it |
| program-job count | 19 | 19 program answers |
| audits counted | 14, each with its all-racer count | 14 entries in the audit log |
| held entries in the audit log | 12 | 12 held answers |

Also kept: 11 examples, one from each raced job; the one adoption and its rule check.
`checks_pending` ended empty.

**One write at a time: ONE AT A TIME.** One writing attempt, from 3.9 s to 26.7 s; none
overlapping, none taken over, no claim left, 7 refusals.

**Probation ends with jobs overlapping: ENDED.** 12 answers held, then 7 served unheld.

**Runs cleanly: WORKED.** Every process exited normally and printed an answer.

**Right answers: WORKED,** 30 of 30.

**Jobs overlapped: MET.** 3 at once through most of the run.

**Descriptive:**
- **Held answers: 12, against 10 one at a time.** Each process judges probation by the
  served count it loads. Jobs 20 and 21 each loaded 8, and job 22 loaded 9, before the
  others' saves reached the disk. So each counted itself 9th or 10th and was held. One at
  a time, jobs 21 and 22 would have been unheld. Handoff open item 5 predicted this.
- **Audits after probation:** 2 of 7 unheld answers (about a quarter, as expected).
- **Times:**
  - held program answers a median 1,351 ms (V5: 1,258);
  - unheld program answers a median 1,018 ms (736 to 1,105). That is slower than V3's
    791 ms one at a time, but 7 answers are too few to say why.
  - race answers a median 1,977 ms (V6: 1,850).
- **Jobs raced: 11; answered from the program: 19.** The write took 22.8 s (V6: 29.3), so
  fewer jobs started before the adoption.
- **Calls:** 292. The writer's process made 78, each raced job 5, each held or audited
  program job 10 (one left a call behind), and each other program job 5.

**Cost:** the credit counter rose from $598.872 to $598.952 by the run's end, and to
$598.979 a minute later. It did not move again in the next half hour. So about 11 cents,
just under the estimate of 12 to 18. About $21.02 is left.

**Expectation:**
- **Right:** LOST NOTHING, ONE AT A TIME, ENDED, runs cleanly, 30 of 30, overlap MET;
  10 to 12 held; about a quarter of unheld answers audited; held times.
- **Cost** just under the estimate.
- **Slightly off:** 11 jobs raced and 19 answered from the program, against 13 to 16 and
  14 to 17, because the write was quicker than in V6. Unheld answers took a median
  1,018 ms, just above the 0.8 to 1.0 s expected.

**What this shows, and what it does not:**
1. **The product path now works end to end with jobs overlapping:** one program written
   while other jobs race, then probation, then unheld answers with a sampled audit,
   with every count kept.
2. **Overlap makes probation slightly longer:** 12 held instead of 10. That is safe, and
   small with 3 at once. It would grow with more at once.
3. **Not shown:** a wrong program caught while jobs overlap; more than 3 at once; other
   shapes.
