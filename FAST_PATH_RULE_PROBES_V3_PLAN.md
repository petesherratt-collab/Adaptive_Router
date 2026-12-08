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
