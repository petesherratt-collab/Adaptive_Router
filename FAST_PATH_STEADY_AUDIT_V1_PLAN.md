# Steady audit V1: prospective test of steady audits on unseen calculation-heavy shapes

**Status:** FROZEN 2026-12-08, before any race or program call on these shapes.
**Scope:** PROSPECTIVE. All four shapes are new (`fast_path_planned_bench_v9.py`). The
bench was frozen before its prose. The prose was written by the same writer model as
V8, outside the race roster. All 144 texts were read by hand, and 2 were excluded as
fitting another label (recorded in the prose file).

## Question

Long stream V2 (V8) was NOT SUPPORTED. An adopted `bike_hire` program was wrong on a
case its probation never saw, and it served 4 wrong answers. In response:

- a steady 25% sample of program answers is audited after probation (it was 10%);
- every audit-caught case is kept as a counterexample that any rewrite must reproduce.

So far only a unit test checks this, with a planted bug. This run asks:

**On shapes the router has never seen, arriving back to back over 50 jobs each, with
steady audits on, is P faster than R without losing accuracy?** And if an adopted
program is wrong on some case, is it caught and dropped before it serves many wrong
answers?

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v9.py \
  --output fast_path_steady_audit_v1.jsonl --label steady_audit_v1 \
  --set plan_shadow=false --probes 6 --arms R,P --jobs 50 --arrival immediate
```

The run covers 4 shapes × 50 jobs, with stream seed 20261208. The command is the same
as V8's apart from the bench and the file names. The settings are as committed:

| Setting | Value | Notes |
|---|---|---|
| `uncertainty_gate` | on | A flagged answer is served and marked; there is no fallback |
| `probation_jobs` | 10 | |
| `plan_audit_rate` | 0.25 | Was 0.10 in V8 |
| Counterexamples | kept | New since V8 |
| `max_plan_attempts` | 2 | A shape whose second program is also dropped stays on the race |
| `plan_examples` | 2 | |
| `program_probes` | 6 | |

## Readings fixed in advance

**Primary: P against R over all 200 jobs.** This is V8's rule unchanged, using the
shape-cluster bootstrap. P is **SUPPORTED** if both hold:

- the upper bound of the median-time ratio interval is below 1.0;
- the lower bound of the correctness-difference interval is above −2 points.

**Steady audits (secondary).** A program served a wrong answer if its answer differs
from gold.

- **WORKED** if both hold:
  - every adopted program that served a wrong answer was dropped after serving at most
    6 wrong answers;
  - no later program for the same shape served a wrong answer on a case already
    caught.
- **FAILED** if either does not hold.
- **NOT EXERCISED** if no adopted program served a wrong answer. In that case the run
  says nothing about catching.

The 6 is the expected count at 25% (1 / (0.25 × 0.7)), not a bound. One program going
over 6 is therefore weak evidence, and the write-up will say so.

**Also reported (descriptive):**
- per shape: the first program job, programs adopted and dropped, and wrong answers
  served by each program;
- audits: probation and steady, checked, inconclusive and mismatched;
- program answers right;
- P and R from the first program job on, and on jobs 21 to 50;
- the flag;
- calls, rate-limit errors and cost;
- the time the 25% sample adds, against V8's per-job program calls. Audits run in the
  background, so they should add calls but not answer time.

**Expectation, stated before the run (not a criterion):** SUPPORTED, with a time ratio
near 0.55. As for the audits, at least one shape's first program will probably be
wrong on a rare case, and if it is, it is caught within a few wrong answers.

## Cost and stop rules

- **Estimate: about $3.50.** V8 cost about $2.53. The steady sample at 25% adds about
  25 audit races over V8's rate, about $0.30. Adding a third gives about $3.50.
- **Credit before the run:** $18.14, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.

## Result (2026-12-08): NOT SUPPORTED; steady audits FAILED

The run completed with no stop. All frozen hashes were checked unchanged after the run.

| | R (race) | P (write once, probed) |
|---|---|---|
| Right | 194/200 | 196/200 |
| Median time | 1,770 ms | 946 ms |

- **Time:** P took **0.53 of R's time (0.48 to 0.59)**. The time criterion was met.
- **Correctness:** **+1.0 point (−3.0 to +6.0)**. The lower bound is below −2, so the
  result is **NOT SUPPORTED** under the frozen rule. P was right more often than R, but
  with four shapes the interval is wide, and one shape's losses decide it.

**Why: an adopted program was wrong, and the audits could not see it.** The
`taxi_fare` program rounded every tariff to the nearest 0.10. The task rounds only
night and holiday fares, so a day fare that does not end in 0 came out 5p too high.
Run against gold, the program is wrong on exactly those jobs. Three came after
adoption, and it served all three wrong: jobs 14, 23 and 45, counting from 1. It was
never dropped.

- **Two of the three were audited.** Jobs 14 and 23 were the program's 1st and 10th
  answers, both in probation, and neither audit flagged a mismatch. The log does not
  say which audit was inconclusive and which agreed. With 0 mismatches over the run,
  though, no audit race agreed on the right fare.
- **The racers make the same mistake.** On the 4 day jobs where the rounding matters,
  arm R itself served the rounded (wrong) fare on 2: jobs 3 and 14. An audit is a race
  that must reach agreement. When two racers share the program's mistake, the audit
  confirms it.
- So steady audits as built cannot catch a fault that the race models share, however
  often they sample. `bike_hire` in V8 was different: there, the race was right and
  the audits simply never sampled the case.

**Steady audits: FAILED** under the frozen rule. A program served wrong answers and
was never dropped. It served 3, fewer than the 6 expected for an uncaught fault, but
the cause is not the rate. The audit reference was wrong.

**Descriptive:**

| Shape | First program job | Programs adopted / dropped | Wrong served | Audits: checked, inconclusive, mismatched |
|---|---|---|---|---|
| taxi_fare | 14 | 1 / 0 | 3 | 22, 6, 0 |
| shift_pay | 13 | 1 / 0 | 0 | 15, 13, 0 |
| phone_bill | 11 | 1 / 0 | 0 | 19, 2, 0 |
| laundry_order | 15 | 1 / 0 | 0 | 17, 0, 0 |

- Program-served answers: **148/151 right**, and all 3 wrong ones are the `taxi_fare`
  fault. Race-served answers on P were 48/49 right.
- **R's own errors:** `shift_pay` 46/50, against P's 50/50, and `taxi_fare` 48/50.
- **`shift_pay` audits were mostly inconclusive (13 of 15).** The racers rarely agree
  on that shape, so it was barely checked. Its program was right on all 38 answers.
- **Time:** P's median, 946 ms, is the same as V8's (957 ms) at 25% audits rather than
  10%. Audits added calls, not answer time.
- **Flag:** unflagged 193/196 right; flagged 3/4.
- **Calls:** P 1,633, R 1,000. Provider errors: 2 empty replies, no rate-limit errors.
- **Cost:** credit fell from $18.14 to $17.40, about $0.74 including the prose, well
  under the $3.50 estimate. V8's $2.53 was an upper bound on a shared balance.

The expectation was wrong on accuracy and right on speed. It predicted that a wrong
program would be caught within a few wrong answers. One was wrong, and none of its
wrong answers was caught.

Files: `fast_path_steady_audit_v1.jsonl` (`fe54c9f0a5add2096e58726e7eb960ade3123d648f250d6704cb2f55442df749`) and
`fast_path_steady_audit_v1_analysis.json` (`0a9c08c84b604f10c512f3b49f196757cb47ffdfc1d8d972a3278952e1b66048`).
