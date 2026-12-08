# Rule probes V7: a repeat of V6 on four fresh shapes

**Status:** FROZEN 2026-12-10, before any race or program call on these shapes.

**Scope:** PROSPECTIVE.
- All four shapes are new (`fast_path_planned_bench_v16.py`): `escape_room`,
  `hedge_trimming`, `music_lessons` and `furniture_delivery`.
- The bench was frozen before its prose. The prose was written by the same writer model
  as V8 to V15, outside the race roster.
- All 144 texts were read by hand, and none was excluded.

## What changed since V6

Nothing in the router, settings, criteria or scoring. Only the bench is new.
- V6 passed both criteria on one set of four shapes. This run asks whether that holds on
  four others.
- As in V15, every placeholder in each output template is defined in the description.

## Question

**On four more unseen shapes, with the V6 code and settings, is P again faster than R
without losing accuracy, and is every drop justified by the reference?**

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v16.py \
  --output fast_path_rule_probes_v7.jsonl --label rule_probes_v7 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --probes 6 --arms R,P --jobs 50 --arrival immediate
```

- The run covers 4 shapes × 50 jobs, with stream seed 20261215.
- The command is V6's apart from the bench and the file names. The settings are as
  committed.

## Readings fixed in advance

**Primary: P against R over all 200 jobs.** This is the same rule as V8 to V15, using
the shape-cluster bootstrap. P is **SUPPORTED** if both hold:

- the upper bound of the median-time ratio interval is below 1.0;
- the lower bound of the correctness-difference interval is above −2 points.

**Secondary: every drop is justified, and no fault is kept.** These are V6's four
conditions, scored with `score_rule_probe_drops_v2.py`:

1. Every `RULE_PROBE` drop has at least one case. On each of its cases, the reference
   gives the answer the racers backed, not the program's.
2. On every `AUDIT_MISMATCH` drop, the reference on that job equals the audit's answer.
3. Every adopted program wrong on gold over its stream is dropped before it serves 3
   wrong answers.
4. No excused audit was excused for a program wrong on that job.

The checks **WORKED** if all four hold and **FAILED** if any does not. A condition with
no case to score is **NOT TESTED**. A rule check that did not run (`not_run`) is
reported, but is not a drop.

**Also reported (descriptive):**
- per shape: the first program job, race disagreements before adoption, program
  answers, and P and R medians;
- the slowest shape, and the time ratio with it left out (descriptive only);
- rule checks: generated cases, outcomes, and any `not_run`;
- audit outcomes;
- calls and cost.

**Expectation, stated before the run (not a criterion):** SUPPORTED, with a time ratio
near 0.75, if no shape's race fails to agree. These shapes have more arithmetic steps
than V15's (tiered rates, minimums, rounding), so a late or failed agreement on one
shape is the likeliest way to miss.

## Cost and stop rules

- **Estimate: about $1.50.** V6 cost about $1.13 for four shapes.
- **Credit before the run:** about $22.15, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.

## Result (2026-12-10): SUPPORTED again; checks NOT TESTED (nothing to score)

The run completed with no stop. All frozen hashes were checked unchanged after the run.

| | R (race) | P (write once, rule probes after adoption) |
|---|---|---|
| Right | 196/200 | 199/200 |
| Median time | 1,584 ms | 1,045 ms |

- **Time:** P took **0.66 of R's time (0.59 to 0.76)**. The criterion was met.
- **Correctness:** **+1.5 points (0.0 to +3.0)**. The criterion was met.
- **Decision: SUPPORTED.** This is the second frozen run in a row to pass both criteria,
  on four shapes neither run had seen.

| Shape | First program job | Race disagreements before adoption | Program answers | P median / R median |
|---|---|---|---|---|
| furniture_delivery | 9 | 0 | 41 | 970 / 1,626 |
| music_lessons | 12 | 3 | 38 | 1,033 / 1,777 |
| hedge_trimming | 15 | 1 | 35 | 1,016 / 1,378 |
| escape_room | 24 | 14 | 26 | 1,364 / 1,578 |

- From each shape's first program job on, P's median was 931 ms against R's 1,596.
- The slowest shape by P/R median is `escape_room` (0.86). It adopted last, after 14
  race disagreements, and only 3 of its 6 probes agreed. Every shape was faster under P.

**Checks (secondary): all four NOT TESTED.**
- There were no drops of either kind.
- All four adopted programs are right on gold over their streams, and all 140 program
  answers were right.
- There were no audit mismatches, so no audit was excused.
- Fix 1 was not exercised: every second program was written, so no check was `not_run`.

**The rule check met a faulty second program, and kept the right one.**
- On `escape_room`, the second program disagreed with the adopted program on 423 of 576
  compared cases. The other three shapes had 0 disagreements on 600 cases each.
- The adopted program's code matches the reference rule for rule. The fault was in the
  second program.
- Adjudication sampled 3 cases, and the program won all 3, so it kept serving. That is
  the right outcome. It is the first prospective case of the check facing a real
  disagreement, though the fault was on the checking side, not the serving side.
- **Logging gap:** the run record keeps only the second program's hash, so its fault
  cannot be read back from this run.

**Errors:**
- **P, 1:** a race-served `escape_room` job (job 22) answered 6 players charged, not 11.
- **R, 4:** two `escape_room` jobs (one gave a £ sign; one charged 4 players, not 8)
  and two `music_lessons` guitar jobs priced wrong.

**Descriptive:**
- Attempts: 4 adopted, none rejected.
- Audits: checked 72, inconclusive 7, mismatches 0.
- Flag: unflagged 195/195 right; flagged 4/5.
- Calls: P 1,653, R 1,000.
- **Cost:** credit fell from $22.15 to $20.67, about $1.48, against an estimate of $1.50.

**Expectation:** right. It predicted SUPPORTED near 0.75. The ratio was 0.66. The
likeliest miss was named as one shape's slow agreement. `escape_room` was that shape,
but it still adopted by job 24.

**What this shows, and what it does not:**
1. Two runs in a row, on eight unseen shapes in all, P was faster than R and at least
   as accurate.
2. Programs were right on every answer again: 140/140. Across V2 to V7 they were right
   on 843 of 845, the 2 being V2 reading errors.
3. The rule check has now met a real disagreement and decided it correctly, but only
   with a faulty second program. It is still untested against a faulty adopted program.
   Fix 1 is still covered only by its unit test.
4. Adjudicating 3 of 423 disagreements was enough here, because the second program was
   wrong throughout. A mixed fault, wrong on some cases only, could slip past a sample
   of 3.

Files: `fast_path_rule_probes_v7.jsonl` (`5f038db9fbf3d8198e39604a0cc20b6a02ee61827bcb2c834acf1e7196415df8`) and
`fast_path_rule_probes_v7_analysis.json` (`506970879a1c25bb3da2ee73f52520fef3f47fdf0cac36c28bc39805f0ca25c3`).
