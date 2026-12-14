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
