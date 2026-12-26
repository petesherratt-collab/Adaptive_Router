# A pass needs two: replayed on the kept bank answers (plan, frozen 2026-12-26)

## Why

An audit passes a program as soon as one racer gives the same answer. A program that shares
one racer's slip is therefore passed by that racer, however many others disagree. Racers on
the bank weeks do slip, and a written program could slip the same way. Neither the replay in
`AUDIT_ACROSS_PROVIDERS_PLAN.md` nor V10 could show this: both planted a value no racer gives.
The owner approved measuring it on the kept answers, and shipping a stricter pass if it meets
a test set in advance. No provider call; no cost.

## What is built

`audit_match_needs_two` (off until this replay decides), in `WriteOnceRouter._quorum_verdict`:

- A match needs two answers equal to the program's, from two providers.
- One such answer no longer ends the audit. It counts as a dissent from the others, so a
  mismatch then needs three agreeing, from two providers.
- An audit that reaches neither is undecided: the program stays, and the audit does not
  count toward ending probation. A held answer is then served as the program gave it.

It acts only on audits decided at quorum (the shipped kind).

## The replay

```
PYTHONPATH=. python score_bank_weekly_matches.py real_tasks/private/bank_weekly_v{7,8,9,10}.jsonl
```

Every week in V7 to V10 with all five racers' answers kept, under the shipped rules (`today`)
and with the new setting as well (`two`), against three programs:

- **`right`:** serves the right answer;
- **`planted`:** serves a value no racer gives;
- **`shared`:** serves a wrong answer a racer really gave that week, one case for each distinct
  wrong answer.

V7 and V10 cover the same weeks (0 to 29), and V9 some of them again, so these are repeated
races of fewer distinct weeks.

## The decision rule (frozen)

`audit_match_needs_two` ships on only if all five hold (`ship` in the scorer):

1. no more right programs are dropped than today;
2. the planted program is caught, with the right value, at least as often;
3. programs sharing a racer's slip are caught, with the right value, more often;
4. right programs are still matched on at least 90% of weeks (else probation drags on);
5. the median extra wait for a right program is at most 5 s.

## What is expected

- **Today,** nearly every shared slip is passed. One is caught only when others agree against
  it before the racer that shares it answers.
- **With two,** most slips given by one racer are caught. Slips two providers share can still
  pass; V7 and V8 had two such weeks.
- **The cost** is a wait for a second agreeing answer, on every audit of a right program.
- **Already seen:** each racer's accuracy, and the timings in V7 to V10. This replay has not
  been run on the data.

## Frozen files

| File | SHA-256 |
|---|---|
| `write_once.py` | `3d4df831a5a71fe01dc51b243b892db2269dc73b6ab633ab55a78d719aac659d` |
| `planner.py` | `96e5d3f32b4388b31d85f1c605194f1951f78f7c0d6f368b6b82fc5a50d1c41c` |
| `config_fast_path.json` | `1f76fc191b6e84fa6fae6880f69171c1dd7e8f4d0cf6affe6bf697f2e497fa58` |
| `score_bank_weekly_audits.py` | `ac3243b7a8e4e7cdfbc3251e4e7589f787eb3ecb44f1383c11475ba770831d95` |
| `score_bank_weekly_matches.py` | `c1cb33e80c27fc381c444c793c6d68e7213e629915f5661e0b48f970cce81bb2` |
| `tests/test_audit_across_providers.py` | `63ebecc94f59536ea53553e28c3635cc925ad851dc3ac96aafde208c6e010cbb` |
| `tests/test_score_bank_weekly_matches.py` | `60e8a9c1fd814d4bfaa211b56c146bdafe78174e4054a8ef81ce0d73a746ab88` |
| `tests/test_config_defaults.py` | `ce8a854310cb2454febe9837338f252bfd9554fb2b30819fdb7be52ea8e94325` |
| `real_tasks/private/bank_weekly_v7.jsonl` | `449ad5212ba5af49eb73151484eb96f0da151d7dc8130830b9c113ebb6545901` |
| `real_tasks/private/bank_weekly_v8.jsonl` | `f867e425d43df5f7524403e11de8f4b593aeb03c4289ea17e2d385688801acf9` |
| `real_tasks/private/bank_weekly_v9.jsonl` | `21d7b6b0288ac16e6f11ff1f8bc96807fcb0f2f968cef38e41bcae7c8ae260f8` |
| `real_tasks/private/bank_weekly_v10.jsonl` | `56ad2b819ff0434fff0df528e1ded952f1eb8de23a5997b2a6bc7fdb400dc20d` |

## Results (replayed 2026-12-26): SHIPS

All five checks held. 81 weeks with every answer kept (V7 30, V8 30, V9 6, V10 15), and 75
cases of a program sharing a racer's slip.

| Program | Rule | Passed | Caught, right value | Undecided |
|---|---|---|---|---|
| Shares one racer's slip (72) | `today` | 53 | 19 | 0 |
| | `two` | 0 | 62 | 10 |
| Shares two racers' slip (3) | `today` | 3 | 0 | 0 |
| | `two` | 1 | 2 | 0 |
| Planted, no racer gives it (81) | both | 0 | 78 | 3 |

| Right program (81) | Matched | Undecided | Dropped | Seconds, median and max |
|---|---|---|---|---|
| `today` | 81 | 0 | 0 | 7.0, 17.8 |
| `two` | 80 | 1 | 0 | 9.3, 23.6 |

1. **The gap was real:** today's audit passes 56 of the 75 programs that share a slip. With
   two, it passes 1 and catches 64, all with the right value. It caught more today (19) than
   expected, where others agreed before the racer sharing the slip had answered.
2. **The cost is waiting.** A right program's audit takes a median 1.9 s longer, at most
   10.4 s. That is felt only while answers are held, on probation.
3. **No right program is dropped.** One audit of a right program ends undecided, so
   probation would take one more week there.

**Limits:**
- **10 of the 75 end undecided.** The program then stays, and a held answer is served as the
  program gave it, unmarked.
- A slip shared by two providers can still pass (1 case).
- The cases are racers' slips, not slips a written program has made. No program written on
  the bank weeks has been wrong this way.
- The weeks repeat: V7 and V10 cover the same ones.

Shipped after the replay: `audit_match_needs_two` true in `config_fast_path.json`
(`7f559f8db92cd50cfa1d4cac98c2730977a703e387506421319bbb510663d90b`), and
`tests/test_config_defaults.py`
(`7a549389d186092f08928d52817921c7d8ec537952a088542af71544b56cee30`) checks it. The full
suite: 1,053 passed, 415 subtests. Not yet run live.
