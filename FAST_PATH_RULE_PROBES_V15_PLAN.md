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

## Result (2026-12-08): all four primaries WORKED; P 200/200 at 0.82 of R's time

The run completed with no stop. All frozen hashes were checked unchanged after the run.

**Primary 1: the checks WORKED.**

| Shape | Planted adopted before job | First fault (probation job) | Wrong answers served (V13 / V14) | Drop justified |
|---|---|---|---|---|
| `pest_control` | 12 | 12 (1st) | **0** (1 / 0) | yes |
| `drain_unblocking` | 13 | 13 (1st) | **0** (1 / 1) | yes |
| `bike_servicing` | 14 | 15 (2nd) | **0** (2 / 0) | yes |
| `loft_insulation` | 17 | 23 (7th) | **0** (1 / 0) | yes |

- Condition 2 held: 4 of 4 audit drops were justified. Condition 3 held: no adopted
  program served a wrong answer. Conditions 1 and 4 had no case.
- The four second programs are right on gold over their streams. Their background
  probation audits found no mismatch.

**Primary 2: held answers WORKED.**
- Every planted program met its first fault on probation.
- Each wrong answer was held, and the audit's answer was served instead. All 4
  `held_audit` answers are right on gold.
- This time `drain_unblocking` was adopted before job 13, so its fault fell on
  probation. In V14 it was adopted before 16, and its first fault (28) came after.

**Primary 3: recovery WORKED.**

| Shape | Drop's job | Replacement first serves | Jobs after |
|---|---|---|---|
| `bike_servicing` | 15 | 17 | 2 |
| `pest_control` | 12 | 15 | 3 |
| `drain_unblocking` | 13 | 17 | 4 |
| `loft_insulation` | 23 | 35 | 12 |

- On `loft_insulation`, the rule check's first second program was invalid, as in V12.
  The retry was written 31.9 s after the drop and adopted 3 s later.
- A model rewrite started at the drop finished trial and probes 39.6 s after it, and was
  logged `NOT_NEEDED`. So 12 jobs is within the 15-job limit, but recovery here hangs on
  the second program being valid at the first try.

**Primary 4: the speed won back WORKED.** On the 40 jobs served by second programs on
probation, P's median was **951 ms against R's 1,388 ms** on the same jobs.
- V14 (held): 1,432 ms against 1,340 ms.
- V13 (no hold): 1,070 ms against 1,336 ms.

**Secondary (descriptive):**

| | V13 (no hold) | V14 (all held) | V15 (written programs held) |
|---|---|---|---|
| P right | 195/200 | 199/200 | **200/200** |
| P/R time | 0.85 (0.78 to 0.89) | 1.00 (0.86 to 1.14) | **0.82 (0.70 to 1.04)** |
| Correctness vs R | −2.5 | −0.5 | **0.0** |
| Held jobs | 0 | 59 | 11 |
| Planted wrong answers served | 5 | 1 | 0 |

- The 95% interval on V15's time ratio is wide and reaches 1.04. The point estimate
  falls below V13's, but V15 alone does not show P faster than R at 95%.
- On all probation jobs (held and unheld), P's median was 1,019 ms against R's 1,394
  (0.73). V14: 1.07. V13: 0.74.
- Held matches waited a median of 0.27 s beyond the program's answer (V14: 0.45 s).
  Held mismatches took 1.4 to 3.1 s in all.
- Audits: 68 decided at quorum (64 matches, 4 mismatches). As in V12 and V14, the
  `loft_insulation` job-23 mismatch would have been inconclusive under the all-racer
  rule; the reference backed it. No false drop. Across V12 to V15, all 16 quorum
  mismatches were backed by the reference.
- Attempts: 8 adopted (4 planted, 4 second programs), 3 `NOT_NEEDED`.
- Calls: P 1,933, R 1,000.
- **Cost:** credit fell from $11.77 to $10.63, about $1.14, against an estimate of $1.00.

**Expectation:** right, and better on correctness than allowed for.
- Second-program probation jobs ran at about V13's unheld speed (0.69 of R's).
- The overall ratio, 0.82, fell below the predicted 0.88 to 0.93, since only 11 jobs
  were held.
- No planted program served a wrong answer. Every first fault fell on probation, so the
  case of a fault after probation (V14's one wrong answer) did not arise.

**What this shows, and what it does not:**
1. **Holding only written programs keeps the hold's protection and gives back the
   speed.**
   - On these streams, planted programs served 0 wrong answers, as in V14.
   - P ran at 0.82 of R's time, against 1.00 with every program held and 0.85 with none.
   - Second programs were audited on every probation answer without being held, and
     none was wrong. That makes 19 of 19 right on gold across V11 to V15.
2. **The hold covers only faults that bite on probation.** A fault first biting after
   probation is left to the 25% sample and the rule check, as V14 showed. Whether a
   planted program meets its fault on probation depended here on when it was adopted.
3. **Recovery can still be slow when a second program comes out invalid.** On
   `loft_insulation` it took 12 jobs. That shape's second program was invalid at the
   first try in two of four runs.
4. **This is a repeat on known shapes.** Its strength is the like-for-like comparison
   across V13, V14 and V15 on the same streams. Unseen shapes would test whether second
   programs stay right without the hold.

Files: `fast_path_rule_probes_v15.jsonl` (`b9ee1851dfccc9d13105dd936e455571d8be7041ac8e11f481bd3012b9db213a`) and
`fast_path_rule_probes_v15_analysis.json` (`51b1faedafb5056c7428eb4f42bace02bb218af5ff47e70fdeff268b71a99d11`).
