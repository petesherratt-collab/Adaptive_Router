# Why one racer comes back empty (plan, frozen 2026-12-21)

## Why

In bank weekly V5 (`BANK_WEEKLY_V5_PLAN.md`), the fifth racer in `race_models` came back
empty (`OPENROUTER_EMPTY_CONTENT`) on 20 of its 30 calls, so most races had four voices. The
empty replies took 6.7 to 26.4 s, not an instant. The provider client records why a reply
was empty: finish reason, and how many of the completion tokens were reasoning. On
OpenRouter, `max_tokens` (the race's `answer_max_tokens`, 4096) caps hidden reasoning and
the visible answer together. The smoke driver's call log kept only the error's name.

## Code

- `run_task_path_smoke_v1.py`: each finished call in a job's call log now keeps `detail`
  (the client's reason for a failure), `finish_reason`, `completion_tokens` and
  `reasoning_tokens`. 1 new test (`tests/test_call_detail.py`): 985 passed, 415 subtests.
- `check_empty_racer.py`: sends one model chosen bank weeks with the race's own prompt
  (`planner.build_task_prompt`) and call settings (`config.json`'s remote settings, with
  the chosen `max_tokens`). For each reply it prints the finish reason, token counts,
  whether the answer parsed, and whether it equals the gold. Rows, answers included, go
  to `real_tasks/private/`.

## The check

The fifth racer, on weeks 0, 1 and 2 of the 92 (70, 96 and 57 transactions; all empty in
V5).

1. At `max_tokens` 4096, as in the race: 3 calls.
2. Only if those come back empty with their tokens spent (finish reason `length`, or
   reasoning at 90% or more of the cap): the same 3 weeks at `max_tokens` 16000, to see
   whether it then answers, how many tokens it needs, and whether the answers are right.

```
cd /home/user/Adaptive_Router
FIFTH=$(python -c 'import json; print(json.load(open("config_fast_path.json"))["fast_path"]["race_models"][4])')
export BANK_WEEKLY_COMBINED=combined_all.csv BANK_WEEKLY_CATEGORIES=categories_all.csv \
       BANK_WEEKLY_FIRST_DAY=2025-03-07 BANK_WEEKLY_WEEKS=92 OPENROUTER_API_KEY=sk-or-v1-dummy
python check_empty_racer.py --model "$FIFTH" --weeks 0 1 2 --max-tokens 4096 \
    --output real_tasks/private/empty_racer_check.jsonl
# step 2, only on the condition above:
python check_empty_racer.py --model "$FIFTH" --weeks 0 1 2 --max-tokens 16000 \
    --output real_tasks/private/empty_racer_check.jsonl
```

What is sent is as the bank runs: account, the owner's category names and amounts; no
dates, no payee names.

## Price

About 1 to 3 cents for up to 6 calls to one low-cost model. Stop if the counter passes
5 cents. Credit before: about $16.72.

## What will be reported

For each call: finish reason, completion and reasoning tokens, time, and whether the
answer parsed and was right. Then the cause, and the fix it points to, for example a
larger `answer_max_tokens` for this racer or another racer in its place. Any fix is
proposed separately.

## Frozen inputs

Private inputs as V3 to V5: `combined_all.csv`
`ee40f5f7fa7b81b6879bcd35ddfe0f2418cf39c86d86dc2107d299cefc2214be`,
`categories_all.csv` `d01b3d6a8250531af64aec0bafe5f121b6e849937bebbd4967fb4011dfdaae5b`.

| File | SHA-256 |
|---|---|
| `check_empty_racer.py` | `b43989f243002eb742821548ebbb9775dd9a7e18fc90f3ab965d98c1ad72ad5c` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `e70069d2673ffb533ca8511b58cd0feca189a18593a473c5ea4ff93d8b05401c` |
| `bank_weekly_bench.py` | `eab4f15518b14bdfadb40ea52356bf2de93f1633d869349fd3d4eef5752c857e` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `1e7e61e6dfe6173b5ce778a543c5768736992d26950acf4d43e7ab5f4f813612` |
| `run_task_path_smoke_v1.py` | `d29a0e287ddad20aa87d6b837bc661d5e46d2c548e0e9070bf94ac46bd957792` |
| `tests/test_call_detail.py` | `8420dc15c8f793d51138fc5f266d463c54cb198ea648ae95d83cbd3085febb84` |
