# Rule probes V3: listed values in generated inputs, and reading-aware audits

**Status:** FROZEN 2026-12-10, before any race or program call on these shapes.

**Scope:** PROSPECTIVE.
- All four shapes are new (`fast_path_planned_bench_v12.py`).
- The bench was frozen before its prose. The prose was written by the same writer model
  as V8 to V11, outside the race roster.
- All 144 texts were read by hand, and none was excluded.
- Both changes tested here were made after rule probes V2, in response to its result
  (`FAST_PATH_RULE_PROBES_V2_PLAN.md`). They were checked offline on earlier programs
  before this bench existed.

## What changed since V2

1. **Generated strings come from the values the task lists.** A string input that the
   task lists with others in brackets, as in "(car, suv or van)", is swapped among all
   of them, not only among the strings seen in the example. In V2 the `car_wash` check
   generated 21 cases, all lists of cars.
   - Offline, `car_wash` now gets 200 cases (15 with three or more vans).
   - On right V10 and V11 programs these inputs give 0 differences from the reference.
2. **`audit_reading_check`.** On an audit mismatch, the program is rerun on that job
   under every choice of labels for its readings, with no call. If one choice
   reproduces the audit's answer, the mismatch is a reading disagreement. The program
   stays, and the case is logged. Otherwise it is dropped as before.
   - In V2 an audit dropped a right `car_wash` program for a misread note.
   - Offline, both V2 drops would have been kept.
   - None of the 9 faulty answers of the two known wrong programs (V8 `bike_hire`, V9
     `taxi_fare`) is excused.
3. **Logging.** Every adopted program and every excused audit is kept in the run file,
   so each can be scored against gold.

## Question

**With both changes, is P faster than R without losing accuracy on unseen shapes, and
do the rule check and the reading-aware audit avoid both false drops and kept faults?**

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v12.py \
  --output fast_path_rule_probes_v3.jsonl --label rule_probes_v3 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --probes 6 --arms R,P --jobs 50 --arrival immediate
