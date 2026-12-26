# Bank weekly V12: a race always needs three agreeing (plan, frozen 2026-12-26)

## Why

In V11 week 5 the first two racers, from two providers, missed the same row. Two agreeing
answers settle a race that has not split, so it was served wrong and unmarked. The other three
racers were right, the first of them 0.7 s later. The owner approved making every race need
three agreeing answers, replaying it on the kept answers, and, only if it passes, running it
live.

## What is built

`race_needs_three` (off until the replay decides): every race is settled as a split one
already is, by three agreeing answers from two providers. If that never happens, the first
answer is served, marked. It concerns races only; audits and learning do not change.

## Part 1: the replay (no cost)

```
PYTHONPATH=. python score_bank_weekly_three.py real_tasks/private/bank_weekly_v{7,8,9,10,11}.jsonl
```

Every week whose five answers were all kept, under the gate as shipped (`two_agree`) and with
the new rule. It ships only if all hold (`ship`):

1. fewer wrong answers unmarked;
2. at least as many right answers unmarked;
3. at most 2 more answers marked;
4. a mean extra wait of at most 5 s;
5. at most 15 s extra on any week.

**This is not a blind test.** Before the rule was written, a quick look at the same 92 weeks
showed it fixing week 5, marking no more, and waiting at most 12.4 s longer. The criteria were
set knowing that. The replay checks the product's own code; the live run is the fresh test.

## Part 2: the live run, only if part 1 ships

Weeks 60 to 91, races only, so all 32 test the rule. V3 and V9 ran these weeks from a program;
they have never been a race-only run.

```
cd /home/user/Adaptive_Router
BANK_WEEKLY_COMBINED=combined_all.csv BANK_WEEKLY_CATEGORIES=categories_all.csv \
BANK_WEEKLY_FIRST_DAY=2025-03-07 BANK_WEEKLY_WEEKS=92 \
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
    --bench bank_weekly_bench.py --shape bank_weekly --first-job 60 --jobs 32 --stream-length 92 \
    --race-only --label bank_weekly_v12 --budget 1.00 --timeout 600 \
    --output real_tasks/private/bank_weekly_v12.jsonl
PYTHONPATH=. python score_bank_weekly_race.py real_tasks/private/bank_weekly_v12.jsonl
```

What is sent and what stays private is as V1 to V11.

**Readings:**
1. **Wrong answers served unmarked** (the primary; aim 0), right answers, and marked ones.
2. **Against the gate before it** (`two_agree`), replayed on the same answers: which weeks
   change, and how much longer the new rule waited.
3. **The replay must reproduce what was served** on every week.
4. **Each racer alone,** and whether three racers ever agree on a wrong figure, which this
   rule cannot catch.

**Expected:** no wrong answer unmarked. The two rules may well agree on every week: a first
pair agreeing on a wrong figure is rare (1 in 92). Then the run shows only the cost in waiting.

**Price:** about 45 to 60 cents, stop at $1.00. Credit before: about $13.42.

## Frozen inputs

`combined_all.csv` `ee40f5f7fa7b81b6879bcd35ddfe0f2418cf39c86d86dc2107d299cefc2214be`,
`categories_all.csv` `d01b3d6a8250531af64aec0bafe5f121b6e849937bebbd4967fb4011dfdaae5b`.
If the rule ships, `config_fast_path.json` and the two tests that check it change before part 2;
their new hashes are recorded below before the run.

