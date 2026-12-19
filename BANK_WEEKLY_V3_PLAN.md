# Bank weekly run V3: the owner's 92 weeks, both accounts (plan, frozen 2026-12-19)

## Why

V2 (`BANK_WEEKLY_V2_PLAN.md`) got all 21 of the owner's recent weeks right, with the rule
check comparing all 200 made-up weeks. V3 is the same task, the same settings and a fresh
record, run over 92 weeks: 4.4 times as many jobs, a much longer stretch served by an
adopted program, and about 20 audits after probation where V2 had 3.

## The weeks

- **Period:** Fri 7 Mar 2025 to Thu 10 Dec 2026, 92 Friday-to-Thursday weeks, in date
  order (oldest first). The last 21 are V1's and V2's weeks, row for row.
- **Sources (private, local):** 22 current-account PDFs, every balance checked; Monzo's
  search export (1 Mar 2025 to 31 Jul 2026, read two ways, no disagreements) and its full
  export from 13 Jul 2026 (the two agree exactly where they overlap). Own transfers (251
  paired) and savings moves left out.
- **Categories:** the owner's 113 payees as before, plus 166 new payees. The owner checked
  every new one: 59 corrected; the other 107 kept as suggested, which the owner confirmed
  means correct. 30 categories appear in the weeks, 3 of them new (`bills`,
  `net zero payment`, `personal payment`).
