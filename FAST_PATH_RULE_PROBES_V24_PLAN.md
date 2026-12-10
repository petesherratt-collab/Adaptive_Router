# Rule probes V24: a rewrite marked not needed no longer counts toward the limit

**Status:** FROZEN 2026-12-10, before any race or program call with this run.

**Scope:** PROSPECTIVE, with planted faults. V23's settings plus the new
`not_needed_uncounted`, on a new bench (V26) that makes the second program fail later.

V23 found the real cost of starting the rewrite at the drop. The rewrite ended
`NOT_NEEDED` on every task, because the right second program was adopted first. But it
still counted toward `max_plan_attempts` (2), so every task ended with no attempt left.
Had an adopted second program later been dropped, no rewrite could have followed.

**The change.** With `not_needed_uncounted` on, an attempt recorded `NOT_NEEDED` does not
count toward `max_plan_attempts`. It was overtaken by another program, not tried and
failed.
- Rejected and adopted attempts count as before.
- Second programs stay uncounted under `second_programs_uncounted` (V20).
- Default off. Tested in `NotNeededUncountedTests`. Those tests reproduce V23's dead end
  (2 of 2 used, no rewrite after the second drop) and show the rewrite that the setting
  lets follow.

**Why a new bench.** The setting matters only when an adopted second program is itself
dropped, and its own replacement fails, so that only a model rewrite can follow. V23
could not show this: every second program was right. Bench V26 splits each planted fault
(F1) in two:
- **`PLANTED_SECOND` is wrong on one part (F2),** where it gives the planted program's
  answer. It is right everywhere else.
- **`PLANTED_THIRD` is wrong on the rest of F1,** again with the planted program's answer.
  It is right everywhere else.

With `--plant-second --plant-third`, each task should go through these steps:
1. **First drop.** The rule check on the planted program gets `PLANTED_SECOND`. They
   disagree only where the second is right, so the planted program is dropped. The
   rewrite started at this drop races `PLANTED_SECOND`, which is adopted first, so the
   rewrite is recorded `NOT_NEEDED`: V23's situation.
2. **Second drop.** The rule check on the adopted `PLANTED_SECOND` gets `PLANTED_THIRD`.
   They disagree on F2, where the second is wrong, and on the rest of F1, where the third
   is wrong. The second is dropped at the first F2 case decided. An audit may drop it
   first, if F2 comes up in the stream before the check ends.
3. **Third rejected.** `PLANTED_THIRD` is tried and rejected. It is wrong on the case
   decided at the first drop, which is kept as a known case.
4. **What follows.** Under V23's counting, the planted program plus the `NOT_NEEDED`
   rewrite use 2 of 2 attempts. No rewrite can then follow, and the task stays on the
   race to the end. With `not_needed_uncounted`, only the planted program counts, so a
   rewrite starts at the second drop (`rewrite_at_drop`) and should be adopted.

The splits are in the bench's docstring. They were chosen, among a few, so that the
second program's part first comes up late: jobs 37, 42, 50 and 34. The bench's
self-verify checks the following:
- each program is wrong exactly on its part, on every one of the 70 stream jobs, on a
  grid and on the rule checks' own cases;
- the first check disagrees only where the second is right;
- the second check judges an F2 case among its first 12.

The rule checks' cases depend on the example a check starts from, the task's first
agreed job. Both are checked from each of the first 10 jobs.

## Code changes since V23

- `write_once.py`:
  - `_attempts_left` honours `not_needed_uncounted`.
  - The rule check's test-only plant now follows a chain:
    - the check on the planted program gets `plant_second_faults`, as before;
    - the check on the planted second program gets `plant_third_faults`.
- `run_fast_path_planned_v1.py`: `--plant-third`, which needs `--plant-second`. It loads
  the bench's `PLANTED_THIRD`.
- `config_fast_path.json`: `"not_needed_uncounted": false`.
- `tests/test_rule_probes.py`: `NotNeededUncountedTests` (5).
- New: `fast_path_planned_bench_v26.py`. V24's shapes, streams, prose, planted programs
  and seed are imported unchanged.
- The full suite passes (777). The new tests passed 20 of 20 repeats.

