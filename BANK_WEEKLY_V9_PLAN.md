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

## Results (run 2026-12-24, 13:25 to 13:35 UTC)

Completed: 92 of 92 jobs, one at a time, 583 s (V3: 668 s). 152 calls finished, with no
errors; 61 more were left running when their process exited after its answer. Results in
`real_tasks/private/bank_weekly_v9.jsonl`
(`21d7b6b0288ac16e6f11ff1f8bc96807fcb0f2f968cef38e41bcae7c8ae260f8`); the task record is in
`real_tasks/private/product_state_after_bank_weekly_v9/`. All 18 frozen hashes matched
before and after the run.

1. **Right answers served: 92 of 92, none marked, 0 wrong unmarked** (V3: 91 of 92, the
   wrong one marked). Races 5 of 5; the program 87 of 87.
2. **Learning, faster than V3:**
   - All five racers agreed on weeks 3 and 4, which gave the two examples, both right.
     (V3: weeks 7 and 8.)
   - Writing began 108 s in, during week 4. The first program was written in 6.4 s and
     its 6 edge-case probes took 22.8 s: 5 agreed, none failed.
   - **It was adopted on its first try, 137 s in.** V3 took two tries and 265 s: its
     first program was rejected on a half-penny probe, which the same-precision setting
     now prevents.
   - The program served weeks 5 to 91, all right.
3. **The rule check: 200 of 200 made-up weeks compared, 0 disagreements.** It finished
   8.9 s after adoption (V3: about 9 s).
4. **Probation and audits:**
   - Weeks 5 to 14 were held while audited, a median 7.6 s and at most 15.0 s.
   - After probation, program answers took a median 44 ms, at most 77 ms.
   - **31 audits, all matched at quorum, no mismatch, no drop.** The risk recorded in the
     plan did not occur. In 25 of the 31 audits, the first valid answer already gave the
     program's figure (median 1 answer read). By the stricter all-racer rule, 16 agreed
     and 15 were inconclusive; none was a mismatch.
5. **Races (weeks 0 to 4): all 5 right, unmarked.**
   - Weeks 0, 1 and 2 split, and each was settled by three agreeing answers.
   - Replayed under the rule before `race_split_needs_three`, the same 5 answers come out
     the same. The new rule waited 0, 8.9 and 3.9 s longer in those three weeks.
   - Answer times: split weeks 16.4 to 28.0 s, the other two 10.8 and 11.5 s.
6. **Each racer, on race and audit answers (not the probes):**

   | Racer | Right |
   |---|---|
   | First | 15 of 23 |
   | Second | 24 of 35 |
   | Third | 29 of 34 |
   | Fourth | 13 of 13 |
   | Fifth | 14 of 14 |
7. **Cost:** the driver's counter read 60.1 cents, and the credit counter had moved 62.5
   cents by the end.

### What it means

- **The product works end to end on the owner's 92 weeks with every current setting:**
  - 92 of 92 right, none marked;
  - a program after 5 raced weeks, adopted on its first try;
  - 87 weeks served by the program, each checked against 200 made-up weeks;
  - 31 audits, all matched.

  V3 needed 10 raced weeks and two tries.
- **The four changes since V3 cost nothing visible here.** The split rule added a few
  seconds to 2 raced weeks. Every racer answering did not delay learning: all five
  agreed on weeks 3 and 4.
- **The audit risk is still there; it just did not occur.** An audit at quorum would
  drop a right program if its first two valid answers agreed on a wrong figure. That
  happened in 1 of 120 recorded races. The fix is to apply the provider rule to audits
  too. It is a product change, and it is not made here.

**Settled cost: about 67 cents.** The counter read $604.908 before and $605.579 thirty
minutes after the run: just under the planned 70 cents to $1.00, and below V3's 75
cents. The counter is shared with the owner's other projects, which spend about
1 cent a day. Credit left: about $14.42.
