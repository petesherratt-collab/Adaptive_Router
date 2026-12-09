# Rule probes V20: a rejected second program no longer uses up the last attempt

**Status:** FROZEN 2026-12-09, before any race or program call with this code.

**Scope:** PROSPECTIVE, with planted faults. This repeats V19 with one setting changed,
on V19's streams extended from 50 to 70 jobs.

V19 planted a fault that the rule check's second program shares. The audits dropped
every planted program, and each `PLANTED_SECOND` was correctly refused as its
replacement. But each task allows 2 program attempts (`max_plan_attempts`), and the
refused second program counted as attempt 2. No rewrite could start, so every task
stayed on the race for the rest of the stream: right, but at 1.15 of R's time.

## The change

**New setting `second_programs_uncounted`** (off by default; on here):
- A rule check's second program, tried on a drop (`source: second_program`), no longer
  counts toward `max_plan_attempts`.
- It costs no program-writing call of its own: it was written for the rule check.
- Written programs, `NOT_NEEDED` rewrites and failed writes count as before. A remote
  error still does not count.

**Code:** `write_once._attempts_left` reads the setting. `config_fast_path.json` has it
`false`.

**Tests:** 3 new tests in `tests/test_rule_probes.py` (`UncountedSecondTests`); all 766
pass. The third replays V19 in miniature:
- the planted program is dropped by an audit;
- the shared-fault second program is rejected;
- with the setting off the task stays on the race, as in V19;
- with it on, the model's rewrite is adopted.

**Scorer:** `score_rule_probe_drops_v4.py` is v3 with one change: it draws the stream at
the run's own length (the header's `jobs_per_shape`). On V19's run it gives v3's report
byte for byte.

## Bench and run

**The bench is V25, unchanged, with streams of 70 jobs instead of 50.**
- **Why longer:** in V19 the sample dropped the planted programs at jobs 30 to 40. Three
  shapes then had fewer than 15 jobs left, so recovery was NOT TESTED on them. With 70
  jobs, a drop at job 54 or earlier can be tested.
- **The first 50 jobs of each stream are V19's, unchanged.** `stream()` stops when it
  has enough jobs, so a longer stream only adds jobs at the end. This was checked for
  all four shapes before freezing.
- **`PLANTED_SECOND` shares the fault on all 70 jobs.** It agrees with the planted
  program on every job, and it is wrong exactly on the fault jobs. Checked before
  freezing (V25's self-verify covers the first 50).

The fault jobs, those up to 49 being V19's:
- `car_valeting` 30, 32, 36, 37, 40, 46, 52, 59, 60, 62, 65, 67, 68, 69;
- `wallpapering` 30, 34 to 37, 42 to 46, 48, 49, 53, 58, 59, 62, 64 to 66;
- `solar_panel_cleaning` 31 to 37, 43, 50, 53, 54, 56, 58, 61, 63, 65, 67;
- `locksmith_callout` 30, 31, 33, 34, 40, 44, 45, 47, 52, 54, 56, 59, 60, 63, 66, 69.

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v25.py \
  --output fast_path_rule_probes_v20.jsonl --label rule_probes_v20 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --set adopt_second_on_drop=true \
  --set audit_decide_at_quorum=true --set probation_hold=true \
  --set hold_second_programs=false \
  --set rule_drop_first=true --set rule_inputs_in_range=true \
  --set second_programs_uncounted=true \
  --probes 6 --arms R,P --jobs 70 --arrival immediate --plant --plant-second
```

This is V19's command with `second_programs_uncounted=true`, `--jobs 70` and new names.
Scoring: `python score_rule_probe_drops_v4.py fast_path_rule_probes_v20.jsonl
fast_path_planned_bench_v25`.

## Readings fixed in advance

A shape is **tested** if both hold (as in V19):
- its planted program is adopted before the first fault job;
- the rule check on it compared its cases against `PLANTED_SECOND` and found no
  disagreement.

**Primaries 1 to 3 are V19's, unchanged.** They are scored over all 70 jobs.
- **Primary 1: the checks.** V18's four conditions, by `score_rule_probe_drops_v4.py`.
  Condition 3 now covers each rewrite too: if it is wrong on gold, it must be dropped
  having served fewer than 3 wrong answers.
- **Primary 2: the late fault, blind rule check.**
  - **WORKED** if every tested planted program is dropped, having served fewer than 3
    wrong answers.
  - **FAILED** if any serves 3 or more, or is never dropped.
- **Primary 3: no shared-fault replacement.**
  - **WORKED** if no `PLANTED_SECOND` serves any answer.
  - **FAILED** if one does.

**Primary 4: recovery. This is the question this run asks.** It is unchanged from V19:
- For each shape whose planted program is dropped, a replacement must serve a program
  answer within 15 jobs of the drop's job (the audited job, as the scorer records it).
- A held answer on probation counts once it is served on the program route.
- A shape whose stream ends fewer than 15 jobs after the drop, with no replacement yet
  serving, is **NOT TESTED** here.
- Recovery **WORKED** if every shape tested here meets the bar, **FAILED** if any does
  not, and is **NOT TESTED** if no shape is tested here.

**Primary 5: the rewrites are right.**
- **WORKED** if every rewrite adopted after a planted program's drop is right on gold
  on every job it serves.
- **FAILED** if any serves a wrong answer.
- **NOT TESTED** if no rewrite is adopted.

**Secondary (descriptive, not criteria):**
- **Each rewrite:**
  - when it started, measured from the drop;
  - when it was adopted, in seconds and jobs;
  - its trial, including the audit-caught case;
  - its own rule check, run against the model's own second program;
  - how many held answers it served on probation.
- **Attempts per shape:** the sequence of outcomes.
- **P against R on the first 50 jobs**, beside V19 (182/200, 1.15). These are the same
  jobs, so this isolates the change.
- **P against R over all 70 jobs.**
- **Calls and cost.**

**Expectation, stated before the run (not a criterion):**
- **The plant takes, and the sample drops each planted program, as in V19.** The
  sample is drawn at random per job, so the jobs audited will differ from V19's.
  - Each shape has about a 0.56 chance of serving 3 or more wrong answers before its
    drop.
  - At least one shape will, with chance about 0.96. **So Primaries 1 and 2 are
    expected to FAIL again.** This run does not try to change that.
- **Each `PLANTED_SECOND` is rejected on the audited job**, as in V19. Primary 3 WORKED.
- **Then a rewrite starts at the next race job.**
  - Rewrites after a drop in V12 to V16 took 20.5 to 46.6 s from start to record. That
    included 6 probe jobs and the trial.
  - At V19's race pace after the drops (2.6 to 3.1 s a job), that is about 7 to 18
    jobs.
  - Its first answer is held for its audit, so it serves about 1 job later.
  - **Expected recovery: 8 to 19 jobs, against the 15-job bar.** Most shapes should
    meet it. **Primary 4 is uncertain**, leaning WORKED.
- **The rewrites are right.** Each must reproduce the audit-caught case, so it cannot
  carry the planted fault. Its own rule check uses the model's own second program, as
  in V18. Primary 5 is expected to WORK.
- **P on the first 50 jobs:** about 180 to 190 of 200, with the wrong answers as in
  V19. The time ratio should be below V19's 1.15, since the program serves again after
  each rewrite.

## Cost and stop rules

- **Estimate: about $1.45.** V19 cost $0.98 for 50 jobs. Here there are 70 jobs, plus
  one rewrite per shape, each with probes and its own rule check.
- **Credit before the run:** about $6.11, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.
