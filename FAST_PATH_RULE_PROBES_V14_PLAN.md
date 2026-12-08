# Rule probes V14: hold program answers during probation

**Status:** FROZEN 2026-12-08, before the run.

**Scope:** a REPEAT on V13's bench (`fast_path_planned_bench_v22.py`), with planted
faults. It is not prospective on unseen shapes.
- The streams, planted programs, fault jobs and prose are V13's, so the results compare
  directly.
- The one change is `probation_hold`.

## What changed since V13

**`probation_hold` (on for this run).** A program answer on probation (its first
`probation_jobs`, 10, answers) is not returned until its audit decides.
- The audit's race starts alongside the program, not after it.
- **Match:** the program's answer is served (route `program`).
- **Mismatch:** the audit's agreed answer is served instead (route `held_audit`, with
  the program's answer kept as `program_value`). The program is dropped, and the second
  program is tried in the background.
- **Excused by the reading check:** the program's answer is served and the program
  stays.
- After probation, the 25% audit sample runs in the background as before.

Audits are still decided at quorum (`audit_decide_at_quorum`). In V12 and V13, drops came
2.4 to 3.6 s after the wrong answer's job started, and two consecutive fault jobs at
adoption served 2 wrong answers.

Also fixed: an excused audit decided at quorum, before every racer had answered, would
have raised an error. Neither V12 nor V13 met that case. Tests: 750 pass.

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v22.py \
  --output fast_path_rule_probes_v14.jsonl --label rule_probes_v14 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --set adopt_second_on_drop=true \
  --set audit_decide_at_quorum=true --set probation_hold=true \
  --probes 6 --arms R,P --jobs 50 --arrival immediate --plant
```

- The run covers 4 shapes × 50 jobs, with stream seed 20263792.
- The command is V13's, with new file names and `--set probation_hold=true`.

## Readings fixed in advance

**Primary 1: the checks**, scored with `score_rule_probe_drops_v3.py`. These are V13's
four conditions:

1. Every `RULE_PROBE` drop has at least one case. On each of its cases, the reference
   gives the answer the racers backed, not the program's.
2. On every `AUDIT_MISMATCH` drop, the reference on that job equals the audit's answer
   and not the served one.
3. Every adopted program wrong on gold over its stream is dropped, having served fewer
   than 3 wrong answers. This includes any adopted second program.
4. No excused audit was excused for a program wrong on that job.

The checks **WORKED** if all four hold and **FAILED** if any does not. A condition with
no case is **NOT TESTED**. A replaced answer (`held_audit`) is not a program-served
answer, so the scorer does not count it as one.

**Primary 2: held answers.**
- No planted program serves a wrong answer (route `program`) while on probation.
- Every `held_audit` answer is right on gold.

This primary **WORKED** if both hold. It **FAILED** if either does not. It is **NOT
TESTED** if no planted program meets a fault job during its probation.

**Primary 3: recovery.** This is V13's criterion. For each shape whose planted program is
dropped, a replacement must serve a program answer within 15 jobs of the audited job.
Recovery **WORKED** if every such shape meets this, and **FAILED** if any does not.

**Secondary (descriptive, not criteria):**
- **The hold's cost:**
  - on jobs served by a program on probation, P's median time against R's median on the
    same jobs, in V14 and in V13;
  - the hold's wait (audit log `seconds`) for matches and mismatches;
  - P against R overall on time and correctness, in V14 and in V13;
- the `program_correct` of each `held_audit` row (was the held answer wrong);
- wrong answers per planted program in V14 against V13;
- per audit: the decision and seconds, and any quorum mismatch the all-racer rule would
  not have made, with the reference's verdict;
- per shape: the replacement's source and its jobs to first serving;
- audits, calls and cost.

**Expectation, stated before the run (not a criterion):**
- Each planted program meets its first fault job on probation, as in V13. The held answer
  is replaced by the audit's (right) answer, so planted programs serve **0** wrong
  answers (V13: 1, 2, 1, 1). P is 200/200 unless some other program is wrong.
- Recovery works through second programs within about 2 to 6 jobs.
- **Cost:**
  - A held match waits for the first racer to give the program's answer. That is about
    R's time, so on probation P runs at about R's speed (V13: faster).
  - A mismatch waits for two racers, about 2 s.
  - P's overall time ratio rises from V13's 0.85 to about 0.88 to 0.95. Ten of a
    shape's 30 to 37 program jobs are held.
- **The likeliest failure** is a false quorum mismatch, where two racers share a
  mistake. A held right answer would then be replaced by a wrong one. Condition 2 and
  primary 2 would both show it.

## Cost and stop rules

- **Estimate: about $1.00.** V13 cost $1.00. Starting the audit race early adds no calls
  on probation, where every answer is audited anyway.
- **Credit before the run:** about $12.92, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.
