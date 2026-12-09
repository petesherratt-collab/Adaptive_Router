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

## Result (2026-12-09): all four primaries WORKED; 0 planted wrong answers, against V17's 13 on the same streams

The run completed with no stop. All frozen hashes were checked unchanged after the run.
P was right on 200 of 200 jobs and R on 200 of 200.

**Primary 2: the late fault WORKED.** All four shapes were tested: each planted program
was adopted by job 15, and the first fault came at job 30 or 31.

| Shape | Adopted before job | Dropped by | Adoption to drop | Drop's job | Wrong answers served (V17) |
|---|---|---|---|---|---|
| `wallpapering` | 12 | rule check, 1st case | 7.3 s | 14 | **0** (1) |
| `solar_panel_cleaning` | 11 | rule check, 1st case | 7.5 s | 14 | **0** (4) |
| `locksmith_callout` | 11 | rule check, 1st case | 10.9 s | 15 | **0** (4) |
| `car_valeting` | 15 | rule check, 1st case | 10.9 s | 19 | **0** (4) |

- Each planted program was dropped while still on probation, after 3 to 5 held answers.
  None of those answers met a fault, so all were right.
- Each was dropped 11 to 16 jobs before its first fault.

**Primary 1: the checks WORKED.**
- **Condition 1 held.** Each of the 4 `RULE_PROBE` drops rests on one case, and on each
  the reference gives the racers' answer.
- **Condition 3 held.** Each planted program was dropped having served no wrong answer.
  No other program was wrong on gold.
- **Conditions 2 and 4 had no case.** There was no audit drop and no excused audit.

**Primary 3: recovery WORKED.**

| Shape | Last program job before the drop | Replacement first serves | Jobs after |
|---|---|---|---|
| `solar_panel_cleaning` | 14 | 15 | 1 |
| `wallpapering` | 14 | 16 | 2 |
| `locksmith_callout` | 15 | 17 | 2 |
| `car_valeting` | 19 | 21 | 2 |

**Primary 4: in range WORKED.** The four cases decided against a program were all inside
the stated ranges (hand-written list):

| Shape | Case |
|---|---|
| `car_valeting` | cars 11, interior 0, miles 1960, `suv` |
| `wallpapering` | rolls 15, strip_walls 3000 |
| `solar_panel_cleaning` | panels 2654 |
| `locksmith_callout` | locks 1, hour 0 |

Three of the cases use large values. No upper bound is stated for those inputs, so the
task defines them.

**Secondary (descriptive):**

- **Each rule check:**
  - The second program was written 3.7 to 7.7 s after adoption.
  - Both programs ran on the 600 cases in 0.1 s or less.
  - The first adjudication took 2.5 to 4.0 s.
  - On every shape it went against the program.
  - Disagreements: `car_valeting` 200 (1 kind), `wallpapering` 429, `solar_panel_cleaning`
    216 and `locksmith_callout` 213 (3 kinds each). These are the offline replay's
    counts exactly.
- **Correction to V17's estimate:** V17's write-up assumed about 10 s to run both
  programs, taken from V16. In V16 that interval also held the replacement's adoption:
  the program had been dropped while its second program was being written, and that
  replacement was adopted inside the check. So the first decided case comes sooner
  than V17 estimated.
- **No correct program was dropped.** All four second programs are right on gold, and
  their own rule checks found no disagreement in range. On probation they ran at
  943 ms against R's 1,130 on the same 40 jobs.

| | V16 (fault on probation) | V17 (fault after probation) | V18 (same streams, new rule check) |
|---|---|---|---|
| P right | 200/200 | 187/200 | **200/200** |
| Correctness vs R | 0.0 | −6.5 points | **0.0** |
| P/R time | 0.98 (0.91 to 1.03) | 0.99 (0.90 to 1.02) | **0.93 (0.86 to 1.00)** |
| Planted wrong answers served | 0 | 13 | **0** |
| Planted programs dropped by | audit (held) | audit (sampled) | **rule check** |
| Correct programs dropped | 0 | 1 (out of range) | **0** |

- **After adoption,** P's median was 961 ms against R's 1,109 (0.87).
- **Audits:** 85 decided at quorum, all matches. No audit was needed to drop anything.
- **Attempts:** 8 adopted (4 planted, 4 second programs), none rejected.
- **Calls:** P 1,816 (V17: 2,091), R 1,000.
- **Cost:** credit fell from $8.13 to $7.26, about $0.87, against an estimate of $1.05.

**Expectation:** right on the outcome, and faster than predicted.
- The plan expected drops 19 to 25 s after adoption, around job 20 to 27. They came at
  7.3 to 10.9 s, jobs 14 to 19, because the 10 s run-time assumption was wrong (see the
  correction above).
- No planted wrong answer, no correct program dropped, and 200/200 were all as
  expected.
- The time ratio, 0.93, was a little better than the expected 0.95 to 1.0.

**What this shows, and what it does not:**
1. **A rule check that acts on its first decided case closes V17's gap on these
   faults.**
   - On the same streams, every planted program was dropped 7 to 11 s after adoption,
     before its fault ever bit: 0 wrong answers against V17's 13.
   - The change alters only when a program is dropped, not whether: under the old rule
     the same single case already failed it.
2. **Keeping generated inputs in the stated ranges stopped the false drop.** The case
   that dropped `car_valeting`'s correct second program in V17 cannot be generated now.
   This run dropped no correct program.
3. **On these plants, the rule check now does the work the hold did in V14 to V16,**
   whenever the fault bites. Each planted program was gone before the 25% sample or the
   end of probation mattered.
4. **What remains untested:**
   - A fault that the rule check's second program shares: there is then no
     disagreement to judge, and only the audits are left.
   - A fault on inputs the generator does not reach.
   - A range phrased in words the parser does not read. That input then gets no range,
     as before.
   - A first adjudication that goes the wrong way or stays undecided. Here all four went
     against the planted program at the first try.
   - The figures are four plants in one run.

Files: `fast_path_rule_probes_v18.jsonl` (`0aab955726c08ca0a5a7002206b6568db5e5cf90cf9be948bb12e9a7bdf4b26f`) and
`fast_path_rule_probes_v18_analysis.json` (`b5a0e8dfda171342bc0d2014e57472700f04f3d3818ca11109b75c8aac4bbdd3`).
