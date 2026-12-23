# Bank weekly run V7: the race alone on the first 30 weeks, with every racer's answer kept (plan, frozen 2026-12-23)

## Why

In V6 (`BANK_WEEKLY_V6_PLAN.md`) the 16,000-token cap ended empty replies (0 of 150),
but one wrong answer was served unmarked, in week 23. Two racers from different
providers gave the same wrong figure. One of the two used 5,518 tokens, so the old
4,096 cap would have cut it off. The gate then would have waited for the fourth racer.
The fourth and fifth racers answered about 1 s later, but their answers were lost: the
driver kept only the answers the gate read. So V6 cannot say:

- whether the larger cap raises or lowers the race's error rate;
- whether waiting for more answers on a split would have caught week 23, or at what time
  cost;
- how often each racer is right on its own.

## The change (test driver only, no product change)

`run_task_path_smoke_v1.py` now keeps every racer's answer, whether or not the gate read
it. For each answer it keeps the model, the value as the race parsed it, whether it was
valid, its start and finish times, and its token counts. They go in each job's row as
`race_answers`. They hold the job's figures, so they stay in the private results file.
`tests/test_call_detail.py` checks that a racer answering after the gate has served is
kept. The full suite: 997 passed, 415 subtests.

`score_bank_weekly_race.py` (new, with `tests/test_score_bank_weekly_race.py`) replays
each week's kept answers, in the order they finished, under:

1. **`shipped`**: the gate as shipped. It must reproduce what was served; any week
   where it does not is reported.
2. **`old_cap`**: the shipped gate, with every answer over 4,096 tokens made empty.
3. **`split_needs_three`**: the shipped gate until the first two valid answers differ.
   After a split, three valid answers from at least two providers must agree before a
   value is served unmarked. Otherwise the first answer is served, marked.
4. **`old_cap_split_needs_three`**: 2 and 3 together.

For each rule it reports right and wrong answers, marked and unmarked, and the median and
slowest time to the answer it acted on. It also reports each racer's answers, valid,
right and over 4,096 tokens, and the weeks where all five agreed. The rules and the
scorer are fixed now, before any call.

## The run

V6 again, on the same 30 weeks (7 Mar to 2 Oct 2025), with shipped defaults:

```
cd /home/user/Adaptive_Router
BANK_WEEKLY_COMBINED=combined_all.csv BANK_WEEKLY_CATEGORIES=categories_all.csv \
BANK_WEEKLY_FIRST_DAY=2025-03-07 BANK_WEEKLY_WEEKS=92 \
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
    --bench bank_weekly_bench.py --shape bank_weekly --jobs 30 --stream-length 92 \
    --race-only --label bank_weekly_v7 --budget 1.00 --timeout 600 \
    --output real_tasks/private/bank_weekly_v7.jsonl
PYTHONPATH=. python score_bank_weekly_race.py real_tasks/private/bank_weekly_v7.jsonl
```

What is sent and what stays private is as V1 to V6: account, the owner's category names
and amounts; no dates, no payee names. Results stay in `real_tasks/private/`; only counts,
timings and costs go into git.

## Price

About 56 cents (V6: 56.4 for the same 150 calls). Stop at $1.00. Credit before: about
$16.04.

## What will be reported

1. The served answers against V6: wrong unmarked (aim 0), right unmarked, marked.
2. Each rule's outcomes and times, side by side. **Would the old cap have served fewer
   wrong unmarked answers than the new one, or more? Does `split_needs_three` catch
   a wrong settlement, and how many seconds does it add?**
3. Each racer's accuracy on all 30 weeks.
4. Week 23 again: what happened, and what each rule would have served.
5. Whether the shipped replay reproduced every served answer.
6. Calls, times and cost.

One run of 30 weeks gives a handful of splits (V5: 17, V6: 12) and maybe one or two wrong
settlements. It can show what each rule does to those weeks, not a reliable error rate.

## Frozen inputs

Private inputs as V3 to V6: `combined_all.csv`
`ee40f5f7fa7b81b6879bcd35ddfe0f2418cf39c86d86dc2107d299cefc2214be`,
`categories_all.csv` `d01b3d6a8250531af64aec0bafe5f121b6e849937bebbd4967fb4011dfdaae5b`.

| File | SHA-256 |
|---|---|
| `bank_weekly_bench.py` | `eab4f15518b14bdfadb40ea52356bf2de93f1633d869349fd3d4eef5752c857e` |
| `run_task_path_smoke_v1.py` | `edc3f64875989c3516de4412eb2903a33c711e6fc8635a91310ecd6dde313153` |
| `score_bank_weekly_race.py` | `168325efb60bccfe06471e4846762c40c0972dad5fe6a8768d49974714387398` |
| `main.py` | `6b2b967a4e1f4a3abf12388fcc1ec277551e8a47a8c418c25f15d9efc9604a81` |
| `write_once.py` | `35cfd01005016dd8cec447e812d5868d5ce1fb5b1748de72339c04bbc7b1a67f` |
| `fast_path.py` | `e70069d2673ffb533ca8511b58cd0feca189a18593a473c5ea4ff93d8b05401c` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `133dc68c8427d93d09c554927856111a4afc8b95331b59e4697fb07d0784a560` |
| `tests/test_call_detail.py` | `009b24ea66d03bfbabdadff4a4d6588ad26a0b6d2c29ec3c0061cedd167cb120` |
| `tests/test_score_bank_weekly_race.py` | `f71015ec755b726ce3a1e5c4bcbb23f1a505cd10b90c62ee9a67d25b0613b74a` |

