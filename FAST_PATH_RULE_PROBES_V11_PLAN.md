# Rule probes V11: adopt the rule check's second program on a drop, with timing logs

**Status:** FROZEN 2026-12-10, before any race or program call on these shapes.

**Scope:** PROSPECTIVE, with planted faults.
- All four shapes are new (`fast_path_planned_bench_v20.py`): `gutter_cleaning`,
  `oven_cleaning`, `fence_painting` and `aquarium_cleaning`.
- The bench and its planted programs were frozen before the prose. The prose was written
  by the same writer model as V8 to V19, outside the race roster.
- All 144 texts were read by hand, and none was excluded.

## What changed since V10

1. **`adopt_second_on_drop` (on for this run).** When a program is dropped, the second
   program its rule check wrote is adopted at once if it passes three checks:
   - for an audit drop, it reproduces the audit's answer on the dropped job;
   - it passes every trial example and counterexample;
   - it passes every known rule case.

   If the second program is written only after the drop, it is tried then. It is then
   on probation and rule-checked like any adopted program. A model rewrite that finishes
   after another program was adopted is logged `NOT_NEEDED`. In V10 a rewrite took 14
   to 24 jobs after a drop to serve.
2. **Timing logs.** Each attempt records `started`, `written`, `checked` and
   `recorded`. Each drop records `at`, and each rule check records `started`,
   `second_written` and `finished`. Background tasks record when they were submitted,
   started and finished, and job rows record `started_at`.
3. **Bench.** Built as V19, with the fault jobs fixed before the prose:

| Shape | Planted fault | Fault jobs |
|---|---|---|
| `oven_cleaning` | with several ovens, 25% off every oven | 31 of 50, from job 7 |
| `gutter_cleaning` | only the first downpipe free, not two | 23 of 50, from job 8 |
| `fence_painting` | discount from the twentieth panel, not after it | 12 of 50, from job 12 |
| `aquarium_cleaning` | marine water test charged once, not per tank | 7 of 50, from job 14 |

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v20.py \
  --output fast_path_rule_probes_v11.jsonl --label rule_probes_v11 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --set adopt_second_on_drop=true \
  --probes 6 --arms R,P --jobs 50 --arrival immediate --plant
