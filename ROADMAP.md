# Adaptive Router roadmap

**Drafted:** 2026-11-21. **Updated:** 2026-12-13. **Status:** Phases A to C done. From
25 November to 13 December the work made the current path safe and ready to use: a
safety net for wrong programs (rule probes V1 to V35) and the product path tested end to
end (task-path smoke tests V1 to V20). **The next phase is the owner's choice:** see
"Choices for the next phase" below. Paused 2026-11-21 for want of a real repeated task;
restarted 2026-11-25 on one: `change-signals`, daily labelling of company web-page
changes (`RESEARCH_PAUSE_2026-11-21.md`).

The roadmap covers the fast-path line (started 2026-11-15). The earlier
local-authority line closed on 2026-09-22 (`RESEARCH_ENDPOINT_2026-09-22.md`)
and is not on it.

## Goal

Answer repeated tasks sooner than asking models every time, by moving the work
that code can do into verified code and racing models only for what needs
reading. **Time is the objective; cost is not**, though calls and spend are
metered and the remaining credit is a hard limit.

Rules that hold throughout:

- No model judges code, plans or answers. Adoption is by execution against
  answers the racing models agreed on.
- Every experiment is frozen and hashed before its first provider call.
  Results on reused jobs are descriptive; only unseen jobs are prospective.
- Evidence is never overwritten.

## Where we are

The findings so far, with their limits: [`FINDINGS_2026-11-25.md`](FINDINGS_2026-11-25.md).

