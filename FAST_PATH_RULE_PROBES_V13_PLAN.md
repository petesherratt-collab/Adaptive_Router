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
