# Rule probes V34: what the holds cost when the rule check outlasts probation (a slow provider)

**Status:** FROZEN 2026-12-11, before any race or program call with this run.

**Scope:** PROSPECTIVE. V33's control run with one change: every rule check starts 60 s
late. Nothing is wrong: no planted program and no outage.

## The question

V33 measured what the holds cost when nothing goes wrong: a median 1.7% (UNDECIDED against
5%).
- Checks finished 5 to 10 s after adoption, inside probation, so the check hold added
  almost nothing. Only probation's 10 held answers cost time.
- **Behind a slow provider a check can outlast probation.** With `hold_until_checked`, every
  answer then waits for its audit until the check finishes.
- Task-path smoke test V3 saw a single call take 60.7 s.
- **So how much do the default holds cost when a check takes that long?** This is open
  item 1 of the handoff.

## Code change since V33

- **`write_once.py`, test only:** a setting `plant_check_delay`, `{task description:
  seconds}`.
  - Every rule check on that task starts that many seconds late, as it would behind a slow
    provider.
  - The program's check stays pending meanwhile, so `hold_until_checked` holds its answers.
  - A program that stops serving is not waited for.
  - The check's log records `planted_delay` (seconds, start, end).
- **The runner:** a flag `--plant-check-delay SECONDS` sets it for every shape. It applies
  to every write-once arm: P and U alike. U holds nothing, so the delay changes nothing
  there except when its check finishes.
- **`analyze_check_delay_v1.py`** (new), because the frozen analysis compares MEDIAN
  times.
  - A median moves only once held answers pass half of an arm's answers, so it can hide
    holds that cover a third of them.
  - The script reports the ratio of MEAN answer times, P against U, over the jobs both arms
    answered from a program. Jobs either arm raced are left out: race times vary, and the
    arms adopt at different jobs. In V33, P's race answers before adoption were 13% slower
    than U's, with no hold involved.
  - It uses the same shape-cluster bootstrap (10,000 replicates, seed 20261116).
  - It also reports P's held answers, on probation and for the check (matched to jobs by
    time), the check's timing against the program's answers, and P minus U on held and
    unheld jobs.
  - **Run on V33's file (post hoc, a reference only):** P/U by means, program jobs, 1.062
    (1.043 to 1.082). That is 40 held answers among 247, held answers costing a mean 314 ms
    more than U's.
- **Tests:** 11 new: 3 on the delay, 3 on the flag, 5 on the analysis. The full suite
  passes (830).
- The shipped config is unchanged: `plant_check_delay` is test only and not in it.

## Bench and run

Bench V30, unchanged. V33's command with the delay added. The defaults are V33's arm P
settings, so only `plan_shadow` is set.

```
OPENROUTER_API_KEY=sk-or-v1-dummy python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v30.py \
  --output fast_path_rule_probes_v34.jsonl --label rule_probes_v34 --set plan_shadow=false \
  --probes 6 --arms R,P,U --unheld --jobs 70 --arrival immediate --plant-check-delay 60
```

- 4 shapes, 70 jobs each, arms R, P and U in an order shuffled per job.
- **Why 60 s:**
  - about the slow call seen in task-path smoke test V3 (60.7 s);
  - at V33's pace (a job every 3.0 to 3.3 s per shape) it keeps each check pending for
    about 20 program answers, against probation's 10.

**After the run:**
- `python analyze_check_delay_v1.py fast_path_rule_probes_v34.jsonl --output
  fast_path_rule_probes_v34_delay_analysis.json`;
- `python analyze_write_once_v1.py fast_path_rule_probes_v34.jsonl --primary P --output
  fast_path_rule_probes_v34_analysis.json`;
- `python score_rule_probe_drops_v5.py fast_path_rule_probes_v34.jsonl
  fast_path_planned_bench_v30`.

## Readings fixed in advance

**Primary 1: what the holds cost with a slow check.** P against U: the ratio of mean answer
times over the jobs both arms answered from a program, with its 95% interval.
- **SMALL** if the interval's upper bound is below 1.10.
- **LARGE** if its lower bound is above 1.10.
- **UNDECIDED** otherwise.

**Primary 2: the delay did its job.**
- **MET** if, on every shape, P's first rule check finished after its program's 11th
  answer began. Then answers after probation waited for the check.
- **NOT MET** otherwise. Primary 1 then reads, on those shapes, a delay that did not outlast
  probation, and it is reported per shape.

**Primary 3: speed against racing, with the holds on.** P against R, by the frozen analysis
criterion: the median time ratio's upper bound below 1.0, and the correctness
difference's lower bound above −0.02.
- **SUPPORTED** if both hold.
- **NOT SUPPORTED** otherwise.
- U against R is reported the same way, descriptively.

**Primary 4: correctness.**
- **The checks on P,** by scorer v5's four conditions: WORKED if all hold, FAILED if any
  does not, NOT TESTED where a condition has no case. With nothing planted, most will
  have none.
- **Alongside:** each arm's wrong answers. For each wrong answer U serves that P did not,
  what held P's.

**Descriptive (not criteria):**
- **V33's measure:** P against U by the ratio of medians, read against V33's 5% line, for
  comparison.
- **Per shape:**
  - P's held answers, on probation and for the check after probation;
  - the check's timing: when the delay started and ended, when the check finished, and
    after how many program answers;
  - P minus U on held and unheld jobs.
- **Ratios over all jobs:** P against U, P against R and U against R, by means.
- Programs adopted and dropped, routes and median times per arm, calls and cost.

## Expectation (stated before the run, not a criterion)

- **Adoption,** as in V33, before jobs 6 to 9.
- **Each check finishes about 65 to 70 s after adoption,** 20 to 22 program answers in. So
  P holds about 20 answers a shape, 10 on probation and about 10 after, about 80 in all
  (V33: 40).
- **Each held answer costs about 300 ms more than U's** (V33: 314 ms).
- **Primary 1:** P/U by means about 1.10 to 1.13, so likely UNDECIDED, possibly LARGE.
  - By medians about 1.02 to 1.05: held answers stay under half of P's answers.
- **Primary 2 MET** on all four shapes.
- **Primary 3 likely SUPPORTED:** P/R by medians about 0.80 to 0.90 (V33: 0.78).
- **Primary 4:** every arm right on all 280 jobs or nearly; the checks NOT TESTED.

## Cost and stop rules

- **Estimate:** about $1.70 to $1.80, as V33 ($1.71). The delay adds no calls.
- **Credit before the run:** about $24.85, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.
- **Time:** about 30 minutes, as V33. The delay holds one of each arm's 4 background workers
  for 60 s per check; a real slow call would do the same.