| Stage | Status | Evidence |
|---|---|---|
| 1. Single steps turned into code | **Done.** Passed prospectively on easy and hard step shapes (about 40x to 90x faster than one model). | README, timing V1 and V2 |
| 2. Multi-step jobs with given plans | **Done.** Passed on large jobs; missed the speed bar on small ones. | Jobs V1, V2 |
| 3. Router writes its own step plans | **Superseded.** Passed once, margin not secure; lost every later comparison. | Planned jobs V1 to V3 |
| 4. Write the whole job once | **Current path** (`main.py --task-json`). Prospective: one pass (0.50 of the race's time, +2.1 points), one fail (a rounding rule). | Write-once V1 to V3 |
| 4a. Catch wrong programs | **Done.** A second program compared on generated inputs (the rule check), audits, holds and recovery. Planted wrong programs were caught and replaced; the safety settings cost a median 1.7% with checks on time, about 18% with checks 60 s late, and the router stayed faster than racing (0.78 to 0.88 of its time). | Rule probes V1 to V35 |
| 4b. The product path | **Done.** One process per job, jobs in parallel, records merged on disk, one program written at a time; all four bench tasks; a planted wrong program caught by an audit in 8 runs of 8; 6 jobs at once. | Task-path smoke tests V1 to V20 |
| 5. Jobs with many readings each | **Open.** Write-once loses its speed edge; the planner does worst; batching cut calls but cost accuracy; the uncertainty flag separates good answers from bad (94% against 18% right). | Hard jobs V1, reading fixes V1 |
| 6. Real tasks | **Running** (change-signals, daily, since 2026-11-24); before that, bank categories: Bank transaction categories (owner's Monzo export): hybrid 94.9% against code 84.6% and models 63.6%, a model needed for 3% to 16% of transactions. | `REAL_BANK_V1_PLAN.md` |

Side line: EvoLab's code-only condition is done (evolab PR #1).

## Since 2026-11-25

- **A safety net for wrong programs (rule probes V1 to V35, 2026-12-08 to 2026-12-11).**
  After adoption, a second program written by another model family is compared with
  the adopted one on generated inputs, and the program is dropped if they disagree.
  Around it: a new program's first 10 answers are held for their audit (probation),
  answers wait while the check is pending, and a dropped program is replaced by a
  rewrite, with one repair. Planted wrong programs were caught and replaced from V12
  on; twice one served a wrong answer first (V17, a fault that bit after probation;
  V28, a check lost to provider errors), and each gap was then closed (V18; V29 to
  V32). V33, nothing planted, measured the cost: a median 1.7% on program
  answers, and the router at 0.78 of the race's time. Its settings are now the defaults
  (`config_fast_path.json`). With checks 60 s late (V34) the holds cost about 18%; the
  owner kept the check hold on (2026-12-11).
- **The product path (task-path smoke tests V1 to V20, 2026-12-11 to 2026-12-13).**
  `main.py --task-json`, one process per job, as a caller would use it. Fixed on the way:
  counts were not saved between processes (V1); a process waited for racers nothing
  needed (V4); parallel processes could lose counts and write the same program more
  than once (fixed for V5 and V6); a drop made in one process was logged again in
  another (V10, V13). Since then: all four bench tasks run; a planted wrong program was
  caught in all 10 runs that planted one (by the rule check in V8 and V9, by an audit in
  the 8 since, with checks made 60 s late), none of its wrong answers was served, and a
  checked rewrite took over within about 5 to 8 s; two audits catching it at once log
  one drop (V19); with 6 jobs at once probation holds 15 answers instead of 10, about
  0.5 s each (V20).
- **The race now waits for a third answer when its first two differ** (owner's
  decision, 2026-12-13). That happened in about 1% of races, and the first answer,
  served, was wrong 3 times in 4. A planted slip showed the third answer settling the
  race rightly, about 0.4 s later (V18).
- **Open items** are listed in `HANDOFF.md`; the ones that need the owner are below.

## Next phases

### Phase A: consolidate (no provider cost)

- Merge Adaptive_Router PR #19 and evolab PR #1 after review.
- Turn the uncertainty gate on by default for write-once; leave batching and
  narrow racing off (they cost accuracy).
- Remove or archive the superseded planner path from the default code paths,
  keeping it for the record.

**Done when:** `main` holds the current path, and the defaults match the
evidence. **Done 2026-11-21:** gate on, batching and narrow racing off; the planner
was already off the default path (`planner.py` kept, marked superseded).

### Phase B: make the flag pay (about $6)

Built 2026-11-25 (no provider cost): `fast_path.decide()` with two rules, "first"
(answers someone waits on, rule-like steps) and "majority" (judgement steps), used by
write-once through `decision: "majority"`; and an agreed-answer cache
(`answer_cache`, off by default). change-signals showed the need for both: a fast
outlier made a "sell" label that four of five models rejected.

- Serve unflagged answers from the program; send flagged ones to a fallback
  (the full whole-task race, or "needs review").
- Measure on the hard jobs: accuracy of what is served unflagged, share of
  answers flagged, and time including the fallback.
- Then test batching and narrow racing separately, to see which one cost
  accuracy, and keep only what does not.

**Done when:** a frozen run shows served answers at least as accurate as the
race, with a stated share flagged. **Met 2026-11-25** (flag fallback V1): served
accuracy +4.4 points over the race, 6.4% flagged, but 1.42 times the race's time; the
fallback itself added no accuracy, so the flag is kept as a filter and the fallback
is not the default.

### Phase C: prove it on unseen work (about $6 to $8)

- A prospective run of the Phase B design on fresh job shapes, mixing one- and
  many-reading jobs, with jobs arriving back to back.
- First measurement of early writing (`write_early`), built but never tested.

**Done when:** the frozen primary test passes on unseen jobs under live
arrival, or fails with a stated reason. **Done 2026-11-25 (Phase C V1): failed, with a
stated reason.** Programs were adopted only at jobs 11 to 14 of 20 under back-to-back
arrival. After adoption they ran at 0.64 of the race's time on calculation-heavy jobs,
all right. On reading-heavy jobs they were 1.3 times slower. The flag held: unflagged
answers were 99% right. `write_early` did not help.

### Phase D: real work (cost depends on the tasks)

- **Running:** change-signals (separate repository) labels page changes daily
  through this router; its step-A code share and agreement are reported weekly,
  with a criterion read on 2027-01-05.
- Run the router on tasks the owner actually repeats, through `real_tasks/`.
  This is the test every earlier result stands in for. Started 2026-11-21
  with bank transaction categories; next on the same data: the monthly or
  weekly spending summary as a whole job (race against write-once), and the
  router itself learning the merchant table (an answer cache for agreed
  answers) instead of a table built by hand.
- Without real tasks, the project ends at Phase C with a bounded claim, as the
  first line did on 2026-09-22.

**Done when:** a frozen run on real tasks gives a decision, or the owner
closes the line.

## Choices for the next phase (2026-12-13)

The product path is ready for real work. Credit left: about $19.29, shared with other
projects. Each choice below is priced from the last comparable run.

1. **Real work on the bank data (recommended).** The monthly spending summary as one
   job, through the product path: the race against the program, scored against the
   totals computed directly from the export. This is the test the benchmarks stand in
   for. It needs the owner's Monzo export in `real_tasks/private/`, which is git-ignored,
   so it is never committed. It also needs the owner's agreement to send the months'
   transactions themselves (dates, merchants, amounts) to the model providers: the run
   of 21 November sent only merchant names. About $1 to $2, a guess, since each job's
   input is a month of transactions.
2. **Another task the owner repeats.** Any job done again and again, with 10 to 15
   worked examples, in `real_tasks/` (format in `real_tasks/README.md`; those files are
   committed and sent to the providers, so nothing private goes in them). A first run
   costs under $1.
3. **Replicate V33,** the one run the defaults rest on, to see whether its 1.7% and 0.78
   hold. About $1.40 to $1.70 a run.
4. **Two decisions for the owner** (handoff open items 1 and 10), free to decide:
   - let a raced job's process stop waiting for slow racers. It stays up about 2.5 s
     after its answer (the answer itself is not delayed). The catch: a late racer that
     disagrees would no longer stop the answer being kept as an example. Code and a
     smoke run, about 20 cents.
   - hold an answer for a pending check only up to a limit of answers or seconds. Code
     and a run with a planted fault, about $1.60 to $1.80.
5. **Reading-heavy jobs (stage 5).** No variant has made the program faster than the
   race there. Without a real task of that kind, recording it as a stated limit costs
   nothing; more variants would cost about $1 to $2 each.
6. **Stop the line here,** with the bounded claim in `FINDINGS_2026-11-25.md`, and let
   change-signals run to its criterion read on 2027-01-05. No cost.

**Recommendation:** choice 1, or 2 if another task is easier to provide. The benchmark
work has answered what it can; only real work can say whether the router pays.

## Not on the roadmap

- Local models serving answers (closed 2026-09-22).
- Step-by-step plan learning as the main path (superseded by write-once).
- Cost as an objective (dropped by the owner).

## Open questions for the owner

1. Is there a source of real repeated tasks, even a small one? Phase D depends
   on it. (2026-12-13: the bank export is the one in hand; it is not in the cloud
   container, so a run needs it supplied.)
2. Is "needs review" an acceptable answer for flagged cases, or must every
   request get an answer?
3. What credit is available? Recent estimates have run up to twice the actual
   cost, so each phase is priced from the last comparable run plus 50%. (2026-12-13:
   about $19.29 left; smoke runs have come in within their estimates.)
4. Which of the choices for the next phase, above?
