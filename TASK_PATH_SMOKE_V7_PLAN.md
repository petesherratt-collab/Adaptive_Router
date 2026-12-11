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
