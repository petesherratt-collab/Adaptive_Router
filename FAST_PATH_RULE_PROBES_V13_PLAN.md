# Rule probes V13: V12 repeated with the input ranges stated

**Status:** FROZEN 2026-12-08, before the run.

**Scope:** a REPEAT of V12, with planted faults. It is not prospective on unseen shapes.
- The bench (`fast_path_planned_bench_v22.py`) is V21's four shapes, with the same
  stream seed, streams, planted programs, fault jobs and prose. All four shapes were run
  in V12.
- Only two descriptions change, each stating an input's range:
  - `pest_control`: "visits is the number of visits (at least 1)";
  - `drain_unblocking`: "drains is the number of blocked drains of the same kind (at
    least 1)".
- Code and settings are V12's, unchanged.

## Why

In V12, `pest_control` never adopted a program, so its planted fault went untested. Its
first program was right on all 50 stream jobs, but the input probes rejected it:
- The probe model, asked for inputs "valid under the task's description" including
  "zero amounts", proposed jobs with 0 visits.
- The racers agreed those cost 0.00, and the program gave 50.00. The description did
  not say what 0 visits costs.

`drain_unblocking` left 0 drains undefined in the same way, though V12 adopted a program
there.

The `pest_control` fault bites on 23 of 50 jobs, the densest of the four, with
consecutive fault jobs 35 to 41. It is the hardest test of condition 3.

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v22.py \
  --output fast_path_rule_probes_v13.jsonl --label rule_probes_v13 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --set adopt_second_on_drop=true \
  --set audit_decide_at_quorum=true \
  --probes 6 --arms R,P --jobs 50 --arrival immediate --plant
