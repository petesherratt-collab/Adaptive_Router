# Rule probes V5: eight shapes per run

**Status:** FROZEN 2026-12-10, before any race or program call on these shapes.

**Scope:** PROSPECTIVE.
- All eight shapes are new (`fast_path_planned_bench_v14.py`).
- The bench was frozen before its prose. The prose was written by the same writer model
  as V8 to V13, outside the race roster.
- All 288 texts were read by hand. Two were excluded as open to another reading (see
  the prose file's `excluded`).
- No router code changed since V3 and V4.

## What changed since V4

**Eight shapes per run, not four.**
- Rule probes V2, V3 and V4 each missed the time bound by a small margin: upper bounds
  of 1.04, 1.10 and 1.01.
- Each time, one shape of four adopted late or lost its program. With 4 clusters, the
  shape-cluster bootstrap's upper bound follows the slowest shape.
- With 8, one slow shape weighs half as much.

The jobs per shape (50), the settings and the scoring rules are as in V4.

## Question

**Over eight unseen shapes, is P faster than R without losing accuracy, and is every
drop justified by the reference?**

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v14.py \
  --output fast_path_rule_probes_v5.jsonl --label rule_probes_v5 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --probes 6 --arms R,P --jobs 50 --arrival immediate
```

- The run covers 8 shapes × 50 jobs, with stream seed 20261213.
- The command is V4's apart from the bench and the file names.
- The runner's default of 4 workers is kept, so the shapes run four at a time, in two
  waves. Within a shape, R and P meet the same arrival pattern as before.

## Readings fixed in advance

**Primary: P against R over all 400 jobs.** This is the same rule as V8 to V13, using
the shape-cluster bootstrap with 8 clusters. P is **SUPPORTED** if both hold:

- the upper bound of the median-time ratio interval is below 1.0;
- the lower bound of the correctness-difference interval is above −2 points.

**Secondary: every drop is justified, and no fault is kept.** These are V4's four
conditions unchanged, scored with `score_rule_probe_drops_v1.py`:

1. On every case a `RULE_PROBE` drop was made for, the reference gives the answer the
   racers backed, not the program's.
2. On every `AUDIT_MISMATCH` drop, the reference on that job equals the audit's answer.
3. Every adopted program wrong on gold over its stream is dropped before it serves 3
   wrong answers.
4. No excused audit was excused for a program wrong on that job.

The checks **WORKED** if all four hold and **FAILED** if any does not. A condition with
no case to score is **NOT TESTED**.

**Also reported (descriptive):**
- per shape: the first program job, program answers served, and P and R medians;
- the slowest shape, and the time ratio with it left out (descriptive only);
- generated cases and outcomes per rule check;
- audit outcomes;
- calls and cost.

**Expectation, stated before the run (not a criterion):** SUPPORTED, with a time ratio
near 0.75 and an upper bound below 0.95.

## Cost and stop rules

- **Estimate: about $3.** V4 cost about $1.37 for 4 shapes; prose for 8 shapes cost
  about $0.81 (already spent).
- **Credit before the run:** about $7.48, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.

## Result (2026-12-10): NOT SUPPORTED (time bound 1.13); checks FAILED (one drop with no evidence)

The run completed with no stop. All frozen hashes were checked unchanged after the run.

| | R (race) | P (write once, rule probes after adoption) |
|---|---|---|
| Right | 392/400 | 394/400 |
| Median time | 1,423 ms | 1,174 ms |

- **Time:** P took **0.83 of R's time (0.68 to 1.13)**, so the time criterion was not met.
- **Correctness:** **+0.5 points (−0.5 to +1.75)**. This criterion was met.
- **Decision: NOT SUPPORTED.**

**Why speed missed: one shape never got a program, for a reason in this bench.**

| Shape | First program job | Program answers | P median / R median | Race disagreements |
|---|---|---|---|---|
| dog_walking | 11 | 39 | 942 / 1,643 | 1 |
| wedding_flowers | 20 | 30 | 1,074 / 1,365 | 0 |
| gym_membership | 20 | 30 | 1,040 / 1,511 | 6 |
| piano_tuning | 21 | 29 | 1,035 / 1,186 | 12 |
| tyre_fitting | 21 | 29 | 953 / 1,412 | 7 |
| storage_unit | 22 | 28 | 1,132 / 2,150 | 20 |
| boat_hire | 28 | 22 | 1,553 / 1,328 | 1 |
| carpet_cleaning | never | 0 | 1,925 / 1,505 | 50 |

- **`carpet_cleaning`:** the racers disagreed on all 50 jobs, so no agreed example was
  ever collected and no program was written. The answers show why: one racer kept
  writing the rooms charge where the number of rooms belongs ("rooms 170.00").
  - The task's output template ends "| rooms <r>" and never says what r is. The other
    seven shapes define every placeholder. This is a fault in this bench's description,
    found only by the run.
  - P served that shape from its race, slower than R.
- **`boat_hire`:** its first program failed its trial (1 of 2), so the shape adopted at
  job 28.
- **Descriptive, as fixed in advance:** the slowest shape by P/R median is
  `carpet_cleaning` (1.28). With it left out, P took **0.74 of R's time (0.65 to
  0.86)** over the other seven shapes, with correctness +0.9 points (0.0 to +2.0). This
  is not a criterion.

**Checks (secondary): FAILED.**
- **Condition 1, `RULE_PROBE` drops: one drop with no evidence.** The `storage_unit`
  program is right on all 50 stream jobs. Its rule check could not get a second
  program: 2 invalid programs and 1 provider error in 3 attempts (`NO_SECOND_PROGRAM`).
  It counts as failed, so the program was dropped. The drop came after the stream's
  last job (49) had already been served by the program, so it cost no speed here.
  - The frozen condition scores only the cases a drop was made for. This drop had none,
    so it holds vacuously, and `score_rule_probe_drops_v1.py` marks it justified.
  - I count it as **not justified**: a right program was dropped with no reference
    evidence against it. That is the V1 gap fix ("no valid second program means not
    adopted") applied after adoption, where it drops a serving program.
- **Condition 2:** no `AUDIT_MISMATCH` drops (0 mismatches in 133 audits).
- **Condition 3: NOT TESTED.** All seven adopted programs are right on gold over their
  streams, and P's 207 program answers were all right.
- **Condition 4: NOT TESTED.** No audit was excused.
- Six rule checks generated 600 cases each and found 0 disagreements.

**Errors:**
- **P's 6 errors were all race-served:**
  - `storage_unit` 4: a customer's name in place of the label, two "£" signs, and
    830.87 for 830.88;
  - `carpet_cleaning` 2: "rooms 170.00".
- **R's 8 errors:** "£" signs, half-penny rounding, one 374.40 for 373.80, and one
  "rooms 119.00".

**Descriptive:**
- Attempts: 7 adopted, 1 rejected (`boat_hire`'s first program).
- Audits: checked 101, inconclusive 32, mismatches 0.
- Flag: unflagged 377/377 right; flagged 17/23.
- **Cost:** credit fell from $7.48 to $3.56, about $3.91, against an estimate of $3.
  Credit is now low.

**Expectation:** wrong. It predicted SUPPORTED with an upper bound below 0.95. One shape
with no program was enough to break that even with 8 clusters.

**What this shows:**
1. More shapes did not stop one shape from deciding the bound. Here the cause was a
   race that never agreed, not the rule checks. When race agreement fails on a shape,
   P is slower than R on it for the whole stream.
2. Programs were right on every answer again: 207/207. Across V2 to V5 that is 572 of
   574, the 2 being V2 reading errors.
3. A missing second program should not drop a program already serving. In after-mode
   it should leave the program in place and record that the check could not run.
4. `score_rule_probe_drops_v1.py` should not mark a drop with no cases as justified.

None of these changes is made or tested here.

Files: `fast_path_rule_probes_v5.jsonl` (`1509f7c9c3a6215f1165a6ce68286f500978e5315edbe393d5427784d3eeb8cf`) and
`fast_path_rule_probes_v5_analysis.json` (`6484e5f07f234e5583509ec7d27195663640b6377d1a1af047aacf37e700b818`).
