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
