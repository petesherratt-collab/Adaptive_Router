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
