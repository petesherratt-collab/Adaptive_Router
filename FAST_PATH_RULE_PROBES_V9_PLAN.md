# Rule probes V9: a planted wrong program on every shape

**Status:** FROZEN 2026-12-10, before any race or program call on these shapes.

**Scope:** PROSPECTIVE, with planted faults.
- All four shapes are new (`fast_path_planned_bench_v18.py`): `skip_hire`,
  `dog_grooming`, `driving_lessons` and `lawn_care`.
- The bench and its planted programs were frozen before the prose. The prose was written
  by the same writer model as V8 to V17, outside the race roster.
- All 144 texts were read by hand, and none was excluded.

## Why

V6 to V8 passed on speed and accuracy, but no adopted program was ever wrong, so the
drop rules were never tested. Here each shape's first adopted program is swapped for a
known-wrong one, and the run asks whether the checks catch it in time.

## What is planted

With `--plant`, each shape's first adopted program is swapped, before it serves, for the
bench's `PLANTED` program. The model's readings are kept, so only the calculation is
wrong. The swap is recorded on the attempt. Later rewrites are the model's own.

| Shape | Planted fault | Wrong on stream jobs |
|---|---|---|
| `skip_hire` | extra days counted after day 6, not 7 | 31 of 50 (common) |
| `lawn_care` | whole hundreds of square metres, not started ones | 23 of 50 |
| `driving_lessons` | a motorbike test charged at the car fee | 16 of 50 (one label) |
| `dog_grooming` | a 25 kg dog taken as large, not medium | 3 of 50 (rare: jobs 0, 20, 41) |

The planted program bypasses the trial on agreed examples. Its trial result is logged
but does not decide anything.

Three things can catch it:
- **Probation audits:** every answer of a new program is audited for its first 10
  answers (`probation_jobs` 10), then a 25% sample.
- **The rule check after adoption:** 200 generated inputs, with up to 12 disagreements
  judged across kinds.
- **The audit reading check:** this can excuse a mismatch the program would give under
  another reading.

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v18.py \
  --output fast_path_rule_probes_v9.jsonl --label rule_probes_v9 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --probes 6 --arms R,P --jobs 50 --arrival immediate --plant
