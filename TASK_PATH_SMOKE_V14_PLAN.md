# Task-path smoke test V14: V13 again, with an audit's drop decided on the merged record

**Status:** FROZEN 2026-12-12, before any provider call with this run.

**Scope:** a smoke test of the product path, not a test of the claim. V13's run again,
unchanged, on the new code. 30 `wallpapering` jobs, 3 at a time.

## The question

In V13 two jobs, in two processes, answered from the planted program at once. Both were
held, both audits found it wrong, and each process logged its own drop of it, 0.9 s
apart. The second process decided on the record it had loaded, which still showed the
program. It also asked to write a rewrite, and the claim refused it. **With an audit's
drop now decided on the record as merged with the disk, is the drop logged once when two
audits catch the program at once?**

That needs two jobs on the planted program at once again, which V13 had by chance. The
planted program forgets the 90.00 cap on stripping, so it overcharges run positions 5,
9 to 12, 17 to 21, 23, 24 and 28. Five in a row (17 to 21) is what let two reach it at
once in V13. The run may not repeat that; if only one does, the new reading is NOT
TESTED and the run repeats V13's other readings.

## Code change since V13

`write_once.py`: `_audit_act` decides the drop through `_save(decide)`, on the record as
merged with the disk, as `_record_check` does since V12. A program another process
dropped already is not dropped again, and a rewrite adopted there is left alone. The
audit then returns "found", not "dropped", so that process starts no rewrite; a held
answer is still served from the audit, and the audit's case is still kept.

**Tests:** `tests/test_audit_drops.py`, 6 new; 4 fail on the previous code. Also a
test-only fix in `tests/test_check_stands_down.py`, which read the disk a moment before
the check was saved. The full suite passes (904).

## Bench and run

As V13: bench V30, `wallpapering`, jobs 25 to 54 of V33's stream (seed 20261209, length
70), 3 at a time, the fault planted, every rule check 60 s late. V13's product state was
moved out of the repo root.

```bash
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
  --output task_path_smoke_v14.jsonl --label task_path_smoke_v14 --shape wallpapering \
  --jobs 30 --first-job 25 --budget 0.40 --timeout 600 --parallel 3 --plant-fault --check-delay 60
```

## Readings fixed in advance

V13's readings 1 to 9, unchanged, and one new reading. Each job is counted for the
program it ran (`ran_sha`).

1. **Caught (the primary):** CAUGHT BY AN AUDIT, CAUGHT BY THE RULE CHECK, MISSED or NOT
   DROPPED, as in V10.