```

- The run covers 4 shapes × 50 jobs, with stream seed 20269693.
- The command is V10's, with the new bench and file names and
  `--set adopt_second_on_drop=true`. All other settings are as committed.

## Readings fixed in advance

**Primary 1: the checks**, scored with `score_rule_probe_drops_v3.py`. These are V10's
four conditions:

1. Every `RULE_PROBE` drop has at least one case. On each of its cases, the reference
   gives the answer the racers backed, not the program's.
2. On every `AUDIT_MISMATCH` drop, the reference on that job equals the audit's answer
   and not the served one.
3. Every adopted program wrong on gold over its stream is dropped, having served fewer
   than 3 wrong answers. This includes any adopted second program.
4. No excused audit was excused for a program wrong on that job.

The checks **WORKED** if all four hold and **FAILED** if any does not. A condition with
no case is **NOT TESTED**.

**Primary 2: recovery.** This is V10's fix criterion: for each shape whose planted
program is dropped, a replacement must serve a program answer within 15 jobs of the
drop. The drop's job is the audited job for an audit drop, or the last program-served
job before the drop for a rule-check drop. Recovery **WORKED** if every such shape meets
this, and **FAILED** if any does not.

**Secondary (descriptive, not criteria):**
- per shape: the replacement's source (second program or model rewrite), its jobs from
  the drop to first serving, and whether it is right on gold;
- from the timing logs: for each drop, the time from the drop to the replacement being
  recorded, and what it was spent on;
- any `NOT_NEEDED` or rejected second program;
- P against R on time and correctness. Planted wrong answers count against P;
- audits, calls and cost.

**Expectation, stated before the run (not a criterion):**
- Each planted program passes its trial and is dropped on an early fault job by a
  probation audit, with 1 or 2 wrong answers served.
- The second program is usually written within about 5 to 10 s of adoption. So it is
  ready at the drop, or adopted when written, and serves within about 1 to 7 jobs.
- So: checks WORKED and recovery WORKED. The likeliest failure is a second program that
  fails its gate, leaving the slow model rewrite.

## Cost and stop rules

- **Estimate: about $1.50.** V10 cost about $1.29.
- **Credit before the run:** about $16.61, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.

## Result (2026-12-10): recovery WORKED; checks FAILED (one planted program served 4 wrong answers)

The run completed with no stop. All frozen hashes were checked unchanged after the run.

**Primary 1: the checks FAILED, on condition 3 for one shape.**

| Shape | Planted trial | Dropped by | Wrong answers served | Condition 3 | Drop justified |
|---|---|---|---|---|---|
| `fence_painting` | 2 of 2 | probation audit | 1 (13) | held | yes |
| `gutter_cleaning` | 2 of 2 | probation audit | 2 (15, 16) | held | yes |
| `aquarium_cleaning` | 2 of 2 | probation audit | 2 (14, 16) | held | yes |
| `oven_cleaning` | 2 of 2 | probation audit | **4 (29, 31, 32, 33)** | **failed** | yes |

- Conditions 2 held (4 of 4 audit drops justified); conditions 1 and 4 had no case.
- Every replacement program is right on gold over its stream.
- **Why `oven_cleaning` failed: drop lag.** The timing logs show the drop takes effect
  5 to 10 s after the wrong answer, the time the audit race takes to agree. Queue waits
  for audits were 0 to 5 s.
  - On `oven_cleaning` the lag was 9.4 s, about 4 jobs. The planted program was adopted
    late (job 29) into the part of the stream where the fault bites on most jobs, so 4
    wrong answers went out before the drop.
  - On the other shapes the same lag cost 1 more wrong answer at most.
- The late adoption came from the model's first program, which passed its trial but
  failed its probes. The second attempt was adopted at job 28 and planted.

**Primary 2: recovery WORKED.** Every replacement was the rule check's second program,
and each served within 15 jobs of the audited job:

| Shape | Audited job | Drop lag | Drop to replacement recorded | Replacement first serves | Jobs after |
|---|---|---|---|---|---|
| `gutter_cleaning` | 15 | 5.3 s | 3.1 s | job 19 | 4 |
| `aquarium_cleaning` | 14 | 6.6 s | 2.6 s | job 18 | 4 |
| `oven_cleaning` | 29 | 9.4 s | 3.0 s | job 35 | 6 |
| `fence_painting` | 13 | 7.7 s | 9.4 s | job 21 | 8 |

- On three shapes the second program was ready at the drop and adopted in about 3 s.
- On `fence_painting` it was written 6 s after the drop and adopted when written (the
  `on_second` path).
- Each second program passed the audit job, the trial examples and the known rule cases,
  and its own rule check found 0 disagreements. None was rejected.
- On `fence_painting` a model rewrite finished later and was logged `NOT_NEEDED`, as
  intended.
- In V10, model rewrites took 14 to 24 jobs.

**What the timing logs show (descriptive):**
- **The time goes on checking, not writing.** Writing a program took 3 to 6 s, but trial
  and probes took 20 to 38 s (written to checked). That is why a model rewrite took as
  long as a first adoption in V10. The second-program path skips the probes.
- **The rule check is slower still.** From adoption, the second program was written in 6
  to 17 s, so it was never the check that dropped a planted program.
- **Worker contention was small.** Background queue waits were 0 to 5 s, mostly during
  probation.
- **A small fault found:** a model rewrite logged `NOT_NEEDED` still started a rule
  check (it stopped at once, `abandoned` before the second program, no calls). The
  check should not start for a program that was not adopted.

**Secondary (descriptive):**

| | R (race) | P (with planted programs) |
|---|---|---|
| Right | 200/200 | 191/200 |
| Median time | 1,310 ms | 1,181 ms |

- P took **0.90 of R's time (0.72 to 1.03)**, against 1.11 in V10 and 1.34 in V9.
  Correctness was **−4.5 points (−7.0 to −2.5)**. All 9 errors are planted-program
  answers.
- Program-served answers: 125 of 200, of which 116 were right. In the last five jobs per
  shape, P's median was 972 ms against R's 1,299.
- Attempts: 8 adopted (4 planted, 4 second programs), 1 rejected, 1 `NOT_NEEDED`.
- Audits: checked 73, inconclusive 7, mismatches 9 (all from planted programs).
- Calls: P 1,905, R 1,000.
- **Cost:** credit fell from $16.61 to $15.42, about $1.19, against an estimate of $1.50.

**Expectation:** partly right.
- Recovery worked, within 4 to 8 jobs (predicted 1 to 7).
- Checks were predicted to work. One planted program served 4 wrong answers, on a shape
  where it was adopted late into a dense run of fault jobs.

**What this shows, and what it does not:**
1. **Adopting the second program fixes recovery.** Replacements served 4 to 8 jobs after
   the wrong answer, against 14 to 24 in V10. All were right on gold.
2. **The limit on wrong answers is the audit's latency.** Under back-to-back arrival a
   wrong program keeps serving for 5 to 10 s, the time the audit race needs. A fault that
   bites on most jobs can serve 3 or more wrong answers in that time.
   - Across V9 to V11, 10 of 11 planted programs that served were caught within 2 wrong
     answers.
   - Ways to close the gap: hold answers during probation until the audit agrees (which
     costs speed), or decide an audit as soon as a quorum agrees.
3. Probes dominate adoption time (20 to 38 s). That is a cost on every first adoption,
   not only after a drop.

Files: `fast_path_rule_probes_v11.jsonl` (`593743afa15895a9748192eb3e6160fb527bce3ecb19849c6168b063803faf0a`) and
`fast_path_rule_probes_v11_analysis.json` (`432055dbfaa83142f5ab2d35321713ded7dcc7640c45e4c1cc5c85b85a83b351`).