- **Size:** 4,935 transactions; 30 to 105 a week (median 51; V2's weeks averaged 54).
- **Edge cases in the gold:** 7 weeks have a category whose only rows are £0.00 (card
  checks), so it must be listed with 0.00; 23 weeks hold rent payments to ignore; 14
  categories first appear after week 3, the last in week 81.

## Code change (`bank_weekly_bench.py`, no product change)

- The period and files are settable: `BANK_WEEKLY_COMBINED`, `BANK_WEEKLY_CATEGORIES`,
  `BANK_WEEKLY_FIRST_DAY`, `BANK_WEEKLY_WEEKS`. Unset, it gives V1's and V2's 21 weeks,
  unchanged (checked: same 1,141 rows).
- Payees are matched with `weekly_categories.match`, so names Monzo's search export cuts
  short find their category; a payee with no category stops the stream with an error naming
  the date.
- 2 new tests; 957 passed, 415 subtests.
- **Free offline check:** V2's adopted program, run on the 92 weeks in the sandbox, gets
  92 of 92 right, so the gold and the task text agree on the older weeks too.

## The run

From a fresh record (V2's record moved to
`real_tasks/private/product_state_after_bank_weekly_v2/`):

```
cd /home/user/Adaptive_Router
BANK_WEEKLY_COMBINED=combined_all.csv BANK_WEEKLY_CATEGORIES=categories_all.csv \
BANK_WEEKLY_FIRST_DAY=2025-03-07 BANK_WEEKLY_WEEKS=92 \
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
    --bench bank_weekly_bench.py --shape bank_weekly --jobs 92 --stream-length 92 \
    --label bank_weekly_v3 --budget 1.50 --timeout 600 \
    --output real_tasks/private/bank_weekly_v3.jsonl
```

What is sent and what stays private is as V1 and V2: account, the owner's category names
and amounts; no dates, no payee names. Results stay in `real_tasks/private/`.

## Price

About 45 to 65 cents (V2: 32 cents for 21 jobs). Most of the extra is audits: about 10 in
probation and a quarter of the roughly 80 jobs after it. Stop at $1.50. Credit before:
about $18.44 (counter 601.557 of 620 on 2026-12-19).

## What will be reported

1. **Right answers served** out of 92, and **wrong answers served unmarked** (aim 0).
2. Whether and when a program was adopted; how many weeks it served, and how fast.
3. **Audits:** how many, matches at quorum, mismatches; whether any audit demoted the
   program.
4. **The rule check:** made-up weeks compared (aim about 200), disagreements, adjudications.
5. The edge weeks: the 7 weeks with a £0.00-only category, and weeks with categories first
   seen late.
6. Races, splits, the third racer, marked answers; cost and time.

## Frozen inputs

Private inputs: `combined_all.csv`
`ee40f5f7fa7b81b6879bcd35ddfe0f2418cf39c86d86dc2107d299cefc2214be`,
`categories_all.csv` `d01b3d6a8250531af64aec0bafe5f121b6e849937bebbd4967fb4011dfdaae5b`.

| File | SHA-256 |
|---|---|
| `rule_probes.py` | `389413153c8f9818f175f2ae83b7b9ae53f1de3855aa75ace673f644b4462ee9` |
| `bank_weekly_bench.py` | `eab4f15518b14bdfadb40ea52356bf2de93f1633d869349fd3d4eef5752c857e` |
| `weekly_categories.py` | `45b475585d32cef3191d4ff827b314a923306fc3d335be4726e2926e69b757a1` |
| `run_task_path_smoke_v1.py` | `92f3a23696ef5a042ba251c2c9e29bdb4a5680120248c30e49bf848371de2349` |
| `main.py` | `6b2b967a4e1f4a3abf12388fcc1ec277551e8a47a8c418c25f15d9efc9604a81` |
| `write_once.py` | `2a6da48e415f28599025069d112a2e892dc7c78d84ce6d90fbe6a6451417b900` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `config_fast_path.json` | `2500b3b350cb1bf4bed4a3783007eded2b39e1b40a4e18d131a5be94d8d64d2c` |
| `tests/test_rule_probes.py` | `0b28c40f4b242094d673666caba25712a87bdc9c1d363d84d3b51e669d41ffed` |
| `tests/test_bank_weekly_bench.py` | `905fe1ff4d88e1cfd75d2c35d2908ac2f4c3fef750d6a6739ad7c928d43b9c26` |

## Results (run 2026-12-19)

COMPLETED: 92 jobs, one at a time, 668 s in all, 218 calls (21 came back empty and counted
as invalid answers). Results file (private, carries the inputs):
`real_tasks/private/bank_weekly_v3.jsonl`, SHA-256
`3b08e3defcf604924b20b1d0f7776cf5c566a931e9db8f8a95de8e4cefd3d88f`. Every frozen hash
matched before the run.

1. **Right answers served: 91 of 92.** Races 9 of 10; the program 82 of 82.
2. **Wrong answers served unmarked: 0.** The one wrong answer (week 3, a race) was marked
   uncertain. Its three racers gave three different answers: one had every figure right but
   two categories out of order, one had a wrong figure, one was right. With no two
   agreeing, the router served the first and marked it.
3. **Races:** jobs 0 to 9. The first two answers differed in 4 (jobs 2 to 5); the third
   racer settled 3 of them.
4. **Learning:** a program is written from weeks on which every racer agreed, late answers
   included. Jobs 0 to 6 each had a racer differ, so the first two such weeks were jobs 7
   and 8, and writing began in job 8, 163 s in (V2: job 2).
   - **The first program was rejected** (trial 2 of 2; probes 6 agreed, 1 failed). The
     failed probe was a made-up week with a half-penny amount (-10.125): the racers rounded
     it up, the program rounded it to even (Python's `round`).
   - **The second, written in job 9, was adopted** 265 s in (trial 2 of 2; probes 5 of 6
     agreed, none failed). It rounds half-pennies the same way as the first; its probes
     simply held none. Bank amounts are whole pence, so the rejection guarded nothing on
     real weeks. It cost one more write and one more raced week.
   - The program served jobs 10 to 91, all right.
5. **The rule check: 200 of 200 made-up weeks compared**, 0 disagreements, no
   adjudication. It finished 9 s after adoption.
6. **Probation:** 10 answers (jobs 10 to 19) were held 5.0 to 11.0 s while audited; all 10
   audits confirmed the program. After probation it answered in 32 to 72 ms (median
   39 ms). 20 of the 72 later weeks were audited after answering; those answers were not
   held.
7. **Audits:** 30 checked, 0 mismatches. At quorum all 30 matched; 17 were inconclusive
   under the stricter all-racer rule.
8. **Edge weeks:** all right. That covers the 7 weeks with a category whose only rows are
   £0.00, the 23 weeks with rent payments to ignore, and every week holding a category
   first seen after week 3.
9. **Cost:** the counter read 71 cents just after the run, above the planned 45 to
   65 cents. The run made 218 calls against V2's 84: 7 more raced weeks and 17 more audits
   (settled figure below).

**Settled cost: about 75 cents** ($601.557 before, $602.310 thirty minutes after the run;
the counter read 71 cents just after). Credit left: about $17.69.
