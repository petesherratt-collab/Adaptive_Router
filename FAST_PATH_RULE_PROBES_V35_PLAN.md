# Rule probes V35: how much of the holds' cost under a slow check is the check hold

**Status:** FROZEN 2026-12-11, before any race or program call with this run.

**Scope:** PROSPECTIVE. V34's run with one change: in arm P, `hold_until_checked` is off.
Probation still holds each program's first 10 answers. Every rule check still starts 60 s
late. Nothing is wrong: no planted program and no outage.

## The question

V34 measured what the default holds cost when every rule check starts 60 s late: P's
program answers took about 18% longer than U's by mean times (1.185, 1.0995 to 1.267).
- **Two holds made up that cost.** Probation held each program's first 10 answers (40 in
  all). The check hold then held 10 to 15 more a shape, until the late check finished
  (49 in all).
- Each held answer cost about 350 ms. Counting held answers, the check hold would be
  about 55% of the cost.
- **P's unheld program answers were also 30 ms slower than U's** (none in V33). Its
  cause is not established. If the check hold is behind it, it is part of that hold's
  cost too.
- **So, with the check hold off and probation kept, how much of V34's cost remains?**
  This is open item 1 of the handoff. Open item 2, the 30 ms, is read alongside.

**What turning it off gives up:** answers after probation are served unheld while the
check is pending.
- **This run counts them.** It cannot show their risk, because nothing is wrong.
- V29 to V30 showed the risk with a planted fault: a program served unchecked while its
  check waited. On one shape it was dropped a single job before its first wrong answer.

## Code change since V34

- **`analyze_check_delay_v1.py`:**
  - **`--line`** sets the line P/U by means is read against. The default, 1.10, is V34's.
  - It now reports P's program answers after probation that began before the check
    finished and were not held: `unheld_while_check_pending`, per shape and in all.
  - It also reports the run's total `check_holds` and its `hold_until_checked` setting.
  - On V34's file it reproduces every V34 figure. Its new count there is 0: the check
    hold held every such answer.
- **Tests:** 2 new on the analysis. The full suite passes (832).
- No other code changed. The shipped config is unchanged: `hold_until_checked` stays on.

## Bench and run

Bench V30, unchanged. V34's command with `hold_until_checked=false` added.
- `--set` changes the base settings, which arm P uses.
- Arm U already has every hold off.
- Arm R races every job and uses no hold.

```
OPENROUTER_API_KEY=sk-or-v1-dummy python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v30.py \
  --output fast_path_rule_probes_v35.jsonl --label rule_probes_v35 --set plan_shadow=false \
  --set hold_until_checked=false --probes 6 --arms R,P,U --unheld --jobs 70 --arrival immediate \
  --plant-check-delay 60
```

- 4 shapes, 70 jobs each, arms R, P and U in an order shuffled per job.

**After the run:**
- `python analyze_check_delay_v1.py fast_path_rule_probes_v35.jsonl --line 1.0925 --output
  fast_path_rule_probes_v35_delay_analysis.json`;
- `python analyze_write_once_v1.py fast_path_rule_probes_v35.jsonl --primary P --output
  fast_path_rule_probes_v35_analysis.json`;
- `python score_rule_probe_drops_v5.py fast_path_rule_probes_v35.jsonl
  fast_path_planned_bench_v30`.

## Readings fixed in advance

**Primary 1: what probation alone costs with a slow check.** P against U: the ratio of
mean answer times over the jobs both arms answered from a program, with its 95% interval.
It is read against 1.0925, half of V34's measured cost (1.185).
- **SMALL: most of V34's cost was the check hold,** if the interval's upper bound is below
  1.0925.
- **LARGE: most of it was not the check hold,** if its lower bound is above 1.0925.
- **UNDECIDED** otherwise.
- The point estimate gives the check hold's share of V34's cost: (1.185 − P/U) / 0.185.
  This share is descriptive, because it takes V34's figure as exact.

**Primary 2: the run tested what it meant to.**
- **MET** if both hold:
  - on every shape, P's first rule check finished after its program's 11th answer began
    (the delay outlasted probation, as in V34);
  - P made no check hold (`check_holds` 0).
- **NOT MET** otherwise. Primary 1 is then reported per shape, saying where the condition
  failed.

**Primary 3: speed against racing.** P against R, by the frozen analysis criterion: the
median time ratio's upper bound below 1.0, and the correctness difference's lower bound
above −0.02.
- **SUPPORTED** if both hold.
- **NOT SUPPORTED** otherwise.
- U against R is reported the same way, descriptively.

