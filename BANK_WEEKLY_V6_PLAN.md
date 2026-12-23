# Bank weekly run V6: the race alone on the first 30 weeks, with room for every racer to answer (plan, frozen 2026-12-23)

## Why

In V5 (`BANK_WEEKLY_V5_PLAN.md`), the fifth racer came back empty on 20 of 30 calls.
`EMPTY_RACER_CHECK_PLAN.md` found why: its hidden reasoning used the whole
`answer_max_tokens` (4096), leaving nothing for the answer. At 16,000 it answered all 3
weeks tried, all right, with 3,292 to 8,361 reasoning tokens. Empty replies also appear
to be billed for their reasoning.

## The change (shipped)

`answer_max_tokens` 4096 → 16000 in `config_fast_path.json`, for every racer. A racer stops
when it has answered, so the cap only changes calls that would have come back empty.
`tests/test_config_defaults.py` now records this as the second setting that differs from
V33's measured settings (with `plan_shadow`). 985 passed, 415 subtests.

## The run

V5 again, on the same 30 weeks (7 Mar to 2 Oct 2025): `--race-only`, so every week is
raced and goes through the gate; shipped defaults otherwise, including
`race_agree_across_providers`. The driver's call log now keeps each failure's reason and
token counts.

```
cd /home/user/Adaptive_Router
BANK_WEEKLY_COMBINED=combined_all.csv BANK_WEEKLY_CATEGORIES=categories_all.csv \
BANK_WEEKLY_FIRST_DAY=2025-03-07 BANK_WEEKLY_WEEKS=92 \
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
    --bench bank_weekly_bench.py --shape bank_weekly --jobs 30 --stream-length 92 \
    --race-only --label bank_weekly_v6 --budget 1.00 --timeout 600 \
    --output real_tasks/private/bank_weekly_v6.jsonl
```

What is sent and what stays private is as V1 to V5: account, the owner's category names
and amounts; no dates, no payee names. Results stay in `real_tasks/private/`.

## Risks

- **Slower jobs.** A long-reasoning racer can take 30 to 40 s (41 s in the check). The
  gate does not wait for it once two answers settle a value. But a raced job's process
  waits for every racer before exiting (handoff open item 1), so jobs may take longer
  than V5's 10 to 27 s.
- **The call timeout** (`config.json`, 90 s) now bounds a long reasoner instead of the
  token cap. Calls that run out of time show as `OPENROUTER_TIMEOUT` in the call log.

## Price

About 55 to 70 cents (V5: 54). The fifth racer's 30 calls cost more as answers than as
empty replies, and other racers' rare empties become answers. Stop at $1.00. Credit
before: about $16.61. The counter is shared with the owner's other projects: it moved
9 cents between the last check and this plan.

## What will be reported, against V5

1. **Empty replies** by racer (V5: the fifth 20 of 30, another 4), with reasons from the
   new log; any timeouts.
2. **Wrong answers served unmarked** (aim 0); right unmarked; marked, right and wrong
   (V5: 23 right unmarked; 7 marked, 4 of them wrong).
3. **Splits** (V5: 17 of 30), and what the provider rule did.
4. How often each racer was valid and right.
5. Answer times (the gate) and job times (the process); calls and cost.

## Frozen inputs

Private inputs as V3 to V5: `combined_all.csv`
`ee40f5f7fa7b81b6879bcd35ddfe0f2418cf39c86d86dc2107d299cefc2214be`,
`categories_all.csv` `d01b3d6a8250531af64aec0bafe5f121b6e849937bebbd4967fb4011dfdaae5b`.

| File | SHA-256 |
|---|---|
| `bank_weekly_bench.py` | `eab4f15518b14bdfadb40ea52356bf2de93f1633d869349fd3d4eef5752c857e` |
| `run_task_path_smoke_v1.py` | `d29a0e287ddad20aa87d6b837bc661d5e46d2c548e0e9070bf94ac46bd957792` |
| `main.py` | `6b2b967a4e1f4a3abf12388fcc1ec277551e8a47a8c418c25f15d9efc9604a81` |
| `write_once.py` | `35cfd01005016dd8cec447e812d5868d5ce1fb5b1748de72339c04bbc7b1a67f` |
| `fast_path.py` | `e70069d2673ffb533ca8511b58cd0feca189a18593a473c5ea4ff93d8b05401c` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `133dc68c8427d93d09c554927856111a4afc8b95331b59e4697fb07d0784a560` |
| `tests/test_config_defaults.py` | `baeba3963d6b32b1bc69e622f82e92b71a7f49c3fc0fd0aa0b613b99bf112c32` |

## Results (run 2026-12-23, 18:57 to 19:08 UTC)

