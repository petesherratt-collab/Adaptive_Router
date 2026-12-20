# Bank weekly run V4: the first 30 of the 92 weeks, learning from four of five racers (plan, frozen 2026-12-20)

## Why

In V3 (`BANK_WEEKLY_V3_PLAN.md`) most of the cost came before the program took over:
47 of the counter's 71 cents went on weeks 0 to 29.

- **Why learning was slow:** the router keeps a week as a learning example only when every
  valid answer from the five racers is identical, late answers included. On weeks 0 to 6,
  at least one racer differed each time, so the first two examples were weeks 7 and 8. The
  program was adopted after week 9 and served from week 10.
- **The open question:** the handoff (open item 1) calls this a decision, not a fix. Should
  one dissenting racer block learning?
- **V4 tries the answer "no":** a week counts when at least 4 of the 5 agree and no other
  answer has as many (`job_agreement_min` 4). That value was used on the planned path in
  earlier work (`FAST_PATH_PLANNED_V2_PLAN.md`, follow-up 2), but never on the write-once
  path the product uses.

## The one change

`job_agreement_min` 4, for this run only, passed to every job's process by the driver's new
`--job-agreement-min` option and recorded in the run's header. The shipped default stays
unset (every answer must agree). In the product it is read in four places:

1. **Learning examples from raced weeks:** the change under trial.
2. **Edge-case probes before adoption:** a probe's raced answer counts with 4 of 5 too.
3. **Audits at quorum:** only in the fallback where no racer gave the served answer and
   no 2 agreed on another early. An answer from 4 of 5 then counts as a mismatch, which
   drops the program; unset, all would have to agree. This makes a drop easier, not
   harder. In V3 the fallback never ran: all 30 audits matched.
4. **The all-racer audit count:** kept for the record only.

Everything else is as V3, including yesterday's `job_probe_same_precision` (shipped on),
which this run also exercises live for the first time.

## Code (no product logic changed)

- `run_task_path_smoke_v1.py`: `--job-agreement-min N` (at least 2) adds the setting to
  every child, as `--race-only` adds its own; the header records it.
- Tests:
  - 2 driver tests;
  - 2 write-once tests: with 5 racers and one always wrong, 4 of 5 make examples and the
    program is adopted; unset, no example is kept and no program is written.
  - 966 passed, 415 subtests.

## The run

From a fresh record (V3's record is in
`real_tasks/private/product_state_after_bank_weekly_v3/`). Same stream as V3; its first 30
weeks (7 Mar to 2 Oct 2025):

```
cd /home/user/Adaptive_Router
BANK_WEEKLY_COMBINED=combined_all.csv BANK_WEEKLY_CATEGORIES=categories_all.csv \
BANK_WEEKLY_FIRST_DAY=2025-03-07 BANK_WEEKLY_WEEKS=92 \
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
    --bench bank_weekly_bench.py --shape bank_weekly --jobs 30 --stream-length 92 \
    --job-agreement-min 4 --label bank_weekly_v4 --budget 1.00 --timeout 600 \
    --output real_tasks/private/bank_weekly_v4.jsonl
```

What is sent and what stays private is as V1 to V3: account, the owner's category names
and amounts; no dates, no payee names. Results stay in `real_tasks/private/`.

## V3's first 30 weeks, the comparison

- **Answers:** 29 of 30 right; the one wrong answer, week 3, was marked.
- **Racing:** 10 weeks raced; the first examples were weeks 7 and 8.
- **Adoption:** the first program was rejected by a half-penny probe; the second was
  adopted 265 s in, after week 9.
- **Cost and time:** 157 calls, 437 s, and the counter read 47 cents.

Racer answers vary from run to run, so one run gives a direction, not a measured size.

## Price

About 30 to 50 cents. The setting should mean fewer raced weeks, but probation's 10
audits and a quarter of the later weeks are audited as before. Stop at $1.00. Credit
before: about $17.69 (counter 602.310 of 620).

## What will be reported

1. **When the program was adopted** (week and seconds) against V3's week 9 and 265 s. How
   many raced weeks counted as examples, and how many of those had a racer dissent.
2. **Whether every example was right on gold.** This is the risk the change takes: an
   example 4 racers agree on but that is wrong. Also, whether the program then served any
   wrong answer.
3. **Right answers served** of 30, and wrong answers served unmarked (aim 0).
4. **Probes:** any dropped as finer than the example, and any failures.
5. Audits (matches at quorum, mismatches, any fallback decisions); the rule check
   (compared, disagreements).
6. Calls, time and cost against V3's first 30 weeks.

## Frozen inputs

Private inputs as V3: `combined_all.csv`
`ee40f5f7fa7b81b6879bcd35ddfe0f2418cf39c86d86dc2107d299cefc2214be`,
`categories_all.csv` `d01b3d6a8250531af64aec0bafe5f121b6e849937bebbd4967fb4011dfdaae5b`.

