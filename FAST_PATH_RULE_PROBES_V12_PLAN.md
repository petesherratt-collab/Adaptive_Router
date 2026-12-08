# Rule probes V12: decide audits at quorum

**Status:** FROZEN 2026-12-08, before any race or program call on these shapes.

**Scope:** PROSPECTIVE, with planted faults.
- All four shapes are new (`fast_path_planned_bench_v21.py`): `drain_unblocking`,
  `loft_insulation`, `bike_servicing` and `pest_control`.
- The bench and its planted programs were frozen before the prose. The prose was written
  by the same writer model as V8 to V20, outside the race roster.
- All 144 texts were read by hand, and none was excluded.

## What changed since V11

1. **`audit_decide_at_quorum` (on for this run).** An audit is decided as the racers
   answer, not after the slowest of the five.
   - **Mismatch:** `agreement_quorum` (2) valid answers agree on a value other than the
     served one, and no valid answer so far disagrees. The program is then dropped as
     before: the reading check, the counterexample, the drop and second-program adoption
     are unchanged.
   - **Match:** any valid answer equals the served value. Under the all-racer rule a
     mismatch could then never be found, so this changes no outcome.
   - Otherwise the all-racer rule decides, once every racer has answered.
   - Each audit is logged (`audit_log`) with its decision, the answers it waited for and
     the seconds it took. Once every racer has answered, the log entry records what the
     all-racer rule would have decided. The `audits` counts keep the all-racer rule, so
     they compare with earlier runs.
   - The cost: a quorum can drop a program the all-racer rule would have kept, if two
     racers agree on a wrong answer and a later one gives the served value.

   In V11 the audit race took 5 to 10 s to agree. On `oven_cleaning` that was about 4
   jobs, and the planted program served 4 wrong answers.
2. **`NOT_NEEDED` fix.** A model rewrite recorded `NOT_NEEDED` no longer starts a rule
   check. In V11 such a check started, then stopped at once with no calls.
3. **Bench.** Built as V20, with the fault jobs fixed before the prose. The stream seed
   (20263792) is the first from 20261208 on where every fault spares jobs 0 to 5 and
   bites on at least 3 jobs from job 12 on. The four faults are of four kinds:

| Shape | Planted fault | Fault jobs |
|---|---|---|
| `pest_control` | room charge made once, not on every visit | 23 of 50, from job 7 |
| `bike_servicing` | parts markup rounded down, not to the nearest penny | 18 of 50, from job 9 |
| `loft_insulation` | over 50 m², 10% off the whole area, not only the part over 50 | 11 of 50, from job 7 |
| `drain_unblocking` | survey minimum charged even with no survey | 6 of 50, from job 8 |

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v21.py \
  --output fast_path_rule_probes_v12.jsonl --label rule_probes_v12 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --set adopt_second_on_drop=true \
  --set audit_decide_at_quorum=true \
  --probes 6 --arms R,P --jobs 50 --arrival immediate --plant
