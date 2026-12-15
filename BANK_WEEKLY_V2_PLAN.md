# Bank weekly run V2: the owner's 21 weeks again, with the rule check able to vary transaction lists (plan, frozen 2026-12-14)

## Why

In V1 (`BANK_WEEKLY_V1_PLAN.md`) the rule check, the safety net for a wrong program, compared
only 1 of its 200 made-up inputs. Its generator varied each `[account, category, amount]` row
as if it were a list of any length, so rows came out with the wrong number of fields and both
programs refused 199 cases. It also forced amounts to 0 or more and onto a 50p grid.

## The fix (`rule_probes.py`)

- **Records keep their shape.** A list of equal-length lists (2 or more fields) is varied by
  dropping, repeating and reordering rows; each row keeps its fields, a text field now and
  then drawn from that column's values or from a short value the task names in quotes
  (here `'rent'`).
- **Signs and pence.** When the example holds negative numbers, made-up numbers may go down to
  the smallest of them (before: never below 0). Numbers keep to the coarsest of 0.5, 0.1 and
  0.01 that holds the example's numbers (before: always 0.5). With no negatives and a 0.5
  grid, nothing changes.
- **Offline check on V1's own two programs** (no calls): all 200 made-up weeks now run on
  both, and they agree on all 200 (rows per week 0 to 97; about 80% negative; most in pence).
  Planted wrong programs against V1's second program: ignoring money back, 168 of 200
  disagree; counting rent payments, 114 to 138; rent of 206.00, 200. Before the quoted-value
  step, counting rent payments gave 0.
- 3 new tests; 947 passed, 415 subtests.

## The run

As V1, from a fresh record (V1's record moved to
`real_tasks/private/product_state_after_bank_weekly_v1/`):

```
cd /home/user/Adaptive_Router
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
    --bench bank_weekly_bench.py --shape bank_weekly --jobs 21 --stream-length 21 \
    --label bank_weekly_v2 --budget 1.00 --timeout 600 \
    --output real_tasks/private/bank_weekly_v2.jsonl
```

What is sent and what stays private is as V1: account, the owner's category names and
amounts; no dates, no payee names. Results stay in `real_tasks/private/`.

## Price

About 35 to 45 cents (V1: 35 cents). Adjudication calls are added only if the adopted
program and the second program disagree on made-up weeks. Stop at $1.00. Credit before:
about $18.94.

## What will be reported

1. **The rule check:** how many made-up weeks were compared (V1: 1 of 200; aim: about 200),
   disagreements, and adjudications.
2. As V1: right answers served; wrong answers served unmarked (aim 0); races, splits and
   the third racer; marked answers; whether and when a program was adopted; audits; cost
   and time.

## Frozen inputs

Private inputs as V1, unchanged: `combined.csv`
`1d9d67a6481c207ea16af3f2228dcd575516d1ce035401eeaec496e7321c7cea`,
`categories_resolved.csv` `740b7665b22d063680fae92c79463a172e4629ba799f6fdebb5672c190dc47fb`.

| File | SHA-256 |
|---|---|
| `rule_probes.py` | `389413153c8f9818f175f2ae83b7b9ae53f1de3855aa75ace673f644b4462ee9` |
| `bank_weekly_bench.py` | `91579e315e4df3d1e22b003cc29e927f3269a0d03c43633a68cd408e8a8d68d1` |
| `weekly_categories.py` | `43c3f5568200f4479bad61dbed520ba022fa106eab1175b2fb4b555d665dbf1e` |
| `run_task_path_smoke_v1.py` | `92f3a23696ef5a042ba251c2c9e29bdb4a5680120248c30e49bf848371de2349` |
| `main.py` | `6b2b967a4e1f4a3abf12388fcc1ec277551e8a47a8c418c25f15d9efc9604a81` |
| `write_once.py` | `4b9fa1356b02bbbc551b90713a7cf7c9df8c96f2ac12a08e5d1ecb5ef8b75e79` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `config_fast_path.json` | `a2a7904de935c46123d40c6f2403ed4f8789a3836003048ccb4d2a68fae5a4ad` |
| `tests/test_rule_probes.py` | `64918aceca9f2f870b57fc9605301d040b6e493ebeb6d5e340e60b542de7ce3a` |
| `tests/test_bank_weekly_bench.py` | `3a151eb45f79c5d74c4bca7e253a2db3e727118526cf2a9a515f442527db20b5` |

## Results (run 2026-12-14)

COMPLETED: 21 jobs, one at a time, 291 s in all, 84 calls (8 came back empty and counted as
invalid answers). Results file (private, carries the inputs):
`real_tasks/private/bank_weekly_v2.jsonl`, SHA-256
`9bd3b94a39ef540c74b6c34f81ff1b97d7dad6c5e76d520d18ce68c49f982284`.

1. **The rule check: 200 of 200 made-up weeks compared** (V1: 1 of 200), 0 disagreements,
   so no adjudication was needed. It wrote its second program and finished in 14 s.
2. **Right answers served: 21 of 21.** Races 3 of 3; the program 18 of 18.
3. **Wrong answers served unmarked: 0**; none marked uncertain.
4. **Races:** jobs 0 to 2. The first two answers differed once (job 0), and the third racer
   settled it, right and unmarked. The racers agreed more often than in V1 (2 of 3 against
   2 of 7): a run-to-run difference in the racers, not something this change touched.
5. **Learning:** a program was written from 2 agreed examples, passed its trial (2 of 2) and
   probes (4 of 6 agreed, none failed), and was adopted 95 s in, after job 2 (V1: after
   job 6). It served jobs 3 to 20, all right. Probation held 10 answers 5.5 to 32.7 s while
   they were audited; after probation it answered in 25 to 36 ms.
6. **Audits:** 13 checked, 0 mismatches, 5 inconclusive (V1: 11, 0, 7). At quorum, the
   shipped rule, 12 of the 13 matched (V1: 10 of 11); "inconclusive" is the all-racer count.
7. **Cost:** the counter read 29 cents just after the run (settled figure below).

**Settled cost: about 32 cents** ($601.058 before, $601.376 thirty minutes after the run;
the counter read 29 cents just after). Credit left: about $18.62.
