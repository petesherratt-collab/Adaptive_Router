# Rule probes V1: prospective test on unseen calculation-heavy shapes

**Status:** FROZEN 2026-12-09, before any race or program call on these shapes.

**Scope:** PROSPECTIVE.
- All four shapes are new (`fast_path_planned_bench_v10.py`).
- The bench was frozen before its prose. The prose was written by the same writer model
  as V8 and V9, outside the race roster.
- All 144 texts were read by hand, and none was excluded.
- The rule-probe check (`rule_probes.py`) was built and tuned on the two known faults
  (V8 `bike_hire`, V9 `taxi_fare`) before this bench existed. Its design and step 1
  are in `FAST_PATH_RULE_PROBES_V1_DESIGN.md`.

## Question

Steady audit V1 found that a fault the race models share passes every check that
trusts their agreement. Rule probes compare the program with a second program written
by another model family, over inputs generated near the task's numbers and under every
label. The racers vote only where the two disagree, and they are shown both answers.

**On shapes the router has never seen, arriving back to back over 50 jobs each, with
rule probes on, is P faster than R without losing accuracy, and does any adopted
program serve a wrong answer?**

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v10.py \
  --output fast_path_rule_probes_v1.jsonl --label rule_probes_v1 \
  --set plan_shadow=false --set rule_probes=200 --probes 6 --arms R,P --jobs 50 --arrival immediate
```

The run covers 4 shapes × 50 jobs, with stream seed 20261209. The command is the same
as V9's apart from the bench, the file names and `rule_probes=200`. The settings are as
committed:

| Setting | Value | Notes |
|---|---|---|
| `rule_probes` | 200 | Generated input sets, each run under every label. New |
| `second_program_model` | `google/gemini-3.8-flash` | Writer is `openai/gpt-6-luna` |
| `rule_adjudications` | 3 | At most 3 disagreements voted on per program |
| `rule_second_attempts` | 3 | With no valid second program, the program is not adopted |
| `plan_audit_rate` | 0.25 | Steady audits stay on |
| `probation_jobs` | 10 | |
| `max_plan_attempts` | 2 | |
| `uncertainty_gate` | on | |

## Readings fixed in advance

**Primary: P against R over all 200 jobs.** This is V8's and V9's rule unchanged,
using the shape-cluster bootstrap. P is **SUPPORTED** if both hold:

- the upper bound of the median-time ratio interval is below 1.0;
- the lower bound of the correctness-difference interval is above −2 points.

**Rule probes (secondary):**

- **WORKED** if no adopted program serves an answer that differs from gold.
- **FAILED** if one does.

Every program, whether adopted or rejected, is also scored against gold over its whole
50-job stream with the planted labels, as in step 1. This shows whether a wrong
program was rejected, and whether a right one was rejected (a false rejection).

**Also reported (descriptive):**
- per shape: the first program job, against V9's 11 to 15, since the extra check
  delays adoption;
- rule-probe outcomes: disagreements, adjudications and rejections;
- programs adopted and rejected, and whether each is right on gold;
- program answers right;
- the steady audits;
- P and R from the first program job on, and on jobs 21 to 50;
- calls and cost.

**Expectation, stated before the run (not a criterion):** SUPPORTED, with a time ratio
near 0.55 and no adopted program wrong. Adoption about 2 to 5 jobs later than in V9.

## Cost and stop rules

- **Estimate: about $1.50.** V9 cost about $0.74 including its prose. Rule probes add
  one second-program write per program (up to 3 on failure) and, rarely, up to 15
  adjudication calls. Step 1 cost about $0.50 for 24 checks.
- **Credit before the run:** about $15.40, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.