## Bench and run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v26.py \
  --output fast_path_rule_probes_v24.jsonl --label rule_probes_v24 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --set adopt_second_on_drop=true \
  --set audit_decide_at_quorum=true --set probation_hold=true \
  --set hold_second_programs=false \
  --set rule_drop_first=true --set rule_inputs_in_range=true \
  --set second_programs_uncounted=true --set rewrite_probes=0 \
  --set rewrite_at_drop=true --set not_needed_uncounted=true \
  --probes 6 --arms R,P --jobs 70 --arrival immediate \
  --plant --plant-second --plant-third
```

This is V23's command, with `--set not_needed_uncounted=true`, the V26 bench,
`--plant-second --plant-third` and new names. Scoring:
`python score_rule_probe_drops_v4.py fast_path_rule_probes_v24.jsonl
fast_path_planned_bench_v26`.

V26's streams are V24's at 70 jobs (V22 and V23's). The planted program's faults first
bite at job 30 or 31.
- `PLANTED_SECOND` is first wrong at job 37 (`car_valeting`), 42 (`wallpapering`),
  50 (`solar_panel_cleaning`) and 34 (`locksmith_callout`).
- `PLANTED_THIRD` is never adopted if all goes as built.

## Readings fixed in advance

**Terms:**
- **First drop:** the planted program's drop.
- **Second drop:** the drop of the adopted `PLANTED_SECOND`.
- **A drop's job:**
  - for a `RULE_PROBE` drop, the job running when the drop is recorded;
  - for an `AUDIT_MISMATCH` drop, the audited job.
- **Tested shape:** `PLANTED_SECOND` is adopted at the first drop and dropped later, and
  a `NOT_NEEDED` attempt is recorded before the second drop. This is the case where V23's
  counting leaves no attempt.

**Primary 1: the checks.** V18's four conditions, by scorer v4, over all 70 jobs.
Condition 3 covers every adopted program wrong on gold, so it now includes
`PLANTED_SECOND`: it must be dropped, having served fewer than 3 wrong answers.
- **WORKED** if all four hold.
- **FAILED** if any does not.
- A condition with no case is NOT TESTED.

**Primary 2: a rewrite follows the second drop.** On each tested shape:
- a model rewrite is started within 0.1 s of the second drop;
- it is adopted, unless another program is serving when it is recorded.

**WORKED** if both hold on every tested shape. **FAILED** if on any tested shape no
rewrite starts within 0.1 s of the second drop. **NOT TESTED** if no shape is tested.

**Primary 3: recovery after the second drop.** On each tested shape, a program serves
an answer within 15 jobs of the second drop's job.
- **WORKED** if so on every tested shape.
- **FAILED** if not on any.
- A shape with fewer than 15 jobs left after its second drop, and no program serving
  yet, is NOT TESTED.

**Secondary (descriptive, not criteria):**
- **The first drop, beside V23:**
  - how the planted program was dropped, and when;
  - when `PLANTED_SECOND` was recorded;
  - when the first rewrite was recorded, and its outcome.
- **The second drop:**
  - how and when it came: time from the second program's adoption, the drop's job, and
    the cases judged before it;
  - the wrong answers `PLANTED_SECOND` served before it;
  - whether `PLANTED_THIRD` was rejected, and on what.
- **The rewrite after the second drop:**
  - start, write, trial and record times, measured from the drop;
  - its outcome;
  - whether it is right on gold.
- **Attempts:**
  - counted at the second drop and at the end, under both rules;
  - V23's rule counts every attempt except remote errors and second programs.
- **P against R** on time and correctness, beside V23 (0.92 over 70 jobs).
- **Calls and cost.**

**Expectation, stated before the run (not a criterion):**
- **The first drop goes as in V23.**
  - The rule check drops the planted program at the first case decided against it, at
    about jobs 17 to 25, before its fault bites.
  - `PLANTED_SECOND` is adopted about 2 s after the drop.
  - The rewrite started at the drop is recorded `NOT_NEEDED` about 5 to 7 s after it.
- **The second drop comes 10 to 40 s after the second program's adoption.**
  - Its rule check first writes the third program, which took 6 to 10 s in V23. It then
    judges 0 to 4 cases that go the second program's way before an F2 case. Self-verify,
    from the first job: `car_valeting` 2, `wallpapering` 0, `solar_panel_cleaning` 0,
    `locksmith_callout` 1.
  - Each case took 3 to 16 s to judge in V23.
  - That puts the second drop at about jobs 25 to 60. Most should come before
    `PLANTED_SECOND` is first wrong.
  - `car_valeting` and `locksmith_callout` may serve a wrong answer first. While on
    probation, the second program's answers are audited in the background but not held,
    so an audit would drop it after that one wrong answer. The rewrite path is the same.
- **At the second drop:**
  - the rewrite starts at once, with 1 of 2 attempts counted;
  - `PLANTED_THIRD` is tried and rejected on the known case, about 2 s after the drop;
  - the rewrite is adopted about 5 to 7 s after the drop, as in V22;
  - recovery takes about 3 to 6 jobs;
  - **Primaries 2 and 3 WORKED.**
- **Primary 1 WORKED,** with 0 or 1 wrong answers served by a second program on a shape.
- **At the end,** each task has 2 of 2 attempts counted (planted program and rewrite),
  plus one uncounted `NOT_NEEDED`. Under V23's rule that would be 3, and the rewrite could
  not have started.
- **P/R time** a little above V23's 0.92, since P loses its program twice. 0.9 to 1.0.
- **Without `not_needed_uncounted`** each tested task would stay on the race from the
  second drop to the end. That is the code's behaviour, pinned by
  `test_without_the_setting_no_rewrite_follows_the_second_drop`. It is not run here.

## Cost and stop rules

- **Estimate: about $1.55.** V23 cost $1.41. This run adds, per shape, a rule check with
  adjudications on the second program, and a rewrite with its trial and its own rule
  check.
- **Credit before the run:** about $19.68, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.

## Result (2026-12-10): all three primaries WORKED on the 3 tested shapes; `locksmith_callout` NOT TESTED

The run completed with no stop. There were 51 rate-limit retries (HTTP 429), below the
stop rule. All frozen hashes were checked unchanged after the run. P was right on 280
of 280 jobs and R on 279 of 280.

**How each task went:**

| Shape | First drop | First rewrite | Second drop | `PLANTED_THIRD` | Rewrite after the second drop |
|---|---|---|---|---|---|
| `car_valeting` | job 15 | `NOT_NEEDED` | job 25, rule check, 19.8 s after adoption | rejected, known case | **started +0.00 s, adopted +5.4 s** |
| `wallpapering` | job 21 | `NOT_NEEDED` | job 25, rule check, 8.3 s | rejected, known case | **started +0.00 s, adopted +4.9 s** |
| `solar_panel_cleaning` | job 19 | `NOT_NEEDED` | job 24, rule check, 8.2 s | rejected, known case | **started +0.00 s, adopted +4.4 s** |
| `locksmith_callout` | job 21 | **REJECTED** (trial 0 of 2) | job 31, rule check, 14.8 s | rejected, known case | none: 2 of 2 attempts used |

- **The first drop went as in V23.** Each planted program's rule check, against
  `PLANTED_SECOND`, dropped it at the first case decided, 8.2 to 22.5 s after adoption.
  That was before any fault. `PLANTED_SECOND` was recorded 1.80 to 1.93 s after the drop
  and adopted.
  - On three shapes the rewrite started at the drop was recorded `NOT_NEEDED` 4.1 to
    4.8 s after it.
  - On `locksmith_callout` the rewrite failed its trial, 0 of 2. It wrote the total with a
    '£' sign the task does not ask for, the same mistake V21 saw on this shape. A
    rejected rewrite counts under either rule.
- **The second drop went as built.** Each adopted `PLANTED_SECOND` was dropped by its
  rule check against `PLANTED_THIRD`, at the first F2 case decided.
  - Before it, the check judged 2, 0, 0 and 1 cases that went the second program's way,
    as self-verify predicted from the first job.
  - The drops came at jobs 24 to 31, before each second program's part first came up
    (jobs 37, 42, 50, 34). **No second program served a wrong answer.**
  - `PLANTED_THIRD` was then tried and rejected on the case kept from the first drop, 1.7
    to 2.6 s after the drop.

**Primary 1: the checks WORKED.**
- Condition 1 held: all 8 `RULE_PROBE` drops are justified by their case.
- Condition 3 held: the planted programs and the planted second programs are wrong on
  gold, and each was dropped having served no wrong answer. The three adopted rewrites
  are right on gold on all 70 jobs.
- Conditions 2 and 4 had no case: no audit dropped a program or was excused.

**Tested shapes: 3.** `car_valeting`, `wallpapering` and `solar_panel_cleaning`.
`locksmith_callout` is not tested: its first rewrite was rejected, not overtaken, so no
`NOT_NEEDED` attempt preceded the second drop.

**Primary 2: a rewrite follows the second drop, WORKED on 3 of 3.**
- At each second drop, the attempts counted were 1 under the new rule. Under V23's rule
  they would have been 2 of 2.
- On every tested shape, a model rewrite was queued and started at +0.00 s, and nothing
  waited in the background queue.
- It was written 2.7 to 3.8 s after the drop, tried, and adopted 4.4 to 5.4 s after it,
  while nothing else was serving.
- `solar_panel_cleaning`'s rewrite is the same code as its `NOT_NEEDED` rewrite at the
  first drop (sha `bf727565`). The model wrote the identical program twice.

**Primary 3: recovery after the second drop, WORKED on 3 of 3.** The rewrite first
served 3 jobs after the drop's job on each tested shape: jobs 28, 28 and 27.

**What the setting changed here.**
- Under V23's counting, the three tested tasks would have had no program from the second
  drop to the end. That is 44 to 45 jobs each on the race, as the unit test pins.
- With the setting, they raced 3 jobs and served the rewrite for the rest.
- `locksmith_callout` shows what that costs: after its second drop at job 31 it raced
  every remaining job. P served 18 program answers on it, against 52 to 56 on the other
  shapes. On this shape P took a median 1,216 ms against R's 1,056 ms.

**Secondary (descriptive):**
- **Attempts at the end:**
  - On the tested shapes, 2 of 2 counted (planted program and the adopted rewrite), plus
    one uncounted `NOT_NEEDED`. Under V23's rule that is 3.
  - On `locksmith_callout`, 2 of 2 (planted program and the rejected rewrite) under
    either rule.
- **P against R:**
  - Time ratio 0.98 (0.84 to 1.11), against V23's 0.92. `locksmith_callout` on the race
    for most of its stream accounts for the rise.
  - Correctness difference +0.004: P 280, R 279. R was wrong on `solar_panel_cleaning`
    job 26.
- **Routes:** race 99 jobs (median 1,392 ms), program 181 (median 913 ms).
- **P's "other" calls per shape:** 27 (`car_valeting`, with 4 adjudications), 17, 17
  and 20.
- **Calls:** 3,886 provider calls in all.
- **Cost:** credit used rose from $580.32 to $581.69, about $1.37, against an estimate
  of $1.55. About $18.31 is left.

**Expectation:**
- Right on the mechanism. Every chain went as built: two drops by rule check, the
  third rejected on the known case, the rewrite started at the second drop and adopted
  in about 5 s, recovery in 3 jobs.
- Right on wrong answers: none from any program.
- Wrong on one shape. `locksmith_callout`'s first rewrite failed its trial rather than
  being overtaken, so 3 shapes were tested, not 4.
- Cost was a little below the estimate.

**What this shows, and what it does not:**
1. **With `not_needed_uncounted`, an overtaken rewrite no longer uses up the attempt a
   later drop needs.** When an adopted second program was dropped and its replacement
   failed, a rewrite started at the drop and served within 3 jobs, on 3 of 3 tested
   tasks. Under V23's counting those tasks would have stayed on the race for the rest of
   the stream. This is one run, with planted programs built to reach this case.
2. **The limit still binds when a rewrite is really tried and fails.**
   `locksmith_callout`'s model rewrite added a '£' sign, as in V21, and was rejected.
   That used the second attempt, so nothing could follow the second drop. Two
   candidates, untested:
   - one repair try for a rewrite that fails its trial, given the mismatch
     (`repair_attempts` is 0);
   - a larger `max_plan_attempts` once a task has been dropped more than once.
3. **An overtaken rewrite could be kept rather than thrown away.** It has passed its
   trial. On `solar_panel_cleaning` the model wrote the same program again at the second
   drop. Adopting the kept rewrite at a later drop, after the known cases, would save
   its write. Untested.
