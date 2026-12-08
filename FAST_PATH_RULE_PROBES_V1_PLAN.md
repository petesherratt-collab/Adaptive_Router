# Rule probes V1: prospective test on unseen calculation-heavy shapes

**Status:** FROZEN 2026-12-09, before any race or program call on these shapes.

**Scope:** PROSPECTIVE.
- All four shapes are new (`fast_path_planned_bench_v10.py`).
- The bench was frozen before its prose. The prose was written by the same writer model
  as V8 and V9, outside the race roster.
- All 144 texts were read by hand, and none was excluded.
- The rule-probe check (`rule_probes.py`) was built and tuned on the two known faults
  (V8 `bike_hire`, V9 `taxi_fare`) before this bench existed. Its design and step 1
  are in `FAST_PATH_RULE_PROBES_V1_DESIGN.md`.

## Question

Steady audit V1 found that a fault the race models share passes every check that
trusts their agreement. Rule probes compare the program with a second program written
by another model family, over inputs generated near the task's numbers and under every
label. The racers vote only where the two disagree, and they are shown both answers.

**On shapes the router has never seen, arriving back to back over 50 jobs each, with
rule probes on, is P faster than R without losing accuracy, and does any adopted
program serve a wrong answer?**

## Run

```
python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v10.py \
  --output fast_path_rule_probes_v1.jsonl --label rule_probes_v1 \
  --set plan_shadow=false --set rule_probes=200 --probes 6 --arms R,P --jobs 50 --arrival immediate
```

The run covers 4 shapes × 50 jobs, with stream seed 20261209. The command is the same
as V9's apart from the bench, the file names and `rule_probes=200`. The settings are as
committed:

| Setting | Value | Notes |
|---|---|---|
| `rule_probes` | 200 | Generated input sets, each run under every label. New |
| `second_program_model` | `google/gemini-3.8-flash` | Writer is `openai/gpt-6-luna` |
| `rule_adjudications` | 3 | At most 3 disagreements voted on per program |
| `rule_second_attempts` | 3 | With no valid second program, the program is not adopted |
| `plan_audit_rate` | 0.25 | Steady audits stay on |
| `probation_jobs` | 10 | |
| `max_plan_attempts` | 2 | |
| `uncertainty_gate` | on | |

## Readings fixed in advance

**Primary: P against R over all 200 jobs.** This is V8's and V9's rule unchanged,
using the shape-cluster bootstrap. P is **SUPPORTED** if both hold:

- the upper bound of the median-time ratio interval is below 1.0;
- the lower bound of the correctness-difference interval is above −2 points.

**Rule probes (secondary):**

- **WORKED** if no adopted program serves an answer that differs from gold.
- **FAILED** if one does.

Every program, whether adopted or rejected, is also scored against gold over its whole
50-job stream with the planted labels, as in step 1. This shows whether a wrong
program was rejected, and whether a right one was rejected (a false rejection).

**Also reported (descriptive):**
- per shape: the first program job, against V9's 11 to 15, since the extra check
  delays adoption;
- rule-probe outcomes: disagreements, adjudications and rejections;
- programs adopted and rejected, and whether each is right on gold;
- program answers right;
- the steady audits;
- P and R from the first program job on, and on jobs 21 to 50;
- calls and cost.

**Expectation, stated before the run (not a criterion):** SUPPORTED, with a time ratio
near 0.55 and no adopted program wrong. Adoption about 2 to 5 jobs later than in V9.

## Cost and stop rules

- **Estimate: about $1.50.** V9 cost about $0.74 including its prose. Rule probes add
  one second-program write per program (up to 3 on failure) and, rarely, up to 15
  adjudication calls. Step 1 cost about $0.50 for 24 checks.
- **Credit before the run:** about $15.40, shared with other projects.
- **Stop rules:** the runner's provider-failure monitor.

## Result (2026-12-09): NOT SUPPORTED (on speed); rule probes WORKED, but with one false rejection

The run completed with no stop. All frozen hashes were checked unchanged after the run.

| | R (race) | P (write once, rule probes on) |
|---|---|---|
| Right | 197/200 | 198/200 |
| Median time | 1,631 ms | 1,997 ms |

- **Time:** P took **1.22 of R's time (0.78 to 1.51)**. The time criterion was not met,
  so the result is **NOT SUPPORTED**. Speed was met in V8 and V9; this is the first of
  these prospective runs where it failed.
- **Correctness:** **+0.5 points (0.0 to +1.5)**. The criterion was met.
- **Rule probes: WORKED** under the frozen rule. No adopted program served a wrong
  answer: all 55 program answers were right. But no adopted candidate here was wrong,
  so the check never had a real fault to catch. The one wrong program (the first
  `print_shop` program) failed its 2 trial examples, before rule probes ran.

**Why speed failed: programs came late, and one shape never got one.**

| Shape | First program job (V9: 11 to 15) | Program answers | Every program scored against gold |
|---|---|---|---|
| pet_boarding | 24 | 27 | adopted: right |
| print_shop | never served | 0 | 1st wrong (failed trial); 2nd right, adopted after job 50 |
| ferry_fare | 26 | 25 | adopted: right |
| water_bill | 48 | 3 | **1st right but rejected by rule probes**; 2nd right, adopted |

- **The extra check sits on the adoption path.** It writes a second program and, where
  the programs disagree, waits for votes. With jobs arriving back to back, the tens of
  seconds this takes are about 10 jobs, which P serves from its slower race: P's
  race-served median was 2,348 ms, against R's 1,631. Only 55 of 200 jobs were served
  by a program, against 151 in V9.
- **A false rejection.** The first `water_bill` program was right on all 50 jobs, but
  rule probes rejected it. The generator made an end reading below the start reading
  (each field was kept in range, but not the order between them). That gives negative
  units, on which the two programs round 90% differently, and the racers backed the
  second program 5–0 on a case the task does not cover. The rewrite was adopted at job
  48.
- **`print_shop`** disagreements, 12 of 600: 2 adjudicated for the program, 1
  undecided. The program was right on gold. It was adopted after the stream ended.

**Descriptive:**
- Audits: checked 34, inconclusive 16, mismatches 0. No demotions.
- Flag: unflagged 182/182 right; flagged 16/18.
- P's 2 errors were race-served `ferry_fare` jobs.
- **Cost:** credit fell from $15.40 to $13.48, about $1.92, against an estimate of
  $1.50.

**Expectation:** wrong on speed (it predicted 0.55 and adoption 2 to 5 jobs later), and
right on accuracy.

**What this shows:**

1. The generator must keep the order between fields that the example shows (end
   reading ≥ start reading, check-out ≥ check-in). Otherwise it makes cases the task
   does not define, and the racers' vote on those is not evidence.
2. The check should run after adoption, not before it, as audits do. A program would
   be adopted after its trial and probes as before, and rule probes would run in the
   background and drop it on a decided disagreement. That keeps V9's speed. The risk
   is that a wrong program serves for the tens of seconds the check takes.

Neither change is tested here.

Files: `fast_path_rule_probes_v1.jsonl` (`ba96f2b79c3008689e118de819277d63dfdd5b9b4ae040c9af9f0e6d4ba9b9a9`) and
`fast_path_rule_probes_v1_analysis.json` (`0aff014dce68e10d90d7172f6df468533ef19d1c324ba9ecca33aa2eaa75949c`).
