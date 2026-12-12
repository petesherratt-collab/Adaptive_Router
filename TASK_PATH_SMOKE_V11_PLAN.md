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

## Result (2026-12-12): CAUGHT BY AN AUDIT; the caught answer WORKED; LOST NOTHING; ONE AT A TIME; 30/30 right; the mark NOT TESTED

30 `car_valeting` jobs (stream jobs 25 to 54), 3 at a time, the fault planted, every
rule check 60 s late, no stop, 325 calls, no provider errors, 106 s in all. All 30 frozen
hashes were checked unchanged after the run.

**What happened:**
- **Jobs 0 to 14 raced,** one fewer than in V10. Job 2's process took the claim 4.5 s in
  and wrote a program. It passed its trial (2 of 2) and probes (6 of 6) and was swapped
  for the planted one (`2ce96173`), adopted 27.5 s in, 1.7 s earlier than in V10. 11
  processes found the claim and stood back. The SUVs at positions 5, 7, 11 and 12 raced.
- **So the first SUV to reach the planted program was position 15** (stream job 40, a
  Nissan Qashqai, 2 cars, interior, 15 miles), at 30.0 s, not position 21 as in V10.
  The program said 80.00, the van fee on both cars. The answer was held; the audit's
  racers agreed on 70.00, so the audit's answer was served (route `held_audit`, right),
  and the program was dropped (`AUDIT_MISMATCH`) 32.1 s in, 4.6 s after its adoption.
  The case was kept as a counterexample. The hold cost that job 1,209 ms.
- **Position 16 had loaded the planted program at 30.5 s** and answered from it at 31.9
  s, just before the drop: held, audit matching, right (a hatchback). No answer from it
  went out after the drop.
- **At the drop, position 15's process started the rewrite** and took the claim. It was
  written in 3.0 s, passed its trial on the two examples and the audit's case (3 of 3),
  and was adopted (`c737ae2b`) 37.9 s in, 5.9 s after the drop.
- **Position 17 started in the gap** (34.6 s) and raced.
- **Positions 18 to 29 answered from the rewrite** (12 answers), all held while its
  check was pending. The SUVs at positions 21 and 27 were right.
- **Job 2's check ran at 87.5 s on the planted program,** which its process still held,
  found 200 disagreements in 600 inputs, and logged a second drop (`RULE_PROBE`) at
  102.0 s, as in V10. The merge kept the rewrite; that process wrote and adopted nothing.
- **The rewrite's check** found no disagreement in 600 inputs and finished at 105.5 s.

**Primary: caught: CAUGHT BY AN AUDIT,** for the second run of two. The rewrite serves at
the end.

**The caught answer: WORKED.** The one SUV job that ran the planted program was served
the audit's answer, 70.00, which is the gold.

**Nothing lost: LOST NOTHING.** At the end, on disk:

| Check | On disk | From the jobs |
|---|---|---|
| the drop | the planted program twice in `demotions` (`AUDIT_MISMATCH`, then `RULE_PROBE`), not serving | |
| program | `c737ae2b`, the rewrite | positions 18 to 29 ran it |
| its served count | 12 | 12 jobs ran it |
| program-job count | 14 | 14 jobs ran a program (2 planted, 12 rewrite) |
| audits counted | 14, each with its all-racer count; 1 mismatch | 14 entries in the audit log |
| held entries in the audit log | 14 | 14 held answers |
| the audit's case | kept as a counterexample | position 15 |

Also kept: 16 examples, one from each race (no race disagreed); both rule checks; both
attempts. `checks_pending` ended empty, and no claim was left.

**One write at a time: ONE AT A TIME.** Two claimed writes, the first program (4.5 s to
27.5 s, job 2's process) and the rewrite (32.1 s to 37.9 s, position 15's process), not
overlapping; none taken over; no claim left; 11 refusals, all during the first write.

**Runs cleanly: WORKED.** Every process exited normally and printed an answer.

**Right answers: WORKED,** 30 of 30.

**Jobs overlapped: MET.**

**The mark: NOT TESTED.** No answer was flagged uncertain, and none was marked. Position
12 (stream job 37) raced and its racers agreed; position 15 did not race this time.

**Descriptive:**
- **Drops logged:** two, for the one program: the audit's in position 15's process
  (32.1 s), and the rule check's in job 2's process (102.0 s).
- **Each SUV job:** positions 5, 7, 11 and 12 raced; 15 was served from the audit; 21
  and 27 answered from the rewrite.
- **Held answers:** all 14 program answers. The rewrite served 12, past probation's 10,
  but its answers were still held for its pending check.
- **Times:** held program answers a median 1,321 ms; race answers 1,436 ms.
- **Calls:** 325. Job 2's process made 93; position 15's made 27.

**Cost:** about 13 cents by the credit counter (from $599.397 to $599.525), under the
estimate of 15 to 20. It rose within a minute of the run's end and did not move again in
the next half hour. About $20.47 is left.

**Expectation:**
- **Right:** CAUGHT BY AN AUDIT; the caught answer WORKED; the rewrite adopted within
  about 6 s of the drop; a second drop by the delayed check about 100 s in; LOST
  NOTHING; ONE AT A TIME; runs cleanly; overlap MET; 30 of 30 right; the adoption fell
  earlier, so a different SUV (position 15) reached the planted program first.
- **Even odds, as stated:** the mark was NOT TESTED.
- **Off:** the cost came in under the estimate.

**What this shows, and what it does not:**
1. **An audit caught the planted program in both runs,** on whichever SUV reached it
   first, each time within 5 to 15 s of adoption, with the right answer served and a
   rewrite adopted about 6 s later.
2. **The duplicate drop by a waiting check happened in both runs,** as the code predicts.
   It is wasted work, not a loss.
3. **Not shown:** an uncertain answer marked on the live path. The offline tests cover
   it; no answer here was flagged.