```

- The run covers 4 shapes × 50 jobs, with stream seed 20261211.
- The command is V2's apart from the bench, the file names and
  `audit_reading_check=true`.
- All other settings are as committed and as in V2.

## Readings fixed in advance

**Primary: P against R over all 200 jobs.** This is V8's to V11's rule unchanged,
using the shape-cluster bootstrap. P is **SUPPORTED** if both hold:

- the upper bound of the median-time ratio interval is below 1.0;
- the lower bound of the correctness-difference interval is above −2 points.

**Secondary: checks.** Every adopted program is scored against gold over its whole
50-job stream with the planted labels. The checks **WORKED** if all three hold:

- no program that is right on gold is dropped with reason `RULE_PROBE`;
- every adopted program that is wrong on gold is dropped (by `RULE_PROBE` or an audit)
  before it serves 3 wrong answers;
- no excused audit (reading mismatch) was excused for a program that is wrong on gold
  on that job, with the planted label.

They **FAILED** if any of these does not hold. The second condition is **NOT TESTED** if
no adopted program is wrong on gold; the other two are still read.

**Also reported (descriptive):**
- generated cases per rule check; with an empty extras list in its example, a
  `language_course` check cannot vary that list;
- per shape: the first program job, against V9's 11 to 15 and V2's 16 to 20;
- program answers served, and how many were wrong on gold;
- rule-check outcomes and audit outcomes, including reading mismatches;
- calls and cost.

**Expectation, stated before the run (not a criterion):** SUPPORTED, with a time ratio
near 0.6. Rule checks get about 200 cases on every shape whose example list is not
empty, and there is no false drop.

## Cost and stop rules

- **Estimate: about $2.** V2 cost about $1.67. The audit reading check makes no calls.
- **Credit before the run:** about $11.49, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.

## Result (2026-12-10): NOT SUPPORTED (time bound missed); checks FAILED under the frozen rule, on a drop that caught a real edge-case bug

The run completed with no stop. All frozen hashes were checked unchanged after the run.

| | R (race) | P (write once, both changes on) |
|---|---|---|
| Right | 191/200 | 199/200 |
| Median time | 1,768 ms | 1,252 ms |

- **Time:** P took **0.71 of R's time (0.65 to 1.10)**. The upper bound is above 1.0,
  so the time criterion was not met.
- **Correctness:** **+4.0 points (0.0 to +8.0)**. This criterion was met.
- **Decision: NOT SUPPORTED.**

**Checks (secondary): FAILED under the frozen rule.**
- **One drop of a program right on its stream.** The `parking_permit` program was right
  on all 50 stream jobs. Its rule check found 18 disagreements in 600 cases. All 3
  adjudicated went to the second program, 3 votes to 0 each, and the program was dropped
  with `RULE_PROBE` after serving 17 jobs (11 to 27).
- **But the drop caught a real bug.** Every adjudicated case had `vehicles` = 0. The
  program charged 6.00, 24.00 and 378.00 there, as if for one vehicle; the bench
  reference and the second program both give 0.00. The stream never has 0 vehicles, so
  gold over the stream cannot see it. The rewrite charged negative amounts (−3.00,
  −12.00, −189.00) on the same cases, and the kept cases rightly rejected it.
  (Corrected 2026-12-10: the first version of this result gave the rewrite's amounts as
  the first program's.)
  The shape then stayed on the race (`max_plan_attempts` 2).
- **Wrong adopted program dropped before 3 wrong answers: NOT TESTED.** All four adopted
  programs are right on gold over their streams. Program answers: 118 of 118 right.
- **Excused audits: none.** There were no audit mismatches, so the reading check never
  ran.

**Generated cases:** 600 for every rule check, including the three list shapes, against
21 for `car_wash` in V2. `language_course`'s example list was not empty.

**Speed:**

| Shape | First program job (V9: 11 to 15; V2: 16 to 20) | Program answers |
|---|---|---|
| bike_service | 12 | 38 |
| bin_collection | 14 | 36 |
| parking_permit | 11 (dropped after job 27) | 17 |
| language_course | 23 | 27 |

- From each shape's first program job on, P's median was 1,037 ms against R's 1,808 ms.
- `parking_permit` P's median was 2,432 ms, against R's 1,982, because it went back to
  the slower race after the drop. That shape sets the time interval's upper bound.

**Errors:**
- **P's one error** was race-served: `language_course` job 12, right apart from a
  "£" sign.
- **R's 9 errors:**
  - four answers with a "£" sign;
  - `parking_permit`: two visitor fees applying the 1.5 rate wrongly (405.00, not
    360.00), one 51.00 not 45.00, and one blue-badge fee charging the day rate;
  - `language_course`: one certificate charged although the exam was bought.

**Descriptive:**
- Attempts: 4 adopted, 1 rejected (the `parking_permit` rewrite).
- Audits: checked 54, inconclusive 12, mismatches 0.
- Flag: unflagged 194/194 right; flagged 5/6.
- **Cost:** credit fell from $11.49 to $9.90, about $1.59, against an estimate of $2.

**Expectation:** right on accuracy and on generated cases (600 everywhere). Wrong on no
false drop, and on SUPPORTED.

**What this shows:**
1. The list-value fix worked: every rule check got its full 600 cases.
2. The frozen criterion, "right on gold over the stream", calls this a false drop. But
   the program is wrong on an input the task defines (no vehicles) and the stream never
   holds. The check did what it is for; the criterion was too narrow. A future plan
   should score drops against the reference on the adjudicated cases as well.
3. Whether dropping such a program is worth it depends on whether that input can
   occur. Here it cost the shape its program and pushed the time bound above 1.0. One
   option is to generate counts of at least 1 when the example's count is at least 1,
   as V1's order fix did for related numbers. That would trade this catch for speed.
4. Accuracy is now well ahead of the race (+4.0 points). Speed is limited by drops and
   late adoption on single shapes, which the 4-cluster bootstrap magnifies.

Not tested here: a wrong adopted program, and the reading check (no mismatch occurred).

Files: `fast_path_rule_probes_v3.jsonl` (`9932fe4089e0db8d7559fc967677a4e6dfe92652ce0293fa430b05484e2ef1aa`) and
`fast_path_rule_probes_v3_analysis.json` (`a338354750da1f248aea45276aa09574fa916cbb8dceea9ee0ad2c3ce9ceb63e`).
