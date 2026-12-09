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

## Result (2026-12-09): Primaries 1, 2 and 4 FAILED, Primary 3 WORKED; 18 planted wrong answers, and no rewrite was allowed after the drop

The run completed with no stop. All frozen hashes were checked unchanged after the run.
P was right on 182 of 200 jobs and R on 200 of 200.

**The plant took on all four shapes.** Each planted program's rule check compared 600
generated cases against `PLANTED_SECOND`, found 0 disagreements, and finished without a
drop, 4.4 to 19.2 s after adoption. Each planted program was adopted by job 16, before
its first fault at job 30 or 31. All four shapes were tested.

**Primary 2: the late fault, blind rule check, FAILED.** Every planted program was
dropped by a sampled audit after probation. Three served 5 to 7 wrong answers.

| Shape | Probation ended | Answers audited after probation | Wrong answers served (V17) | Audit that dropped it | First wrong answer to drop |
|---|---|---|---|---|---|
| `car_valeting` | job 25 | 30 | **1** (4) | job 30 | 0 jobs, 2.4 s |
| `wallpapering` | job 26 | 29, 32, 37 | **5** (1) | job 37 | 7 jobs, 16.4 s |
| `solar_panel_cleaning` | job 24 | 26, 36 | **7** (4) | job 36 | 5 jobs, 12.6 s |
| `locksmith_callout` | job 22 | 23, 24, 28, 36, 40 | **5** (4) | job 40 | 10 jobs, 22.6 s |

- **The sample audited 11 of the 50 answers served after probation (22%).** Each audit
  is decided at quorum, so the answers served while it waits also count: on
  `solar_panel_cleaning`, job 37 was served wrong before job 36's audit came back.
- **`car_valeting` was lucky:** its first fault answer was the one sampled.
- **Same streams as V17, different sample.** V17 served 13 wrong answers, this run 18.
  The sample is drawn at random per job, so the jobs audited differ between runs. A
  fault met on every answer is caught, on average, at about its 4th wrong answer, plus
  any served while the audit is decided. Both runs fit that.

**Primary 1: the checks FAILED,** on condition 3.
- **Condition 2 held.** Each of the 4 `AUDIT_MISMATCH` drops has the reference equal to
  the audit.
- **Condition 3 failed** on `wallpapering`, `solar_panel_cleaning` and
  `locksmith_callout` (5, 7 and 5 wrong answers served). It held on `car_valeting` (1).
- **Conditions 1 and 4 had no case.** There was no `RULE_PROBE` drop and no excused
  audit.

**Primary 3: no shared-fault replacement WORKED.** On each drop, `adopt_second_on_drop`
tried the rule check's second program, here `PLANTED_SECOND`. Its trial was the 2 known
cases plus the audited job's audit answer. Each passed 2 of 3, failed the audited job,
and was REJECTED. No `PLANTED_SECOND` served an answer.

**Primary 4: recovery FAILED.** No replacement served on any shape.

| Shape | Drop's job | Jobs left in the stream | Program answers after the drop | Reading |
|---|---|---|---|---|
| `car_valeting` | 30 | 19 | 0 (18 race jobs) | **FAILED** |
| `wallpapering` | 37 | 12 | 0 | NOT TESTED |
| `solar_panel_cleaning` | 36 | 13 | 0 | NOT TESTED |
| `locksmith_callout` | 40 | 9 | 0 | NOT TESTED |

The drop's job is the audited job, as the scorer records it. The drop itself is recorded
at the next job or two (31, 38, 38, 40).

**Why there was no rewrite.** The plan expected recovery to wait for the model's
rewrite, 11 to 19 jobs after the drop. No rewrite started.
- `max_plan_attempts` is 2. A rule check's second program counts as an attempt whether it
  is adopted or rejected.
- Here the rejected `PLANTED_SECOND` was recorded at the moment of the drop (its trial
  takes no model call). That was attempt 2 of 2, so no rewrite could start.
- In V12 to V16, the rewrites that the 23.5 to 52.4 s figure came from had started
  before the second program's attempt was recorded: 0.6 to 30.1 s before, in all 9
  cases. They ended `NOT_NEEDED` because the
  second program was adopted meanwhile.
- So the plan's expectation for recovery was wrong. Under the frozen limit, a task whose
  second program is rejected on a drop goes back to the race for the rest of the stream.
  The race answers are right, so the cost is time, not correctness.

**Secondary (descriptive):**

- **Each rule check:** compared, 0 disagreements, no adjudication. It finished 4.4 to
  19.2 s after adoption (jobs 16 to 23). Blind as planted.
- **Audits:** 51 decided across the run (probation and sample), 1 inconclusive
  (`wallpapering`), 4 mismatches. Each mismatch dropped a planted program.
- **Replacements:** the 4 `PLANTED_SECOND` programs were rejected; there was no other.

| | V17 (late fault, old rule check) | V18 (late fault, first-case rule check) | V19 (late fault, blind rule check) |
|---|---|---|---|
| P right | 187/200 | 200/200 | **182/200** |
| Correctness vs R | −6.5 points | 0.0 | **−9.0 points (−13 to −4)** |
| P/R time | 0.99 (0.90 to 1.02) | 0.93 (0.86 to 1.00) | **1.15 (1.09 to 1.26)** |
| Planted wrong answers served | 13 | 0 | **18** |
| Planted programs dropped by | audit (sampled) | rule check | **audit (sampled)** |
| Replacement | second program, 3 jobs | second program, 1 to 2 jobs | **none (attempts used up)** |
| P jobs: race / program | 58 / 142 | 52 / 148 | **110 / 90** |

- **Calls:** P 1,647 (V18: 1,816; no adjudications, no rewrites), R 1,000.
- **Cost:** credit fell from $7.12 to $6.13, about $0.98, against an estimate of $1.10.

**Expectation:** right on Primaries 2 and 3, wrong on recovery and so on time.
- Primary 2 FAILED as expected. Three of the four shapes served 3 or more wrong answers;
  the plan put the chance of at least one at about 0.96.
- Each `PLANTED_SECOND` was rejected on the audited job, as expected.
- Recovery: see above. The expectation missed the attempt limit.
- P 182/200 was below the expected 186 to 190. The time ratio, 1.15, was well above the
  expected ~1.0, because all 49 jobs after the drops went to the race.

**What this shows, and what it does not:**
1. **When the rule check's second program shares the fault, the system falls back to the
   25% sample, and that lets V17's gap through again.** On the same streams, the blind
   check served 18 wrong answers, where V18's working check served 0. V18's result rests
   on the second program getting the faulty case right.
2. **Refusing a shared-fault replacement works.** The audited job's answer is part of
   the second program's trial, so a second program with the same fault cannot replace
   the dropped one.
3. **Refusing it then blocks recovery under the attempt limit.** The rejected second
   program uses the task's last attempt, and no rewrite can follow. The task stays on
   the race: correct, but at 1.15 of R's time over this run. This is a limit of the
   current settings, not of the rule check.
4. **Candidates for a next run (not tested here):**
   - Do not count a rule check's second program against `max_plan_attempts`, or allow
     one model rewrite after any drop, so that recovery is the model's rewrite as the
     plan assumed.
   - Make the rule check harder to blind. For example, write the second program from
     the description alone, or check against a third program when the two agree.
   - Raise the audit rate while a program is new after probation, where these faults
     first bite.
5. **What remains untested:** a fault on inputs the generator does not reach; ranges
   phrased in words the parser does not read; a first adjudication that goes the wrong
   way. The figures are four plants in one run.
