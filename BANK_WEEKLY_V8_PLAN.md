# Bank weekly run V8: the stricter split rule, live, on 30 weeks it has not seen (plan, frozen 2026-12-24)

## Why

In V7 (`BANK_WEEKLY_V7_PLAN.md`) every racer's answer was kept, and a rule fixed before
the run was replayed on those answers. **`split_needs_three`**: once the first two
answers differ, three answers from at least two providers must agree before one is
served unmarked. It served 29 right and 1 wrong (marked), against 27 and 3 for the shipped
rule. It made no week worse, and it waited a median 3.4 s more on split weeks (at most
10.3 s). That was one replay on 30 weeks, and the gain rested on 2 of them. V8 ships the
rule and runs it live on weeks the rule has never seen.

## The change (shipped)

- **`race_split_needs_three`** (on) in `config_fast_path.json`, read by
  `WriteOnceRouter._gate_answer` and `_gate_across`. Once a race's first two valid answers
  differ, `_settle_split` reads on until three valid answers give one value. With
  `race_agree_across_providers` they must come from at least two providers. That value is
  served, unmarked. If every racer answers without that, the first answer is served,
  marked. A race whose first two answers agree is unchanged.
- **With only three racers a split is always marked.** Two tests that ran the product
  with three racers and checked the third racer's rule (`tests/test_race_third.py`,
  `tests/test_plant_slip.py`) now turn it off.
- **New tests:**
  - `SplitNeedsThreeTests` (12) replays V7 weeks 11, 23 and 25 and V6 week 23, and covers
    the rule's limit: three racers making the same slip outvote the rest.
  - A five-racer end-to-end test: a planted slip splits the race, three right answers
    settle it, and the held-back racer is not waited for.
  - `tests/test_config_defaults.py` lists the setting.
- **`score_bank_weekly_race.py`** now replays the product's own gate:
  - `shipped`: with the settings in `config_fast_path.json`. It must reproduce what was
    served.
  - `before_split_rule`: the gate as shipped until now.
  - `old_cap`.
  - `split_needs_three`: V7's own definition. It must match `shipped` on every week.

  On V7's kept answers, `shipped` gives 29 right and 1 wrong marked, identical to V7's
  definition on all 30 weeks. `before_split_rule` reproduces what V7 served.
- The full suite: 1,012 passed, 415 subtests.

## The run

The race alone on **weeks 30 to 59** (Fri 3 Oct 2025 to Thu 30 Apr 2026), shipped defaults:

```
cd /home/user/Adaptive_Router
BANK_WEEKLY_COMBINED=combined_all.csv BANK_WEEKLY_CATEGORIES=categories_all.csv \
BANK_WEEKLY_FIRST_DAY=2025-03-07 BANK_WEEKLY_WEEKS=92 \
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
    --bench bank_weekly_bench.py --shape bank_weekly --first-job 30 --jobs 30 --stream-length 92 \
    --race-only --label bank_weekly_v8 --budget 1.00 --timeout 600 \
    --output real_tasks/private/bank_weekly_v8.jsonl
PYTHONPATH=. python score_bank_weekly_race.py real_tasks/private/bank_weekly_v8.jsonl
```

What is sent and what stays private is as V1 to V7: account, the owner's category names
and amounts; no dates, no payee names. Results stay in `real_tasks/private/`; only counts,
timings and costs go into git.

## These weeks are easier

Weeks 30 to 59 hold 1,397 rows, against 1,776 in weeks 0 to 29. Median rows a week: 45
(weeks 0 to 29: 53.5). Median entertainment rows: 24.5 (36), at most 46. Most wrong answers
so far missed entertainment, so expect fewer wrong answers and fewer splits: fewer cases
for the rule to act on.

## Price

About 45 to 55 cents (V7: 52.6 for 150 calls on larger weeks). Stop at $1.00. Credit
before: about $15.52.

## What will be reported

1. **Served answers: wrong unmarked (aim 0)**, right unmarked, marked.
2. **What the new rule changed:** the same answers under `before_split_rule`, so the
   weeks the rule fixed or spoiled can be counted. The extra wait on split weeks: median
   and slowest.
3. That the `shipped` replay reproduced every served answer, and that it matched V7's
   definition on every week.
4. Each racer's accuracy on these 30 weeks, and splits.
5. Answer and process times, calls and cost, against V7.

One run on 30 easier weeks may hold few splits. If the rule acts on only a handful of
weeks, the report will say so and not read a rate from it.

## Frozen inputs

Private inputs as V3 to V7: `combined_all.csv`
`ee40f5f7fa7b81b6879bcd35ddfe0f2418cf39c86d86dc2107d299cefc2214be`,
`categories_all.csv` `d01b3d6a8250531af64aec0bafe5f121b6e849937bebbd4967fb4011dfdaae5b`.

