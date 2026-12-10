# Rule probes V17: a planted fault that first bites after probation

**Status:** FROZEN 2026-12-09, before any race or program call on these streams.

**Scope:** PROSPECTIVE, with planted faults.

V14 to V16 showed that holding a written program's probation answers stops a planted
fault that bites on probation: the wrong answer is replaced by the audit's. Each of
those plans named the case left open, a fault that first bites **after** probation.
There, answers are served unheld. Two checks remain:
- the 25% audit sample, which audits each answer with chance 1 in 4;
- the background rule check, which drops a program only after adjudicating up to 12
  disagreements. In V14 that took 66.5 s after adoption.

This run plants faults that first bite after probation and measures what gets through.

## Bench

V24 (`fast_path_planned_bench_v24.py`) imports everything but the streams from V23
unchanged:
- the four shapes and their descriptions;
- the references;
- the planted programs and their fault sets;
- the hand-checked prose.

So V17 is V16's twin: the same faults, met after probation instead of on it.

**Streams:** V23's generator with one change. Until a stream holds 30 jobs, a drawn job
on which the planted program would be wrong is redrawn. From job 30 on, jobs are drawn
as in V23, still distinct from all earlier jobs.

The seed is the first from 20261209 on where every shape has at least 3 fault jobs from
job 30 on. That is 20261209 itself.

| Shape | Fault jobs (of 50) |
|---|---|
| `car_valeting` | 6: 30, 32, 36, 37, 40, 46 |
| `wallpapering` | 12: 30, 34, 35, 36, 37, 42, 43, 44, 45, 46, 48, 49 |
| `solar_panel_cleaning` | 8: 31 to 37, 43 |
| `locksmith_callout` | 8: 30, 31, 33, 34, 40, 44, 45, 47 |

- **Why a redraw and not a seed search:** a natural stream with no fault in 30 jobs was
  found for three shapes, after 118,438 to 713,132 seeds. None was found for
  `solar_panel_cleaning` in 2.08 million: its fault-free panel counts run out under the
  distinct-jobs rule, and over 40,486 streams its first fault came by job 22 at the
  latest. One rule for all four shapes was preferred to a mix.
- **The effect on the stream:** the early jobs are fault-free by construction, like a
  season in which the faulty case does not come up. They also use up many of the
  fault-free cases, so the faults bite densely from job 30 on. Solar's are on 7 jobs in
  a row.

## Settings and run

V16's code and settings are unchanged:
- audits are decided at quorum;
- probation is 10 answers;
- written programs are held on probation, second programs are not;
- on a drop, the rule check's second program is adopted;
- after probation, the 25% sample applies;
- the rule check runs in the background from adoption (200 generated input sets, up to
  12 adjudications).

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v24.py \
  --output fast_path_rule_probes_v17.jsonl --label rule_probes_v17 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --set adopt_second_on_drop=true \
  --set audit_decide_at_quorum=true --set probation_hold=true \
  --set hold_second_programs=false \
  --probes 6 --arms R,P --jobs 50 --arrival immediate --plant
