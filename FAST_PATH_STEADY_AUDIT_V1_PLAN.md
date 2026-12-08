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
