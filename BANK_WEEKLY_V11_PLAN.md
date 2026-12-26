# Bank weekly run V11: the stricter pass and the undecided mark, live (plan, frozen 2026-12-26)

## Why

Two changes to audits have shipped since V10 and neither has run live:

- **`audit_match_needs_two`:** a pass needs two providers' answers (`AUDIT_MATCH_TWO_PLAN.md`,
  replayed).
- **`flag_undecided_audits` (new):** a held answer whose audit finds neither a match nor a
  mismatch is still served, but marked `| uncertain`, as a race that cannot settle is. Before,
  it went out unmarked. Tests cover a decided audit, an undecided one, and one where no racer
  answered.

V11 plants nothing. It checks that right programs still get through probation, and what the
stricter pass costs in waiting.

## The run

Weeks 0 to 29, one at a time, from a fresh record, every shipped setting, as V9 ran them:

```
cd /home/user/Adaptive_Router
BANK_WEEKLY_COMBINED=combined_all.csv BANK_WEEKLY_CATEGORIES=categories_all.csv \
BANK_WEEKLY_FIRST_DAY=2025-03-07 BANK_WEEKLY_WEEKS=92 \
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
    --bench bank_weekly_bench.py --shape bank_weekly --jobs 30 --stream-length 30 \
    --label bank_weekly_v11 --budget 1.00 --timeout 600 \
    --output real_tasks/private/bank_weekly_v11.jsonl
```

What is sent and what stays private is as V1 to V10.

## Readings, fixed in advance

1. **Right programs get through (the primary).** WORKED if a program is adopted, no program
   that was right on every week it ran is dropped, and probation ends within the 30 weeks.
   NOT TESTED if none is adopted by week 15.
2. **Wrong answers served unmarked** (aim 0), and right answers by route.
3. **Held waits,** against V9's median 7.6 s and most 15.0 s over 10 holds. The replay
   suggests about 2 s more.
4. **Audits:** matched, mismatched, undecided. For each undecided held one, whether the
   answer was marked, and whether it was right.
5. **Runs cleanly:** every process exits normally within 600 s.

## What is expected

All of probation's audits matched, or one undecided (1 of 81 in the replay). So the mark may
well not be seen live; the tests cover it. A right answer marked is a cost, not a fault.

## Price

About 40 to 60 cents; stop at $1.00. Credit before: about $13.85.

## Frozen inputs

Private inputs as V3 to V10: `combined_all.csv`
`ee40f5f7fa7b81b6879bcd35ddfe0f2418cf39c86d86dc2107d299cefc2214be`,
`categories_all.csv` `d01b3d6a8250531af64aec0bafe5f121b6e849937bebbd4967fb4011dfdaae5b`.

| File | SHA-256 |
|---|---|
| `bank_weekly_bench.py` | `189f9115ad95ded8e85f4545ee1a39dada139111978dae0a53d5392b3f8eddf9` |
| `run_task_path_smoke_v1.py` | `edc3f64875989c3516de4412eb2903a33c711e6fc8635a91310ecd6dde313153` |
| `score_bank_weekly_audits.py` | `ac3243b7a8e4e7cdfbc3251e4e7589f787eb3ecb44f1383c11475ba770831d95` |
| `score_bank_weekly_race.py` | `ef5303431fee363f8568eec6d41a9aa5ebbbdde16743f5410c88872307881762` |
| `main.py` | `1381be80f7c4c87ff1248a7c9d71c601c65f8b2934c998fd8a755116f0d18e5c` |
| `write_once.py` | `98248e560f4aad2034f7b9542c52588caa70a570dbadff61a3dee3184396d809` |
| `fast_path.py` | `e70069d2673ffb533ca8511b58cd0feca189a18593a473c5ea4ff93d8b05401c` |
| `planner.py` | `96e5d3f32b4388b31d85f1c605194f1951f78f7c0d6f368b6b82fc5a50d1c41c` |
| `rule_probes.py` | `389413153c8f9818f175f2ae83b7b9ae53f1de3855aa75ace673f644b4462ee9` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `a6432eafd1e08acafd2d1a0c73551815ef5efbf4e0cd75a8936f3dce6b800478` |
| `tests/test_audit_across_providers.py` | `0d76ad152ad8f23137b893df3eb4dce169654fae49f83ef7667e734bfdd685e5` |
| `tests/test_config_defaults.py` | `db98f22b8624acfba6459e7643f70a672dc246190b9755d047cafa86d3fd6797` |

## Results (run 2026-12-26)

Completed: 30 of 30, one at a time, 451 s, 115 calls finished and 18 left running at exit.
Results in `real_tasks/private/bank_weekly_v11.jsonl`
(`f0628bf0e9dd8e1a75ac4057c0b192fd102e3b78ec4c1bef35b085a0d3a7b549`); the task record is in
`real_tasks/private/product_state_after_bank_weekly_v11/`. All 17 frozen hashes match.

1. **Right programs get through: WORKED.** The first program written was adopted 214 s in,
   after 8 raced weeks, and served weeks 8 to 29, all 22 right. Probation ended after 10
   weeks. Nothing was dropped. The rule check compared 200 of 200 with no disagreement.
2. **Wrong answers served unmarked: 1 (week 5, a race).** 29 of 30 right: races 7 of 8, the
   program 22 of 22. One right race answer (week 4) was marked.
3. **Held waits:** a median 9.8 s, at most 19.7 s (V9: 7.6 and 15.0). On the same answers, the
   old one-answer pass would have ended a median 1.5 s sooner, at most 9.5 s.
4. **Audits:** 13, all matched (10 held). None was undecided, so the new mark was not seen live.
5. **Ran cleanly.** Every process exited normally, the slowest after 68.8 s.

### Week 5

It is not an audit matter: no program existed yet. The first two answers came from different
providers and gave the same wrong figure in one category, off by one of its 31 rows. The race
settles as soon as two providers agree, so it stopped there, unmarked. The next answer, 0.7 s
later, was right, and so were the other two. The split rule did not act, because it starts
only after two answers differ.

**Looked at afterwards, not planned:** on the 92 fully kept races and audits of V7 to V11, the
race as shipped serves a wrong answer unmarked once: this one. Always asking for three
agreeing answers would serve none, with the same number marked. It would wait at most 12.4 s
longer. One case is what prompted the look, so this suggests a rule and does not confirm it.

**Settled cost: about 42 cents.** The counter read $606.153 before and $606.576 thirty
minutes after the run. The counter is shared with the owner's other projects. Credit left:
about $13.42.
