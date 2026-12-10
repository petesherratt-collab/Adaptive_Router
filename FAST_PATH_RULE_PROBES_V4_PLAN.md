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

## Result (2026-12-10): NOT SUPPORTED (time bound missed by 0.01); checks NOT TESTED (nothing to score)

The run completed with no stop. All frozen hashes were checked unchanged after the run.

| | R (race) | P (write once, rule probes after adoption) |
|---|---|---|
| Right | 199/200 | **200/200** |
| Median time | 1,601 ms | 1,247 ms |

- **Time:** P took **0.78 of R's time (0.63 to 1.01)**. The upper bound is 1.0099, just
  above 1.0, so the time criterion was not met.
- **Correctness:** **+0.5 points (0.0 to +1.5)**. This criterion was met.
- **Decision: NOT SUPPORTED.**

**Checks (secondary): all four NOT TESTED.**
- There were no drops: no `RULE_PROBE` and no `AUDIT_MISMATCH`.
- No adopted program was wrong on gold. All four are right on all 50 jobs of their
  streams, and P's 133 program answers were all right.
- No audit mismatch occurred, so no audit was excused.
- Every rule check generated 600 cases and found 0 disagreements.

**Why speed missed: `ski_rental` adopted late, for a reason unrelated to the checks.**

| Shape | First program job | Program answers | Race disagreements before adoption |
|---|---|---|---|
| ski_rental | 25 | 25 | 13 |
| window_cleaning | 14 | 36 | 2 |
| pottery_class | 14 | 36 | 2 |
| van_rental | 14 | 36 | 0 |

- On `ski_rental` the racers disagreed on 13 jobs before 2 agreed examples were
  collected, so the program came 11 jobs later than on the other shapes. Its rule
  check ran after adoption and did not delay it.
- On that shape P's median was 1,522 ms against R's 1,386, which sets the upper bound.
- From each shape's first program job on, P's median was 1,026 ms against R's 1,613.

**Errors:** P none. R one: `pottery_class` job 16, a private session priced 285.00, not
225.00.

**V3's drop rescored by condition 1:** justified. On all three of its cases (0
vehicles) the reference gives 0.00, as the racers backed. The program gave 6.00, 24.00
and 378.00. This plan's "What changed" section says that program charged "a negative
amount". That came from an error in V3's first write-up (since corrected): the negative
amounts were its rewrite's.

**Descriptive:**
- Attempts: 4 adopted, none rejected.
- Audits: checked 62, inconclusive 13, mismatches 0.
- Flag: unflagged 197/197 right; flagged 3/3.
- **Cost:** credit fell from $9.66 to $8.29, about $1.37, against an estimate of $2.
- Scoring script: `score_rule_probe_drops_v1.py` (committed after the run).

**Expectation:** right on accuracy, and speed hinged on one shape as foreseen, though
the cause was slow race agreement, not a drop.

**What this shows:**
1. Across V2 to V4 the program route was right on 365 of 367 answers. The 2 wrong
   answers were V2 reading errors; the programs' own arithmetic was right throughout.
   P's accuracy now matches or beats the race every time.
2. Speed has now missed by small margins three times (1.04, 1.10, 1.01), each time
   because one shape of four adopted late or lost its program. With 4 shape clusters,
   the bootstrap's upper bound follows the slowest shape.
3. The rule check is still unproven on a real fault in a prospective run. It caught
   V3's edge-case bug, and here it ran on four right programs with no false drop.

Files: `fast_path_rule_probes_v4.jsonl` (`d87fde85ccb46543a97fb0ea0dda07da5f5efecefd7f3d02e531228b06dd5d42`) and
`fast_path_rule_probes_v4_analysis.json` (`407d33a5ae88e17629888dea47b103c710a2ab436c71aaca4ff919142b8c8493`).
