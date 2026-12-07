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
