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
