# Rule probes V33: what the holds cost when nothing goes wrong (control run)

**Status:** FROZEN 2026-12-11, before any race or program call with this run.

**Scope:** PROSPECTIVE control run. Nothing is planted: there are no planted programs
and no planted outage. V32's settings for P, beside a new arm U (P with every hold off)
and R.

## The question (V29 to V32)

**Each step from V29 to V32 closed a gap, and none served a wrong answer.** The steps:
- retrying the second-program write;
- holding a program's answers until its rule check has run;
- running a failed check again;
- keeping a program held if no check ever runs.

**But P/R time rose each time:** 0.99, 1.08, 1.12, 1.14.
- P's program answers lost their speed edge: a median of 1,126 ms in V32, against R's
  1,106. In V29 it was 919 against 1,102.
- **In those runs the planted outages kept checks pending for most of a program's
  life,** so most program answers were held (129 of 159 in V32).
- **So what the holds cost when nothing is planted is not known.** That cost decides
  whether these settings should be on by default.

## Code change since V32

**Arm U (runner flag `--unheld`):** as P, with every hold off.
- The three holds are `probation_hold`, `hold_until_checked` and `hold_unchecked`.
- Everything else is P's: the rule checks, their retries, the audits (in the background),
  drops, second programs and rewrites.
- **So P against U is the cost of the holds,** in the same run, on the same jobs.

**The analysis** (`analyze_write_once_v1.py`) reports U against R and P against U, by the
same method as P against R:
- the ratio of median answer times;
- a 95% interval from resampling the four shapes.

**Other changes:**
- One new runner test (`RunnerUnheldArmTests`).
- One flaky V31 test fixed: it compared two times each rounded to the millisecond against
  an exact 0.4 s. It now allows for the rounding. The code under test is unchanged.
- The full suite passes (804).

## Bench and run

Bench V30, unchanged.

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v30.py \
  --output fast_path_rule_probes_v33.jsonl --label rule_probes_v33 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --set adopt_second_on_drop=true \
  --set audit_decide_at_quorum=true --set probation_hold=true \
  --set hold_second_programs=false --set hold_until_checked=true \
  --set hold_unchecked=true \
  --set rule_drop_first=true --set rule_inputs_in_range=true \
  --set second_programs_uncounted=true --set rewrite_probes=0 \
  --set rewrite_at_drop=true --set not_needed_uncounted=true \
  --set rewrite_repairs=1 --set rule_second_backoff_seconds=5 \
  --set rule_check_retries=1 --set rule_check_retry_seconds=5 \
  --probes 6 --arms R,P,U --unheld --jobs 70 --arrival immediate
```

This is V32's settings, with:
- no `--plant` flag of any kind, and no outage;
- arm U added.

Each job is answered by all three arms, in an order shuffled per job.

Scoring: `python score_rule_probe_drops_v5.py fast_path_rule_probes_v33.jsonl
fast_path_planned_bench_v30` (arm P). Analysis: `python analyze_write_once_v1.py
fast_path_rule_probes_v33.jsonl --primary P --output
fast_path_rule_probes_v33_analysis.json`.

## Readings fixed in advance

**Primary 1: what the holds cost.** P against U on time: the ratio of median answer
times, with its 95% interval.
- **SMALL** if the interval's upper bound is below 1.05.
- **LARGE** if its lower bound is above 1.05.
- **UNDECIDED** otherwise.

**Primary 2: speed against racing, with the holds on.** P against R, by the analysis's
own criterion.
- **SUPPORTED** if:
  - the time interval's upper bound is below 1.0;
  - and the correctness interval's lower bound is above −0.02.
- **NOT SUPPORTED** otherwise.
- U against R is reported the same way, descriptively.

**Primary 3: correctness.**
- **The checks on P,** by scorer v5's four conditions:
  - **WORKED** if all four hold;
  - **FAILED** if any does not;
  - NOT TESTED where a condition has no case. With nothing planted, condition 3 may
    have none.
- **Alongside,** the wrong answers of each arm (descriptive). For each wrong answer U
  serves that P did not, what held P's.

**Secondary (descriptive, not criteria):**
- **For P and U:**
  - programs adopted and dropped, and why;
  - rule checks and their times;
  - the first program job.
- **P's held answers,** on probation and for a pending check: how many, the extra wait,
  and outcomes.
- **Routes and median times** for each arm.
- P against U, and U against R, on each shape.
- Calls and cost.

**Expectation, stated before the run (not a criterion):**
- **The model's own programs are adopted at about jobs 10 to 15,** and are right, so
  rule checks finish within about 5 to 15 s.
- **P then holds about the first 10 answers of each program** (probation, which outlasts
  most checks). That is about 40 to 50 held answers, against 129 in V32.
- **U holds none.**
- **P against U:** about 1.01 to 1.05. **Primary 1 likely SMALL,** though with four
  shapes the interval may straddle 1.05 (UNDECIDED).
- **U against R:** about 0.85 to 0.92, as V29's unheld program answers (919 ms against
  1,102).
- **P against R:** about 0.88 to 0.95. **Primary 2: SUPPORTED if the interval stays
  under 1.0.** It is not likely to by much.
- **All three arms right on all 280 jobs, or nearly.** Primary 3 WORKED, or NOT TESTED
  on the conditions with no case.

## Cost and stop rules

- **Estimate: about $2.20.** That is V32's $1.49 for R and P, plus about $0.70 for U.
  There are fewer rewrites and checks with nothing planted.
- **Credit before the run:** about $6.83, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.
