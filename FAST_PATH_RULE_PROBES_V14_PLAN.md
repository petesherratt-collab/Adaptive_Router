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

## Result (2026-12-08): checks WORKED, held answers WORKED, recovery WORKED; the hold costs P its speed edge on probation

The run completed with no stop. All frozen hashes were checked unchanged after the run.

**Primary 1: the checks WORKED.** Condition 1 was tested for the first time since V10.

| Shape | Planted adopted before job | Dropped by | Wrong answers served (V13) | Condition 3 | Drop justified |
|---|---|---|---|---|---|
| `bike_servicing` | 13 | held probation audit | **0** (2) | held | yes |
| `loft_insulation` | 15 | held probation audit | **0** (1) | held | yes |
| `pest_control` | 15 | held probation audit | **0** (1) | held | yes |
| `drain_unblocking` | 16 | rule check | 1: job 28 (1) | held | yes, 12 of 12 cases |

- **Condition 1 held.** The rule check dropped `drain_unblocking`'s planted program on
  12 judged cases. All 12 were 0-metre surveys, and on each the reference gave the answer
  the racers backed.
- Condition 2 held: 3 of 3 audit drops were justified. Condition 4 had no case.
- The four second programs adopted as replacements are right on gold over their streams.
- **Why `drain_unblocking` still served a wrong answer.** Its probation (jobs 16 to 25)
  met no fault job; its fault jobs are 8, 9, 13, 14, 28 and 48.
  - Job 28 came after probation, and the 25% audit sample missed it.
  - The rule check took 66.5 s to judge its 12 cases and dropped the program then (by
    job 43), before the next fault job (48).
  - The hold cannot cover a fault that first bites after probation.
- `pest_control`'s first program failed its trial (0 of 2) and was rejected. The second
  was adopted and planted.

**Primary 2: held answers WORKED.**
- Each of the three planted programs that met a fault on probation met it on its 1st to
  9th probation job: `pest_control` job 15, `bike_servicing` job 15 and
  `loft_insulation` job 23.
- Each wrong answer was held, and the audit's answer was served instead (route
  `held_audit`, `program_correct` false). All 3 replacements are right on gold.
- No planted program served a wrong answer while on probation.

**Primary 3: recovery WORKED.**

| Shape | Drop's job | Replacement first serves | Jobs after |
|---|---|---|---|
| `drain_unblocking` (rule check) | 43 | 44 | 1 |
| `loft_insulation` | 23 | 25 | 2 |
| `bike_servicing` | 15 | 17 | 2 |
| `pest_control` | 15 | 19 | 4 |

- The plan's wording names "the audited job". For the rule-check drop it applies V13's
  definition, as stated ("V13's criterion"): the last program-served job before the drop.
- Each replacement was the rule check's second program. It was recorded 1.6 to 7.0 s
  after its drop, and its own rule check found 0 disagreements.

**The hold's cost (descriptive):**

| Program-served jobs | V13 P | V14 P | R on the same jobs (V14) |
|---|---|---|---|
| On probation (V14: 59 jobs) | 994 ms | **1,429 ms** | 1,334 ms |
| After probation (V14: 77 jobs) | 971 ms | 977 ms | 1,361 ms |

- **A held job takes about R's time plus 7%**, against 26% faster without the hold.
- The wait beyond the program's own answer was a median of 0.45 s for a match (max 1.95
  s) and 0.89 s for a mismatch (max 1.05 s).
- The three replaced answers took 1.2 to 2.2 s.
- Answers after probation are unchanged.
- **Overall, P took 1.00 of R's time (0.86 to 1.14)**, against 0.85 (0.78 to 0.89) in
  V13. Correctness was **−0.5 points (−1.5 to 0.0)**, against −2.5. P was 199/200; its
  one error is `drain_unblocking` job 28.
- With two programs per shape, each on probation for up to 10 jobs, 59 of the 136
  program-served jobs (43%) were held. That is why the overall ratio rose more than
  expected.

**Audits (descriptive):**
- 71 audits were decided at quorum: 68 matches and 3 mismatches.
- As in V12, the `loft_insulation` job-23 mismatch would have been inconclusive under the
  all-racer rule; the reference backed it.
- No false drop, and no match on a wrong served answer. Across V12 to V14, all 12 quorum
  mismatches were backed by the reference.
- Calls: P 1,817, R 1,000.
- **Cost:** credit fell from $12.92 to $11.78, about $1.14, against an estimate of $1.00.
  The credit is shared, so this may include other use.

**Expectation:** right on correctness, wrong on cost.
- Planted programs that met a fault on probation served 0 wrong answers. The one wrong
  answer came from a plant whose probation held no fault, a case the expectation did not
  cover.
- Recovery took 1 to 4 jobs (predicted 2 to 6).
- The overall time ratio was 1.00, against the predicted 0.88 to 0.95: second programs'
  probation doubles the held jobs.

**What this shows, and what it does not:**
1. **Holding answers on probation stops a wrong program's answers reaching the user
   there.** Three planted programs met their first fault on probation, and none served
   a wrong answer (V13: 1 to 2 each, on the same streams).
2. **It costs P its speed edge on probation.** Held jobs ran at R's speed plus 7%, not
   26% faster. With a second program after every drop, 43% of program jobs were held,
   and P's overall time edge went (1.00, against 0.85).
   - Ways to cut the cost: a shorter probation, or no hold for a second program that
     already passed the audit job and the known cases.
   - Neither is tested.
3. **A fault that first bites after probation still gets through.** It is caught by the
   25% sample or the rule check. Here the rule check took 66.5 s, and 1 wrong answer was
   served.
4. **This is a repeat on known shapes.** Its value is the like-for-like comparison with
   V13.

Files: `fast_path_rule_probes_v14.jsonl` (`366e4d637e0eeb5d30165b2539b2d0fbc0c45a70388464281a41a57980575d24`) and
`fast_path_rule_probes_v14_analysis.json` (`5ddedca9a19447f0fe193063653f0050b79ca061454fb9efdd519bad302983f1`).
