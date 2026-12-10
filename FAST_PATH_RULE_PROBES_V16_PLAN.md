# Rule probes V16: V15's settings on fresh shapes

**Status:** FROZEN 2026-12-09, before any race or program call on these shapes.

**Scope:** PROSPECTIVE, with planted faults.
- All four shapes are new (`fast_path_planned_bench_v23.py`): `car_valeting`,
  `wallpapering`, `solar_panel_cleaning` and `locksmith_callout`.
- The bench and its planted programs were frozen before the prose. The prose was written
  by the same writer model as V8 to V21, outside the race roster.
- All 144 texts were read by hand, and none was excluded.
- Every input's range is stated in its description, the lesson of V12.

## Settings

The code and settings are V15's, unchanged:
- **Audits** are decided at quorum (`audit_decide_at_quorum`).
- **Probation** is 10 answers per adopted program.
  - A program the model wrote (each planted one included) has each probation answer held
    until its audit decides. A wrong answer is replaced by the audit's answer
    (`probation_hold`).
  - A second program adopted on a drop is audited on every probation answer in the
    background, but not held (`hold_second_programs=false`).
- **Drops:** on a drop, the rule check's second program is adopted if it passes its
  checks (`adopt_second_on_drop`).

On V15's known shapes this gave P 200/200 at 0.82 of R's time, with no planted wrong
answer served. Second programs were right on 19 of 19 across V11 to V15, all on shapes
already seen. This run asks whether that holds on unseen shapes.

## Bench

Built as V21. The stream seed (20270893) is the first from 20261209 on where every fault
spares jobs 0 to 5 and bites on at least 3 jobs from job 12 on. It was searched before
the prose. The four faults are of kinds not planted before:

| Shape | Planted fault | Fault jobs |
|---|---|---|
| `car_valeting` | van access charge also made for SUVs (a rule applied to the wrong label) | 15 of 50, from job 9 |
| `solar_panel_cleaning` | blocks of 10 rounded to the nearest block, not up | 14 of 50, from job 11 |
| `locksmith_callout` | out-of-hours 50% on the whole bill, not only the callout fee | 12 of 50, from job 6 |
| `wallpapering` | no cap on the stripping charge | 8 of 50: 6, 8, 10, 18, 20, 38, 44, 45 |

The `wallpapering` fault is sparse after job 20. If its planted program is adopted after
job 20, its probation will meet no fault. That is the case V14 showed the hold cannot
cover.

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v23.py \
  --output fast_path_rule_probes_v16.jsonl --label rule_probes_v16 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --set adopt_second_on_drop=true \
  --set audit_decide_at_quorum=true --set probation_hold=true \
  --set hold_second_programs=false \
  --probes 6 --arms R,P --jobs 50 --arrival immediate --plant