**Primary 4: correctness.**
- **The checks on P,** by scorer v5's four conditions: WORKED if all hold, FAILED if any
  does not, NOT TESTED where a condition has no case. With nothing planted, all will
  likely have none.
- **Alongside:** each arm's wrong answers.

**Descriptive (not criteria):**
- **What turning the check hold off gives up:** P's answers after probation served while
  its check was pending (`unheld_while_check_pending`), per shape.
- **Open item 2:** P minus U on unheld program answers, against V34's +30 ms and V33's
  −4 ms. If it stays near 30 ms, the check hold did not cause it.
- **P's held answers** (probation only, expected) and P minus U on them.
- **The share** in Primary 1, and P/U by means read against V34's 1.10 line.
- **V33's measure:** P against U by the ratio of medians.
- **Ratios over all jobs:** P against U, P against R and U against R, by means.
- Programs adopted and dropped, audits per arm, routes and median times per arm, calls
  and cost.

## Expectation (stated before the run, not a criterion)

- **Adoption,** as in V33 and V34, before jobs 6 to 12.
- **Primary 2 MET:** the delay outlasts probation as in V34. No check hold.
- **P holds 40 answers,** its first 10 program answers on each shape, each costing about
  350 ms more than U's.
- **About 10 to 18 answers a shape are served while the check is pending,** 40 to 70 in
  all. V34's checks finished after 20 to 25 program answers had begun. Without the check
  hold, P answers faster, so a few more may begin before the check ends.
- **Primary 1:** P/U by means about 1.06 to 1.10.
  - Probation alone (40 held answers of about 245, at 350 ms each) gives about 1.07.
    V33's figure, with checks inside probation, was 1.062.
  - If P's unheld answers are again 30 ms slower than U's, add about 0.03.
  - So likely UNDECIDED against 1.0925, possibly SMALL. The share of V34's cost from the
    check hold: about 45% to 65%.
- **Open item 2:** no firm expectation. Both suspected causes shrink without the check
  hold.
  - P audits each held answer, so its audits fall to about 90 (V34: 127; U: 83).
  - P no longer waits on the check.
  - So if the 30 ms goes, this run cannot say which caused it. If it stays, neither did.
- **Primary 3 SUPPORTED:** P/R by medians about 0.78 to 0.85 (V33: 0.78, V34: 0.88).
- **Primary 4:** every arm right on all 280 jobs or nearly; the checks NOT TESTED.

## Cost and stop rules

- **Estimate:** about $1.60, as V34 ($1.58). Turning the hold off adds no calls.
- **Credit before the run:** about $23.08, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.
- **Time:** about 30 minutes, as V34.

## Result (2026-12-11): probation alone cost about 6%, so about 70% of V34's cost was the check hold (SMALL); 47 answers served while a check was pending; P against R SUPPORTED (0.79); checks NOT TESTED; every arm right on all 280 jobs

The run completed with no stop. There were 104 rate-limit errors (HTTP 429), below the
stop rule, and no job errors. All 22 frozen hashes were checked unchanged after the run.

**What happened:**
- **Each arm adopted one program on each shape:**
  - P before jobs 9, 8, 9 and 10;
  - U before jobs 7, 10, 10 and 9.
- **Each was the model's own, and none was dropped.**
- **Every check on both arms waited its 60 s,** then ran with no disagreement (600 inputs
  compared each). The check itself took 6.1 to 7.3 s after the delay on P.
- **No audit found a mismatch** (P 93 audits, U 102).
- **No second program, rewrite or retry arose.**

**Primary 1: probation alone with a slow check is SMALL** against half of V34's cost.
- P against U by mean answer times, over the 241 jobs both answered from a program: 1.057,
  with an interval of 1.029 to 1.077. The upper bound is below 1.0925.
- So most of V34's cost was the check hold. **Its share, by the point estimates, is
  about 69%:** (1.185 − 1.057) / 0.185.
- **Per shape:**

  | Shape | P/U |
  |---|---|
  | `car_valeting` | 1.062 |
  | `wallpapering` | 1.079 |
  | `solar_panel_cleaning` | 1.015 |
  | `locksmith_callout` | 1.076 |

- Against V34's 1.10 line it is also SMALL.

**Primary 2: the run tested what it meant to (MET).**
- On every shape P's check finished 61 to 64 s after its program's first answer, after 20
  to 23 program answers had begun. The delay outlasted probation.
- P made no check hold.