## Results (run 2026-12-23, 19:48 to 19:57 UTC)

Completed: 30 of 30 jobs, 150 calls, 566 s. Every job kept all 5 racers' answers. Results
in `real_tasks/private/bank_weekly_v7.jsonl`
(`449ad5212ba5af49eb73151484eb96f0da151d7dc8130830b9c113ebb6545901`); the task record is in
`real_tasks/private/product_state_after_bank_weekly_v7/`. All 15 frozen hashes matched
before and after the run.

1. **Served: 27 right unmarked, 3 wrong marked, 0 wrong unmarked** (V6: 23 right, 1
   right marked, 5 wrong marked, 1 wrong unmarked). Splits: 13 of 30 (V6: 12). The
   provider rule acted twice, and both times the next provider confirmed (waits 0.7 and
   4.0 s). **The shipped replay reproduced all 30 served answers.**
2. **The rules on the same answers:**

   | Rule | Right unmarked | Right marked | Wrong marked | Wrong unmarked | Answer median | Answer slowest |
   |---|---|---|---|---|---|---|
   | `shipped` | 27 | 0 | 3 | 0 | 9.8 s | 18.3 s |
   | `old_cap` | 26 | 0 | 4 | 0 | 9.8 s | 37.3 s |
   | `split_needs_three` | **29** | 0 | **1** | 0 | 11.0 s | 23.6 s |
   | `old_cap_split_needs_three` | 24 | 1 | 5 | 0 | 11.0 s | 37.3 s |

   - **The old cap** would have cut off 28 answers. That leaves one more wrong marked
     answer (week 28), and the slowest answer would have taken twice as long. Under it,
     week 28 has only two valid answers, and they differ.
   - **`split_needs_three` turned 2 wrong marked weeks into right unmarked (11 and 25)
     and made none worse.** It waited longer on 12 of the 13 splits: a median of
     3.4 s more, at most 10.3 s (week 25). In both weeks it fixed, the fourth and fifth
     racers were among the three that gave the right answer.
   - **Together with the old cap it is worst:** with fewer valid answers, three rarely
     agree.
3. **Each racer on all 30 weeks:**

   | Racer | Right | Median call |
   |---|---|---|
   | First | 17 of 30 | 10.0 s |
   | Second | 22 of 30 | 8.4 s |
   | Third | 25 of 30 | 8.3 s |
   | Fourth | 28 of 30 | 14.5 s |
   | Fifth | 28 of 30 (one empty) | 13.7 s |

   The two fastest are among the least accurate, and the gate's first answers usually
   come from them.
   - All five agreed on 10 weeks, all right.
   - The fifth racer's one empty reply hit the new cap: 16,000 tokens in 31.1 s
     (week 5).
   - 29 of the 150 answers were wrong. 22 of the 29 miss entertainment, about 41 rows a
     week.
4. **Week 23 again** (88 rows): only 1 of the 5 racers was right, and the 4 wrong ones did
   not agree with each other. Every rule serves it wrong and marked. In V6 it was served
   wrong and unmarked; in V5, wrong and marked. It is the hardest week of the 30.
5. **Times:**

   | | V6 median | V6 slowest | V7 median | V7 slowest |
   |---|---|---|---|---|
   | Answers | 10.3 s | 20.2 s | 9.8 s | 18.3 s |
   | Processes | 20.8 s | 38.2 s | 18.2 s | 37.4 s |
6. **Cost:** the driver's counter read 50.2 cents, and the credit counter had moved 50.2
   cents by the end. **Settled 20:27 UTC, 30 minutes after: 52.6 cents**
   (603.956955264 to 604.483124654). About $15.52 left.

### What it means

- **The larger cap helps, a little, in this run.** It cost no wrong answers and saved one
  week (28). It halved the slowest answer. Across V6 and V7 its effect on errors is small
  either way: in V6 it let one through, in V7 it saved one. Ending empty replies is the
  clear gain.
- **`split_needs_three` is the stronger lever.** On a split, waiting for three agreeing
  answers from two providers let the slower, more accurate racers decide. It turned 2 of
  3 wrong answers into right ones, and it cost a few seconds only on split weeks. It was
  frozen before this run, so this is a fair first test. But it is one run on 30 weeks,
  and the fix rests on 2 weeks.
- **Some weeks are beyond the race.** In week 23 four racers gave four different wrong
  totals. Only marking can help there, and the marks worked. A program that adds up the
  rows does not have this problem.