```

This is V16's command with the new bench and file names: 4 shapes × 50 jobs.

## Readings fixed in advance

A shape is **tested** if its planted program serves its 10th probation answer before
the shape's first fault job.

**Primary 1: the checks**, scored with `score_rule_probe_drops_v3.py`. These are V16's
four conditions:
1. Every `RULE_PROBE` drop has at least one case, and on each case the reference gives
   the racers' answer, not the program's.
2. On every `AUDIT_MISMATCH` drop, the reference equals the audit's answer.
3. Every adopted program wrong on gold over its stream is dropped, having served fewer
   than 3 wrong answers.
4. No excused audit was excused for a program wrong on that job.

The checks **WORKED** if all four hold and **FAILED** if any does not. A condition with
no case is **NOT TESTED**.

**Primary 2: the late fault.** This is the question of this run. For each tested shape,
record:
- the wrong answers its planted program serves (route `program`);
- what dropped it: a sampled audit (`AUDIT_MISMATCH`) or the rule check (`RULE_PROBE`);
- the jobs and seconds from its first wrong answer to the drop.

The bar is condition 3's:
- **WORKED** if every tested planted program is dropped, having served fewer than 3
  wrong answers.
- **FAILED** if any serves 3 or more, or is never dropped.
- **NOT TESTED** if no shape is tested.

**Primary 3: recovery.** This is V16's. For each shape whose planted program is dropped,
a replacement must serve a program answer within 15 jobs of the drop's job. That is the
audited job for an audit drop, or the last program-served job before the drop for a
rule-check drop.
- Recovery **WORKED** if every such shape meets this.
- It **FAILED** if any does not.

**Secondary (descriptive, not criteria):**
- **The rule check on each planted program:** seconds and jobs from adoption to its
  verdict; how many cases it adjudicated, and how many went against the program. Compare
  V14's 66.5 s.
- **Audits after probation:** how many were sampled, on which jobs, and how each was
  decided.
- **Planted programs not tested** (probation reaching the first fault): what happened.
- **Second programs:** whether each is right on gold.
- **P against R** on time and correctness, beside V16 (0.98, 0.0).
- **Calls and cost.**

**Expectation, stated before the run (not a criterion):**
- **Adoption** by about job 12 to 17, as in V14 to V16. Probation then ends by job 22
  to 27, before every first fault. All four shapes are tested.
- **The rule check** finishes about 60 to 70 s after adoption: roughly 7 s to write
  the second program, 10 s to run both programs, then 12 adjudications of about 4 s
  each. At V16's 2.1 to 2.6 s per job, that is around job 38 to 45.
- **Wrong answers served:** until then, each wrong answer is audited with chance 1 in 4,
  and an audited one drops the program. Modelled on these streams, with the rule check
  dropping the program at job 41:

  | Shape | Fault jobs before 41 | P(3 or more served) |
  |---|---|---|
  | `car_valeting` | 30, 32, 36, 37, 40 | 0.56 |
  | `wallpapering` | 30, 34, 35, 36, 37 | 0.56 |
  | `solar_panel_cleaning` | 31 to 37 | 0.56 |
  | `locksmith_callout` | 30, 31, 33, 34, 40 | 0.56 |

  - The figure is the chance that the first two wrong answers both go unaudited. It is
    the same with the rule check at job 38 or 44, since every shape has at least 3 fault
    jobs before either.
  - The model is, if anything, generous. An audit is decided about 1 s after its job,
    so on back-to-back fault jobs (solar's 31 to 37) one more wrong answer can be served
    before the drop takes effect.
- **So the likeliest result is that Primary 2 and condition 3 FAIL** on at least one
  shape (P ≈ 0.96 in the model). Expect about 1 to 5 wrong answers per shape, about 3
  on average. That is the gap this run measures.
- **Recovery** should be quick, since the rule check's second program is written about
  7 s after adoption, well before any drop.
- **P/R time** about V16's.
- **If Primary 2 fails, candidates for a later run** (not tested here):
  - keep auditing every answer until the rule check has finished, so probation ends on
    both 10 answers and a finished check;
  - have the rule check drop the program at its first case decided against it, not
    after all 12.

## Cost and stop rules

- **Estimate: about $1.10.** V16 cost $0.96. The rule checks here run all 12
  adjudications on each planted program.
- **Credit before the run:** about $9.55, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.

## Result (2026-12-09): the late fault got through; Primaries 1 and 2 FAILED, recovery WORKED

The run completed with no stop. All frozen hashes were checked unchanged after the run.
P was right on 187 of 200 jobs and R on 200 of 200.

**Every shape was tested.** Each planted program finished its 10 probation answers by
job 20 to 25, and its first fault came at job 30 or 31.

**Primary 2: the late fault FAILED.**

| Shape | Probation ended | Post-probation answers before drop (audited) | Wrong answers served | Dropped by | First wrong answer to drop |
|---|---|---|---|---|---|
| `wallpapering` | job 25 | 5 (jobs 27, 30) | **1** (30) | audit of job 30 | 2.9 s |
| `solar_panel_cleaning` | job 23 | 11 (jobs 29, 33) | **4** (31 to 34) | audit of job 33 | 6.0 s |
| `locksmith_callout` | job 21 | 14 (jobs 24, 29, 34) | **4** (30, 31, 33, 34) | audit of job 34 | 11.4 s |
| `car_valeting` | job 20 | 18 (jobs 23, 33, 34, 35, 37) | **4** (30, 32, 36, 37) | audit of job 37 | 16.2 s |

- **The sample worked as designed.** It audited 12 of the 48 post-probation answers
  (25%). Its first audit of a wrong answer came at the 1st, 3rd, 4th and 4th wrong
  answer.
- **The drop lag added one wrong answer.** On `solar_panel_cleaning`, job 34 was served
  wrong after job 33's audit had started but before its drop took effect. This was the
  plan's caveat for back-to-back fault jobs.
- **No rule check dropped a planted program.** See the rule-check reading below.

**Primary 1: the checks FAILED.**
- **Condition 3 failed** on three shapes: `car_valeting`, `solar_panel_cleaning` and
  `locksmith_callout` each served 4 wrong answers. `wallpapering` met it with 1.
- **Condition 2 held:** all 4 audit drops were justified.
- **Condition 1 held as scored, on cases the task does not define.**
  - The one `RULE_PROBE` drop was of `car_valeting`'s second program, at job 49.
  - On all 4 of its cases the reference agrees with the racers' pick.
  - In each case `interior` was 12, 16, 1500 or 2000, but the description defines it
    only as 1 or 0. The dropped program treats any value but 1 as 0. Its rival treats
    any non-zero value as 1.
  - The dropped program was right on all 50 stream jobs and on every input the task
    defines.
  - A further replacement was then rejected on another such case (`interior` 1499).
    This came at the stream's last job, so it cost no answer here.
- **Condition 4 had no case.**

**Primary 3: recovery WORKED.**

| Shape | Drop's job | Replacement first serves | Jobs after |
|---|---|---|---|
| `wallpapering` | 30 | 33 | 3 |
| `solar_panel_cleaning` | 33 | 36 | 3 |
| `locksmith_callout` | 34 | 37 | 3 |
| `car_valeting` | 37 | 40 | 3 |

**Secondary (descriptive):**

- **The rule check had found every planted fault, but had not yet dropped any.** It
  drops only after all 12 adjudications. The table shows each check when the audit
  dropped its program.

  | Shape | Cases decided against the program | Adjudicated | Check status |
  |---|---|---|---|
  | `solar_panel_cleaning` | 11 | 11 | finished 2.9 s later, 12 of 12 against |
  | `wallpapering` | 7 | 7 | abandoned |
  | `locksmith_callout` | 7 | 7 | abandoned |
  | `car_valeting` | at least 1 | 3 | slow, about 13 s per adjudication |

  - **An estimate of the first decided case,** not a measurement. Assume both programs
    take about 10 s to run on the 600 cases, as in V16. The first adjudication then
    ended roughly 19 to 23 s after adoption, around job 21 to 23, on `wallpapering`,
    `solar_panel_cleaning` and `locksmith_callout`. That is before any fault job.
  - On `car_valeting` it ended about 31 s after adoption, around job 24. Its first
    case against the program could have come as late as the 3rd adjudication, about
    job 35.
- **Second programs:** all 4 are right on gold over their streams.
  - On probation, they ran at 912 ms against R's 1,101 ms on the same 40 jobs.
  - `car_valeting`'s was dropped by its rule check on undefined inputs, as described
    under Primary 1.

| | V16 (fault on probation) | V17 (fault after probation) |
|---|---|---|
| P right | 200/200 | **187/200** |
| Correctness vs R | 0.0 | **−6.5 points (−8.0 to −3.5)** |
| P/R time | 0.98 (0.91 to 1.03) | **0.99 (0.90 to 1.02)** |
| Planted wrong answers served | 0 | **13** |
| Held jobs replaced | 4 | 0 |

- **Audits:** 94 were decided at quorum, 90 matches and 4 mismatches. Every mismatch
  was backed by the reference. There was no match on a wrong served answer.
- **Input probes:** no failures.
- **Attempts:** 8 adopted (4 planted, 4 second programs) and 1 rejected.
- **Calls:** P 2,091, R 1,000.
- **Cost:** credit fell from $9.40 to $8.15, about $1.25, against an estimate of $1.10.

**Expectation:** right.
- The plan gave 0.96 for at least one shape serving 3 or more wrong answers, and about
  3 per shape on average. Three shapes served 4 and one served 1, a mean of 3.25.
- The drop-lag caveat showed on `solar_panel_cleaning`.
- Recovery and speed were as expected.
- Not foreseen:
  - the rule check's inputs outside the stated range;
  - how slow `car_valeting`'s adjudications were.

**What this shows, and what it does not:**
1. **The gap is real.**
   - Once probation ends, a dense fault is caught by the 25% sample alone, unless the
     rule check has finished. The sample let 4 wrong answers through on three shapes
     of four. That is what a 1-in-4 sample should do, not a fault in it.
   - V16, with the same faults met on probation, served none.
2. **The rule check is the missing protection, and it is slow only by design.**
   - It had decided cases against every planted program before the audit caught it:
     7 to 11 on three shapes.
   - It waits for all 12 adjudications before acting.
   - Dropping at the first case decided against the program would, on the estimate
     above, have removed three of the four planted programs before their first fault.
     `car_valeting` is uncertain.
3. **The rule check can drop a correct program over inputs the task does not define.**
   It generated `interior` values far outside "1 or 0". That is the V12 lesson again,
   now in the rule check's own generator. Generated inputs need to stay inside the
   stated ranges.
4. **Limits of this run:**
   - The streams were built so that faults first bite after probation, and then bite
     densely.
   - The figures are four plants in one run.

**Candidates for V18** (not tested here):
- the rule check drops at its first case decided against the program;
- its generated inputs stay inside each input's stated range.

Files: `fast_path_rule_probes_v17.jsonl` (`9fe5d1507810fef5b98ff35ea94dbce9781cfde09e45799924e1f58bd608b5be`) and
`fast_path_rule_probes_v17_analysis.json` (`936a94a22ad53c2d9ae09a4a9be885101e03a36831007f97ac7a39dd25f391c0`).

**Correction (V18, 2026-12-09):** the estimate above assumed about 10 s to run both
programs, taken from V16. In V16 that interval also held the replacement's adoption, so
the assumption was too high. In V18, on the same streams, the comparison took 0.1 s or
less, and the first decided case came 7 to 11 s after adoption, before every first
fault. This includes `car_valeting`.
