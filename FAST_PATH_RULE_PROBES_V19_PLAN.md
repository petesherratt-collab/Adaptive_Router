# Rule probes V19: a planted fault the rule check's second program shares

**Status:** FROZEN 2026-12-09, before any race or program call with this code.

**Scope:** PROSPECTIVE, with planted faults. This repeats V18 on the same streams, with
the rule check made blind.

V18 showed that a rule check acting on its first decided case drops each planted
program 7 to 11 s after adoption, before its fault bites. That rests on the check's
second program, written by a model of another family, getting the faulty case right.
V18 named the case left open: a fault the second program shares. The two programs then
agree on every input, the check has nothing to judge, and only the audits remain:
- the hold on probation;
- the 25% sample after probation.

On these streams every fault first bites after probation. So this run measures what
the 25% sample lets through when the rule check is blind, and how the system recovers
when the second program cannot replace the dropped one.

## What is planted

- **The program:** as in V16 to V18, the first adopted program per shape is swapped for
  V23's planted program (`--plant`).
- **The second program (new, `--plant-second`):** the rule check on that planted
  program gets the bench's `PLANTED_SECOND` in place of the second program the model
  writes. The model's readings are kept.
  - `PLANTED_SECOND` is written independently of the planted program, with other
    structure and names, but has the same fault.
  - The V25 bench's self-verify checks that the two agree on 1,514 to 3,818 answers per
    shape: every stream job, a grid over each input's stated range, and the rule
    check's own generated cases.
- **Only the planted program's rule check is affected.** Any later program, such as a
  rewrite after a drop, is checked against the model's own second program.
- **Code:** `rule_probes.check` takes `second_code`, `write_once` passes it from
  `plant_second_faults` only for the planted program, and the runner has
  `--plant-second`. 3 new tests were added; all 763 tests pass.

## Bench and run

V25 (`fast_path_planned_bench_v25.py`) is V24 plus `PLANTED_SECOND`. The streams are
V24's, unchanged:
- `car_valeting` 30, 32, 36, 37, 40, 46;
- `wallpapering` 30, 34 to 37, 42 to 46, 48, 49;
- `solar_panel_cleaning` 31 to 37, 43;
- `locksmith_callout` 30, 31, 33, 34, 40, 44, 45, 47.

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v25.py \
  --output fast_path_rule_probes_v19.jsonl --label rule_probes_v19 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --set adopt_second_on_drop=true \
  --set audit_decide_at_quorum=true --set probation_hold=true \
  --set hold_second_programs=false \
  --set rule_drop_first=true --set rule_inputs_in_range=true \
  --probes 6 --arms R,P --jobs 50 --arrival immediate --plant --plant-second
```

This is V18's command with `--plant-second` and new names.

## Readings fixed in advance

A shape is **tested** if both hold:
- its planted program is adopted before the first fault job;
- the rule check on it compared its cases against `PLANTED_SECOND` and found no
  disagreement.

**Primary 1: the checks**, scored with `score_rule_probe_drops_v3.py`. These are V18's
four conditions:
1. Every `RULE_PROBE` drop is justified by its cases.
2. Every `AUDIT_MISMATCH` drop has the reference equal to the audit.
3. Every adopted program wrong on gold is dropped, having served fewer than 3 wrong
   answers.
4. No excused audit was excused for a wrong program.

The checks **WORKED** if all four hold and **FAILED** if any does not. A condition with
no case is **NOT TESTED**.

**Primary 2: the late fault, blind rule check.** For each tested shape, record:
- the wrong answers its planted program serves;
- what dropped it;
- the jobs and seconds from its first wrong answer to the drop.

The verdict:
- **WORKED** if every tested planted program is dropped, having served fewer than 3
  wrong answers.
- **FAILED** if any serves 3 or more, or is never dropped.
- **NOT TESTED** if no shape is tested.

**Primary 3: no shared-fault replacement.** When a planted program is dropped, its
`PLANTED_SECOND` must not be adopted. Its trial includes the audited job, on which it
repeats the fault.
- **WORKED** if no `PLANTED_SECOND` serves any answer.
- **FAILED** if one does.
- **NOT TESTED** if no planted program is dropped.

**Primary 4: recovery.** For each shape whose planted program is dropped, a replacement
must serve a program answer within 15 jobs of the drop's job.
- A shape whose stream ends fewer than 15 jobs after the drop, with no replacement yet
  serving, is **NOT TESTED** for this reading.
- Recovery **WORKED** if every shape tested here meets the bar, **FAILED** if any does
  not, and is **NOT TESTED** if no shape is tested here.

**Secondary (descriptive, not criteria):**
- **Each rule check:** whether it compared, its disagreements, and its finish time.
- **Audits after probation:** how many were sampled, on which jobs, and how each was
  decided.
- **Each replacement:** where it came from (the rejected `PLANTED_SECOND`, then the
  model's rewrite), its timing, and whether it is right on gold.
- **P against R** on time and correctness, beside V17 (187/200, 0.99) and V18 (200/200,
  0.93).
- **Calls and cost.**

**Expectation, stated before the run (not a criterion):**
- **The plant takes on all four shapes.** Each planted program's rule check finds no
  disagreement and finishes without a drop. All four shapes are tested.
- **Wrong answers served** are as in V17, which also had no rule check that acted in
  time. Each answer after probation is audited with chance 1 in 4.
  - Each shape has about a 0.56 chance of serving 3 or more wrong answers.
  - At least one shape will, with chance about 0.96.
  - V17 served 4, 1, 4 and 4.
  - **So Primary 2 and condition 3 are expected to FAIL**, as in V17.
- **No shared-fault replacement.** Each `PLANTED_SECOND` is rejected on the audited job.
  Primary 3 WORKED.
- **Recovery** waits for the model's rewrite. After audit drops in V12 to V16, that took
  23.5 to 52.4 s, or 11 to 19 jobs.
  - With drops expected around job 30 to 38, some shapes will be NOT TESTED (the
    stream ends first), and others may miss the 15-job bar.
  - Primary 4 is uncertain.
- **P** about 186 to 190 of 200, at a time ratio near 1.0, since the race serves until
  each rewrite is adopted.
- **What this run is for:** to measure the gap left when the rule check is blind, not
  to close it. A FAILED Primary 2 is the expected result.

## Cost and stop rules

- **Estimate: about $1.10.** V18 cost $0.87. Here there is no adjudication, but there
  is one rewrite per shape.
- **Credit before the run:** about $7.26, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.
