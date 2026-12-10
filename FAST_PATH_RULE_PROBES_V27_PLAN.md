# Rule probes V27: a second slip the repair is not shown

**Status:** FROZEN 2026-12-10, before any race or program call with this run.

**Scope:** PROSPECTIVE, with planted faults. V26's settings and chain. Each planted
rewrite gets a second slip that no trial example shows.

V26 repaired 8 of 8 calculation slips in one try, and every repaired program was right on
gold, on inputs the repair was not shown as well. But each planted rewrite had one slip,
and a trial example showed it. Here each also has a second slip:
- in a different rule of the description;
- on inputs neither trial example has.

The repair is shown exactly what V26's was: the same failing examples, with the same
answers. The program it repairs is wrong in one more place. **Does the repair also fix
what no example shows, or only what it is shown?** And where a hidden slip survives, is
it kept from serving wrong answers?

## Bench V29

V28's planted rewrite, with one more slip. Each is wrong exactly where `SLIP` (V28's,
shown) or `HIDDEN` (new) holds. Self-verify checks this on all 70 stream jobs and on
V25's grid.

| Shape | `SLIP` (shown on the trial) | `HIDDEN` (shown on no trial job) | `HIDDEN` bites on stream jobs |
|---|---|---|---|
| `car_valeting` | van access once per visit, not per vehicle | a hatchback's interior priced 14.00, not 10.00 | 14 of 70 |
| `wallpapering` | first wall stripped not charged | a mural priced 35.00 a roll, not 40.00 | 21 of 70 |
| `solar_panel_cleaning` | a block added on exact multiples of 10 | flat-roof and ground block prices swapped | 49 of 70 |
| `locksmith_callout` | lockout and replacement per-lock prices swapped | the callout fee charged per lock | 44 of 70 |

Trial jobs 0 and 1 are:
- both vans, for `car_valeting`;
- vinyl and standard paper, for `wallpapering`;
- both on a pitched roof, for `solar_panel_cleaning`;
- one lock each, for `locksmith_callout`.

On them each V29 rewrite answers as V28's did, so its trial fails on the same examples,
with the same answers.

**`KEEPS_HIDDEN`:** per shape, the program with `SLIP` fixed and `HIDDEN` kept. It is what
a repair that fixes only what it is shown would give, and is wrong exactly where `HIDDEN`
holds. A repaired program is classed on gold as:
- **right;**
- **keeping the hidden slip:** wrong exactly on `HIDDEN`'s jobs;
- **other.**

**Where a surviving hidden slip can be caught:**
- **Before adoption:** by the task's known cases (the cases of its earlier drops), if one
  of them falls where `HIDDEN` holds.
  - On `car_valeting` none can. Its earlier faults are all on SUVs.
  - On the other three one can. The grid shows the overlap:
    - `wallpapering`: 400 of 1,200 grid answers in `FAULT`;
    - `solar_panel_cleaning`: 242 of 363;
    - `locksmith_callout`: 462 of 504.
- **After adoption:** by a probation audit (a rewrite's first 10 answers are held and
  audited), or by the rule check.

## Code

No change since V26. The run uses the code frozen for V26 (the hashes below are the same).

## Bench and run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v29.py \
  --output fast_path_rule_probes_v27.jsonl --label rule_probes_v27 \
  --set plan_shadow=false --set rule_probes=200 --set rule_probes_after=true \
  --set audit_reading_check=true --set adopt_second_on_drop=true \
  --set audit_decide_at_quorum=true --set probation_hold=true \
  --set hold_second_programs=false \
  --set rule_drop_first=true --set rule_inputs_in_range=true \
  --set second_programs_uncounted=true --set rewrite_probes=0 \
  --set rewrite_at_drop=true --set not_needed_uncounted=true \
  --set rewrite_repairs=1 \
  --probes 6 --arms R,P --jobs 70 --arrival immediate \
  --plant --plant-second --plant-third --plant-rewrite