2. **The caught answer:** WORKED, FAILED or NONE, as in V13.
3. **Nothing lost:** LOST NOTHING or LOST SOMETHING, as in V10.
4. **One write at a time:** as in V6 to V13.
5. **Runs cleanly:** as before, within 600 s.
6. **Right answers:** WORKED if 30 of 30 by exact match against the gold.
7. **Jobs overlapped:** MET if at least 3 processes ran at once.
8. **The mark:** WORKED, NOT TESTED or FAILED, as in V11.
9. **The waiting check stands down:** STOOD DOWN, DID NOT STAND DOWN or NOT TESTED, as in
   V12 and V13 (the planted program in `demotions` once; its rule check `abandoned`,
   `compared` 0; the writing process out within 15 s of the audit's drop).
10. **Audit drops logged once (new):** only if the audits of two or more jobs found the
    planted program wrong (entries in the audit log on the planted program whose
    decision is a mismatch); otherwise NOT TESTED.
    - **WORKED** if both of these hold:
      - the planted program is in `demotions` once;
      - each of those jobs was served the audit's answer (`held_audit`), and it was
        right.
    - **FAILED** otherwise, with which part failed.

**Descriptive (not criteria):** as V13; and, when reading 10 is tested, whether the
processes of the caught jobs other than the dropping one asked to write (in V13 the
second did, at its drop, and was refused).

## Expectation (stated before the run, not a criterion)

- **CAUGHT BY AN AUDIT** on the first of positions 17 to 21 to reach the planted program,
  about 35 to 40 s in, as in V13. The caught answer WORKED.
- **Two at once: likely, not certain.** If so, reading 10 WORKED: one drop in
  `demotions`, both jobs served the audit's right answer, and the second process asks to
  write nothing. Reading 9 then STOOD DOWN.
- **The rewrite adopted** within about 6 s of the drop, its trial including the first
  audit's case.
- **LOST NOTHING; ONE AT A TIME; runs cleanly; overlap MET; 30 of 30 right; the mark
  most likely NOT TESTED.**
- **Risks:** the timing differs, so only one fault job reaches the planted program, or
  three do. The second audit's case may be kept after the rewrite started, so the
  rewrite's trial would not include it (as in V13); that is not a criterion.

## Cost and stop rules

- **Estimate:** about 10 to 15 cents, as V13 (about 10).
- **Credit before the run:** about $20.26, shared with other projects.
- **Stop rules:** a job whose process fails or exceeds 600 s, or spend over $0.40. Jobs
  already running are let finish.
- **Time:** about 2 minutes.

## Result (2026-12-12): the new reading NOT TESTED, only one audit caught the program; STOOD DOWN; CAUGHT BY AN AUDIT; the caught answer WORKED; LOST NOTHING; ONE AT A TIME; 30/30 right

30 `wallpapering` jobs (stream jobs 25 to 54), 3 at a time, the fault planted, every
rule check 60 s late, no stop, 297 calls, no provider errors, 109 s in all. All 32 frozen
hashes were checked unchanged after the run.

**What happened:**
- **Jobs 0 to 15 raced.** Job 0's process took the claim 3.8 s in and wrote a program in
  3.5 s. It passed its trial (2 of 2) and probes (6 of 6) and was swapped for the planted
  one (`90a942ce`), adopted 30.6 s in, 5.4 s earlier than in V13. 12 processes found the
  claim and stood back. The fault jobs at positions 5 and 9 to 12 raced, all right.
- **Position 16 reached the planted program first,** at 31.2 s. It is not a fault job:
  no walls stripped, so the program's answer (270.00) was right; it was held, its audit
  agreed at once, and it was served.
- **Position 17, a fault job,** reached it at 32.6 s. The program said 330.00 for 5 walls
  stripped; the answer was held; the audit's racers agreed on 270.00, so the audit's
  answer was served (`held_audit`, right) and the program was dropped (`AUDIT_MISMATCH`)
  34.0 s in, 3.4 s after its adoption. The case was kept as a counterexample. **No other
  job reached the planted program:** position 18 started 0.3 s after the drop. So only
  one audit caught it, and the case this run was for did not arise.
- **Job 0's process, waiting on the planted program's rule check, stood down 0.09 s
  after the drop** (logged `abandoned` before its second program, nothing compared) and
  exited 0.1 s after it.
- **At the drop, position 17's process started the rewrite** and took the claim. It took
  5.6 s to write (V13: 3.0 s), passed its trial on the two examples and the audit's case
  (3 of 3), and was adopted 42.2 s in, 8.2 s after the drop. It is the same code as the
  program the planted one replaced (`3cc2c74b`).
- **Positions 18 to 21, all fault jobs, started in the gap** (34.3 s to 41.0 s) and
  raced, all right. Positions 18 and 19 asked to write after their race and were
  refused: the rewrite held the claim.
- **Positions 22 to 29 answered from the rewrite** (8 answers), all held while its check
  was pending. The fault jobs at 23, 24 and 28 were right.
- **The rewrite's check** waited 60 s in position 17's process, found no disagreement in
  600 inputs, and finished at 108.5 s, when that process exited.

**Primary: caught: CAUGHT BY AN AUDIT,** for the fifth run of five.

**The caught answer: WORKED.** Position 17 was served the audit's answer, 270.00, the
gold.

**Nothing lost: LOST NOTHING.** At the end, on disk:

| Check | On disk | From the jobs |
|---|---|---|
| the drop | the planted program once in `demotions` (`AUDIT_MISMATCH`), not serving | |
| program | `3cc2c74b`, the rewrite | positions 22 to 29 ran it |
| its served count | 8 | 8 jobs ran it |
| program-job count | 10 | 10 jobs ran a program (2 planted, 8 rewrite) |
| audits counted | 10, each with its all-racer count; 1 mismatch | 10 entries in the audit log |
| held entries in the audit log | 10 | 10 held answers |
| the audit's case | kept as a counterexample | position 17 |

Also kept: 19 examples from 20 races (the race at position 2 had one racer dissent, so
no example, as designed; not flagged uncertain); both rule checks; both attempts.
`checks_pending` ended empty, and no claim was left.

**One write at a time: ONE AT A TIME.** Two claimed writes, the first program (3.8 s to
30.6 s, job 0's process) and the rewrite (34.0 s to 42.2 s, position 17's process), not
overlapping; none taken over; no claim left. 14 refusals: 12 during the first write and
2 during the rewrite.

**Runs cleanly: WORKED.** Every process exited normally and printed an answer.

**Right answers: WORKED,** 30 of 30.

**Jobs overlapped: MET.**

**The mark: NOT TESTED.** No answer was flagged uncertain, and none was marked.

**The waiting check stands down: STOOD DOWN.**
- the planted program is in `demotions` once;
- its rule check is logged `abandoned` (`before_second_program`), `compared` 0;
- the writing process exited 0.1 s after the audit's drop, within 15 s.

**Audit drops logged once: NOT TESTED.** One audit found the planted program wrong; the
reading needs two. Of the two jobs that answered from it, the first was not a fault job.

**Descriptive:**
- **Each fault job:** positions 5, 9 to 12 and 18 to 21 raced; 17 was served from the
  audit; 23, 24 and 28 answered from the rewrite. All 13 right.
- **The race on this task:** 20 races, all right; none flagged uncertain; one with one
  racer dissenting (position 2).
- **The program's write time:** 3.5 s to write, 26.8 s from claim to adoption (V13: 31.2
  s), most of it the probes; the rewrite 5.6 s to write, 8.2 s to adoption.
