# Task-path smoke test V20: all 70 car-valeting jobs, 6 at a time, nothing planted, to measure probation under overlap

**Status:** FROZEN 2026-12-13, before any provider call with this run.

**Scope:** a smoke test of the product path, not a test of the claim. All 70 jobs of
bench V30's `car_valeting` stream, 6 at a time, with the shipped settings and nothing
planted: the product path as callers sending jobs together would meet it. Its aim is
handoff open item 5.

## The question

A newly adopted program serves its first `probation_jobs` (10) answers held: each waits
for its audit, a whole-task race, before it is served. Each process judges probation by
the served count it loads from the record. With jobs overlapping, a process may load a
count that others' answers have not yet raised, so a few more than 10 answers are held.
V7, 3 at a time, held 12. Each held answer cost about 350 ms (rule probes V33 to V35).
**With 6 at a time, how many answers does probation hold, and does it still end?**

**A bound, from the mechanism.** A process can be held past the 10th answer only if it
loaded a count below 10 that the answers of processes then running had not yet raised.
At most 5 other processes run beside it. So probation should hold at most 15 answers.
Answers held only because the program's rule check is still pending are a different hold
and could add to that early on: in V7 the check finished 7 s after adoption, within the
first 3 program answers.

## Code change since V19

None.

## Bench and run

Bench V30, `car_valeting`, jobs 0 to 69 of V33's stream (seed 20261209, length 70), 6 at
a time, nothing planted, no check delay. V19's product state was moved out of the repo
root.

```bash
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
  --output task_path_smoke_v20.jsonl --label task_path_smoke_v20 --shape car_valeting \
  --jobs 70 --first-job 0 --budget 0.50 --timeout 600 --parallel 6
```

## Readings fixed in advance

Each job is counted for the program it ran (`ran_sha`). A **held** answer is a program
answer whose row has `held_ms`.

1. **Probation ends with 6 at once (the primary),** as V7's reading 3:
   - **ENDED** if at least 10 program answers were held and a later program answer was
     served without being held;
   - **NOT ENDED** if more than 10 program answers were served and every one was held;
   - **NOT TESTED** if 10 or fewer program answers were served.
2. **Holds within the bound:** among the answers of the first program adopted,
   - **WITHIN** if at most 15 were held, not counting answers held while its rule check
     was pending (`check_pending`) that came after the 10th held answer;
   - **OVER** otherwise;
   - **NOT TESTED** if probation did not end.
3. **Nothing lost:** LOST NOTHING or LOST SOMETHING, as in V10.
4. **One write at a time:** as in V6 to V19.
5. **Runs cleanly:** as before, within 600 s.
6. **Right answers:** WORKED if 70 of 70 by exact match against the gold.
7. **Jobs overlapped:** MET if at least 6 processes ran at once.
8. **The mark:** WORKED, NOT TESTED or FAILED, as in V11.

**Descriptive (not criteria):** the held answers against the 10 one at a time would give,
and for each held answer past the 10th, the served count on disk when its job started;
answers held while the rule check was pending; when the check finished; audits after
probation (the 25% sample); answer times, held, unheld and raced, and the cost of the
extra holds (extra holds times the held-minus-unheld median); jobs raced and answered
from the program; refusals; split races (the third racer); calls and cost.

## Expectation (stated before the run, not a criterion)

- **Probation ENDED.**
- **Holds: 12 to 15, WITHIN.** About twice V7's 2 extra, at twice the overlap.
- **About 30 to 40 jobs race:** the program should be adopted 25 to 30 s in, as in V7
  (26.7 s) and V19 (23.9 s), and at 6 at a time a job starts about every 0.8 s.
- **About 30 to 40 answer from the program;** after probation about a quarter of the
  unheld answers are audited.
- **The rule check** finishes within about 10 s of adoption, so only the first few
  program answers are also held for it.
- **LOST NOTHING; ONE AT A TIME; runs cleanly; 70 of 70 likely; overlap MET; the mark
  most likely NOT TESTED** (V17 and V18: no race split by itself in 85 races).
- **Times:** held program answers about 1.1 to 1.4 s; unheld about 0.8 to 1.0 s; races
  about 1.5 s. Each extra hold costs about 0.3 to 0.4 s.
