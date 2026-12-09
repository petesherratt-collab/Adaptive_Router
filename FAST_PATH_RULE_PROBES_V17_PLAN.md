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
