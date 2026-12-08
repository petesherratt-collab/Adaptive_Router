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