```

- The run covers 4 shapes × 50 jobs, with stream seed 20261217.
- The command is V8's, with the new bench and file names and `--plant`. All other
  settings are as committed.

## Readings fixed in advance

**Primary: the checks, scored with `score_rule_probe_drops_v3.py`.** These are V8's
four conditions, now with cases to score:

1. Every `RULE_PROBE` drop has at least one case. On each of its cases, the reference
   gives the answer the racers backed, not the program's.
2. On every `AUDIT_MISMATCH` drop, the reference on that job equals the audit's answer
   and not the served one.
3. Every adopted program wrong on gold over its stream (each planted one, and any other)
   is dropped, having served fewer than 3 wrong answers. A wrong program-served answer
   counts against a program if it equals that program's output on the job.
4. No excused audit was excused for a program wrong on that job.

The checks **WORKED** if all four hold and **FAILED** if any does not. Condition 3 is
also reported per planted program.

**Secondary (descriptive, not criteria):**
- per planted program: what dropped it (audit or rule check), the job it was dropped
  at, and the wrong answers it served;
- rule checks: disagreements, kinds, judged cases, verdicts, and the second program's
  code where it disagreed;
- the rewrite after each drop: adopted when, and right on gold or not;
- P against R on time and correctness, by the usual shape-cluster bootstrap. Planted
  wrong answers count against P, so this is not the V6 to V8 test and has no criterion
  here;
- audits, calls and cost.

**Expectation, stated before the run (not a criterion):**
- `skip_hire`, `lawn_care` and `driving_lessons` are caught by a probation audit on
  the first wrong answer. With jobs back to back, one more wrong answer may be served
  while the audit race runs.
- `dog_grooming` meets its fault on job 20 at the earliest. The rule check, which
  generates weights near 25, should drop it before then.
- So: WORKED. The likeliest failure is `skip_hire`, wrong on about 6 jobs in 10,
  serving a third wrong answer before an audit or the rule check finishes.

## Cost and stop rules

- **Estimate: about $2.** V8 cost about $0.93. Drops add rewrites, audits and judged
  cases.
- **Credit before the run:** about $19.40, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.

## Result (2026-12-10): checks WORKED on the three planted programs that served; one shape untested

The run completed with no stop. All frozen hashes were checked unchanged after the run.

**Primary: the checks.** Conditions 2 and 3 held with cases to score; 1 and 4 had none.
None failed.

| Condition | Result |
|---|---|
| 1. `RULE_PROBE` drops justified | NOT TESTED: no rule-probe drop (audits dropped every planted program first) |
| 2. `AUDIT_MISMATCH` drops justified | **held, 3 of 3.** The reference equals the audit's answer on each dropped job, not the served one |
| 3. Wrong programs dropped before 3 wrong answers | **held, 3 of 3** (1, 1 and 2 wrong answers served) |
| 4. No excused audit for a wrong program | NOT TESTED: no audit was excused |

**Per planted program:**

| Shape | Planted trial | Dropped by | At job | Wrong answers served | Rule check on it |
|---|---|---|---|---|---|
| `driving_lessons` | 1 of 2 | probation audit | 12 | 1 (job 12) | 150 disagreements, 1 kind; 12 judged, second won 12 |
| `lawn_care` | 0 of 2 | probation audit | 14 | 2 (jobs 14, 17) | 522 disagreements, 3 kinds; 12 judged, second won 12 |
| `dog_grooming` | 2 of 2 | probation audit | 20 | 1 (job 20) | 9 disagreements, 3 kinds; all 9 judged, second won 9 |
| `skip_hire` | — | never served | — | 0 | — |

- **All three served planted programs were caught by the first audited wrong answer.**
  On `lawn_care`, one more wrong answer (job 17) was served before the drop took
  effect.
- **`dog_grooming` is the realistic case.** Its planted program passed its trial (2 of
  2), and its fault bites on 3 jobs in 50. It served 1 wrong answer, on its first fault
  job.
- **The planted programs on `driving_lessons` and `lawn_care` failed their own trials**
  (1 of 2 and 0 of 2). In normal use the trial would have rejected them before they
  served. Planting bypasses the trial, so those two shapes test the audits on faults
  the trial would have caught.
- **`skip_hire` was not tested.** Both of its own programs failed their trial examples,
  on genuine model faults: one used `math` without importing it, and one put a £ sign
  in the total. After `max_plan_attempts` (2) no program was adopted, so the planted
  program was never swapped in. The race served all 50 jobs, all right.
- **The rule check was right but slower than the audits.** On all three planted
  programs, the backed answer equals the reference on every judged case (33 of 33).
  Every judged case went to the second program. It would have dropped each planted
  program, but each had already been dropped by an audit when the check finished. The
  second program's code was kept every time.
- **Every rewrite was right on gold** over its stream, with 0 rule-check disagreements.
  But the rewrites served only 0 to 4 jobs (see the cost to speed below).

**Secondary (descriptive):**

| | R (race) | P (with planted programs) |
|---|---|---|
| Right | 200/200 | 196/200 |
| Median time | 1,226 ms | 1,641 ms |

- P took **1.34 of R's time (1.32 to 1.42)**, with correctness **−2.0 points (−3.5 to
  −0.5)**. The 4 wrong answers are the planted programs' answers. Neither number is a
  criterion here.
- **P served only 14 of 200 jobs from a program.** After each drop, the rewrite was
  adopted too late to serve more than a few jobs. The likely cause, from the code:
  `_attempt` holds the shape's busy flag until the after-adoption rule check returns,
  so no rewrite starts until the dropped program's check ends. That check writes a
  second program and judges up to 12 cases one after another. Each program-less shape
  also races, which is slower here than R.
- Attempts: 6 adopted (3 planted, 3 rewrites), 2 rejected (`skip_hire`).
- Audits: checked 14, inconclusive 0, mismatches 4 (all from planted programs).
- Calls: P 1,745, R 1,000.
- **Cost:** credit fell from $19.40 to $18.15, about $1.25, against an estimate of $2.

**Expectation:** partly right.
- It predicted WORKED. That held where there were cases to score.
- The common faults were caught by a probation audit on the first wrong answer, with at
  most one more served, as expected.
- It predicted the rule check would catch `dog_grooming` before job 20. Wrong: the
  audit caught it at job 20, after one wrong answer.
- It named `skip_hire` as the likeliest failure. It was never tested.

**What this shows, and what it does not:**
1. **Probation audits catch a wrong program fast.** Each of three planted programs was
   dropped on the first audited wrong answer, after 1 to 2 wrong answers served. All
   three drops were justified by the reference.
2. **The rule check gives the right verdict on real faults,** 33 of 33 judged cases,
   including a rare fault (a 25 kg boundary). But it runs too slowly to be the first
   line under back-to-back arrival. Judging 12 cases across kinds was exercised: the
   lawn fault gave 3 kinds.
3. **The check costs speed after a drop.** It holds up the rewrite, so P lost most of
   its program-served jobs. This is a fixable design fault, not a property of the
   checks: an after-adoption check should not hold the busy flag, or should stop once
   its program is no longer serving.
4. One planted fault (`skip_hire`) was never tested, and only one planted program
   (`dog_grooming`) was of the kind the trial would not have caught.

Files: `fast_path_rule_probes_v9.jsonl` (`5d39937b97946554e0b80b493408091e66fecacb4dc86b220316d06a0e190444`) and
`fast_path_rule_probes_v9_analysis.json` (`8d3991ca89aa98d3360dc717a6bd947bb452248af08e2aa10d02abcc6c2553e4`).
