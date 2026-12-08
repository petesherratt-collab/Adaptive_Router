# Rule probes V4: edge cases kept, drops scored against the reference

**Status:** FROZEN 2026-12-10, before any race or program call on these shapes.

**Scope:** PROSPECTIVE.
- All four shapes are new (`fast_path_planned_bench_v13.py`).
- The bench was frozen before its prose. The prose was written by the same writer model
  as V8 to V12, outside the race roster.
- All 144 texts were read by hand, and none was excluded.
- No router code changed since V3. The only change is how the secondary reading scores
  drops, which was decided after V3.

## What changed since V3

In V3 a rule check dropped a `parking_permit` program for charging a negative amount
for 0 vehicles. That is an input the task defines but the 50-job stream never holds.
The frozen rule counted it as a false drop because the program was right on its stream.

Decision since then: **keep catching such edge cases.** The generator is unchanged, so
counts may still be 0. **A drop is scored against the bench reference on the cases that
caused it**, not only on the stream. Each V13 reference was checked to give an answer
on 200 generated inputs per shape.

## Question

**On unseen shapes, with edge cases kept, is P faster than R without losing accuracy,
and is every drop justified by the reference?**

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v13.py \
  --output fast_path_rule_probes_v4.jsonl --label rule_probes_v4 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --probes 6 --arms R,P --jobs 50 --arrival immediate
```

The run covers 4 shapes × 50 jobs, with stream seed 20261212. The command is V3's apart
from the bench and the file names. The settings are as committed.

## Readings fixed in advance

**Primary: P against R over all 200 jobs.** This is the same rule as V8 to V12, using
the shape-cluster bootstrap. P is **SUPPORTED** if both hold:

- the upper bound of the median-time ratio interval is below 1.0;
- the lower bound of the correctness-difference interval is above −2 points.

**Secondary: every drop is justified, and no fault is kept.** The checks **WORKED** if
all four hold:

1. **`RULE_PROBE` drops.** On a decided case the racers back one answer over another.
   For every program dropped with reason `RULE_PROBE`, on every case it was dropped for
   (the check's `rule_cases`), the reference with that case's label must give the answer
   the racers backed, not the program's. A drop where the reference agrees with the
   program on any of its cases is a **false drop**.
2. **Audit drops.** For every program dropped with reason `AUDIT_MISMATCH`, the
   reference on that job, with its planted label, must equal the audit's answer, not
   the program's.
3. **Wrong programs.** Every adopted program that is wrong on gold over its 50-job
   stream (planted labels) is dropped before it serves 3 wrong answers.
4. **Excused audits.** No excused audit (reading mismatch) was excused for a program
   that is wrong on that job with its planted label.

They **FAILED** if any of these does not hold. A condition with no case to score is
**NOT TESTED**, and the others are still read.

**Also reported (descriptive):**
- V3's one drop rescored by condition 1. All three of its cases had 0 vehicles, where
  the program charged a negative amount and the reference gives 0.00, so it would count
  as justified.
- generated cases per rule check;
- per shape: the first program job and program answers served;
- jobs served by a program dropped later, and how many of them were wrong on gold;
- audit outcomes, including reading mismatches;
- calls and cost.

**Expectation, stated before the run (not a criterion):** SUPPORTED on accuracy. Speed
depends on whether a rule check drops a program for an edge case.

## Cost and stop rules

- **Estimate: about $2.** V3 cost about $1.59.
- **Credit before the run:** about $9.66, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.
