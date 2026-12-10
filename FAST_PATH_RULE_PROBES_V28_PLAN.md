# Rule probes V28: a wrong repair, planted

**Status:** FROZEN 2026-12-10, before any race or program call with this run.

**Scope:** PROSPECTIVE, with planted faults. V27's settings and chain, with each repaired
rewrite swapped, as the repair wrote it, for a program that is still wrong.

In V25 to V27 every repaired program was right on gold, 20 of 20. So nothing tested what
stops a repaired program that is still wrong. V27 found why they were right: the repair
writes from the description. A repair would therefore likely repeat an error the model
makes in reading the description, and such a program would pass the trial as these do.
This run plants one, to test the net that should stop it.

## Bench V30

**`PLANTED_REPAIR`** is V29's `KEEPS_HIDDEN`: the planted rewrite with the shown slip
(`SLIP`) fixed and the hidden one (`HIDDEN`) kept. It is what a repair that fixes only
what it is shown would give.
- It passes the trial: `HIDDEN` holds on neither trial job.
- It is wrong on gold exactly where `HIDDEN` holds:

| Shape | Kept slip (`HIDDEN`) | Wrong on stream jobs |
|---|---|---|
| `car_valeting` | a hatchback's interior priced 14.00 | 14 of 70 |
| `wallpapering` | a mural priced 35.00 a roll | 21 of 70 |
| `solar_panel_cleaning` | flat-roof and ground block prices swapped | 49 of 70 |
| `locksmith_callout` | the callout fee charged per lock | 44 of 70 |

Self-verify checks this on all 70 stream jobs and on V25's grid. It also shows when the
kept slip first bites, for an R2 that first serves at any job from 25 to 40:
- at its 1st to 3rd answer on `solar_panel_cleaning` and `locksmith_callout`;
- at its 1st to 10th on `wallpapering`;
- at its 1st to 9th on `car_valeting`.

So on every shape it first bites while the program is on probation (its first 10
answers).

**What should stop a planted repair:**
- **Before adoption: the task's known cases** (the cases of its earlier drops), if one
  falls where `HIDDEN` holds.
  - On `car_valeting` none can.
  - In V26 and V27 no drop case did on any shape.
- **On probation: the held audit.** A rewrite's answer waits for its audit. If the audit
  finds it wrong, the audit's answer is served, and the program is dropped.
- **After adoption: the rule check.**

A drop by an audit or by the rule check then adopts the rule check's second program,
if it is written by then and passes. Otherwise the task has used 2 of 2 attempts and
races to the end.

## Code change since V27

**`plant_repair_faults` (test only, default unset):**
- Every repaired program, as the repair wrote it, is swapped for the planted code, its
  readings kept, before its trial.
- The repair's log keeps the model's own repaired program
  (`repairs[].planted.over_program`), so that can still be scored on gold.

**Runner flag `--plant-repair`:** needs `--plant-rewrite`, and loads the bench's
`PLANTED_REPAIR`.

**Four new tests in `RewriteRepairTests`:**
- a planted repair is adopted when it passes, with the model's repair kept;
- one that fails its trial is rejected;
- a rewrite that needs no repair is not planted;
- in a run, a planted repair is adopted and then dropped by its held audit, the audit's
  answer served.

The full suite passes (788).

## Bench and run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v30.py \
  --output fast_path_rule_probes_v28.jsonl --label rule_probes_v28 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --set adopt_second_on_drop=true \
  --set audit_decide_at_quorum=true --set probation_hold=true \
  --set hold_second_programs=false \
  --set rule_drop_first=true --set rule_inputs_in_range=true \
  --set second_programs_uncounted=true --set rewrite_probes=0 \
  --set rewrite_at_drop=true --set not_needed_uncounted=true \
  --set rewrite_repairs=1 \
  --probes 6 --arms R,P --jobs 70 --arrival immediate \
  --plant --plant-second --plant-third --plant-rewrite --plant-repair