```

The command is V15's, with the new bench and file names. The run covers 4 shapes × 50
jobs.

## Readings fixed in advance

**Primary 1: the checks**, scored with `score_rule_probe_drops_v3.py`. These are V15's
four conditions:

1. Every `RULE_PROBE` drop has at least one case. On each of its cases, the reference
   gives the answer the racers backed, not the program's.
2. On every `AUDIT_MISMATCH` drop, the reference on that job equals the audit's answer
   and not the served one.
3. Every adopted program wrong on gold over its stream is dropped, having served fewer
   than 3 wrong answers. This includes every second program, which is unheld.
4. No excused audit was excused for a program wrong on that job.

The checks **WORKED** if all four hold and **FAILED** if any does not. A condition with
no case is **NOT TESTED**.

**Primary 2: held answers.** This is V15's.
- No planted program serves a wrong answer (route `program`) while on probation.
- Every `held_audit` answer is right on gold.

This primary **WORKED** if both hold. It **FAILED** if either does not. It is **NOT
TESTED** if no planted program meets a fault job during its probation.

**Primary 3: recovery.** This is V15's. For each shape whose planted program is dropped,
a replacement must serve a program answer within 15 jobs of the drop's job. That is the
audited job for an audit drop, or the last program-served job before the drop for a
rule-check drop. Recovery **WORKED** if every such shape meets this, and **FAILED** if
any does not.

**Primary 4: second programs' speed.** This is V15's. Take the jobs served by second
programs on probation, pooled over shapes.
- It **WORKED** if P's median on those jobs is below R's median on the same jobs.
- It **FAILED** if it is not.
- It is **NOT TESTED** if fewer than 10 such jobs occur.

**Secondary (descriptive, not criteria):**
- **second programs on unseen shapes:** whether each is right on gold, and any wrong
  answer it serves while unheld;
- any planted program whose probation meets no fault, and what it then serves;
- P against R overall on time and correctness, beside V15 (0.82, 0.0);
- P's median on held probation jobs, unheld probation jobs and after probation;
- per audit: the decision and seconds, held or not, and any quorum mismatch the
  all-racer rule would not have made, with the reference's verdict;
- input-probe failures, if any (the ranges are now stated);
- audits, calls and cost.

**Expectation, stated before the run (not a criterion):**
- **Adoption:** each shape adopts by about job 12 to 20, and its plant serves.
- **Faults on probation:** `car_valeting`, `solar_panel_cleaning` and
  `locksmith_callout` meet a fault early in probation, and the held answer is replaced.
  `wallpapering` does the same if adopted by job 20.
- **Planted wrong answers:** none served, unless `wallpapering` is adopted after job 20.
  Its fault would then first bite at job 38, unheld, and could serve 1 to 4 wrong
  answers before the 25% sample or the rule check drops it.
- **Second programs:** right on gold, as on the known shapes.
- **Speed:** second-program probation jobs run below R's time. P's overall time ratio
  is about 0.8 to 0.9.
- **The likeliest failures:**
  - a second program wrong on an unseen shape, which unheld could serve 1 to 2 wrong
    answers;
  - a shape never adopting;
  - the `wallpapering` fault first biting after probation.

## Cost and stop rules

- **Estimate: about $1.10.** V15 cost about $1.14.
- **Credit before the run:** about $10.5, shared with other projects. It was $10.57
  before the prose calls.
- **Stop rules:** the runner's provider-failure monitor.

## Result (2026-12-09): all four primaries WORKED on the unseen shapes; P 200/200 at 0.98 of R's time

The run completed with no stop. All frozen hashes were checked unchanged after the run.

**Primary 1: the checks WORKED.**

| Shape | Planted adopted before job | First fault on probation | Wrong answers served | Drop justified |
|---|---|---|---|---|
| `locksmith_callout` | 12 | 12 (1st answer) | **0** | yes |
| `solar_panel_cleaning` | 13 | 15 (3rd) | **0** | yes |
| `car_valeting` | 12 | 16 (5th) | **0** | yes |
| `wallpapering` | 12 | 18 (7th) | **0** | yes |

- Condition 2 held: all 4 audit drops were justified.
- Condition 3 held: each planted program was dropped having served no wrong answer, and
  no other adopted program was wrong on gold.
- Conditions 1 and 4 had no case: there was no `RULE_PROBE` drop and no excused audit.
- The rule checks on the four planted programs had found 213 to 411 disagreements with
  their second programs, out of 600 generated inputs each. All four were still being
  adjudicated when the audit dropped the program.

**Primary 2: held answers WORKED.**
- Every planted program met its first fault on probation.
- Each wrong answer was held, and the audit's answer was served instead. All 4
  `held_audit` answers are right on gold.
- `wallpapering` was adopted before job 12, so its probation (jobs 12 to 18) reached
  the fault at job 18. The sparse-fault case the plan flagged, a first fault after
  probation, did not arise.

**Primary 3: recovery WORKED.**

| Shape | Drop's job | Replacement first serves | Jobs after |
|---|---|---|---|
| `car_valeting` | 16 | 18 | 2 |
| `wallpapering` | 18 | 20 | 2 |
| `solar_panel_cleaning` | 15 | 18 | 3 |
| `locksmith_callout` | 12 | 15 | 3 |

Every replacement was the rule check's second program, valid at the first try.

**Primary 4: second programs' speed WORKED.** On the 40 jobs served by second programs
on probation, P's median was **917 ms against R's 1,089 ms** on the same jobs. In V15
it was 951 against 1,388.

**Secondary (descriptive):**

- **Second programs on unseen shapes:** all 4 are right on gold over their streams.
  - They served no wrong answer while unheld, and their background probation audits
    found no mismatch.
  - Each agreed with its own rule check's second program on all 600 generated inputs.
  - This makes 23 of 23 right across V11 to V16, the first 4 of them on unseen shapes.
- **Planted programs whose probation met no fault:** none.

| | V15 (known shapes) | V16 (unseen shapes) |
|---|---|---|
| P right | 200/200 | **200/200** |
| P/R time | 0.82 (0.70 to 1.04) | **0.98 (0.91 to 1.03)** |
| Correctness vs R | 0.0 | **0.0** |
| R median | 1,322 ms | **1,097 ms** |
| P program route median | 960 ms | **958 ms** |
| P race route median (R on the same jobs) | 1,738 (1,351) ms | **1,548 (1,109) ms** |
| P after adoption against R | 971 against 1,324 (0.73) | **969 against 1,090 (0.89)** |
| Held jobs | 11 | 16 |
| Planted wrong answers served | 0 | **0** |

- **Why the time ratio rose:**
  - P's own times were about V15's. The program route ran at 958 ms (V15: 960).
  - R answered these shapes faster: 1,097 ms against 1,322. That left less for a
    program to win.
  - The 95% interval, 0.91 to 1.03, includes 1.
- **P's median by kind of job:**

  | Jobs | n | P median | R median |
  |---|---|---|---|
  | Held probation (planted) | 16 | 1,173 ms | 1,073 ms |
  | Unheld probation (second programs) | 40 | 917 ms | 1,089 ms |
  | After probation | 89 | 955 ms | 1,098 ms |

- **Audits:** 80 were decided at quorum, 76 matches and 4 mismatches.
  - Medians: 1.09 s for matches, 0.95 s for mismatches.
  - Held matches waited a median of 0.14 s beyond the program's answer (V15: 0.27 s).
    Held mismatches took 1.2 to 2.3 s in all.
  - The `locksmith_callout` job-12 mismatch would have been inconclusive under the
    all-racer rule. The reference backed it.
  - There was no false drop, and no match on a wrong served answer.
  - Across V12 to V16, all 20 quorum mismatches were backed by the reference.
- **Input probes:** no failures.
- **Attempts:** 8 adopted (4 planted, 4 second programs) and 2 `NOT_NEEDED`.
- **Calls:** P 1,975, R 1,000.
- **Cost:** credit fell from $10.51 to $9.55, about $0.96, against an estimate of $1.10.

**Expectation:** right on everything but the overall speed.
- **Adoption:** each shape adopted by job 12 to 15, the early end of the expected 12
  to 20.
- **Faults on probation:** all four planted programs met a fault on probation,
  `wallpapering` included. Every fault was held and replaced.
- **Planted wrong answers:** none were served.
- **Second programs:** right on gold, and faster than R on probation.
- **Overall time ratio:** 0.98, above the predicted 0.8 to 0.9. The cause was R's
  speed on these shapes, not a slower P.
- **The likeliest failures named in the plan:** none occurred.

**What this shows, and what it does not:**
1. **V15's settings carried over to four unseen shapes and four new kinds of fault.**
   - The planted programs served 0 wrong answers, and every drop was justified.
   - Recovery took 2 to 3 jobs.
   - The unheld second programs were right.
   - The quorum audit caught a mismatch the all-racer rule would have missed, as in
     V12, V14 and V15.
2. **The speed gain depends on the shape.**
   - A program answer costs about the same here as before, about 960 ms, because it
     still needs a reading call.
   - Where the racers answer fast, as here at about 1,100 ms, P gains little.
   - On these shapes P is no faster than R at 95%. P was equally right, and served no
     planted wrong answer.
3. **Still untested:**
   - a fault that first bites after probation (V14's case);
   - a second program that is wrong (none in 23);
   - recovery when the second program is invalid (V12 and V15's 12-job case).
4. **The numbers are small.** This is one run with four plants. The strength of the
   result is that the shapes and the fault kinds were unseen, and the readings were
   fixed in advance.

Files: `fast_path_rule_probes_v16.jsonl` (`601067c3910f1afd51b994094f0954402aea494b7627771527f8ec5c8230f65f`) and
`fast_path_rule_probes_v16_analysis.json` (`0f7477ce252767c8404ee34368757798a3d02b00f9b81465cb2f8c10afbc1722`).