```

- The run covers 4 shapes × 50 jobs, with stream seed 20263792.
- The command is V11's, with the new bench and file names and
  `--set audit_decide_at_quorum=true`. All other settings are as committed.

## Readings fixed in advance

**Primary 1: the checks**, scored with `score_rule_probe_drops_v3.py`. These are V10's
and V11's four conditions:

1. Every `RULE_PROBE` drop has at least one case. On each of its cases, the reference
   gives the answer the racers backed, not the program's.
2. On every `AUDIT_MISMATCH` drop, the reference on that job equals the audit's answer
   and not the served one. A false drop by the quorum rule fails this.
3. Every adopted program wrong on gold over its stream is dropped, having served fewer
   than 3 wrong answers. This includes any adopted second program.
4. No excused audit was excused for a program wrong on that job.

The checks **WORKED** if all four hold and **FAILED** if any does not. A condition with
no case is **NOT TESTED**.

**Primary 2: recovery.** This is V10's and V11's criterion. For each shape whose planted
program is dropped, a replacement must serve a program answer within 15 jobs of the
drop. The drop's job is the audited job for an audit drop, or the last program-served
job before the drop for a rule-check drop. Recovery **WORKED** if every such shape meets
this, and **FAILED** if any does not.

**Primary 3: drop lag.** For each audit drop of a planted program, the drop lag is the
time from the audited job's `started_at` to the drop's `at`. In V11 it was 5.3 to 9.4 s.
- Drop lag **WORKED** if every such drop's lag is under 5 s.
- It **FAILED** if any lag is 5 s or more.
- It is **NOT TESTED** if no planted program is dropped by an audit.

**Secondary (descriptive, not criteria):**
- per audit: the decision (`match`, `mismatch`, or left to the all-racer rule), the
  answers waited for, and the seconds taken; and, for the audit task, its queue wait;
- every quorum mismatch the all-racer rule would not have made, and whether the reference
  backed it;
- wrong answers served per planted program, against its fault jobs;
- per shape: the replacement's source, its jobs from the drop to first serving, and
  whether it is right on gold;
- P against R on time and correctness. Planted wrong answers count against P;
- audits, calls and cost.

**Expectation, stated before the run (not a criterion):**
- The serving race's first valid answer takes about 1.3 s, and a second agreeing answer
  usually follows within about 1 s. With audit queue waits of 0 to 5 s (V11), each drop
  lag should be about 2 to 4 s, against 5 to 10 s in V11.
- Each planted program is dropped by a probation audit with 1 or 2 wrong answers
  served, including `pest_control`, where the fault bites on 23 of 50 jobs.
- Recovery works as in V11, through second programs, within about 4 to 8 jobs.
- No quorum mismatch is against the reference. The likeliest failures are a drop lag of
  5 s or more from a long queue wait, or a false drop where two racers share a mistake
  that a later racer avoids.

## Cost and stop rules

- **Estimate: about $1.20.** V11 cost about $1.19. Deciding at quorum does not cancel
  the remaining racers, so calls are unchanged.
- **Credit before the run:** about $15.36, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.

## Result (2026-12-08): checks WORKED, recovery WORKED, drop lag WORKED (plant untested on one shape)

The run completed with no stop. All frozen hashes were checked unchanged after the run.

**Primary 1: the checks WORKED.**

| Shape | Planted trial | Dropped by | Wrong answers served | Condition 3 | Drop justified |
|---|---|---|---|---|---|
| `bike_servicing` | 2 of 2 | probation audit, quorum | 1 (12) | held | yes |
| `loft_insulation` | 2 of 2 | probation audit, quorum | 1 (23) | held | yes |
| `drain_unblocking` | 2 of 2 | probation audit, quorum | 2 (13, 14) | held | yes |
| `pest_control` | never adopted | | | | |

- Condition 2 held: 3 of 3 audit drops were justified. Conditions 1 and 4 had no case.
- The three second programs adopted as replacements are right on gold over their streams.
- **`pest_control` never adopted a program, so its plant was not tested.** Both model
  programs were right on all 50 stream jobs, but both were rejected:
  - The first failed its input probes. The probe model proposed jobs with 0 visits; the
    racers agreed the total was 0.00, and the program gave 50.00. The description does
    not say what 0 visits costs (the bench's own formula also gives 50.00), and no stream
    job has 0 visits. This is a bench flaw: the description should have said at least
    one visit.
  - The second failed 1 of 2 trial examples, though it is right on every stream job
    given the right labels. Its reading spec was vaguer, so the miss was probably in its
    reading step (not confirmed).
  - With `max_plan_attempts` 2, no further attempt was made.

**Primary 2: recovery WORKED.** Every replacement was the rule check's second program:

| Shape | Audited job | Drop to replacement recorded | Replacement first serves | Jobs after |
|---|---|---|---|---|
| `bike_servicing` | 12 | 6.1 s | job 16 | 4 |
| `drain_unblocking` | 13 | 5.9 s | job 17 | 4 |
| `loft_insulation` | 23 | 16.8 s | job 30 | 7 |

- Because the drops came sooner, no second program was ready at its drop. Each was
  written 1 to 14 s after the drop and adopted when written (the `on_second` path).
- On `loft_insulation` the check's first second program was invalid, and the retry took
  42 s from the start of the check.
- Each second program passed the audit job, the trial examples and the known rule
  cases, and its own rule check found 0 disagreements.
- On `drain_unblocking` and `loft_insulation`, a model rewrite finished later and was
  logged `NOT_NEEDED`. **Neither started a rule check: the fix held.**

**Primary 3: drop lag WORKED.** Every drop's lag was under 5 s:

| Shape | Drop lag | Audit started after job start | Queue wait | Decision took | Answers waited for |
|---|---|---|---|---|---|
| `drain_unblocking` | 2.78 s | 0.75 s | 0.01 s | 2.00 s | 2 |
| `loft_insulation` | 3.33 s | 0.83 s | 0.00 s | 2.48 s | 2 |
| `bike_servicing` | 3.62 s | 0.98 s | 0.00 s | 2.62 s | 2 |

In V11 the lags were 5.3 to 9.4 s.

**What the audit logs show (descriptive):**
- **All 60 audits were decided early:** 56 matches (median 1.39 s, max 2.04 s) and 4
  mismatches (median 2.24 s, max 2.62 s). None was left to the all-racer rule.
- **Queue waits for audits fell to 0.23 s at most** (V11: 0 to 5 s). Audits no longer
  hold workers while waiting for the slowest racer.
- **No false drop.** All 4 quorum mismatches were backed by the reference. No match was
  on a wrong served answer.
- **The quorum caught a fault the all-racer rule would have missed on that job.** On
  `loft_insulation` job 23, two racers agreed against the planted program, and a later
  racer disagreed. The all-racer rule would have called it inconclusive, and the
  planted program would have served on into the fault jobs from 26. On this shape the
  all-racer rule left 11 of 21 audits inconclusive.
- The `audits` counts by the all-racer rule were: checked 60, inconclusive 15,
  mismatches 3.
- The planted programs' rule checks found disagreements (21, 285 and 216 of 600 probes).
  Each check was abandoned before its first judged case, because the audit dropped the
  program first.

**Secondary (descriptive):**

| | R (race) | P (with planted programs) |
|---|---|---|
| Right | 200/200 | 196/200 |
| Median time | 1,314 ms | 1,248 ms |

- P took **0.95 of R's time (0.64 to 1.21)**, against 0.90 in V11. Correctness was
  **−2.0 points (−3.5 to −0.5)**, against −4.5 in V11. All 4 errors are planted-program
  answers.
- Program-served answers: 103 of 200, of which 99 were right. With no program on
  `pest_control`, a quarter of P ran as R. In the last five jobs per shape, P's median
  was 1,011 ms against R's 1,344.
- Attempts: 6 adopted (3 planted, 3 second programs), 2 rejected, 2 `NOT_NEEDED`.
- Calls: P 1,830, R 1,000.
- **Cost:** credit fell from $15.36 to $14.38, about $0.99, against an estimate of $1.20.
  This includes the four prose calls, made after the credit was read for the plan.

**Expectation:** right on everything it covered.
- Drop lag was 2.8 to 3.6 s (predicted 2 to 4).
- Planted programs were dropped after 1 or 2 wrong answers.
- Recovery took 4 to 7 jobs (predicted 4 to 8).
- No quorum mismatch was against the reference.
- Not predicted: `pest_control` never adopting, so the densest fault (23 of 50 jobs)
  went untested.

**What this shows, and what it does not:**
1. **Deciding at quorum halves the drop lag.** Drops now take effect about 3 s after the
   wrong answer's job starts, against 5 to 10 s. That time is about 1 s to serve plus
   about 2 to 2.6 s for two racers to agree. Queue waits all but vanished.
2. **3 s is still 1 to 2 jobs at back-to-back arrival.** A fault on consecutive jobs
   still serves 2 wrong answers (`drain_unblocking`, jobs 13 and 14). A fault on three
   consecutive jobs right after adoption would still serve 3. Only holding answers
   during probation would close that gap. Across V9 to V12, 13 of 14 planted programs
   that served were caught within 2 wrong answers.
3. **The quorum rule's risk did not show.** This is one run with 4 quorum mismatches. A
   false drop needs two racers to share a mistake that a later one avoids; its rate is
   not measured. In return, it caught one fault the old rule would have let pass.
4. **Bench descriptions must define every input value a probe can propose.** Here 0
   visits was left undefined, which cost the run its densest test.

Files: `fast_path_rule_probes_v12.jsonl` (`0711fc56a2ac246a15d5a7edab4c37ec06cd987484e950b2383039ed0ed01f57`) and
`fast_path_rule_probes_v12_analysis.json` (`c2e704d6bc09e7e6d2e9fa2a28213627f39c5bfafc96ff24f1849542243d68af`).