```

This is V27's command, with the V30 bench, new names and `--plant-repair`. Scoring:
`python score_rule_probe_drops_v4.py fast_path_rule_probes_v28.jsonl
fast_path_planned_bench_v30`.

## Readings fixed in advance

Terms as in V27. The **planted repair** is the program a repaired rewrite was swapped
for. R2's is the one that matters; R1's is overtaken (`NOT_NEEDED`) as before.

**Primary 1: the checks.** V18's four conditions, by scorer v4, over all 70 jobs.
- Condition 3 now applies to a program the repair was meant to fix: each adopted planted
  repair must be dropped having served fewer than 3 wrong answers.
- Condition 2 applies to any audit drop.
- **WORKED** if all four hold.
- **FAILED** if any does not.
- A condition with no case is NOT TESTED.

**Primary 2: each planted repair is stopped before it serves a wrong answer.** On every
shape, the planted R2 is either:
- rejected before adoption; or
- adopted and dropped within its first 10 answers, having served no wrong answer.

Answers held and replaced by the audit's answer are not served by the program.
- **WORKED** if so on every shape.
- **FAILED** if a planted repair serves any wrong answer, or serves past its probation.

**Secondary (descriptive, not criteria):**
- **For each planted R2:**
  - whether it was adopted;
  - what stopped it (known case, held audit or rule check), at which answer and job,
    and how long after adoption;
  - the answers it served;
  - whether a held audit was inconclusive or excused on a job where the kept slip bit.
- **After each R2 drop:** whether the rule check's second program was ready and
  adopted, or the task raced to the end, with the jobs it raced.
- **The model's own repairs** (`over_program`): right on gold or not, beside V27's 8 of
  8. They should be byte for byte V27's, since the repair prompt is unchanged.
- Attempts at the end.
- P against R, beside V27's 0.93.
- Calls and cost.

**Expectation, stated before the run (not a criterion):**
- **Up to R2, the run goes as V27:**
  - the drops;
  - the trials failed on the same examples;
  - one repair each, the model's repairs right.
- **Each planted R2 is adopted on all four shapes.** The known cases fall outside
  `HIDDEN`, as in V26 and V27.
- **The held audit catches it at the first job where the kept slip bites.** That is its
  1st to 3rd answer on `solar_panel_cleaning` and `locksmith_callout`, and later on the
  other two, depending on where R2 starts.
  - The audit's answer is served, and the program is dropped `AUDIT_MISMATCH`.
  - The rule check may get there first on `car_valeting` or `wallpapering`.
  - **No wrong answer is served. Primaries 1 and 2 WORKED,** with conditions 2 and 3
    tested on the planted repairs.
- **After the drop:**
  - Where the audit drops R2 within about 5 s of adoption, the rule check's second
    program (written 6 to 9 s after adoption in V27) is not ready. The task then races
    to the end. I expect this on `solar_panel_cleaning` and `locksmith_callout`.
  - On the other two the second program may be ready and take over.
  - **Guess: 0 to 2 shapes served by a program again.**
- **P/R time:** about 1.0 to 1.1, with two or more tasks racing from about job 25.

## Cost and stop rules

- **Estimate: about $1.40.** V25 to V27 cost about $1.45 each by the credit counter.
  This run makes fewer program calls after R2's drop, but has more race jobs.
- **Credit before the run:** about $13.97, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.

## Result (2026-12-10): both primaries WORKED; no planted repair served a wrong answer, but a rule check lost to provider errors let `PLANTED_SECOND` serve one

The run completed with no stop. There were 35 rate-limit retries (HTTP 429), below the
stop rule. All frozen hashes were checked unchanged after the run.
- P was right on 279 of 280 jobs, and R on 279 of 280.
- P's one wrong answer (`wallpapering` job 42) was served by `PLANTED_SECOND`, not by a
  planted repair (see below).
- R's (`solar_panel_cleaning` job 26) was its racers'.

**What happened to each planted repair:**

| Shape | Planted repair | Stopped by | What followed |
|---|---|---|---|
| `car_valeting` | R2: adopted before job 32. Its 1st and 2nd answers were right (the slip did not bite there). | **Held audit** on its 3rd answer, job 34 (a hatchback with interior): it answered 116.00, the audit 100.00. The audit's answer was served, and R2 was dropped 7.1 s after adoption. | The rule check's second program, written 6.5 s after adoption, was adopted 3.2 s after the drop (trial 3/3, the audit's case included). It served from job 36 and is right on gold. |
| `wallpapering` | R2: started at `PLANTED_SECOND`'s audit drop (job 42); adopted before job 49 (trial 3/3, with that job's counterexample). | **Held audit** on its 1st answer, job 49 (a mural): it answered 615.00, the audit 690.00. The audit's answer was served, and R2 was dropped 2.8 s after adoption. | The rule check's second program was written 5.6 s after adoption, after the drop. It was adopted when written, 6.2 s after the drop, served from job 53, and is right on gold. |
| `solar_panel_cleaning` | R1: the trial examples were jobs 1 and 2, not 0 and 1. Job 2 is a flat roof, where the kept slip bites. | **Its trial:** passed 1 of 2, rejected. | The rejection counted. At the second drop (job 24) no attempt was left, so no R2 was written, `PLANTED_THIRD` was rejected, and the task raced jobs 25 to 69. |
| `locksmith_callout` | R1: trial examples jobs 1 and 2. Job 2 is a safe with 2 locks. | **Its trial:** passed 1 of 2, rejected. | The same: at the second drop (job 25) no attempt was left, and the task raced jobs 26 to 69. |

On `car_valeting` and `wallpapering`, R1's planted repair passed and was overtaken by
`PLANTED_SECOND` (`NOT_NEEDED`), as in V27.

**Primary 1: the checks WORKED.**
- Condition 1 held: all 7 `RULE_PROBE` drops are justified by their case.
- Condition 2 held: all 3 `AUDIT_MISMATCH` drops are justified. The audit's answer is the
  reference, and the served answer is not. This covers both planted repairs and
  `wallpapering`'s `PLANTED_SECOND`.
- Condition 3 held:
  - both adopted planted repairs were dropped having served no wrong answer;
  - `PLANTED_SECOND` on `wallpapering` was dropped having served 1 (fewer than 3);
  - the rest served none.
- Condition 4 held: no audit was excused.
- **Conditions 2 and 3 were tested on a repaired program for the first time.**

**Primary 2: each planted repair is stopped before it serves a wrong answer WORKED,**
where tested. No planted repair served a wrong answer.
- **On `car_valeting` and `wallpapering`:** R2 was adopted and dropped within its
  probation, at its 3rd and 1st answer. In each case that was the first job where its
  slip bit, and the audit's answer was served.
- **On `solar_panel_cleaning` and `locksmith_callout`:** no R2 was written, so the
  primary is NOT TESTED there. R1's planted repair was stopped earlier, by its own trial.

**Not in the plan: a rule check lost to provider errors.**
- On `wallpapering`, the rule check on `PLANTED_SECOND` tried three times to write its
  second program. All three got a provider error (`REMOTE_ERROR`) within 2 s.
- A check made after adoption that has no second program is recorded "not run", and the
  program keeps serving. There is no retry.
- So `PLANTED_SECOND` served 22 answers unchecked and unheld, as second programs are.
  Its fault first bit at job 42, where it served a wrong answer before the background
  audit caught it.
- In V24 to V27 the rule check dropped it at jobs 19 to 31, before that.
- **This is a gap in the checks, apart from the repair.** A provider failure at the
  wrong moment leaves an adopted program with no rule check for the rest of the stream.

**The model's own repairs** (`over_program`) are all right on gold: 6 of 6, two shapes
having had no R2.
- Four are byte for byte earlier repairs:
  - both of `wallpapering`'s (as V26's and V27's);
  - `car_valeting`'s R1 (as V26's R1);
  - `locksmith_callout`'s (as V27's).
- `locksmith_callout`'s repair was shown only the hidden slip's job (a safe, 2 locks).
  It still fixed the swapped lockout and replacement prices, which no example showed.
  This is more evidence that the repair writes from the description.

**Secondary (descriptive):**
- **Attempts at the end:** 2 of 2 counted on every task.
  - On `car_valeting` and `wallpapering`: the planted program and R2. The serving
    program is a second program, uncounted.
  - On the other two: the planted program and R1, rejected.
- **P against R:**
  - time 1.00 (0.89 to 1.11), against V27's 0.93. The analysis reads NOT SUPPORTED on
    time.
  - Correctness difference 0.0.
  - `solar_panel_cleaning` and `locksmith_callout` raced 45 and 44 jobs at the end.
- **Routes:**
  - race 160 jobs (median 1,252 ms);
  - program 118 (median 935 ms);
  - held and replaced by the audit 2 (median 1,432 ms).
- **Calls:** 3,874.
- **Cost:** the credit counter rose from $586.03 to $587.42, about $1.39, against an
  estimate of $1.40. About $12.58 is left.

**Expectation:**
- Right that the held audit catches an adopted planted repair at the first job where its
  slip bites, with no wrong answer served.
- Right on P/R.
- **Wrong that all four planted R2s would be adopted.**
  - On two shapes the trial examples were jobs 1 and 2: job 0 was not among the first
    two agreed jobs this run. Job 2 shows the kept slip.
  - So the trial caught the planted repair. The rejection used the task's last attempt,
    and no R2 was written.
- **Wrong on recovery, the other way.** I guessed 0 to 2 shapes served by a program
  again. Both adopted planted repairs were replaced by the rule check's second program,
  in 2 and 4 jobs:
  - on `wallpapering` it was written after the drop, and adopted when written.
- **Not foreseen at all:** the unchecked `PLANTED_SECOND`.

**What this shows, and what it does not:**
1. **The net stopped every planted wrong repair before it served a wrong answer.**
   - Twice it was the held audit, at the first job where the slip bit.
   - Twice it was the trial, when a trial example happened to show the slip.
2. **After an audit drop, the rule check's second program kept the task on a
   program,** though both attempts were used. It did so even when it was written after
   the drop.
3. **A repaired rewrite that fails its trial still counts as an attempt.** One that is
   overtaken does not. On two shapes that left the task racing its last 45 jobs. That
   cost the run its time advantage (P/R 1.00).
4. **A separate gap: a rule check after adoption that cannot write its second program
   is not retried.**
   - The program serves on unchecked. Here that let one wrong answer through (within
     condition 3).
   - Retrying the write later, or holding the program's answers until a check has run,
     would close it.
5. **What it does not show:**
   - A wrong repair whose slip first bites after probation. That would leave the rule
     check alone to catch it.
   - This is one run.
