# Rule probes V5: eight shapes per run

**Status:** FROZEN 2026-12-10, before any race or program call on these shapes.

**Scope:** PROSPECTIVE.
- All eight shapes are new (`fast_path_planned_bench_v14.py`).
- The bench was frozen before its prose. The prose was written by the same writer model
  as V8 to V13, outside the race roster.
- All 288 texts were read by hand. Two were excluded as open to another reading (see
  the prose file's `excluded`).
- No router code changed since V3 and V4.

## What changed since V4

**Eight shapes per run, not four.**
- Rule probes V2, V3 and V4 each missed the time bound by a small margin: upper bounds
  of 1.04, 1.10 and 1.01.
- Each time, one shape of four adopted late or lost its program. With 4 clusters, the
  shape-cluster bootstrap's upper bound follows the slowest shape.
- With 8, one slow shape weighs half as much.

The jobs per shape (50), the settings and the scoring rules are as in V4.

## Question

**Over eight unseen shapes, is P faster than R without losing accuracy, and is every
drop justified by the reference?**

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v14.py \
  --output fast_path_rule_probes_v5.jsonl --label rule_probes_v5 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --probes 6 --arms R,P --jobs 50 --arrival immediate
```

- The run covers 8 shapes × 50 jobs, with stream seed 20261213.
- The command is V4's apart from the bench and the file names.
- The runner's default of 4 workers is kept, so the shapes run four at a time, in two
  waves. Within a shape, R and P meet the same arrival pattern as before.

## Readings fixed in advance

**Primary: P against R over all 400 jobs.** This is the same rule as V8 to V13, using
the shape-cluster bootstrap with 8 clusters. P is **SUPPORTED** if both hold:

- the upper bound of the median-time ratio interval is below 1.0;
- the lower bound of the correctness-difference interval is above −2 points.

**Secondary: every drop is justified, and no fault is kept.** These are V4's four
conditions unchanged, scored with `score_rule_probe_drops_v1.py`:

1. On every case a `RULE_PROBE` drop was made for, the reference gives the answer the
   racers backed, not the program's.
2. On every `AUDIT_MISMATCH` drop, the reference on that job equals the audit's answer.
3. Every adopted program wrong on gold over its stream is dropped before it serves 3
   wrong answers.
4. No excused audit was excused for a program wrong on that job.

The checks **WORKED** if all four hold and **FAILED** if any does not. A condition with
no case to score is **NOT TESTED**.

**Also reported (descriptive):**
- per shape: the first program job, program answers served, and P and R medians;
- the slowest shape, and the time ratio with it left out (descriptive only);
- generated cases and outcomes per rule check;
- audit outcomes;
- calls and cost.

**Expectation, stated before the run (not a criterion):** SUPPORTED, with a time ratio
near 0.75 and an upper bound below 0.95.

## Cost and stop rules

- **Estimate: about $3.** V4 cost about $1.37 for 4 shapes; prose for 8 shapes cost
  about $0.81 (already spent).
- **Credit before the run:** about $7.48, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.
