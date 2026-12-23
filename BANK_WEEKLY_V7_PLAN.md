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
