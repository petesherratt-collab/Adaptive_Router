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
