# Rule probes V6: a missing second program no longer drops a serving program

**Status:** FROZEN 2026-12-10, before any race or program call on these shapes.

**Scope:** PROSPECTIVE.
- All four shapes are new (`fast_path_planned_bench_v15.py`).
- The bench was frozen before its prose. The prose was written by the same writer model
  as V8 to V14, outside the race roster.
- All 144 texts were read by hand, and none was excluded.

## What changed since V5

1. **Fix 1 (router).** After adoption, a rule check that cannot get a second program
   (`NO_SECOND_PROGRAM`) is logged as not run (`not_run`, `failed` 0). The program keeps
   serving.
   - In V5 such a check dropped a `storage_unit` program that was right on all its jobs.
   - Before adoption the earlier rule stands: with no second program, a program is not
     adopted unchecked. That path is not used with `rule_probes_after`.
2. **Bench.** Every placeholder in each output template is defined in the description.
   In V14, an undefined "<r>" kept the racers from ever agreeing on `carpet_cleaning`,
   which set V5's time bound.
3. **Scoring.** `score_rule_probe_drops_v2.py` replaces v1. A rule-probe drop with no
   cases is counted as not justified; v1 passed it vacuously.

## Question

**On four unseen shapes, with fix 1 in place, is P faster than R without losing
accuracy, and is every drop justified by the reference?**

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v15.py \
  --output fast_path_rule_probes_v6.jsonl --label rule_probes_v6 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --probes 6 --arms R,P --jobs 50 --arrival immediate
```

- The run covers 4 shapes × 50 jobs, with stream seed 20261214.
- The command is V4's apart from the bench and the file names. The settings are as
  committed.

## Readings fixed in advance

**Primary: P against R over all 200 jobs.** This is the same rule as V8 to V14, using
the shape-cluster bootstrap. P is **SUPPORTED** if both hold:

- the upper bound of the median-time ratio interval is below 1.0;
- the lower bound of the correctness-difference interval is above −2 points.

**Secondary: every drop is justified, and no fault is kept.** These are V4's four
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
near 0.75, if no shape's race fails to agree.

## Cost and stop rules

- **Estimate: about $2.** V4 cost about $1.37 for four shapes.
- **Credit before the run:** about $23.47, shared with other projects. $20 was added
  before this run.
- **Stop rules:** the runner's provider-failure monitor.

## Result (2026-12-10): SUPPORTED; checks NOT TESTED (nothing to score), fix 1 not exercised

The run completed with no stop. All frozen hashes were checked unchanged after the run.

| | R (race) | P (write once, rule probes after adoption) |
|---|---|---|
| Right | 197/200 | 199/200 |
| Median time | 1,445 ms | 1,056 ms |

- **Time:** P took **0.73 of R's time (0.64 to 0.78)**. The criterion was met.
- **Correctness:** **+1.0 point (0.0 to +2.0)**. The criterion was met.
- **Decision: SUPPORTED.** This is the first frozen run to pass both criteria since V9
  (steady audit V1).

**Every shape adopted promptly:**

| Shape | First program job | Race disagreements before adoption | Program answers | P median / R median |
|---|---|---|---|---|
| laptop_repair | 16 | 1 | 34 | 1,031 / 1,325 |
| kayak_tour | 17 | 2 | 33 | 1,093 / 1,555 |
| photo_session | 17 | 0 | 33 | 1,048 / 1,697 |
| bouncy_castle | 19 | 0 | 31 | 1,056 / 1,341 |

- From each shape's first program job on, P's median was 931 ms against R's 1,461.
- The slowest shape by P/R median is `bouncy_castle` (0.79). Every shape was faster
  under P, so leaving one out changes little.

**Checks (secondary): all four NOT TESTED.**
- There were no drops of either kind.
- All four adopted programs are right on gold over their streams, and all 131 program
  answers were right.
- There were no audit mismatches, so no audit was excused.
- Every rule check generated 600 cases and found 0 disagreements.
- **Fix 1 was not exercised.** Every second program was written, so no check was
  `not_run`. It is covered only by its unit test.

**Errors:**
- **P, 1:** a race-served `kayak_tour` job where the note was read as beginner, not
  intermediate.
- **R, 3:** two `kayak_tour` jobs read the same way, and one `photo_session` priced
  216.00, not 156.00.

**Descriptive:**
- Attempts: 4 adopted, none rejected.
- Audits: checked 63, inconclusive 5, mismatches 0.
- Flag: unflagged 198/198 right; flagged 1/2.
- **Cost:** credit fell from $23.47 to $22.33, about $1.13, against an estimate of $2.

**Expectation:** right. It predicted SUPPORTED near 0.75, if no shape's race failed to
agree. None did.

**What this shows, and what it does not:**
1. When every shape's race agrees early, write-once with rule probes after adoption is
   faster than the race and at least as accurate. All four shapes adopted by job 19.
2. The earlier misses (V2 to V5) each came from one shape that adopted late or never.
   The causes were a slow agreement, a drop, or a template fault. This run had none of
   these, partly because the bench now defines every placeholder. One run does not show
   how often such a shape will occur.
3. Programs were right on every answer again: 131/131. Across V2 to V6 they were right
   on 703 of 705, the 2 being V2 reading errors.
4. The rule check and fix 1 are still untested against a real fault or a missing second
   program in a prospective run.

Files: `fast_path_rule_probes_v6.jsonl` (`78ea68783b4afeaa590e212081549407a741711bcf9b8e65f2bcea177ea4ca0e`) and
`fast_path_rule_probes_v6_analysis.json` (`b67dc2cdfff671b0d23db111b5631af0c6f7ad3aa473c53b580ae17765cfb1c7`).
