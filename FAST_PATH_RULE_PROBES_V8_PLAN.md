# Rule probes V8: the second program's code kept, and 12 disagreements judged across kinds

**Status:** FROZEN 2026-12-10, before any race or program call on these shapes.

**Scope:** PROSPECTIVE.
- All four shapes are new (`fast_path_planned_bench_v17.py`): `chimney_sweep`,
  `marquee_hire`, `pet_sitting` and `tile_fitting`.
- The bench was frozen before its prose. The prose was written by the same writer model
  as V8 to V16, outside the race roster.
- All 144 texts were read by hand, and none was excluded.

## What changed since V7

1. **The second program's code is kept.** Each rule check's record now includes
   `second_code`. In V7 a faulty second program disagreed on 423 cases, and only its
   hash was kept.
2. **More disagreements are judged, spread across kinds.** `rule_adjudications` is
   raised from 3 to 12. Cases are picked one kind at a time, where a kind is the label
   set plus which fields of the two answers differ. A rare kind of disagreement is
   therefore judged before more of a common one. The number of kinds is logged
   (`disagreement_kinds`).
   - The decision rule is unchanged: the program is dropped if the roster backs the
     second program on any judged case.
3. **Bench.** As in V16, every placeholder in each output template is defined.

## Question

**With these changes, on four more unseen shapes, is P again faster than R without
losing accuracy, and is every drop justified by the reference?**

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v17.py \
  --output fast_path_rule_probes_v8.jsonl --label rule_probes_v8 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --probes 6 --arms R,P --jobs 50 --arrival immediate
```

- The run covers 4 shapes × 50 jobs, with stream seed 20261216.
- The command is V7's apart from the bench and the file names. The settings are as
  committed, which now includes `rule_adjudications` 12.

## Readings fixed in advance

**Primary: P against R over all 200 jobs.** This is the same rule as V8 to V16, using
the shape-cluster bootstrap. P is **SUPPORTED** if both hold:

- the upper bound of the median-time ratio interval is below 1.0;
- the lower bound of the correctness-difference interval is above −2 points.

**Secondary: every drop is justified, and no fault is kept.** These are V7's four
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
- rule checks: generated cases, disagreements, kinds, judged cases and verdicts, any
  `not_run`;
- for any check with disagreements: what the second program got wrong (or right), read
  from its kept code against the reference;
- audit outcomes;
- calls and cost.

**Expectation, stated before the run (not a criterion):** SUPPORTED, with a time ratio
near 0.7. Judging more cases happens after adoption, off the serving path, so it should
not slow P. The risk it adds is a wrong verdict on one of 12 cases dropping a right
program.

## Cost and stop rules

- **Estimate: about $1.80.** V7 cost about $1.48. More judged cases add calls only
  where checks disagree.
- **Credit before the run:** about $20.43, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.

## Result (2026-12-10): SUPPORTED; checks NOT TESTED; the new judging not exercised

The run completed with no stop. All frozen hashes were checked unchanged after the run.

| | R (race) | P (write once, rule probes after adoption) |
|---|---|---|
| Right | 200/200 | 200/200 |
| Median time | 1,292 ms | 918 ms |

- **Time:** P took **0.71 of R's time (0.64 to 0.76)**. The criterion was met.
- **Correctness:** **0.0 points (0.0 to 0.0)**. Both arms were right on every job. The
  criterion was met.
- **Decision: SUPPORTED.** This is the third frozen run in a row to pass both criteria.

| Shape | First program job | Race disagreements before adoption | Program answers | P median / R median |
|---|---|---|---|---|
| marquee_hire | 11 | 0 | 39 | 879 / 1,388 |
| pet_sitting | 12 | 1 | 38 | 872 / 1,198 |
| tile_fitting | 14 | 2 | 36 | 978 / 1,382 |
| chimney_sweep | 15 | 0 | 35 | 931 / 1,206 |

- From each shape's first program job on, P's median was 850 ms against R's 1,295.
- The slowest shape by P/R median is `chimney_sweep` (0.77). Every shape was faster
  under P, and every probe agreed (6 of 6 on each shape).

**Checks (secondary): all four NOT TESTED.**
- There were no drops, no adopted program wrong on gold, and no audit mismatches.
- Every rule check compared 600 cases and found 0 disagreements, so nothing was judged.
  **Judging 12 cases across kinds was not exercised.** It is covered only by its unit
  tests.
- **The second program's code was kept** on all four checks (11 to 20 lines each). That
  change works as intended.

**Errors:** none in either arm.

**Descriptive:**
- Attempts: 4 adopted, none rejected.
- Audits: checked 59, inconclusive 4, mismatches 0.
- Flag: unflagged 199/199 right; flagged 1/1.
- Calls: P 1,587, R 1,000.
- **Cost:** credit fell from $20.43 to $19.50, about $0.93, against an estimate of $1.80.

**Expectation:** right. It predicted SUPPORTED near 0.7. The ratio was 0.71.

**What this shows, and what it does not:**
1. Three runs in a row, on twelve unseen shapes in all, P was faster than R and at least
   as accurate.
2. Programs were right on every answer again: 148/148. Across V2 to V8 they were right
   on 991 of 993, the 2 being V2 reading errors.
3. These shapes were easy for the roster: no errors in either arm. They did not test the
   rule check, the new judging, or the drop rules. A run that does needs shapes where a
   first program is likely to be wrong, or a planted fault.

Files: `fast_path_rule_probes_v8.jsonl` (`143f7a378b4b8f6a3d9fbd848ffbefebb47fc548b1df53729df1054248b55aca`) and
`fast_path_rule_probes_v8_analysis.json` (`eebf99aa8d79518ae49da170a252082c078efdde5a68de9963a4bff262cc0398`).