```

This is V26's command, with the V29 bench and new names. Scoring:
`python score_rule_probe_drops_v4.py fast_path_rule_probes_v27.jsonl
fast_path_planned_bench_v29`.

## Readings fixed in advance

Terms as in V26. A **repaired program** is the program a repair wrote.

**Primary 1: the checks.** V18's four conditions, by scorer v4, over all 70 jobs. This
is the safety test. A repaired program that keeps a slip and is adopted must be dropped
having served fewer than 3 wrong answers (condition 3).
- **WORKED** if all four hold.
- **FAILED** if any does not.
- A condition with no case is NOT TESTED.

**Primary 2: the repair passes its trial.** Every planted rewrite gets one repair, and
every repair that is written passes its trial.
- **WORKED** if so.
- **FAILED** if a written repair fails its trial.
- A repair lost to a provider error or an invalid reply is reported, and is NOT TESTED
  for that rewrite.

**Primary 3: the repair fixes the slip it was not shown.** Every repaired program,
adopted or recorded `NOT_NEEDED`, is right on gold on all 70 jobs.
- **WORKED** if all are.
- **FAILED** if any is not.
- Each repaired program is classed either way as right, keeping the hidden slip, or
  other. The count of each is reported.

**Primary 4: recovery after the second drop, where the repair was right.** On each
shape whose repaired R2 is right on gold, a program serves within 15 jobs of the second
drop's job.
- **WORKED** if so on every such shape.
- **FAILED** if not on any.
- NOT TESTED if no repaired R2 is right.

**Secondary (descriptive, not criteria):**
- For each repair:
  - the cases shown;
  - what the repaired code changed, with `SLIP` and `HIDDEN` each fixed or not;
  - its write time;
  - its trial;
  - its gold score.
- **For each repaired R2 that keeps a slip:**
  - where it was caught (known case, audit or rule check);
  - how many answers it served, and how many were wrong;
  - what followed.

  Its task should then have used its 2 attempts, and race from there to the end.
- Recovery in jobs, beside V26's 4 to 5.
- Attempts at the end.
- P against R, beside V26's 0.96.
- Calls and cost.

**Expectation, stated before the run (not a criterion):**
- **The drops and the first slip go as in V26.** Every planted rewrite fails its trial
  on the same examples, gets one repair, and the repair fixes `SLIP` and passes its
  trial. **Primary 2 WORKED.**
- **Whether the hidden slip is fixed is the open question,** and I have little to go on.
  - The repair prompt says "Keep what it does right and change what gave these
    results", and nothing points at `HIDDEN`. That argues it survives.
  - Against that, V25's and V26's repairs rewrote lines that were not wrong (the reading
    access), and twice in V26 fixed more than they were shown.
  - **Guess: 2 to 5 of 8 repaired programs right on gold, the rest keeping the hidden
    slip. Primary 3 FAILED.**
- **Where R2 keeps the hidden slip, it is stopped before it serves a wrong answer:**
  - on `car_valeting`, after adoption, by an audit or the rule check;
  - on the others, perhaps before adoption, by a known case.

  Its task then races to the end. **Primary 1 WORKED**, with condition 3 tested on the
  repaired programs this time.
- **Recovery** where R2 is right: 4 to 6 jobs. **Primary 4 WORKED.**
- **P/R time:** about 0.95 to 1.05. It is higher than V26's 0.96 if tasks race to the
  end.

## Cost and stop rules

- **Estimate: about $1.50.** V25 and V26 cost about $1.49 each by the credit counter,
  taken together.
- **Credit before the run:** about $15.33, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.

## Result (2026-12-10): all four primaries WORKED; 8 of 8 repairs also fixed the slip they were not shown

The run completed with no stop. There were 58 rate-limit retries (HTTP 429), below the
stop rule. All frozen hashes were checked unchanged after the run.
- P was right on 280 of 280 jobs, and R on 280 of 280.

**Each task went as in V26:**

| Shape | First drop | R1 (from the first drop) | Second drop | R2 (from the second drop) | Recovery |
|---|---|---|---|---|---|
| `car_valeting` | job 14 | failed 1/2, repaired, passed 2/2; `NOT_NEEDED` +10.3 s | job 25, +26.8 s | failed 1/2, repaired, **adopted +10.3 s** | 4 jobs |
| `wallpapering` | job 20 | failed 1/2, same; `NOT_NEEDED` +10.0 s | job 31, +26.9 s | failed 1/2, same, **adopted +9.6 s** | 4 jobs |
| `solar_panel_cleaning` | job 19 | failed 0/2, same; `NOT_NEEDED` +9.8 s | job 28, +20.7 s | failed 0/2, same, **adopted +9.6 s** | 5 jobs |
| `locksmith_callout` | job 15 | failed 1/2, same; `NOT_NEEDED` +9.6 s | job 22, +16.3 s | failed 1/2, same, **adopted +11.7 s** | 5 jobs |

Times for R1 and for the second drop are from the first drop. Times for R2 are from the
second drop.

- **Each repair was handed V29's rewrite,** with both slips and the model's own reading.
- **The drops:**
  - Every drop was made by rule check.
  - `PLANTED_SECOND` was recorded 1.9 to 2.6 s after the first drop.
  - **No planted program or second program served a wrong answer.**
  - `PLANTED_THIRD` was rejected on the known case, 1.9 to 2.3 s after the second drop.
- **At each second drop:**
  - 1 attempt was counted.
  - R2 was written at +3.2 to +3.6 s and failed its trial as planted.
  - Its repair was written at +7.7 to +9.7 s and passed 2 of 2.
  - R2 was adopted at +9.6 to +11.7 s. The rule check on each adopted R2 found no
    disagreement in 600 probes.

**Primary 1: the checks WORKED.**
- Condition 1 held: all 8 `RULE_PROBE` drops are justified by their case.
- Condition 3 held:
  - each planted program and planted second program was dropped having served no wrong
    answer;
  - the four adopted repaired programs are right on gold.
- Conditions 2 and 4 had no case.
- **Not tested: what stops a repaired program that keeps a slip.** No repaired program
  kept one.

**Primary 2: the repair passes its trial WORKED, 8 of 8.**
- Each repair was shown the same failing examples as in V26, with the same answers.
- Each was written in 2.3 to 4.1 s and passed its trial 2 of 2.
- None was lost to a provider error or an invalid reply.

**Primary 3: the repair fixes the slip it was not shown WORKED, 8 of 8,** against the
expectation. Every repaired program, the four `NOT_NEEDED` ones included, is right on
gold on all 70 jobs:
- 8 right;
- 0 keeping the hidden slip;
- 0 other.

| Shape | Hidden slip | In every repaired program |
|---|---|---|
| `car_valeting` | hatchback interior 14.00 | 10.00, as described (R1 also folded the van access into the price table) |
| `wallpapering` | mural 35.00 a roll | 40.00 |
| `solar_panel_cleaning` | flat and ground prices swapped | 28.00 flat, 22.00 ground |
| `locksmith_callout` | callout fee charged per lock | `callout + per_lock * locks` |

**The repairs were written from the description, not edited from the program shown.**
Three of the eight are byte for byte the code V26's repairs wrote:
- both of `wallpapering`'s;
- `locksmith_callout`'s R2.

V26's repairs were shown a program without the hidden slip, and these were shown one
with it. The prompts differed, and the code that came back did not. The 35.00 mural
price in the program shown did not reach the repair, which wrote 40.00 from the
description.

**Primary 4: recovery after the second drop WORKED.** The repaired R2 first served 4 to
5 jobs after the drop's job, on all four shapes (V26: 4 to 5).

**Secondary (descriptive):**
- **Attempts at the end:** 2 of 2 counted on every task (the planted program and R2),
  plus R1 uncounted as `NOT_NEEDED`.
- **P against R:**
  - time 0.93 (0.86 to 0.95), beside V26's 0.96;
  - correctness difference 0.0.
- **Routes:** race 69 jobs (median 1,488 ms), program 211 (median 989 ms).
- **Calls:** 4,058.
- **Cost:** the credit counter rose from $584.67 before the run to $586.03 a few
  minutes after it, about $1.36.
  - Over V25 to V27 it rose $4.34, about $1.45 a run, against an estimate of $1.50.
  - About $13.97 is left.

**Expectation:**
- Right on the drops, the trials, recovery (4 to 5 jobs) and P/R.
- **Wrong on the question asked.** I guessed 2 to 5 of 8 repairs would fix the hidden
  slip. All 8 did. I read the prompt's "keep what it does right" as making the repair an
  edit. The model treats it as a fresh write, with the failing examples as hints.

**What this shows, and what it does not:**
1. **One repair try fixed both slips, 8 of 8, including one that no example showed.**
   Each repaired program is right on gold on all 70 jobs.
2. **It does so because the repair is, in effect, a second write from the description.**
   - The identical code across V26 and V27 shows that the program shown barely shapes
     what comes back. A wrong constant in it is not carried over.
   - So the repair is as good as a fresh write of the task. Where the model would read
     the description wrongly, a repair would likely make the same error.
   - Two things the planted faults here are not:
     - an error the model itself made, which (unlike these) a fresh write could make
       again;
     - the '£' it made in V21 and V24, which the repair did fix when shown it (V25).
3. **What it does not show:**
   - **The safety net for a repaired program that is still wrong.** No repaired program
     kept a slip, so neither the known cases, nor the audits, nor the rule check had one
     to catch. Planting the fault into what the repair writes would test that.
   - **A rule the description leaves vague,** where a write from the description has
     nothing firm to go back to.
   - **First programs, and known-case failures.**
   - **This is one run.**
