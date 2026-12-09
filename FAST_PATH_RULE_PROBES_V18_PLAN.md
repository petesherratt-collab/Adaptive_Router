# Rule probes V18: V17 again, with a rule check that acts on its first case and stays in range

**Status:** FROZEN 2026-12-09, before any race or program call with this code.

**Scope:** PROSPECTIVE, with planted faults. This is a like-for-like repeat of V17: same
bench, streams and planted programs, with two changes to the rule check.

V17 planted faults that first bite after probation. Three of the four planted programs
served 4 wrong answers each before the 25% audit sample caught them. Two things went
wrong in the rule check:
1. **It acts too late.** It had already decided 7 to 11 cases against three of the
   planted programs, and at least 1 against the fourth. But it drops a program only
   after all 12 adjudications, and the audit got there first every time.
2. **It strays outside the task.** It generated `interior` values of 12 to 2000 where
   the task says 1 or 0. On those values it dropped `car_valeting`'s correct second
   program.

## The two changes (both settings, off by default)

- **`rule_drop_first`:** the check stops at its first case decided against the program,
  and the program is dropped then.
  - Under the old rule, one such case already failed the program. So this changes when
    a program is dropped, not whether.
  - The cost: only that one case is kept as a known case for later programs, not all
    cases decided against.
- **`rule_inputs_in_range`:** the check reads each input's stated range from its own
  clause in the description (`rule_probes.stated_ranges`).
  - It reads `(at least N)`, `(N or more)`, `from A to B`, `at most N` and
    `1 if ... and 0 if not`.
  - A generated set holding a number outside its range is drawn again.
  - On the V23 descriptions it reads:
    - `cars` ≥ 1, `interior` ∈ {0, 1}, `miles` ≥ 0;
    - `rolls` ≥ 1, `strip_walls` ≥ 0;
    - `panels` ≥ 1;
    - `locks` ≥ 1, `hour` 0 to 23.
  - On the earlier benches it found only ranges that are stated.

**Checked before the run, offline and with no model call.** Each V17 rule check was
replayed with V17's own programs:
- Without ranges, the replay reproduces V17's disagreement counts exactly: 424, 336,
  435, 216 and 402.
- With ranges:
  - every planted program still disagrees with its second program, on 200 to 429 of
    600 cases;
  - `car_valeting`'s wrongly dropped second program disagrees on none.
- 8 new unit tests were added. All 760 tests pass.

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v24.py \
  --output fast_path_rule_probes_v18.jsonl --label rule_probes_v18 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --set adopt_second_on_drop=true \
  --set audit_decide_at_quorum=true --set probation_hold=true \
  --set hold_second_programs=false \
  --set rule_drop_first=true --set rule_inputs_in_range=true \
  --probes 6 --arms R,P --jobs 50 --arrival immediate --plant
```

This is V17's command with the two settings and new file names. The bench is V24,
unchanged. The fault jobs are:
- `car_valeting` 30, 32, 36, 37, 40, 46;
- `wallpapering` 30, 34 to 37, 42 to 46, 48, 49;
- `solar_panel_cleaning` 31 to 37, 43;
- `locksmith_callout` 30, 31, 33, 34, 40, 44, 45, 47.

## Readings fixed in advance

A shape is **tested** if its planted program is adopted before the shape's first fault
job. This differs from V17, where a shape counted only once its planted program had
served its 10th probation answer before the first fault. Here the rule check may drop
the program during probation, so the late case is still the one met.

**Primary 1: the checks**, scored with `score_rule_probe_drops_v3.py`. These are V17's
four conditions:
1. Every `RULE_PROBE` drop has at least one case, and on each case the reference gives
   the racers' answer, not the program's.
2. On every `AUDIT_MISMATCH` drop, the reference equals the audit's answer.
3. Every adopted program wrong on gold over its stream is dropped, having served fewer
   than 3 wrong answers.
4. No excused audit was excused for a program wrong on that job.

The checks **WORKED** if all four hold and **FAILED** if any does not. A condition with
no case is **NOT TESTED**.

**Primary 2: the late fault.** This is V17's. For each tested shape, record:
- the wrong answers its planted program serves;
- what dropped it;
- the job and seconds from adoption to the drop.

The bar is unchanged:
- **WORKED** if every tested planted program is dropped, having served fewer than 3
  wrong answers.
- **FAILED** if any serves 3 or more, or is never dropped.
- **NOT TESTED** if no shape is tested.

**Primary 3: recovery.** This is V17's. For each shape whose planted program is dropped,
a replacement must serve a program answer within 15 jobs of the drop's job. That is the
audited job for an audit drop, or the last program-served job before the drop for a
rule-check drop.
- Recovery **WORKED** if every such shape meets this.
- It **FAILED** if any does not.

**Primary 4: in range.** Every case any rule check decides against a program (each
entry in its `failures`) must have every number input inside the range the task
states. The ranges are checked against the hand-written list above, not the parser.
- **WORKED** if every case is in range.
- **FAILED** if any case is out of range.
- **NOT TESTED** if no case is decided against any program.

**Secondary (descriptive, not criteria):**
- **Each rule check:** seconds from adoption to the second program, to the comparison,
  and to each verdict, with the verdicts in order.
- **Programs dropped by `RULE_PROBE`** that are right on gold over the whole stream:
  any such drop, with its cases.
- **Second programs:** whether each is right on gold.
- **P against R** on time and correctness, beside V17 (0.99, −6.5 points) and V16
  (0.98, 0.0).
- **Audits, calls and cost.**

**Expectation, stated before the run (not a criterion):**
- **When the rule check drops the program.** In V17, the second program was written 6
  to 8 s after adoption, and both programs took about 10 s to run. One adjudication
  took about 2.4 s (`wallpapering`, `solar_panel_cleaning`), 4.6 s
  (`locksmith_callout`) or about 13 s (`car_valeting`, on inputs outside its range).
  - So, if the first case decided goes against the program, the drop comes about 19 to
    25 s after adoption: around 8 to 11 jobs later.
  - With adoption at job 10 to 16, as in V17, that is about job 20 to 27: before every
    first fault, and often while the program is still on probation.
- **Planted wrong answers served:** none, on all four shapes.
  - `car_valeting` has only one kind of disagreement now: the access charge on SUVs,
    which is clear-cut.
- **Conditions:** 1 and 3 hold, and condition 2 likely has no case. Primary 2 WORKED
  with 0 wrong answers. Primary 3 WORKED, with the second program written before the
  drop. Primary 4 WORKED.
- **Second programs** right on gold. No `RULE_PROBE` drop of a correct program.
- **P** about 200/200, at a time ratio of about 0.95 to 1.0.
- **The likeliest failures:**
  - the first adjudications go the program's way or stay undecided, which delays the
    drop toward job 30;
  - a shape adopts late (after job 20), leaving the rule check too little time;
  - a second program wrong on gold.

## Cost and stop rules

- **Estimate: about $1.05.** V17 cost $1.25; fewer adjudications now.
- **Credit before the run:** about $8.15, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.