| File | SHA-256 |
|---|---|
| `bank_weekly_bench.py` | `189f9115ad95ded8e85f4545ee1a39dada139111978dae0a53d5392b3f8eddf9` |
| `run_task_path_smoke_v1.py` | `edc3f64875989c3516de4412eb2903a33c711e6fc8635a91310ecd6dde313153` |
| `score_bank_weekly_three.py` | `2cae2a8b6754b1cb92799658ea8cdb8b6fcae5fb1caec83b027a62a65975d433` |
| `score_bank_weekly_race.py` | `9cbbe7e252d7cf030859077a17756b891780682bcb57aa3c6f01326c0de54843` |
| `score_bank_weekly_audits.py` | `ac3243b7a8e4e7cdfbc3251e4e7589f787eb3ecb44f1383c11475ba770831d95` |
| `main.py` | `1381be80f7c4c87ff1248a7c9d71c601c65f8b2934c998fd8a755116f0d18e5c` |
| `write_once.py` | `cc77a3c865ddc6b609f6fb0e000ef21390ed56ffd982c47a7e5b02be14e67bac` |
| `fast_path.py` | `e70069d2673ffb533ca8511b58cd0feca189a18593a473c5ea4ff93d8b05401c` |
| `planner.py` | `96e5d3f32b4388b31d85f1c605194f1951f78f7c0d6f368b6b82fc5a50d1c41c` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `bd7d227ffd9004d86bcc600cfcf11c9ae68800b4912a8755f844906b3c635d0a` |
| `tests/test_race_third.py` | `f3ae9840971fad0b7cee0d11c0f544079eab0c18ffb8f988b99329d7cadaff8e` |
| `tests/test_score_bank_weekly_three.py` | `889047eb92ec819ab3a4548b125a7dd1d75dbf16e5be0c404eb26dcd467c13fb` |
| `real_tasks/private/bank_weekly_v7.jsonl` | `449ad5212ba5af49eb73151484eb96f0da151d7dc8130830b9c113ebb6545901` |
| `real_tasks/private/bank_weekly_v8.jsonl` | `f867e425d43df5f7524403e11de8f4b593aeb03c4289ea17e2d385688801acf9` |
| `real_tasks/private/bank_weekly_v9.jsonl` | `21d7b6b0288ac16e6f11ff1f8bc96807fcb0f2f968cef38e41bcae7c8ae260f8` |
| `real_tasks/private/bank_weekly_v10.jsonl` | `56ad2b819ff0434fff0df528e1ded952f1eb8de23a5997b2a6bc7fdb400dc20d` |
| `real_tasks/private/bank_weekly_v11.jsonl` | `f0628bf0e9dd8e1a75ac4057c0b192fd102e3b78ec4c1bef35b085a0d3a7b549` |

## Part 1 result (2026-12-26): SHIPS

All five checks held, on 92 weeks:

| Gate | Right unmarked | Right marked | Wrong marked | Wrong unmarked |
|---|---|---|---|---|
| `two_agree` | 87 | 1 | 3 | 1 |
| `needs_three` | 88 | 1 | 3 | 0 |

Only V11 week 5 changes. 46 weeks wait longer: a mean 1.5 s over all 92, at most 12.4 s.

`race_needs_three` is now true. The older rules' tests switch it off, because they use three
fake racers. The full suite: 1,062 passed. (One planner test failed once with four test
processes running at a time, then passed 8 times of 8 alone and in the final run. It checks
which racers were called without waiting for them.)

**Files changed for part 2, hashed before the run** (the rest are as frozen above):

- `config_fast_path.json`: `72d7aff1bb311db9327e43a5ce395a1e1bcae3e657d8d6babe94dba8c3cb9777`
- `tests/test_race_third.py`: `060ab3b260ca5e60757d213500607db048eb8e50b0163fc603275f06a5f54bde`
- `tests/test_config_defaults.py`: `23eab41beff3e9a18f5206603904b6d8ef6af61ab660337f76059e68589e34bf`
- `tests/test_score_bank_weekly_race.py`: `8a2f3e1347222784cb91af255ab2f0ab5c16753598bcb6cf1d75c30655e2a275`

## Part 2 results (run 2026-12-26): 32 of 32 right, none marked

583 s, 160 calls, every process exited normally. Results in
`real_tasks/private/bank_weekly_v12.jsonl`
(`5ffba842e53671f99f947030beeeeb7fc1dc5605769d153977354c41620ceeae`). All 22 hashes match.

1. **Wrong answers served unmarked: 0.** 32 of 32 right, none marked.
2. **Against the gate before it:** the same outcome on every week, so **the new rule was not
   needed here**; it only cost time. 19 weeks waited longer: a mean 2.3 s over all 32, at most
   11.0 s. Answers took a median 12.4 s, at most 23.0 s (before: 10.8 and 23.0).
3. **The replay reproduced** what was served on all 32 weeks.
4. **Racers alone:** 15, 22, 29, 32 and 32 right of 32. 11 weeks split. Two racers shared a
   wrong figure on 2 weeks; three never did.

So the case for the rule is still the one week in V11. This run shows that it does no harm on
new weeks and what it costs.

**Settled cost: about 52 cents.** The counter read $606.576 before and $607.099 thirty
minutes after the run. The counter is shared with the owner's other projects. Credit left:
about $12.90.
