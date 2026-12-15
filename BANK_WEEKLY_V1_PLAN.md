# Bank weekly run V1: the router on the owner's own 21 weeks (plan, frozen 2026-12-14)

## What this tests

The first run of the product path on real work: the owner's own bank data, both
accounts, 17 Jul to 10 Dec 2026. Each job is one Friday-to-Thursday week: given the
week's transactions, give each category's figure for the week. The answer key is
`weekly_categories.py`'s table, which the owner has seen.

Unlike the test benches, the racers must add up 40 to 88 amounts into 9 to 17 categories,
to the penny. Models may often slip, so races may often split. This run measures what the
router does with that: how often racers agree, what the third racer and the
`| uncertain` mark do, whether a program gets written and adopted from agreed answers,
and whether any wrong answer is served unmarked.

## What goes to the providers, and what stays here

- **Sent:** the task description (in `bank_weekly_bench.py`) and, per week, rows of
  `[account, category, amount]`. Account is "current" or "monzo"; categories are the
  owner's own labels (rent, groceries, council tax, and so on). The owner agreed to send
  amounts and categories.
- **Not sent:** dates, payee names, references, balances, the statements.
- **Kept private** (`real_tasks/private/`, git-ignored): the statements, the joined table,
  the categories, the result rows (they carry each job's inputs) and the task record.
  Only counts, timings and costs are written up in git.

## The run

```
cd /home/user/Adaptive_Router
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
    --bench bank_weekly_bench.py --shape bank_weekly --jobs 21 --stream-length 21 \
    --label bank_weekly_v1 --budget 1.00 --timeout 600 \
    --output real_tasks/private/bank_weekly_v1.jsonl
```

One job at a time, in week order, as a weekly job would run. The shipped settings, nothing
planted. The task record starts empty.

## Price

- 21 jobs, each about 500 to 1,000 input tokens. Raced jobs call up to the 5 race models,
  plus program writing, planning and probes.
- The car-valeting runs cost about 20 cents for 70 jobs with inputs a third of this size.
  If no program is adopted, all 21 jobs race.
- **Expected: about 30 to 60 cents. Stop: the driver stops once spend passes $1.00.**
- Credit before: about $19.29.

## What will be reported

1. **Right answers served:** out of 21, against the answer key; by route (race, program).
2. **Wrong answers served unmarked:** the number that matters most; the aim is 0.
3. **Races:** how often the first two racers agreed; how often the third settled a split;
   how many answers were marked `| uncertain`, and how many of those were wrong.
4. **Learning:** whether a program was written, at which job it was adopted, and what
   probation, audits and the rule check did.
5. **Cost and time:** settled cost after the credit watch; time per job by route.

No threshold is set in advance: this is a first measurement on real work.

## Frozen inputs

Private inputs (not in git), by hash:

| File | SHA-256 |
|---|---|
| `real_tasks/private/combined.csv` | `1d9d67a6481c207ea16af3f2228dcd575516d1ce035401eeaec496e7321c7cea` |
| `real_tasks/private/categories_resolved.csv` | `740b7665b22d063680fae92c79463a172e4629ba799f6fdebb5672c190dc47fb` |

Code:

| File | SHA-256 |
|---|---|
| `bank_weekly_bench.py` | `91579e315e4df3d1e22b003cc29e927f3269a0d03c43633a68cd408e8a8d68d1` |
| `weekly_categories.py` | `43c3f5568200f4479bad61dbed520ba022fa106eab1175b2fb4b555d665dbf1e` |
| `combine_statements.py` | `f8427ee5b3a84475c8d60d47beda4a3ee2595a8c8e8fc8a6c070021679f89167` |
| `monzo_pdf.py` | `e9a018c72f349d9a37036cb1b3449afc1f585ab83890cd5b7084e6bc818498c7` |
| `statement_pdf.py` | `b47a04f0f38f27f80f096b5ed1bb354a9a3f18ad0a0ef491d0374bd809b68e1a` |
| `run_task_path_smoke_v1.py` | `92f3a23696ef5a042ba251c2c9e29bdb4a5680120248c30e49bf848371de2349` |
| `main.py` | `6b2b967a4e1f4a3abf12388fcc1ec277551e8a47a8c418c25f15d9efc9604a81` |
| `write_once.py` | `4b9fa1356b02bbbc551b90713a7cf7c9df8c96f2ac12a08e5d1ecb5ef8b75e79` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `config_fast_path.json` | `a2a7904de935c46123d40c6f2403ed4f8789a3836003048ccb4d2a68fae5a4ad` |
| `tests/test_bank_weekly_bench.py` | `3a151eb45f79c5d74c4bca7e253a2db3e727118526cf2a9a515f442527db20b5` |
| `tests/test_weekly_categories.py` | `06c720fac5ee1fbdf1a48c031ea77cb4170baa424c30ccd3a0af404f3d1c8f8a` |

## Results (run 2026-12-14)

COMPLETED: 21 jobs, one at a time, 345 s in all, 107 calls (10 came back empty and
counted as invalid answers). Results file (private, carries the inputs):
`real_tasks/private/bank_weekly_v1.jsonl`, SHA-256
`f4b5606ce15c16417b5c962f80de080be6ed8022176a118edf737d75246a3d50`.

1. **Right answers served: 20 of 21.** Races 6 of 7; the program 14 of 14.
2. **Wrong answers served unmarked: 0.** The one wrong answer (week 4, job 3) was marked
   `| uncertain`: all three racers gave different answers, and the first was served.
3. **Races:** in 5 of the 7 races the first two answers differed. The third racer
   settled 4 of those, all right and unmarked; the fifth was the marked one. Racers'
   valid answers right: one small model 5 of 6, another 5 of 7, a third 1 of 4; two
   others gave one valid answer each, both right. Adding up 40 to 88 amounts to the
   penny is hard for the racers; a split was the usual case, not the exception.
4. **Learning:** a program was written after job 6 from 2 agreed examples, passed its
   trial (2 of 2) and probes (5 of 6 agreed, none failed), and was adopted. It works in
   whole pence and has the rent rule. It served jobs 7 to 20, all right.
   - Probation held jobs 7 to 16 while they were audited: 4.5 to 23 s each.
   - After probation it answered in 27 to 36 ms (process 0.2 s; job 19 was audited and
     its process ran 8.7 s, the answer still at 36 ms).
   - **Audits: 11 checked, 0 mismatches, 7 inconclusive.** The racers too often
     disagreed among themselves to confirm or fault the program.
     *Corrected 2026-12-15:* the shipped rule decides an audit at quorum, and a racer giving
     the served answer is a match: 10 of the 11 audits matched; 1 had no racer match. The
     "inconclusive" count is the stricter all-racer rule, kept for the record.
   - **The rule check compared only 1 of its 200 generated inputs** (no disagreement).
     The generator does not yet make useful lists of transactions, so on this task the
     rule check barely ran.
5. **Cost and time:** the counter read 33 cents just after the run (settled figure
   below). Raced jobs took a median 21 s; program jobs 11 s in probation, 0.2 s after.

**Settled cost: about 35 cents** ($600.710 before, $601.058 thirty minutes after the run;
the counter read 33 cents just after). Credit left: about $18.94.
