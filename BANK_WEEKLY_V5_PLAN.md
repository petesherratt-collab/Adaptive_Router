# Bank weekly run V5: the race alone on the first 30 weeks, testing agreement across providers (plan, frozen 2026-12-20)

## Why

In V4 (`BANK_WEEKLY_V4_PLAN.md`), week 2 was served wrong and unmarked. The race's first two
answers differed, and the third, from the same provider as the wrong one, gave the
identical wrong figure and settled the split.

Since 2026-12-20, `race_agree_across_providers` (shipped on) lets two answers settle a value
only if their models come from different providers. A same-provider pair waits for the
next answer from another provider: the same value is served unmarked; a different value,
or no answer, means the first answer is served marked.

Replayed on 117 recorded races, the rule changed 3. That replay stopped where the old gate
stopped reading, so it shows the worst case: it never saw the answer the new gate would
wait for. V5 is the live test.

## The run

V3's stream, first 30 weeks (7 Mar to 2 Oct 2025), with the driver's `--race-only`. No
program is written (`max_plan_attempts` 0), so every week is answered by the race, and all
30 go through the gate. That is 30 races against the 8 to 10 a normal run has before
adoption. Every other setting is the shipped default, including
`race_agree_across_providers` and `race_third_on_disagree`.

```
cd /home/user/Adaptive_Router
BANK_WEEKLY_COMBINED=combined_all.csv BANK_WEEKLY_CATEGORIES=categories_all.csv \
BANK_WEEKLY_FIRST_DAY=2025-03-07 BANK_WEEKLY_WEEKS=92 \
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
    --bench bank_weekly_bench.py --shape bank_weekly --jobs 30 --stream-length 92 \
    --race-only --label bank_weekly_v5 --budget 1.00 --timeout 600 \
    --output real_tasks/private/bank_weekly_v5.jsonl
```

What is sent and what stays private is as V1 to V4: account, the owner's category names
and amounts; no dates, no payee names. Results stay in `real_tasks/private/`.

## The comparison

The driver keeps every answer the gate read, in order, with when each came
(`gate_answers`). The new gate reads at least as far as the old one, so the old rule can
be replayed exactly on the same answers. Per week, this gives what each rule would have
served and whether it was marked.

## Price

About 35 to 50 cents: 30 races of 5 racers, about 150 calls, with no program writing,
probes, rule check or audits. Stop at $1.00. Credit before: about $17.26 (counter 602.737
of 620).

## What will be reported

1. **Wrong answers served unmarked** (aim 0); right answers; marked answers, right and
   wrong.
2. **The new rule at work:**
   - how many races had a same-provider pair, as the first two answers or as a third
     settling a split;
   - whether another provider then confirmed the pair, disputed it, or gave nothing;
   - how long the gate waited for that answer.
3. **The old rule replayed on the same answers:** what it would have served, and how many
   answers it would have served wrong and unmarked or marked.
4. Splits (first two differing), and how often each racer was valid and right.
5. Calls, time and cost.

## Frozen inputs

Private inputs as V3 and V4: `combined_all.csv`
`ee40f5f7fa7b81b6879bcd35ddfe0f2418cf39c86d86dc2107d299cefc2214be`,
`categories_all.csv` `d01b3d6a8250531af64aec0bafe5f121b6e849937bebbd4967fb4011dfdaae5b`.

| File | SHA-256 |
|---|---|
| `bank_weekly_bench.py` | `eab4f15518b14bdfadb40ea52356bf2de93f1633d869349fd3d4eef5752c857e` |
| `weekly_categories.py` | `45b475585d32cef3191d4ff827b314a923306fc3d335be4726e2926e69b757a1` |
| `run_task_path_smoke_v1.py` | `e06438fbe78ecf7537b6da004ed6ee342d676345b6cf2b28ea7a248e91f8f5ee` |
| `main.py` | `6b2b967a4e1f4a3abf12388fcc1ec277551e8a47a8c418c25f15d9efc9604a81` |
| `write_once.py` | `35cfd01005016dd8cec447e812d5868d5ce1fb5b1748de72339c04bbc7b1a67f` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `config_fast_path.json` | `1e7e61e6dfe6173b5ce778a543c5768736992d26950acf4d43e7ab5f4f813612` |
| `tests/test_race_third.py` | `8f1a55f6b301e7364c5265285b8d31dbdff7a81944c57fc7a0395913d94406f9` |
| `tests/test_task_path_smoke_v1.py` | `81db5ba152e8e96f49aeca8f5b9269e803c059f3e5c6a20151364eeb51f65082` |

## Results (run 2026-12-20)

COMPLETED: 30 races, one at a time, 539 s, 150 calls (24 came back empty and counted as
invalid). Results file (private, carries the inputs):
`real_tasks/private/bank_weekly_v5.jsonl`, SHA-256
`e937892cbd02c03c33522b28868e0de7bd078d0e9981730434c9c8240c1382d6`. Every frozen hash
matched before the run; the header records `race_only` and the provider rule on. The old
rule replayed on the recorded answers, and the new rule replayed the same way, each
reproduce what the run served in all 30 weeks.

1. **Wrong answers served unmarked: 0.** Right and unmarked: 23. Marked: 7 (4 wrong,
   3 right). The race alone on these older weeks: 23 of 30 right without a mark.
2. **The provider rule acted twice; both times another provider confirmed the pair.**
   - Week 8: a third answer settled a split from the same provider as the answer it
     matched. The next answer from another provider came at the same moment and agreed,
     so there was no wait.
   - Week 11: the first two answers agreed but came from one provider, the first time
     this has been seen (0 of 104 before). The gate waited 14.0 s for another provider,
     which agreed. The answer came at 26.1 s, the slowest of the 30 (median 8.7 s).

   Both pairs were right.
3. **The old rule, replayed on the same answers, serves exactly the same 30 answers**,
   marks and all. In this run, the rule cost one 14 s wait and changed nothing.
4. **Splits: 17 of 30 weeks** had their first two answers differ, far more than on the
   recent weeks. Racers on the answers the gate read (valid right / valid; invalid):
   - one provider's two models: 8/17 and 18/29;
   - a third provider's model: 20/25, 5 invalid;
   - a fourth's: 6/6, all valid but usually too slow for the gate to read;
   - the fifth: 2/2, 12 invalid.

   Over all calls, the fifth racer came back empty 20 times in 30 and the third provider's
   model 4 times; the other three never.
5. **Cost:** the counter read 50 cents just after the run (settled figure below).

**Verdict:** no wrong answer slipped through unmarked in 30 races, but this run neither
shows the provider rule helping nor harming: it acted twice and changed nothing. The new
finding is the empty racer. One of the five gives no answer on two weeks in three of the
owner's, so on most weeks the race has four voices.

**Settled cost: about 54 cents** ($602.737 before, $603.278 thirty minutes after the run;
the counter read 50 cents just after), above the planned 35 to 50. Credit left: about
$16.72.
