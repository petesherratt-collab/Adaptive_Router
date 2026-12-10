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