Completed: 30 of 30 jobs, 150 calls, no call errors, 667 s. Results in
`real_tasks/private/bank_weekly_v6.jsonl`
(`a253c8f2d21391e56c2f1ae0a837f75d48ed9690168f44a822a49f1fb4ce5e73`); the task record is in
`real_tasks/private/product_state_after_bank_weekly_v6/`. All 13 frozen hashes were checked
just before the run and again after it; all matched.

1. **Empty replies: none, 0 of 150** (V5: 24, the fifth racer 20 of 30). 28 of the 150
   calls used more than 4,096 tokens, so the old cap would have cut them off: the fifth
   racer 22 of 30 (up to 10,463 tokens), the fourth 3, the third 2, the first 1. No
   timeouts; the slowest call took 38.0 s.
2. **Served answers:**

   | | V5 | V6 |
   |---|---|---|
   | Right, unmarked | 23 | 23 |
   | Right, marked | 3 | 1 |
   | Wrong, marked | 4 | 5 |
   | **Wrong, unmarked** | **0** | **1** |

   The wrong unmarked answer is week 23 (88 rows, the largest week). The first answer
   (the second racer, 14.1 s) was right. The first racer's answer, 4.8 s later, was
   different. The third racer's answer was identical to the first racer's, so two
   providers agreed and settled the split on the wrong figure (20.2 s). **That third
   answer needed the larger cap:** it used 5,518 tokens, so at 4,096 it would have been
   empty, and the gate would have waited for the fourth racer. The fourth and fifth
   answered 0.9 and 1.2 s later; their answers are not recorded (the call log keeps
   tokens, not answers).
3. **Splits: 12 of 30** (V5: 17). The provider rule acted 4 times. Three times the
   first two came from one provider and the next other-provider answer confirmed them
   (waits 0.1 to 2.2 s). Once, in week 21, it disputed them: the pair was wrong, the
   fourth racer was right, and the answer was served marked instead of wrong unmarked.
   Replayed on the same answers, the old rule would have served 2 wrong unmarked (weeks
   21 and 23).
4. **Per racer, of the answers the gate read:**
   - first racer: 8 of 15 right;
   - second racer: 12 of 22;
   - third racer: 23 of 28;
   - fourth racer: 3 of 3;
   - fifth racer: 8 of 8.

   All five agreed on 12 of 30 weeks, all right (V5: every valid answer agreed on 10, all
   right).
5. **Where wrong answers go wrong: entertainment.** 17 of the 22 wrong answers the gate
   read miss that one category (V5: 21 of 25). It holds 1,223 of the 30 weeks' rows,
   about 41 a week and up to 84; the next largest category has 129 in all. 14 of those 17
   are off by exactly one row's amount (a row missed or counted twice) or by twice one
   (a row's sign flipped). Two racers can make the same slip and agree on the same wrong
   total, as in week 23. A program that adds up the rows does not make this mistake
   (V3's adopted program: 82 of 82 right).
6. **Times:**

   | | V5 median | V5 slowest | V6 median | V6 slowest |
   |---|---|---|---|---|
   | Answers | 8.7 s | 26.1 s | 10.3 s | 20.2 s |
   | Processes (until every racer finished) | 17.3 s | 26.6 s | 20.8 s | 38.2 s |
   | Fifth racer, per call | | | 16.3 s | 38.0 s |

   The run took 667 s (V5: 539 s).
7. **Cost:** the driver's counter read 56.1 cents, and the credit counter had moved 56.1
   cents by the end (V5: 54 cents for the same 150 calls). **Settled 19:39 UTC, 30
   minutes after: 56.4 cents** (603.393228466 to 603.956955264). About $16.04 left.

### What it means

- **The larger cap did what it was for.** Every racer answered, at about V5's cost (56
  cents against 54). The gate does not wait for a slow racer once two answers settle a
  value. V5's slowest answer was a 14 s wait for another provider's answer; V6's
  provider-rule waits were at most 2.8 s. Answers were 1.6 s slower at the median, and
  processes 3.5 s longer; one run cannot say how much of that is chance.
- **It also let through the one wrong unmarked answer.** A call the old cap would have
  cut off settled week 23's split on the wrong figure. More answers mean more chances to
  settle, the wrong way as well as the right one. One run cannot say which way the cap
  moves the error rate. V5 had 0 wrong unmarked, V6 has 1; replayed with the old rule,
  V6 has 2.
- **The provider rule caught one wrong answer** (week 21) and cost at most 2.8 s when it
  acted.
- **Agreement cannot catch two racers making the same slip on a long list.** That is the
  case in week 23. In the product, the race answers only until a program is adopted (V3:
  9 weeks of 92) and in audits.
