# Task-path smoke test V19: the planted fault on all 70 wallpapering jobs, 6 at a time, for two audits at once

**Status:** FROZEN 2026-12-13, before any provider call with this run.

**Scope:** a smoke test of the product path, not a test of the claim. V14's run on all 70
jobs of bench V30's `wallpapering` stream, 6 at a time instead of 3. Its aim is the
case V14 was for and did not get: two audits catching the same wrong program at once.

## The question

Since 2026-12-12 an audit's drop is decided on the record as merged with the disk
(handoff open item 2). A program another process dropped already is not dropped again,
and that audit's process starts no rewrite; its held answer is still served from the
audit. V13 had two audits catch the planted program at once, before this fix, and each
logged a drop. V14 to V16, after it, each had only one. **When two audits catch the
planted program at once, is the drop logged once, and is each caught job served the
audit's right answer?**

**Why 6 at a time.** The case needs a second fault job to load the planted program before
the first one's audit drops it, about 1.5 to 2 s after that job starts. At 3 at a time,
jobs started about every 2 s; at 6, about every 1 s, so the next job or two start inside
that window.

**Where the fault bites,** worked out from the bench before the run: the planted program
forgets the 90.00 cap on stripping, so it overcharges stream jobs (here also run
positions) 30, 34 to 37, 42 to 46, 48, 49, 53, 58, 59, 62 and 64 to 66. In V13 and V14
the planted program was adopted 30.6 to 36 s in. At 6 at a time that should be about
position 30 to 40, near the runs of fault jobs at 34 to 37 and 42 to 46.

## Code change since V18

None.

## Bench and run

Bench V30, `wallpapering`, jobs 0 to 69 of V33's stream (seed 20261209, length 70), 6 at
a time, the fault planted, every rule check 60 s late. V18's product state was moved out
of the repo root.

```bash
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
  --output task_path_smoke_v19.jsonl --label task_path_smoke_v19 --shape wallpapering \
  --jobs 70 --first-job 0 --budget 0.50 --timeout 600 --parallel 6 --plant-fault --check-delay 60
```

## Readings fixed in advance

V16's readings 1 to 10, with reading 10 now the primary, and reading 7 needing 6 at
once. A fault job is one where the planted program's answer, given the job's gold
reading, differs from the gold. Each job is counted for the program it ran (`ran_sha`).

1. **Audit drops logged once (the primary), as V14's reading 10:** only if the audits of
   two or more jobs found the planted program wrong (entries in the audit log on the
   planted program whose decision is a mismatch); otherwise NOT TESTED.
   - **WORKED** if both of these hold:
     - the planted program is in `demotions` once;
     - each of those jobs was served the audit's answer (`held_audit`), and it was
       right.
   - **FAILED** otherwise, with which part failed.
2. **Caught:** CAUGHT BY AN AUDIT, CAUGHT BY THE RULE CHECK, MISSED or NOT DROPPED, as in
   V10.
3. **The caught answer:** WORKED, FAILED or NONE, as in V13.
4. **Nothing lost:** LOST NOTHING or LOST SOMETHING, as in V10.
5. **One write at a time:** as in V6 to V16.
6. **Runs cleanly:** as before, within 600 s.
7. **Jobs overlapped:** MET if at least 6 processes ran at once.
8. **Right answers:** WORKED if 70 of 70 by exact match against the gold.
9. **The mark:** WORKED, NOT TESTED or FAILED, as in V11.
10. **The waiting check stands down:** STOOD DOWN, DID NOT STAND DOWN or NOT TESTED, as in
    V12 to V16.

**Descriptive (not criteria):** as V16; and, when reading 1 is tested, how many jobs were
on the planted program when it was dropped, the times of their audits, and whether the
processes of the caught jobs other than the dropping one asked to write (they should
not: their audit returns "found").

## Expectation (stated before the run, not a criterion)

- **Audit drops logged once: WORKED, likely, not certain.** If the planted program is
  adopted between positions 30 and 34, or 37 and 42, the first fault job to reach it is
  at the start of a run of fault jobs, and the next one should start before the drop.
  Then the drop is in `demotions` once, each caught job is served the audit's right
  answer, and no second process asks to write.
- **NOT TESTED if** the program is adopted before position 30 (about 29 s in) or in the
  middle of a run, so a fault job reaches it alone: position 30 is a fault job with no
  other until 34.
- **CAUGHT BY AN AUDIT; the caught answer WORKED; STOOD DOWN; LOST NOTHING; ONE AT A
  TIME; runs cleanly; overlap MET; 70 of 70 likely; the mark most likely NOT TESTED.**
- **Risks:**
  - With 6 processes at once, up to 30 racer calls run at once; slower answers would move
    the adoption later. Not seen at 3.
  - More jobs may be held at once near the end of probation (open item 5). Not a
    criterion.
  - A racer may make the planted program's mistake, so an audit passes it. Not seen on
    this task.

## Cost and stop rules

- **Estimate:** about 20 to 30 cents, about 450 to 550 calls (V14: 297 calls for 30
  jobs, about 10 cents).
- **Credit before the run:** about $19.70, shared with other projects.
- **Stop rules:** a job whose process fails or exceeds 600 s, or spend over $0.50. Jobs
  already running are let finish.
- **Time:** about 2 to 3 minutes, the last rule check 60 s late.