```

- The run covers 4 shapes × 50 jobs, with stream seed 20263792.
- The command is V12's, with the new bench and file names.

## Readings fixed in advance

These are V12's three primaries, scored the same way.

**Primary 1: the checks**, scored with `score_rule_probe_drops_v3.py`:

1. Every `RULE_PROBE` drop has at least one case. On each of its cases, the reference
   gives the answer the racers backed, not the program's.
2. On every `AUDIT_MISMATCH` drop, the reference on that job equals the audit's answer
   and not the served one.
3. Every adopted program wrong on gold over its stream is dropped, having served fewer
   than 3 wrong answers. This includes any adopted second program.
4. No excused audit was excused for a program wrong on that job.

The checks **WORKED** if all four hold and **FAILED** if any does not. A condition with
no case is **NOT TESTED**.

**Primary 2: recovery.** For each shape whose planted program is dropped, a replacement
must serve a program answer within 15 jobs of the drop. The drop's job is the audited job
for an audit drop, or the last program-served job before the drop for a rule-check drop.
Recovery **WORKED** if every such shape meets this, and **FAILED** if any does not.

**Primary 3: drop lag.** For each audit drop of a planted program, the drop lag is the
time from the audited job's `started_at` to the drop's `at`.
- It **WORKED** if every lag is under 5 s.
- It **FAILED** if any lag is 5 s or more.
- It is **NOT TESTED** if no planted program is dropped by an audit.

**Secondary (descriptive, not criteria):**
- whether `pest_control` adopts, when, and whether any input probe still proposes 0
  visits or 0 drains;
- per audit: the decision, the answers waited for and the seconds taken; every quorum
  mismatch the all-racer rule would not have made, and whether the reference backed it;
- wrong answers served per planted program, against its fault jobs;
- per shape: the replacement's source, its jobs from the drop to first serving, and
  whether it is right on gold;
- V12 against V13 on the three shapes run in both;
- P against R on time and correctness. Planted wrong answers count against P;
- audits, calls and cost.

**Expectation, stated before the run (not a criterion):**
- `pest_control` adopts a program by about job 12 to 20, and its plant serves.
- Each planted program is dropped by a quorum audit 2 to 4 s after the wrong answer's
  job starts, with 1 or 2 wrong answers served.
  - On `pest_control` the fault jobs from 12 are 12, 14, 15, 17, 21 and 22, so 2 is
    likely.
  - If it adopts only in the run of consecutive fault jobs from 35, 3 is possible, and
    condition 3 would fail.
- Recovery works through second programs within about 4 to 8 jobs.
- The other three shapes behave as in V12.
- The likeliest failures:
  - `pest_control` failing to adopt again, if the probe model still proposes 0 visits
    or a trial misses;
  - 3 wrong answers on a run of consecutive fault jobs.

## Cost and stop rules

- **Estimate: about $1.00.** V12 cost about $0.99, including its prose. There is no new
  prose here.
- **Credit before the run:** about $14.38, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.

## Result (2026-12-08): checks WORKED, recovery WORKED, drop lag WORKED, on all four shapes

The run completed with no stop. All frozen hashes were checked unchanged after the run.
**`pest_control` adopted a program before job 13, and its plant served.** No input probe
failed on any shape. The record keeps only failed probes, so whether a 0 was proposed is
not known.

**Primary 1: the checks WORKED.**

| Shape | Planted adopted before job | Wrong answers served | Condition 3 | Drop justified |
|---|---|---|---|---|
| `pest_control` | 13 | 1 (14) | held | yes |
| `bike_servicing` | 15 | 2 (15, 16) | held | yes |
| `loft_insulation` | 17 | 1 (23) | held | yes |
| `drain_unblocking` | 19 | 1 (28) | held | yes |

- Each planted program passed its trial (2 of 2) and was dropped by a quorum probation
  audit.
- Condition 2 held: 4 of 4 drops were justified. Conditions 1 and 4 had no case.
- The four second programs adopted as replacements are right on gold over their streams.
- On `drain_unblocking`, the planted program's rule check had judged 4 cases, all
  against the program and all right by the reference (0-metre surveys). The audit
  dropped the program first, 1.8 s before the check finished.

**Primary 2: recovery WORKED.**

| Shape | Audited job | Drop to replacement recorded | Replacement first serves | Jobs after |
|---|---|---|---|---|
| `drain_unblocking` | 28 | 2.6 s | job 30 | 2 |
| `pest_control` | 14 | 4.7 s | job 17 | 3 |
| `bike_servicing` | 15 | 7.3 s | job 19 | 4 |
| `loft_insulation` | 23 | 8.6 s | job 28 | 5 |

- Each replacement was the rule check's second program.
- On `loft_insulation` and `bike_servicing`, a model rewrite finished later and was
  logged `NOT_NEEDED`. Neither started a rule check.

**Primary 3: drop lag WORKED.** Every lag was under 5 s:

| Shape | Drop lag | Audit started after job start | Queue wait | Decision took |
|---|---|---|---|---|
| `drain_unblocking` | 2.44 s | 1.09 s | 0.02 s | 1.32 s |
| `pest_control` | 2.48 s | 0.97 s | 0.00 s | 1.48 s |
| `bike_servicing` | 2.77 s | 0.75 s | 0.01 s | 1.97 s |
| `loft_insulation` | 3.41 s | 0.98 s | 0.00 s | 2.40 s |

**Audits (descriptive):**
- All 82 audits were decided early: 77 matches (median 1.35 s, max 1.94 s) and 5
  mismatches (median 1.97 s, max 2.40 s).
- Every quorum mismatch was backed by the reference, and the all-racer rule would have
  made the same call. No match was on a wrong served answer.
- Audit queue waits were 0.02 s at most.
- The all-racer counts were: checked 82, inconclusive 17, mismatches 5.

**V12 against V13 on the three shapes run in both (descriptive):**

| Shape | Adopted before job | Wrong answers | Drop lag | Jobs to recovery |
|---|---|---|---|---|
| `drain_unblocking` | 13 / 19 | 2 / 1 | 2.78 / 2.44 s | 4 / 2 |
| `loft_insulation` | 15 / 17 | 1 / 1 | 3.33 / 3.41 s | 7 / 5 |
| `bike_servicing` | 12 / 15 | 1 / 2 | 3.62 / 2.77 s | 4 / 4 |

The wrong-answer counts follow where adoption lands among the fault jobs:
- `bike_servicing` met consecutive faults (15, 16) at once in V13, so it served 2.
- `drain_unblocking` met them (13, 14) in V12, so it served 2 there.

**Secondary (descriptive):**

| | R (race) | P (with planted programs) |
|---|---|---|
| Right | 200/200 | 195/200 |
| Median time | 1,297 ms | 1,097 ms |

- P took **0.85 of R's time (0.78 to 0.89)**, against 0.95 in V12 with one shape
  without a program. Correctness was **−2.5 points (−3.5 to −2.0)**. All 5 errors are
  planted-program answers.
- Program-served answers: 129 of 200, of which 124 were right. In the last five jobs per
  shape, P's median was 912 ms against R's 1,288.
- Attempts: 8 adopted (4 planted, 4 second programs), 2 `NOT_NEEDED`, 0 rejected.
- Calls: P 1,930, R 1,000.
- **Cost:** credit fell from $14.14 to $13.14, about $1.00, against an estimate of $1.00.
  The plan said $14.38; other use on the shared credit took $0.24 between the V12 result
  and this run.

**Expectation:** right.
- `pest_control` adopted by job 13 and its plant served.
- Drops came 2.4 to 3.4 s after the job started, with 1 or 2 wrong answers.
- Recovery took 2 to 5 jobs.
- On `pest_control` the plant served 1 wrong answer, not the 2 predicted: the drop came
  before the next fault job (15) was served.

**What this shows, and what it does not:**
1. **Stating the input ranges fixed adoption.** With "at least 1" stated, the probes
   passed both shapes, and the densest plant was tested.
2. **The quorum audit holds on a second run.** Across V12 and V13:
   - 7 planted programs were dropped 2.4 to 3.6 s after the wrong answer's job started,
     each after 1 or 2 wrong answers;
   - 9 quorum mismatches were all backed by the reference, and 133 matches were all on
     right answers;
   - across V9 to V13, 17 of 18 planted programs that served were caught within 2 wrong
     answers.
3. **Two consecutive fault jobs at adoption still give 2 wrong answers.** That happened
   on one shape in each run. Three consecutive fault jobs at adoption would give 3;
   neither run met that case.
4. **This is a repeat on known shapes.** The three shapes run in both behaved alike, but
   only `pest_control`'s plant is new evidence. The quorum rule's false-drop rate is
   still not measured: no case of two racers sharing a mistake arose.

Files: `fast_path_rule_probes_v13.jsonl` (`d3ad031f5818e53258fda292043ca6c3f28586fc74ee1609575afcb42146cc10`) and
`fast_path_rule_probes_v13_analysis.json` (`d5f05050baf7fd5e2ab679b2e11859140cc55aa1601bc7cf362a7ca7a118d25f`).