**Primary 3: P against R is SUPPORTED.**
- Time 0.795 (0.694 to 0.871) by medians; correctness difference 0.0 (0.0 to 0.0).
- **U against R (descriptive):** 0.748 (0.674 to 0.810).

**Primary 4: correctness.**
- **The checks on P are NOT TESTED.** Scorer v5 found no case for any of the four
  conditions. Its summary line reads "checks WORKED", because none failed.
- **Right answers:** P 280, U 280 and R 280, each of 280.

**What turning the check hold off gave up:** 47 of P's answers after probation were served
unheld while their check was pending: 10, 12, 12 and 13 a shape. All were right. With a
wrong program, those answers would have been checked only by the 25% audit sample.

**Against V33 and V34:**

| | V33 (checks inside probation) | V34 (checks 60 s late) | V35 (60 s late, no check hold) |
|---|---|---|---|
| P's held answers | 40 | 89 | 40 |
| held after probation, for the check | 0 | 49 | 0 |
| served unheld while the check was pending | 0 | 0 | 47 |
| P minus U on a held answer, median | 359 ms | 347 ms | 289 ms |
| P minus U on an unheld program answer, median | −4 ms | 30 ms | 3 ms |
| P/U by mean program-answer times | 1.062 (post hoc) | 1.185 | 1.057 |
| P/U by median answer times | 1.017 | 1.191 | 1.062 |
| P/R by median answer times | 0.78 | 0.88 | 0.79 |
| audits, P and U | | 127 and 83 | 93 and 102 |

- **Open item 2:** P's unheld program answers were a median 3 ms slower than U's, not
  30 ms as in V34. So the 30 ms came with the check hold: from the waiting itself, or from
  auditing each check-held answer. This run cannot say which.
- **Median times:**

  | Arm | All jobs | Program answers | Race answers |
  |---|---|---|---|
  | R | 1,131 ms | none | 280 at 1,131 ms |
  | P | 899 ms | 244 at 862 ms | 36 at 1,461 ms |
  | U | 847 ms | 244 at 822 ms | 36 at 1,380 ms |

  P's held program answers took a median 1,135 ms, its unheld ones 834 ms.
- **Calls:** 5,754 in all: R 1,400, P 2,157 and U 2,197.
- **Cost:** the credit counter rose from $596.919 to $598.599, about $1.68, against an
  estimate of about $1.60. About $21.40 is left.
  - The counter lags. Read when the run ended, it showed $598.284; it caught up over the
    next half hour.
  - V34's figure, $1.58, was read too early in the same way. By this run's start the
    counter showed about $1.77 for it.
- **Time:** the jobs ran over about 4 minutes, not the 30 the plan said. V33 and V34 took
  as long; their plans' time estimates were wrong too.

**Expectation:**
- **Right:**
  - adoption before jobs 8 to 10;
  - Primary 2 MET;
  - 40 held answers;
  - 47 answers served while a check was pending (expected 40 to 70);
  - P/R SUPPORTED (0.795, within 0.78 to 0.85);
  - every arm right; the checks NOT TESTED.
- **A little low:**
  - P/U by means 1.057, just under the expected 1.06 to 1.10;
  - SMALL, which the plan gave as possible, not likely;
  - the check hold's share about 69%, above the expected 45% to 65%. The expectation
    left room for V34's 30 ms to stay, and it went.
- **Open item 2:** no firm expectation was stated. Both suspected causes were removed,
  as the plan said, and the 30 ms went with them.

**What this shows, and what it does not:**
1. **Under a 60 s check, the check hold was about 70% of the holds' cost.** Probation
   alone cost about 6% of program-answer time, as when checks finish inside probation
   (V33: 1.062). So probation's cost does not depend on how long the check takes. The
   check hold's cost does.
2. **The choice for the owner is safety against speed, and only when checks are slow:**
   - **With the check hold** (the default): about 18% on program answers over 70 jobs
     with a 60 s check. Until the check has run, every answer waits for its own
     audit.
   - **Without it:** about 6%. But 10 to 13 answers a shape were served after probation
     before the check had run, without waiting for an audit. V29 to V30 showed that a
     wrong program can serve wrong answers in that window.
   - Either way, P stayed faster than racing every job (0.79 and 0.88 of R's time), and
     right.
3. **P's 30 ms on unheld answers in V34 came with the check hold.** Without it, P's unheld
   answers were as fast as U's.
4. **What it does not show:**
   - what those 47 answers would have risked with a wrong program (nothing was wrong);
   - a cap on the check hold, a middle way;
   - more than one run, or another delay.