- **Risks:** the written program fails its trial or probes, so a second is written and
  adopted later; a rule check finds a disagreement and the program is dropped (not seen
  on this task since V7 without a planted fault); 6 processes at once slow the
  providers' answers.

## Cost and stop rules

- **Estimate:** about 20 to 25 cents, about 450 to 550 calls (V19: 589 calls for 70
  jobs, about 20 cents).
- **Credit before the run:** about $19.50, shared with other projects.
- **Stop rules:** a job whose process fails or exceeds 600 s, or spend over $0.50. Jobs
  already running are let finish.
- **Time:** about 1 to 2 minutes.

## Result (2026-12-13): probation ENDED with 6 at once; 15 held, WITHIN the bound, 5 more than one at a time; LOST NOTHING; ONE AT A TIME; 70/70 right

70 `car_valeting` jobs (stream jobs 0 to 69), 6 at a time, nothing planted, no stop, 542
calls, no provider errors, 61 s in all. All 34 frozen hashes were checked unchanged
after the run.

**What happened:**
- **Jobs 0 to 32 raced.** Job 5's process took the claim 4.7 s in and wrote program
  `9ab7be52` in 2.3 s. It passed its trial (2 of 2) and probes (6 of 6) and was adopted
  28.2 s in, 23.5 s after the claim. 26 processes found the claim and stood back.
- **Jobs 33 to 69 answered from the program** (37 answers), starting 28.6 s in.
  - **The rule check** compared 600 inputs with no disagreement and finished 37.1 s in,
    8.9 s after the adoption. Jobs 33 to 42 were held for it as well as for probation.
  - **Jobs 33 to 47 were held** (15 answers). Jobs 43 to 47 loaded served counts of 6,
    6, 7, 8 and 9 when they started: the answers of the jobs running beside them had not
    yet reached the disk. One at a time they would have been unheld.
  - **Jobs 48 to 69 were served unheld** (22 answers), the first loading a count of 10.
    9 of them were audited by the 25% sample.
- Every audit agreed with the program (24 audits). Nothing was dropped. No race split.

**Primary: probation ends with 6 at once: ENDED.** 15 answers held, then 22 served
unheld.

**Holds within the bound: WITHIN.** 15 held, the bound exactly: 10 for probation and 5
more, one for each other process that can run beside a job. None was held only for the
rule check.

**Nothing lost: LOST NOTHING.** At the end, on disk:

| Check | On disk | From the jobs |
|---|---|---|
| program | `9ab7be52`, the one adopted; no demotions | jobs 33 to 69 answered from it |
| its served count | 37 | 37 jobs answered from it |
| program-job count | 37 | 37 program answers |
| audits counted | 24, each with its all-racer count | 24 entries in the audit log |
| held entries in the audit log | 15 | 15 held answers |

Also kept: 33 examples, one from each raced job (no disagreement); the one adoption and
its rule check. `checks_pending` ended empty, and no claim was left.

**One write at a time: ONE AT A TIME.** One writing attempt, 4.7 s to 28.2 s; none
overlapping, none taken over, no claim left, 26 refusals.

**Runs cleanly: WORKED.** **Right answers: WORKED,** 70 of 70. **Jobs overlapped: MET**
(6 at once). **The mark: NOT TESTED** (no answer flagged).

**Descriptive:**
- **Held answers: 15, against 10 one at a time;** V7, 3 at a time, held 12. So the
  extra holds grew with the overlap: 2 at 3 at once, 5 at 6 at once. Both times that is
  the bound, one extra hold for each other process running at once, as when every job
  after the adoption answers from the program.
- **The cost of the extra holds:** held answers took a median 1,251 ms (998 to 1,619),
  unheld ones 770 ms (678 to 1,043), so each extra hold cost about 0.48 s, about 2.4 s
  over the run.
- **Audits after probation:** 9 of 22 unheld answers (about a quarter expected).
- **Race answers** a median 1,426 ms. A process ran a median 4.3 s.
- **Jobs raced: 33; answered from the program: 37.**
- **Calls:** 542: 315 whole-task, 224 step answers (the program's readings), 2 program
  calls (the write and the rule check's second program), 1 probe proposal.

**Cost:** about 20 cents by the credit counter, settled (from $600.505 to $600.708; the
last 1.2 cents showed 5 minutes after the run, then no change for 25 minutes), within
the estimate of 20 to 25. About $19.29 is left.
