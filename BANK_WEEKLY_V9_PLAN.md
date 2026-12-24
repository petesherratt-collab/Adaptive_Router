# Bank weekly run V9: the whole product on all 92 weeks, with every current setting (plan, frozen 2026-12-24)

## Why

V3 (`BANK_WEEKLY_V3_PLAN.md`, 2026-12-19) ran the whole product on all 92 weeks:
- 91 of 92 right, 0 wrong unmarked;
- a program adopted after week 9 served 82 of 82 right;
- 30 audits, all matched at quorum;
- the rule check compared 200 of 200.

Since then four shipped changes have reached the product, and none has run end to end:

| Setting | Date | What it does | Tested in |
|---|---|---|---|
| `job_probe_same_precision` | 2026-12-20 | A program's edge-case probes keep to the example's precision. | V4, 30 weeks |
| `race_agree_across_providers` | 2026-12-20 | Two race answers settle a value only across providers. | V5 to V8, race only |
| `answer_max_tokens` 16000 | 2026-12-21 | Every racer now answers. | V6 to V8, race only |
| `race_split_needs_three` | 2026-12-24 | A split race needs three agreeing answers from two providers. | V8, race only |

V9 checks that together they still learn a program early and serve every week right.

## The run

From a fresh record, with V8's record moved to
`real_tasks/private/product_state_after_bank_weekly_v8/`. The code, settings and inputs
are those of V8, unchanged:

```
cd /home/user/Adaptive_Router
BANK_WEEKLY_COMBINED=combined_all.csv BANK_WEEKLY_CATEGORIES=categories_all.csv \
BANK_WEEKLY_FIRST_DAY=2025-03-07 BANK_WEEKLY_WEEKS=92 \
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
    --bench bank_weekly_bench.py --shape bank_weekly --jobs 92 --stream-length 92 \
    --label bank_weekly_v9 --budget 1.50 --timeout 600 \
    --output real_tasks/private/bank_weekly_v9.jsonl
```

What is sent and what stays private is as V1 to V8: account, the owner's category names
and amounts; no dates, no payee names. The results and the task record stay in
`real_tasks/private/`; only counts, timings and costs go into git. The driver now keeps
every racer's answer, so each audit's and each race's answers can be read in full.

## What to expect, and the risks

- **Learning may start later than in V3.** An example needs every valid racer to agree.
  In V3 one racer was mostly empty; now all five answer. All five agreed on 10 of weeks 0
  to 29 in V7 and 9 of weeks 30 to 59 in V8, so the two examples should come within
  about the first 6 to 10 weeks.
- **Raced weeks are slower.** A split now waits for three agreeing answers (V8: a median
  4.6 s more), and each raced or audited week's process waits for every racer.
- **An audit could drop a right program.** An audit decided at quorum finds a mismatch
  when its first two valid answers agree on a figure other than the program's. The
  provider rule does not apply there. In the 120 races of V5 to V8, the first two valid
  answers agreed on a wrong figure once (V6 week 21, two models from one provider). With
  about 30 audits here, that is roughly a 1-in-4 chance of one false drop. If it
  happens, the run shows what recovery does: the second program, the rewrite, or the
  race serving the rest. It will be reported as found, not fixed during the run.

## Price

About 70 cents to $1.00. V3: 75 cents for 218 calls. Every racer now answers, at about
0.3 cents a call in V7 and V8. Stop at $1.50. Credit before: about $15.09.

## What will be reported, against V3

1. **Right answers, and wrong answers served unmarked (aim 0)**, by route: race, program,
   held.
2. **Learning:**
   - which weeks gave the examples;
   - when writing began and when a program was adopted;
   - each attempt, with its probes and why it was rejected or adopted.
3. **The rule check:** compared share and disagreements.
4. **Probation and audits:**
   - held times;
   - audits matched, mismatched and inconclusive;
   - any drop, and what followed.
5. **Races:** splits, what the split rule and the provider rule did, and each racer's
   accuracy on the raced and audited weeks.
6. **Times and cost:** answer and process times by route, calls, cost.

## Frozen inputs

Private inputs as V3 to V8: `combined_all.csv`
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
