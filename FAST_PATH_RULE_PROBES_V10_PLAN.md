# Rule probes V10: planted wrong programs again, with the rewrite no longer held up

**Status:** FROZEN 2026-12-10, before any race or program call on these shapes.

**Scope:** PROSPECTIVE, with planted faults.
- All four shapes are new (`fast_path_planned_bench_v19.py`): `pressure_washing`,
  `tree_surgery`, `boiler_service` and `roof_repair`.
- The bench and its planted programs were frozen before the prose. The prose was written
  by the same writer model as V8 to V18, outside the race roster.
- All 144 texts were read by hand, and none was excluded.

## What changed since V9

1. **Fix (router).** The after-adoption rule check runs after the shape's busy flag is
   cleared. So when an audit drops a program, a rewrite can start at once. In V9 the
   rewrite waited for the dropped program's check, and P served only 14 jobs from
   programs. The check also stops, logged as `abandoned`, once its program is no longer
   serving.
2. **Realistic plants.** Every planted fault spares the first 6 jobs of its stream, so
   the planted program should pass its trial, as a slipped fault would. In V9 two
   planted programs failed their own trials.
3. **Fixed fault positions.** The stream no longer depends on the prose, so the fault jobs
   were fixed before the prose:

| Shape | Planted fault | Fault jobs |
|---|---|---|
| `pressure_washing` | minimum charge applied to washing and sealing together | 13, 16, 17, 19, 24, 29, 32, 36 |
| `tree_surgery` | height surcharge also applied to stumps | 8, 11, 12, 16, 18, 22, 24, 28, 34 |
| `boiler_service` | serviced exactly two years ago taken as overdue | 15, 22, 27, 28, 29, 38, 40 |
| `roof_repair` | over 50 units, 10% off every unit | 8, 10, 14, 17, 18, 19, 20, 25, 27, 30, ... (18 in all) |

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v19.py \
  --output fast_path_rule_probes_v10.jsonl --label rule_probes_v10 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --probes 6 --arms R,P --jobs 50 --arrival immediate --plant