| File | SHA-256 |
|---|---|
| `rule_probes.py` | `389413153c8f9818f175f2ae83b7b9ae53f1de3855aa75ace673f644b4462ee9` |
| `bank_weekly_bench.py` | `eab4f15518b14bdfadb40ea52356bf2de93f1633d869349fd3d4eef5752c857e` |
| `weekly_categories.py` | `45b475585d32cef3191d4ff827b314a923306fc3d335be4726e2926e69b757a1` |
| `run_task_path_smoke_v1.py` | `e06438fbe78ecf7537b6da004ed6ee342d676345b6cf2b28ea7a248e91f8f5ee` |
| `main.py` | `6b2b967a4e1f4a3abf12388fcc1ec277551e8a47a8c418c25f15d9efc9604a81` |
| `write_once.py` | `5ee02ccfa3507951d08a6ada9e7212043e09b73466203b682d3d164b57878eb4` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `config_fast_path.json` | `82cd00303bfaf896f7a4b384d93e57f1b95784ab6f94895fc14a813678b60c3b` |
| `tests/test_write_once.py` | `f9d5aa33bfeb401e3fa9d94a43816063e7b7b9c4f73a2651750075e7016d417a` |
| `tests/test_task_path_smoke_v1.py` | `81db5ba152e8e96f49aeca8f5b9269e803c059f3e5c6a20151364eeb51f65082` |
| `tests/test_bank_weekly_bench.py` | `905fe1ff4d88e1cfd75d2c35d2908ac2f4c3fef750d6a6739ad7c928d43b9c26` |

## Results (run 2026-12-20)

COMPLETED: 30 jobs, one at a time, 376 s, 146 calls (15 came back empty and counted as
invalid). Results file (private, carries the inputs):
`real_tasks/private/bank_weekly_v4.jsonl`, SHA-256
`03f5544c90f42aab4afce5dcf4bf61f490e04761155c2d8aa391a3b9880cec04`. Every frozen hash
matched before the run; the header records `job_agreement_min` 4.

1. **Adoption: after week 7, 197 s in** (V3: after week 9, 265 s). The examples were weeks
   3, 6 and 7, **all right on gold**. The program served weeks 8 to 29, all 22 right.
2. **The setting was barely exercised, so the earlier adoption cannot be credited to it.**
   - In weeks 0 to 5 and 7, one racer's call came back empty, which left 4 valid answers.
     "4 of 5 agree" then means all 4 valid answers agree, the same as the old rule.
   - Only week 6 had 5 valid answers, and whether all 5 agreed there is not recorded.
     Under the old rule, weeks 3 and 7 count for certain, so adoption would have come at
     most one week later.
   - The rest of the gain is run-to-run racer variation. Week 3, three different answers
     in V3, was unanimous here.
3. **Right answers served: 29 of 30. Wrong answers served unmarked: 1** (V1 to V3: 0).
   - **Week 2, a race:** the first two answers differed. One was right; one, from one
     provider's model, had the entertainment figure wrong. The third answer came from
     the same provider's other model, carried the identical wrong figure, and settled the
     split unmarked.
   - **The cause is not this run's change:** the race's gate does not read
     `job_agreement_min`, and week 2 was not a learning example.
   - **Earlier runs:** of the 25 splits a third racer settled with gate answers recorded,
     22 were settled by models from different providers, and all 22 were right. 3 were
     settled by two models from one provider: 2 right, and this one wrong.
4. **Probes:** the first program, written in week 6, was rejected on a probe whose figures
   net to zero. It printed "-0.00" where the racers gave "0.00". This is a real fault:
   offline, that program is wrong on 8 of the 92 real weeks, every one by printing
   "-0.00", 2 of them (weeks 11 and 16) within these 30. The second program, written in week 7, passed 5 of 5. Each probe proposal
   kept 5 sets. Whether `job_probe_same_precision` dropped any is not recorded: the
   proposal text is not kept.
5. **The rule check: 200 of 200 compared**, 0 disagreements; finished 10 s after
   adoption.
6. **Probation:** 10 answers held 5.8 to 13.7 s; after it, answers in 26 to 41 ms.
   **Audits:** 13, all matched at quorum, 0 mismatches; the all-racer fallback never
   ran.
7. **Cost and calls against V3's first 30 weeks:** 146 calls against 157; 376 s against
   437 s; the counter read 38 cents against 47 (settled figure below).

**Verdict:** the learning rule is not shown to help or harm, because one racer was mostly
empty and "4 of 5" rarely differed from "all". The shipped default stays unset. The new
finding is the race: two models from one provider can share a mistake and settle a split
between them.

**Settled cost: about 41 cents** ($602.310 before, $602.721 thirty minutes after the run;
the counter read 38 cents just after). Credit left: about $17.28.