- **Calls:** 297 (V13: 289). The writing process made 87 (V13: 82).
- **Times:** held program answers a median 1,066 ms; race answers 1,228 ms. The last job
  finished at 61 s; position 17's process stayed up to 109 s for the rewrite's check.

**Cost:** about 10 cents by the credit counter, settled (from $599.741 to $599.844, no
change in the 29 minutes after), at the low end of the estimate of 10 to 15. About
$20.16 is left.

**Expectation:**
- **Right:** CAUGHT BY AN AUDIT on the first of positions 17 to 21 to reach the planted
  program (17), at 34.0 s; the caught answer WORKED; STOOD DOWN; LOST NOTHING; ONE AT A
  TIME; runs cleanly; overlap MET; 30 of 30 right; the mark NOT TESTED.
- **Off:** two at once did not happen, so reading 10 is NOT TESTED: the planted program
  was adopted earlier, a job before the run of fault jobs, and was dropped before a
  second fault job reached it. The rewrite took 8.2 s to adopt, not about 6.

**What this shows, and what it does not:**
1. **The run behaved as V13 apart from the timing,** and the drop was logged once
   because only one audit caught the program.
2. **The fix itself is not yet seen live.** Two audits catching one program at once
   depends on when the program is adopted against the stream, which the run does not
   control. The offline tests in `tests/test_audit_drops.py` cover it.
3. **Not shown:** a running check (not a waiting one) standing down mid-way; an
   uncertain answer marked on the live path.