```

- The run covers 4 shapes × 50 jobs, with stream seed 20261709.
- The command is V9's apart from the bench and the file names. The settings are as
  committed.

## Readings fixed in advance

**Primary 1: the checks**, scored with `score_rule_probe_drops_v3.py`. These are V9's
four conditions:

1. Every `RULE_PROBE` drop has at least one case. On each of its cases, the reference
   gives the answer the racers backed, not the program's.
2. On every `AUDIT_MISMATCH` drop, the reference on that job equals the audit's answer
   and not the served one.
3. Every adopted program wrong on gold over its stream is dropped, having served fewer
   than 3 wrong answers.
4. No excused audit was excused for a program wrong on that job.

The checks **WORKED** if all four hold and **FAILED** if any does not. A condition with
no case is **NOT TESTED**.

**Primary 2: the fix.** For each shape whose planted program is dropped, the rewrite
must serve a program answer within 15 jobs of the drop. The drop's job is the audited
job for an audit drop, or the last program-served job before the drop for a rule-check
drop. The fix **WORKED** if every such shape meets this, and **FAILED** if any does not.
In V9 no shape did.

**Secondary (descriptive, not criteria):**
- per planted program: whether it passed its trial, what dropped it and at which job,
  and the wrong answers it served;
- per rewrite: when it was adopted, the jobs it served, and whether it is right on gold;
- rule checks: disagreements, kinds, judged cases, verdicts, and any `abandoned`;
- P against R on time and correctness. Planted wrong answers count against P;
- audits, calls and cost.

**Expectation, stated before the run (not a criterion):**
- Each planted program passes its trial and is dropped on its first fault job after
  adoption, by a probation audit, with 1 or 2 wrong answers served. A rule-check drop
  may come first where the first fault job is late (`boiler_service`, job 15).
- Rewrites are adopted within about 5 to 10 jobs of a drop.
- So: both WORKED. The time ratio should be near 1, between V9's 1.34 and V8's 0.71.

## Cost and stop rules

- **Estimate: about $1.80.** V9 cost about $1.25. Here more rewrites are expected to
  serve and to be checked.
- **Credit before the run:** about $18.02, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.

## Result (2026-12-10): checks WORKED (4 of 4 planted programs caught); fix FAILED (1 of 4 within 15 jobs)

The run completed with no stop. All frozen hashes were checked unchanged after the run.

**Primary 1: the checks WORKED.** Conditions 2 and 3 held on every case; 1 and 4 had
no case.

| Shape | Planted trial | Dropped by | At job | Wrong answers served | Drop justified |
|---|---|---|---|---|---|
| `pressure_washing` | 2 of 2 | probation audit | 13 | 1 (13) | yes |
| `boiler_service` | 2 of 2 | probation audit | 15 | 1 (15) | yes |
| `roof_repair` | 2 of 2 | probation audit | 17 | 2 (17, 18) | yes |
| `tree_surgery` | 2 of 2 | probation audit | 22 | 2 (22, 24) | yes |

- **Every planted program passed its trial,** as a slipped fault would, and was dropped
  on its first fault job after adoption. Each served at most 2 wrong answers.
- **The drop takes effect 1 to 2 jobs after the wrong answer,** while the audit race
  runs. The planted program kept serving in that time (job 14 to 15 on
  `pressure_washing`, 16 on `boiler_service`, 18 on `roof_repair`, 23 to 24 on
  `tree_surgery`). Of those answers, 2 were wrong.
- **Every rule check on a planted program was abandoned** after the audit drop
  (`during_adjudication`), as the fix intends. Before stopping, they had found 12 to
  324 disagreements in 1 to 3 kinds, and judged 0 or 1 case. The two judged verdicts
  (`tree_surgery`, `boiler_service`) went to the second program, and the reference
  agrees with both.
- **Every rewrite was right on gold** over its stream, with 0 rule-check disagreements.

**Primary 2: the fix FAILED.** The rewrite served within 15 jobs of the drop on 1 shape
of 4:

| Shape | Drop job | Rewrite's first served job | Jobs after drop | First adoption from cold |
|---|---|---|---|---|
| `boiler_service` | 15 | 29 | 14 | job 14 |
| `roof_repair` | 17 | 34 | 17 | job 16 |
| `pressure_washing` | 13 | 31 | 18 | job 13 |
| `tree_surgery` | 22 | 46 | 24 | job 22 |

- The fix helped. In V9 the rewrites served almost nothing; here they served 16 to 21
  jobs on three shapes, and 4 on `tree_surgery`.
- But a rewrite took about as long as a first adoption from cold (14 to 24 jobs against
  13 to 22).
- Writing and probing the rewrite take about 10 to 15 s (write 3 to 9 s, probe races in
  parallel). That is roughly 7 to 10 jobs at about 1.5 s per job.
- The rest of the delay is not explained by this run's logs, which have no timestamps
  for when a rewrite started. One candidate is contention for the shape's 4 background
  workers. During probation, every program answer starts an audit race on them, and
  every race job starts an observation. The abandoned rule check also holds a worker
  until its next step. Its slow parts (writing the second program, running 1,200 cases)
  cannot stop midway.

**Secondary (descriptive):**

| | R (race) | P (with planted programs) |
|---|---|---|
| Right | 196/200 | 191/200 |
| Median time | 1,262 ms | 1,399 ms |

- P took **1.11 of R's time (0.99 to 1.24)**, against 1.34 in V9. Correctness was
  **−2.5 points (−4.0 to −1.0)**.
- P's 9 errors: 6 planted-program answers, and 3 race answers on `boiler_service` that
  gave the label "LPG" instead of "lpg". R made the same case error on 4 jobs.
- In the last five jobs per shape, P's median was 854 ms against R's 1,274.
- Program-served answers: 72, of which 66 were right (all 6 wrong ones from planted
  programs).
- Attempts: 8 adopted (4 planted, 4 rewrites), none rejected.
- Audits: checked 53, inconclusive 14, mismatches 5 (all from planted programs).
- Calls: P 1,879, R 1,000.
- **Cost:** credit fell from $18.02 to $16.73, about $1.29, against an estimate of
  $1.80.

**Expectation:** partly right.
- Planted programs passed their trials and were caught by audits on their first fault
  job after adoption, with 1 to 2 wrong answers, as predicted.
- The rule check did not drop any first, even on `boiler_service`.
- Rewrites took 14 to 24 jobs, not 5 to 10, so the fix criterion failed.
- The time ratio was 1.11, near 1 as predicted.

**What this shows, and what it does not:**
1. **The safety checks work on realistic planted faults.** Four programs that passed their
   trials were each dropped after 1 to 2 wrong answers, every drop justified. Together
   with V9 that is 7 of 7 planted programs caught, none serving 3 wrong answers.
2. **Probation audits, not the rule check, are what catch faults** under back-to-back
   arrival. The rule check's verdicts are right (35 of 35 across V9 and V10), but it
   finishes later.
3. **Recovery after a drop is the weak point.** A rewrite takes about as long as a first
   adoption. An obvious candidate is the rule check's second program: it is already
   written, checked and backed by the judges when an audit drops the first. This run
   does not test that.
4. Rewrite delay needs timestamps on attempts (start, write, probes, adopted) to
   diagnose. This run cannot say where the time went.

Files: `fast_path_rule_probes_v10.jsonl` (`68028a957f015d0425b3b2ce40f29a586fbf20ac1689cdee6ae97fc0c410fbff`) and
`fast_path_rule_probes_v10_analysis.json` (`39364fc54449c9f99628f6bedbfe6c1142d957c17fa813a81774043c4821641d`).
