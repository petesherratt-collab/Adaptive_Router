# Audits across providers: replayed on the kept bank answers (plan, frozen 2026-12-24)

## Why

An audit checks a program's answer against a race. Decided at quorum
(`audit_decide_at_quorum`, shipped), it drops the program as soon as its first two valid
answers agree on another value, with no answer yet disagreeing. Unlike the race since
2026-12-20 (`race_agree_across_providers`), it does not ask that the two come from different
providers. Two of the five racers are one provider's models.

When planning bank weekly V9 (`BANK_WEEKLY_V9_PLAN.md`), a count over the 120 bank races of
V5 to V8 found one week whose first two valid answers came from that provider and agreed on a
wrong figure (V6 week 21). An audit of a right program on that week would have dropped it.
V9's 31 audits never met this. The owner approved making audits follow the race's rule, and
testing it on the kept answers at no cost.

## What is built

Two settings, each tested offline:

1. **`audit_agree_across_providers` (shipped on, approved by the owner):** a mismatch needs
   the answers agreeing on the other value to come from at least two providers. This holds at
   quorum and under the all-racer rule, and in the audit without a quorum too. A match is
   unchanged: any valid answer equal to the served value.
2. **`audit_split_needs_three` (shipped off until this replay decides):** once the answers
   that differ from the served value differ among themselves, three of them agreeing find a
   mismatch, from two providers when the first setting is on. The race does the same with
   `race_split_needs_three`.

   It is added because of a gap found while writing the tests, before any data was replayed.
   Take a wrong program, and suppose one provider's pair answers first, then another
   provider dissents. With the provider rule alone, the decision then falls to the all-racer
   rule, which needs every valid answer to agree, so the program stays however many racers
   then agree against it. Without the provider rule, that pair would have caught it.

The decision is now its own step (`WriteOnceRouter._quorum_verdict`), so the replay runs the
product's own code. `planner.PlanningRouter._agreement_of` is `_agreement` on answers rather
than their futures.

Tests: `tests/test_audit_across_providers.py` (20) and `tests/test_score_bank_weekly_audits.py`
(11). The full suite: 1,043 passed, 415 subtests.

## The replay

```
cd /home/user/Adaptive_Router
PYTHONPATH=. python score_bank_weekly_audits.py real_tasks/private/bank_weekly_v{1,2,3,4,5,6,7,8,9}.jsonl
```

No provider call; no cost. `score_bank_weekly_audits.py` (its docstring is the full
definition) replays the product's audit decision on every week's kept answers in the order
they finished. It runs under four rules:

| Rule | Settings |
|---|---|
| `before` | neither setting, as V1 to V9 ran |
| `across` | the provider rule |
| `split` | the split rule |
| `across_split` | both |

Each rule is run against two programs:

- **A right program**, serving the week's right answer. A mismatch is a false drop.
- **A wrong program**, serving a value no racer gives (a planted fault). A mismatch catches
  it, and the audit's value is scored right or wrong. That value is what a held answer would
  serve, and what is recorded as the case the program got wrong.

There are two sets of weeks:

- **`full`:** weeks where every racer's answer was kept: V7 and V8 (30 each), V9's 5 races,
  and any V9 audit with all five answers.
- **`partial`:** V1 to V6, where only the answers the race read were kept, and V9's other
  audits. A replay that needs answers past those kept is counted `cannot tell`.

## The decision rule (frozen)

The rule is applied to the `full` set and computed by the scorer (`decision`).

- **A rule passes** if it drops no more right programs than `before`, and catches at least
  as many wrong programs with the right value.
- **If `across` passes,** it stays on. The split rule is shipped on as well only if
  `across_split` passes, with more right-value catches than `across` and no more drops.
- **If only `across_split` passes,** both are shipped on.
- **If neither passes,** both are shipped off, and that is reported.

The `partial` set and the time each rule takes are reported, but do not enter the decision.

## What is expected

- **Right programs:** no false drop in `full` under any rule. The one known case, V6 week 21,
  is in `partial`. There `before` should drop and `across` should keep.
- **Wrong programs:**
  - `before` catches most at the first pair.
  - `across` alone should miss some, where one provider's pair is followed by a dissent.
  - `across_split` should catch about as many as `before`, a few seconds later.
  - `split` may also catch some that `before` misses, where the first two differ and three
    then agree.
- **Already seen:** the V6 week 21 count above. Nothing else of this replay has been run.

## Frozen files

| File | SHA-256 |
|---|---|
| `write_once.py` | `4f8f3f291776aa6da0a6127914f91ae3cedbb34bb38f616b997ef2133aa035d2` |
| `planner.py` | `96e5d3f32b4388b31d85f1c605194f1951f78f7c0d6f368b6b82fc5a50d1c41c` |
| `config_fast_path.json` | `64271f0db22d1a6932fba9a357aa8dd2f4e7ead016630089a6defaafc6e1e486` |
| `score_bank_weekly_audits.py` | `ac3243b7a8e4e7cdfbc3251e4e7589f787eb3ecb44f1383c11475ba770831d95` |
| `tests/test_audit_across_providers.py` | `efefeb47c54776bbf4bd54c4fd8f0c4d4fc400aab569d8e3043960581dbfee64` |
| `tests/test_score_bank_weekly_audits.py` | `6e6f93203b96934b7d8e2bbf7134f19ecda75e661bd6a1cfae59879645056ac9` |
| `tests/test_config_defaults.py` | `f3a6d462a5c0a089969149966e429f79ba4dfe69f8e50d76fe81b1cb12c5b11c` |
| `real_tasks/private/bank_weekly_v1.jsonl` | `f4b5606ce15c16417b5c962f80de080be6ed8022176a118edf737d75246a3d50` |
| `real_tasks/private/bank_weekly_v2.jsonl` | `9bd3b94a39ef540c74b6c34f81ff1b97d7dad6c5e76d520d18ce68c49f982284` |
| `real_tasks/private/bank_weekly_v3.jsonl` | `3b08e3defcf604924b20b1d0f7776cf5c566a931e9db8f8a95de8e4cefd3d88f` |
| `real_tasks/private/bank_weekly_v4.jsonl` | `03f5544c90f42aab4afce5dcf4bf61f490e04761155c2d8aa391a3b9880cec04` |
| `real_tasks/private/bank_weekly_v5.jsonl` | `e937892cbd02c03c33522b28868e0de7bd078d0e9981730434c9c8240c1382d6` |
| `real_tasks/private/bank_weekly_v6.jsonl` | `a253c8f2d21391e56c2f1ae0a837f75d48ed9690168f44a822a49f1fb4ce5e73` |
| `real_tasks/private/bank_weekly_v7.jsonl` | `449ad5212ba5af49eb73151484eb96f0da151d7dc8130830b9c113ebb6545901` |
| `real_tasks/private/bank_weekly_v8.jsonl` | `f867e425d43df5f7524403e11de8f4b593aeb03c4289ea17e2d385688801acf9` |
| `real_tasks/private/bank_weekly_v9.jsonl` | `21d7b6b0288ac16e6f11ff1f8bc96807fcb0f2f968cef38e41bcae7c8ae260f8` |
