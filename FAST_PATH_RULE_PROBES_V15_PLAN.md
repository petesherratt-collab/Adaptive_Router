# Rule probes V15: hold written programs on probation, not second programs

**Status:** FROZEN 2026-12-08, before the run.

**Scope:** a REPEAT on V13's and V14's bench (`fast_path_planned_bench_v22.py`), with
planted faults. It is not prospective on unseen shapes. The streams, planted programs,
fault jobs and prose are the same, so the results compare directly with V13 (no hold)
and V14 (every probation answer held).

## What changed since V14

**`hold_second_programs` (off for this run).**
- A program written by the model (including each planted one) is held on probation as
  in V14. Each answer of its first 10 waits for its quorum audit, and a wrong one is
  replaced by the audit's answer.
- A second program adopted on a drop is **not held**. It is still audited on every
  probation answer, in the background as before V14, and dropped on a mismatch.
- Probation stays 10 answers for every program.

Why: in V14 second programs were 36 of the 59 held jobs. Held jobs took 1,429 ms against
994 ms unheld, and P's overall time ratio rose from 0.85 (V13) to 1.00. Second programs
pass the audited job, the trial examples and counterexamples, and the known rule cases
before they serve. All 15 adopted in V11 to V14 were right on gold. Tests: 752 pass.

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v22.py \
  --output fast_path_rule_probes_v15.jsonl --label rule_probes_v15 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --set adopt_second_on_drop=true \
  --set audit_decide_at_quorum=true --set probation_hold=true \
  --set hold_second_programs=false \
  --probes 6 --arms R,P --jobs 50 --arrival immediate --plant
```

- The run covers 4 shapes × 50 jobs, with stream seed 20263792.
- The command is V14's, with new file names and `--set hold_second_programs=false`.

## Readings fixed in advance

**Primary 1: the checks**, scored with `score_rule_probe_drops_v3.py`. These are V14's
four conditions:

1. Every `RULE_PROBE` drop has at least one case. On each of its cases, the reference
   gives the answer the racers backed, not the program's.
2. On every `AUDIT_MISMATCH` drop, the reference on that job equals the audit's answer
   and not the served one.
3. Every adopted program wrong on gold over its stream is dropped, having served fewer
   than 3 wrong answers. This includes every second program, now unheld.
4. No excused audit was excused for a program wrong on that job.

The checks **WORKED** if all four hold and **FAILED** if any does not. A condition with
no case is **NOT TESTED**.

**Primary 2: held answers.** This is V14's.
- No planted program serves a wrong answer (route `program`) while on probation.
- Every `held_audit` answer is right on gold.

This primary **WORKED** if both hold. It **FAILED** if either does not. It is **NOT
TESTED** if no planted program meets a fault job during its probation.

**Primary 3: recovery.** This is V14's. For each shape whose planted program is dropped,
a replacement must serve a program answer within 15 jobs of the drop's job. That is the
audited job for an audit drop, or the last program-served job before the drop for a
rule-check drop. Recovery **WORKED** if every such shape meets this, and **FAILED** if
any does not.

**Primary 4: the speed won back.** Take the jobs served by second programs on probation,
pooled over shapes. V14 (held): 36 jobs, P median 1,432 ms against R's 1,340 ms on the
same jobs. V13 (no hold): 40 jobs, 1,070 ms against 1,336 ms.
- It **WORKED** if P's median on those jobs is below R's median on the same jobs.
- It **FAILED** if it is not.
- It is **NOT TESTED** if fewer than 10 such jobs occur.

**Secondary (descriptive, not criteria):**
- P against R overall on time and correctness, beside V13 (0.85, −2.5) and V14 (1.00,
  −0.5);
- P's median on held and unheld probation jobs, and after probation;
- any second program that serves a wrong answer, and any second-program audit mismatch;
- wrong answers per planted program, beside V13 and V14;
- per audit: the decision and seconds, held or not, and any quorum mismatch the
  all-racer rule would not have made, with the reference's verdict;
- audits, calls and cost.

**Expectation, stated before the run (not a criterion):**
- **Correctness as in V14.** Planted programs that meet a fault on probation serve 0
  wrong answers, and second programs are right on gold. A planted program whose
  probation holds no fault can still serve one wrong answer later (V14:
  `drain_unblocking` job 28).
- **Speed:** second-program probation jobs run at about V13's unheld speed, about 0.75
  of R's. P's overall time ratio falls to about 0.88 to 0.93. Held jobs remain on the
  planted programs' probations (V14: 23 jobs).
- **The likeliest failure:** a second program wrong on a probation job. Unheld, it would
  serve 1 to 2 wrong answers before its background audit dropped it. Condition 3 would
  hold, but the gain would come at some correctness. None of the 15 to date was wrong.

## Cost and stop rules

- **Estimate: about $1.00.** V14 cost about $1.14, possibly with other use included.
  Calls should be about the same, since every probation answer is still audited.
- **Credit before the run:** about $11.77, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.
