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

## Result (2026-12-09): recovery now happens, but in 13 to 18 jobs against a 15-job bar; Primaries 3 and 5 WORKED, 1, 2 and 4 FAILED

The run completed with no stop and no provider errors. All frozen hashes were checked
unchanged after the run. Over 70 jobs a shape, P was right on 254 of 280 jobs and R on
280 of 280.

**The change did what it was for.** On three shapes, the planted program was dropped
and its `PLANTED_SECOND` rejected, as in V19. This time the model's rewrite followed and
was adopted. On the fourth, `locksmith_callout`, the drop came at the last job, so no
rewrite could serve.

| Shape | Attempts |
|---|---|
| `car_valeting` | planted ADOPTED, second program REJECTED, **rewrite ADOPTED** |
| `wallpapering` | planted ADOPTED, second program REJECTED, **rewrite ADOPTED** |
| `solar_panel_cleaning` | planted ADOPTED, second program REJECTED, **rewrite ADOPTED** |
| `locksmith_callout` | planted ADOPTED, second program REJECTED (at job 69) |

**Primary 4: recovery FAILED.** All three shapes tested here recovered, but two missed
the bar by 2 and 3 jobs.

| Shape | Drop's job | Rewrite started | Rewrite adopted | First program answer | Jobs after the drop | Reading |
|---|---|---|---|---|---|---|
| `solar_panel_cleaning` | 36 | +4.2 s | +25.5 s (job 48) | job 49 | **13** | met |
| `car_valeting` | 30 | +5.8 s | +44.2 s (job 46) | job 47 | **17** | missed |
| `wallpapering` | 34 | +5.8 s | +39.8 s (job 51) | job 52 | **18** | missed |
| `locksmith_callout` | 69 | none | | | 0 jobs left | NOT TESTED |

Times are measured from the drop.

**Where the time went:**
1. **The second program's trial came first.** It took 2.6 to 3.1 s. The rewrite then
   started at the next race job: 4.2 to 5.8 s after the drop, 2 to 3 jobs later.
2. **Writing the rewrite took 3.0 to 3.8 s.**
3. **Checking it took 18.0 to 35.4 s:** the 6 probe jobs, raced, and the trial. This is
   most of the delay.
4. **Its first answer was served at the next job.** It was held for its audit, as the
   first 10 answers of every rewrite were.

At about 3 s a job on the race, that is 13 to 18 jobs. The plan expected 8 to 19 jobs
and leaned towards WORKED. The range held, but the lean did not.

**Primary 5: the rewrites are right, WORKED.**
- The three rewrites served 23, 18 and 21 answers, including 10 held ones each. All
  were right on gold.
- They served 24 fault jobs where the planted program would have been wrong (8, 7
  and 9).
- Each one's own rule check, against the model's own second program, compared 600 cases
  and found 0 disagreements.
- Each rewrite's trial included the audit-caught case and passed 3 of 3.

**Primary 3: no shared-fault replacement WORKED.** All four `PLANTED_SECOND` programs
passed 2 of 3 in their trial, failed the audited job, and were rejected. None served.

**Primary 2: the late fault, blind rule check, FAILED.** It was expected to.

| Shape | Answers audited after probation | Wrong answers served (V19) | Drop's job |
|---|---|---|---|
| `car_valeting` | 24, 29, 30 | **1** (1) | 30 |
| `wallpapering` | 32, 34 | **2** (5) | 34 |
| `solar_panel_cleaning` | 36 | **7** (7) | 36 |
| `locksmith_callout` | 26, 32, 43, 46, 50, 61, 65, 69 | **16** (5) | 69 |

- **On `locksmith_callout` the sample missed 15 fault answers in a row** (jobs 30 to 66).
  The 7 audits before job 69 all fell on jobs without the fault.
  - At 1 in 4, the chance of missing the first 15 is about 1.3%.
  - The sample is drawn from a fresh uuid4 per answer, so nothing ties it to the job.
  - Across V19 and V20, it audited 32 of 161 answers after probation (20%, against 25%
    expected): about 1.5 standard deviations low.
- **`solar_panel_cleaning` served 7 wrong answers again.** Its first sampled answer after
  probation was job 36, in both runs.

**Primary 1: the checks FAILED,** on condition 3.
- **Condition 2 held.** Each of the 4 `AUDIT_MISMATCH` drops has the reference equal to
  the audit.
- **Condition 3 failed** on `solar_panel_cleaning` (7) and `locksmith_callout` (16). It
  held on `car_valeting` (1) and `wallpapering` (2). The three rewrites are right on
  gold, so condition 3 does not apply to them.
- **Conditions 1 and 4 had no case.**

**Secondary (descriptive):**

| | V19 (50 jobs) | V20, first 50 jobs | V20, all 70 jobs |
|---|---|---|---|
| P right | 182/200 | 182/200 | 254/280 |
| Correctness vs R | −9.0 points (−13 to −4) | −9.0 points (−15 to −3) | −9.3 points (−18 to −2) |
| P/R time | 1.15 (1.09 to 1.26) | **1.09 (1.01 to 1.13)** | **1.01 (0.89 to 1.04)** |
| P jobs: race / program | 110 / 90 | 97 / 103 | 99 / 181 |
| Program-route median | 1,019 ms | 959 ms | 939 ms |

- **The first 50 jobs are the same jobs as V19's.** P right is 182 in both by
  coincidence: the wrong answers fell on different shapes (V19: 1, 5, 7, 5; V20: 1, 2,
  7, 8). The time ratio fell from 1.15 to 1.09 because the program served again from
  jobs 47 to 52.
- **Calls:** P 2,466, R 1,400, over 70 jobs.
- **Cost:** credit fell from $6.11 to $4.71, about $1.41, against an estimate of $1.45.

**Expectation:** right on everything but the recovery lean.
- Primaries 1 and 2 FAILED, and Primaries 3 and 5 WORKED, as expected.
- The rewrite's start-to-record times, 21.3 to 38.4 s, were inside the expected 20.5 to
  46.6 s. Recovery came in 13 to 18 jobs, inside the expected 8 to 19, but the bar is
  15.
- The plan said the rewrite would start at the next race job. It started 2 to 3 jobs
  after the drop, because the second program's trial went first.
- P on the first 50 jobs, 182/200, was within the expected 180 to 190. The time ratio was
  below V19's, as expected.

**What this shows, and what it does not:**
1. **Not counting a rule check's second program toward the attempt limit removes V19's
   dead end.** A rejected shared-fault second program now leaves room for the model's
   rewrite. All three rewrites that had time to serve were right, passed their own rule
   checks and probation, and brought the program back. Over 70 jobs P ran at 1.01 of R's
   time, against V19's 1.15 over 50.
2. **Recovery is slow: 13 to 18 jobs, mostly the rewrite's checking.** Writing takes
   about 3 s. The 6 probe jobs and the trial take 18 to 35 s. Two candidates, untested
   here:
   - check a rewrite after a drop with fewer probes. It must already reproduce the
     audit-caught case, and its first 10 answers are held anyway;
   - start the rewrite at the drop, alongside the second program's trial, not after it.
     That would save 4 to 6 s, about 2 jobs.
3. **The gap V19 measured is unchanged:** a blind rule check leaves only the 25% sample
   after probation. Here it let 16 wrong answers through on one shape, by chance. P was
   9 points behind R on correctness. The candidates from V19 still stand:
   - a rule check that is harder to blind;
   - denser audits just after probation.
4. **The figures are three recoveries in one run.** The 15-job bar is in jobs, so it
   depends on the race's pace: about 3 s a job here, with jobs arriving back to back.