| File | SHA-256 |
|---|---|
| `bank_weekly_bench.py` | `eab4f15518b14bdfadb40ea52356bf2de93f1633d869349fd3d4eef5752c857e` |
| `run_task_path_smoke_v1.py` | `edc3f64875989c3516de4412eb2903a33c711e6fc8635a91310ecd6dde313153` |
| `score_bank_weekly_race.py` | `ef5303431fee363f8568eec6d41a9aa5ebbbdde16743f5410c88872307881762` |
| `main.py` | `6b2b967a4e1f4a3abf12388fcc1ec277551e8a47a8c418c25f15d9efc9604a81` |
| `write_once.py` | `28a2da071ec3d81cf40a4570ce9700c41ee6990a45b07823d7a591f793e03fce` |
| `fast_path.py` | `e70069d2673ffb533ca8511b58cd0feca189a18593a473c5ea4ff93d8b05401c` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `011f0909af0c0035d3b562630df99b6b70b65b023baeab6bd028abda9494bcb7` |
| `tests/test_race_third.py` | `f092671ba8bfde332bf9f50a2b65142496c5cd8c3c5008c6893f7800c7dee49a` |
| `tests/test_plant_slip.py` | `063e7bd6301b6761b69b7e893df1d262820865cf5739956bb991dc7f4f590094` |
| `tests/test_config_defaults.py` | `b11220f3468991ebc4eef34b970bba3ceea51449c4a61f64b928baa47a859040` |
| `tests/test_score_bank_weekly_race.py` | `c3d8c9370ddc08742e502a75f44cf21bc8f951df1bb14caa6ff9ca4843f337a5` |
| `tests/test_call_detail.py` | `009b24ea66d03bfbabdadff4a4d6588ad26a0b6d2c29ec3c0061cedd167cb120` |

## Results (run 2026-12-24, 12:25 to 12:33 UTC)

Completed: 30 of 30 jobs (weeks 30 to 59), 150 calls, no call errors, 456 s. Results in
`real_tasks/private/bank_weekly_v8.jsonl`
(`f867e425d43df5f7524403e11de8f4b593aeb03c4289ea17e2d385688801acf9`); the task record is in
`real_tasks/private/product_state_after_bank_weekly_v8/`. All 18 frozen hashes matched
before and after the run.

1. **Served: 30 of 30 right, none marked; 0 wrong unmarked.**
2. **What the new rule changed**, on the same answers:

   | Rule | Right unmarked | Right marked | Wrong marked | Wrong unmarked | Answer median | Answer slowest |
   |---|---|---|---|---|---|---|
   | `shipped` (as served) | **30** | 0 | 0 | **0** | 9.6 s | 19.1 s |
   | `before_split_rule` | 26 | 1 | 2 | **1** | 7.6 s | 15.8 s |
   | `old_cap` | 28 | 0 | 2 | 0 | 9.6 s | 21.3 s |

   - **4 weeks fixed, none spoiled:**
     - Week 59 would have been served **wrong and unmarked** under the previous rule.
       The third racer and then the first, from two providers, gave the same wrong
       figure, which settled the split. This is the pattern of V6's week 23. The new
       rule waited for three agreeing answers: the second, fourth and fifth racers, all
       right, at 19.1 s.
     - Weeks 31 and 54 go from wrong marked to right.
     - Week 30 goes from right marked to right unmarked.
   - **The extra wait:** 13 of the 14 splits waited longer, a median 4.6 s more and at
     most 7.0 s. The median answer took 2.0 s longer across all 30 weeks.
3. **The replays check out.** The `shipped` replay reproduced all 30 served answers, and
   it matched V7's definition of the rule on every week.
4. **Splits: 14 of 30**, though these weeks are smaller (V7: 13). All five agreed on 9
   weeks. Each racer on these 30 weeks, and on V7's and V8's 60 together:

   | Racer | Weeks 30 to 59 | All 60 weeks | Median call |
   |---|---|---|---|
   | First | 12 of 30 | 29 of 60 | 8.2 s |
   | Second | 24 of 30 | 46 of 60 | 7.0 s |
   | Third | 28 of 30 | 53 of 60 | 6.1 s |
   | Fourth | 30 of 30 | 58 of 60 | 13.8 s |
   | Fifth | 30 of 30 | 58 of 60 | 11.3 s |

   - The first racer causes most splits: it is wrong on more than half the weeks.
   - 26 of the 150 answers were wrong, 16 of them in entertainment. 5 gave every figure
     right but in a different form (4 of them the first racer's).
   - The fifth racer used more than 4,096 tokens on 19 of 30 calls (at most 6,825).
5. **Times:**

   | | V7 median | V7 slowest | V8 median | V8 slowest |
   |---|---|---|---|---|
   | Answers | 9.8 s | 18.3 s | 9.6 s | 19.1 s |
   | Processes | 18.2 s | 37.4 s | 14.4 s | 25.6 s |

   V7's answers were served under the previous rule, on larger weeks.
6. **Cost:** the driver's counter read 41.1 cents, and the credit counter had moved 39.8
   cents by the end. **Settled 13:03 UTC, 30 minutes after: 42.5 cents**
   (604.483124654 to 604.907935239). About $15.09 left.

### What it means

- **The rule worked live, on weeks it had never seen.** It turned the one wrong unmarked
  answer the previous rule would have served into a right one, along with 3 marked weeks.
  It spoiled none. It cost a few seconds on split weeks only (median 4.6 s, at most 7.0 s).
  Across V7's replay and V8's run, it has fixed 6 weeks and spoiled 0 of 60.
- **Its limit still stands.** Three racers giving the same wrong figure would outvote the
  rest. That has not happened in these 60 weeks: at most two racers gave the same wrong
  figure, in 2 of the 60. Week 23 (V7: four different wrong totals) can only be marked.
- **The first racer is the weak link:** right on 29 of 60 weeks, so it splits races the
  others would settle at once. Dropping it or moving it would change the roster, a
  separate decision. Its effect can be replayed offline from the kept answers, at no cost.
