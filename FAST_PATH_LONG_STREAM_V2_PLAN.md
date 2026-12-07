# Long stream V2: prospective test on unseen calculation-heavy shapes, back to back

**Status:** FROZEN 2026-12-07, before any provider call.
**Scope:** PROSPECTIVE. All four shapes are new (`fast_path_planned_bench_v8.py`). The
bench was frozen before its prose. The prose was written by a model outside the race
roster, and all 144 texts were read by hand, with none excluded.

## Question

Three back-to-back runs on 50 jobs per shape put the router (P) at 0.64 to 0.68 of the
whole-task race's (R) time on calculation-heavy jobs: long stream V1 and fast adoption
V1, arms P and L. All three used the V7 shapes, which Phase C had already run, so they
are descriptive.

**On shapes the router has never seen, arriving back to back over 50 jobs each, is P
faster than R without losing accuracy?**

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v8.py \
  --output fast_path_long_stream_v2.jsonl --label long_stream_v2 \
  --set plan_shadow=false --probes 6 --arms R,P --jobs 50 --arrival immediate
```

The run covers 4 shapes × 50 jobs, with stream seed 20261207. Settings are as committed:

| Setting | Value | Notes |
|---|---|---|
| `uncertainty_gate` | on | A flagged answer is served and marked; there is no fallback |
| `probation_jobs` | 10 | Each of a new program's first 10 answers is audited in the background, which adds calls but not answer time. New since the V7 runs |
| `plan_examples` | 2 | |
| `program_probes` | 6 | |

## Readings fixed in advance

**Primary: P against R over all 200 jobs**, using the shape-cluster bootstrap. P is
**SUPPORTED** if both hold:

- the upper bound of the median-time ratio interval is below 1.0;
- the lower bound of the correctness-difference interval is above −2 points.

**Also reported (descriptive):**
- the first program job per shape;
- P and R from that point on, and on jobs 21 to 50;
- program-served answers right;
- probation audits (checked, inconclusive, mismatched) and any demotions;
- the flag;
- calls, rate-limit errors and cost.

**Expectation, stated before the run (not a criterion):** SUPPORTED, with a time ratio
near 0.65, as in the three descriptive runs.

## Cost and stop rules

- **Estimate: about $2.70.** Long stream V1 cost $1.65 for R and P over 200 jobs.
  Probation adds up to 40 audit races, about $0.15. Adding 50% gives about $2.70.
- **Credit at freeze:** $20.77, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.

## Result (2026-12-07): NOT SUPPORTED

Run completed with no stop. All frozen hashes were checked unchanged after the run.

| | R (race) | P (write once, probed) |
|---|---|---|
| Right | 187/200 | 190/200 |
| Median time | 1,792 ms | 957 ms |

- **Time:** P took **0.53 of R's time (0.42 to 0.69)**. The time criterion was met.
- **Correctness:** **+1.5 points (−2.5 to +6.0)**. The lower bound is below −2, so the
  correctness criterion was not met, and the result is **NOT SUPPORTED** under the
  frozen rule. The expectation (supported, near 0.65) was wrong on accuracy and
  cautious on speed.

**Why the accuracy bound failed: an adopted program was wrong.** The `bike_hire`
program applied the day's cap ride by ride. Once the running total reached the cap,
later rides cost nothing and were counted as "free rides". The task (and the
reference) prices each ride and caps only the total, so a casual rider who passes the
cap still has 0 free rides. Run against the gold labels, the program disagrees with the
reference on 5 of the 50 jobs, all casual days over the cap. Four of those came after
adoption and were served wrong (jobs 31, 32, 34 and 38, counting from 1). The race got all
four right.

- The program passed its adoption checks (2 trial examples, 5 of 6 agreed probes).
- **Probation missed it.** Its 10 audited jobs (19 to 28) held no casual day over the
  cap. The later shadow audits sampled none of the four wrong jobs. Audits: 13 checked,
  4 inconclusive, 0 mismatches, 0 demotions.
- This is the second adopted program seen to be wrong, after `number_to_words(0)` in
  Timing V2. Like that one, the fault was on a case the checks did not cover.

**Descriptive:**

| Shape | First program job | P right after | R right, same jobs | Time, P/R |
|---|---|---|---|---|
| bike_hire | 19 | 28/32 | 30/32 | 0.56 |
| energy_bill | 18 | 33/33 | 33/33 | 0.42 |
| event_tickets | 13 | 38/38 | 32/38 | 0.38 |
| parcel_courier | 15 | 36/36 | 36/36 | 0.73 |

- Program-served answers: **135/139 right**; all 4 wrong ones are the `bike_hire` fault.
- Jobs 21 to 50: P 116/120 at 866 ms, R 112/120 at 1,724 ms.
- Flag: unflagged 183/187 right; flagged 7/13.
- Calls: P 1,488, R 1,000. Provider errors: 5 empty replies, no rate-limit errors.
- Cost: credit fell from $20.77 to $18.24, about $2.53. The balance is shared, so this
  is an upper bound.

Files: `fast_path_long_stream_v2.jsonl`
(`099f60a03db385340a6ee0ba38dc4da54439869752e72f74fb9c75cdf1a0985e`) and
`fast_path_long_stream_v2_analysis.json`
(`6f7c4a957cea5a73bcc12f00632fabeb06f368e311fb5128dee8d9a89c59cf1a`).
