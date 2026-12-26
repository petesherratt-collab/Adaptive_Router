# Bank weekly run V10: a wrong program planted on the bank weeks (plan, frozen 2026-12-26)

## Why

Audits now need two providers to agree against a program, and three agreeing answers once
the racers differ among themselves (`AUDIT_ACROSS_PROVIDERS_PLAN.md`, 2026-12-24). So far
this has only been replayed on kept answers. There, the old audit missed a planted wrong
program on 31 of 66 weeks, and the new one on 1. V9 planted nothing, so no audit on the bank
task has ever had a wrong program to catch.

V10 plants one, and asks: do the live audits catch it, is the caught week served the right
answer, and does the product recover?

## The planted program

`--plant-fault` swaps the first program adopted for `bank_weekly_bench.PLANTED`, before it
serves. The planted one is right except that **rent is a penny over**: 206.55, where the
description sets 206.54. Every week lists rent, so every answer it gives is wrong, and no
racer should give the same one. Tests run it in the sandbox on 41 made-up weeks: it differs
from the right answer only there, and without the fault it is right on all of them.

## The run

```
cd /home/user/Adaptive_Router
BANK_WEEKLY_COMBINED=combined_all.csv BANK_WEEKLY_CATEGORIES=categories_all.csv \
BANK_WEEKLY_FIRST_DAY=2025-03-07 BANK_WEEKLY_WEEKS=92 \
OPENROUTER_API_KEY=sk-or-v1-dummy python run_task_path_smoke_v1.py \
    --bench bank_weekly_bench.py --shape bank_weekly --jobs 30 --stream-length 30 \
    --parallel 3 --plant-fault --check-delay 60 \
    --label bank_weekly_v10 --budget 1.00 --timeout 600 \
    --output real_tasks/private/bank_weekly_v10.jsonl
```

Weeks 0 to 29, from a fresh record, with every shipped setting. Two options differ from V9,
both as in task-path smoke test V10:

- **`--check-delay 60`:** each rule check starts 60 s late. In V9 the check finished 8.9 s
  after adoption. Undelayed, it would probably drop the planted program first, and no audit
  would meet it.
- **`--parallel 3`:** three weeks at a time. A process waits for its own rule check before
  it exits, so one at a time, the next week would start only after the delayed check had
  dropped the program.

What is sent and what stays private is as V1 to V9: account, the owner's category names and
amounts; no dates, no payee names. Results and the task record stay in
`real_tasks/private/`; only counts, timings and costs go into git.

## Readings, fixed in advance

1. **Caught (the primary).** CAUGHT BY AN AUDIT if an audit's mismatch drops the planted
   program. CAUGHT BY THE CHECK if its rule check drops it first. MISSED if it is still
   serving at the end. NOT TESTED if no program is adopted, or no week is answered from it.
2. **The weeks it answered.** For each week that ran the planted program: held or not, the
   audit's decision, the answers read and the seconds, and whether the answer served was
   right. WORKED if every one of them was served the right answer.
3. **What the old audit would have done.** Each of those audits is replayed on the week's
   kept answers without the two new settings (`score_bank_weekly_audits.py`). An answer
   still running when the process exited is not kept; if the replay needs one, the result is
   "cannot tell".
4. **Recovery.** RECOVERED if a program that is not the planted one is adopted after the
   drop, and every answer it serves is right. Its adoption time is counted from the drop.
5. **Wrong answers served unmarked** over the 30 weeks (aim 0), and right answers by route.
6. **Runs cleanly:** every process exits normally within 600 s. Whether the drop was logged
   once, and whether the delayed check stood down after it.

## What is expected

- **Learning** starts within about the first 6 to 10 weeks, as in V9. Three at a time, the
  weeks running beside the adopting one are raced too.
- **The first or second week answered from the planted program catches it.** It is on
  probation, so its answers are held for their audits.
- **The replay puts the new audit at 65 of 66 on such a program.** Its one miss was a week
  where four racers gave four different wrong figures. If a held audit cannot decide, the
  program's answer is served, wrong by a penny and unmarked. That would count against
  reading 5 and be reported.
- **One catch is a small sample.** This run checks that the parts work together live. It
  does not measure how often audits catch a wrong program; the replay does that.
- **A program making the same slip as a racer is not tested.** That racer's answer would
  match it, under the old rules and the new.

## Price

About 40 to 70 cents. V9 spent 67 cents on 92 weeks, most of it in the first 30: the races,
the program's probes and probation. The drop adds a rewrite and a second probation. Stop at
$1.00. Credit before: about $14.40.

## Frozen inputs

Private inputs as V3 to V9: `combined_all.csv`
`ee40f5f7fa7b81b6879bcd35ddfe0f2418cf39c86d86dc2107d299cefc2214be`,
`categories_all.csv` `d01b3d6a8250531af64aec0bafe5f121b6e849937bebbd4967fb4011dfdaae5b`.

| File | SHA-256 |
|---|---|
| `bank_weekly_bench.py` | `189f9115ad95ded8e85f4545ee1a39dada139111978dae0a53d5392b3f8eddf9` |
| `run_task_path_smoke_v1.py` | `edc3f64875989c3516de4412eb2903a33c711e6fc8635a91310ecd6dde313153` |
| `score_bank_weekly_audits.py` | `ac3243b7a8e4e7cdfbc3251e4e7589f787eb3ecb44f1383c11475ba770831d95` |
| `score_bank_weekly_race.py` | `ef5303431fee363f8568eec6d41a9aa5ebbbdde16743f5410c88872307881762` |
| `main.py` | `6b2b967a4e1f4a3abf12388fcc1ec277551e8a47a8c418c25f15d9efc9604a81` |
| `write_once.py` | `4f8f3f291776aa6da0a6127914f91ae3cedbb34bb38f616b997ef2133aa035d2` |
| `fast_path.py` | `e70069d2673ffb533ca8511b58cd0feca189a18593a473c5ea4ff93d8b05401c` |
| `planner.py` | `96e5d3f32b4388b31d85f1c605194f1951f78f7c0d6f368b6b82fc5a50d1c41c` |
| `rule_probes.py` | `389413153c8f9818f175f2ae83b7b9ae53f1de3855aa75ace673f644b4462ee9` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `c5fe04db82d54b20da4db84c559a1c119f8a6cb7652c46bba92ac3e354d98da8` |
| `tests/test_bank_weekly_bench.py` | `d6763798343f3d9a9d4250755c0c5c9003e05d46ff2317931ca6b7e8bd4c740b` |
| `tests/test_audit_across_providers.py` | `75cac537abe1a1b94449c3bd351013ea89f23d1f28384a9b588b640593ef72d2` |
| `tests/test_config_defaults.py` | `ab60afc9554e25cf57475417bfcea879231e9ed025a26ed018dd541866af3563` |

## Results (run 2026-12-26)

Completed: 30 of 30 jobs, 3 at a time, in about 200 s. 141 calls finished; 28 more were
left running when their process exited. Results in `real_tasks/private/bank_weekly_v10.jsonl`
(`56ad2b819ff0434fff0df528e1ded952f1eb8de23a5997b2a6bc7fdb400dc20d`); the task record is in
`real_tasks/private/product_state_after_bank_weekly_v10/`. All 18 frozen hashes matched
before and after the run.

1. **CAUGHT BY AN AUDIT.** The planted program was adopted 74.6 s in. The first week answered
   from it (week 11) caught it, and it was dropped 24.7 s after adoption.
2. **The weeks it answered: WORKED.** Weeks 11 and 12, both held, both served the right answer:

   | Week | Audit | Answers read | Held | Served |
   |---|---|---|---|---|
   | 11 | mismatch | 2, from two providers | 9.0 s | right |
   | 12 | mismatch | 5 (wrong, right, wrong, right, right) | 20.7 s | right |

3. **What the old audit would have done:** the same on week 11. **On week 12 it could not have
   decided**, because the racers differed, so that week would have been served the planted
   program's wrong answer, unmarked. The split rule found three agreeing answers instead.
   Every racer's answer was kept on both weeks.
4. **RECOVERED.** The rewrite was adopted 5.1 s after the drop, on its first try. It served
   weeks 14 to 25 (held, a median 7.0 s) and 26 to 29 (not held), all 16 right. Its 14
   audits all matched. Its rule check compared 200 of 200 made-up weeks with no
   disagreement.
5. **Wrong answers served unmarked: 0.** 29 of 30 right: races 11 of 12, held audits 2 of 2,
   the rewrite 16 of 16. The one wrong answer (week 1, a race before any program) was marked:
   only two racers were right, so no three agreed.
6. **Ran cleanly.** Every process exited normally, the slowest after 82.5 s. The drop was
   logged once. The delayed check on the planted program stood down at the drop, having
   compared nothing.
7. **Cost:** the driver's counter read 42.3 cents, and the credit counter had moved 49.4 cents
   shortly after the run. The settled figure is below.

### What it means

- **The new audit rules work live,** and week 12 shows the split rule changing an answer from
  wrong to right.
- **Week 12 was answered from a program already caught.** It had started before the drop. On
  its own the old audit would still have dropped the program, on week 11; the gain here is
  one week's answer.
- **Limits:** one planted fault, two audits of it. How often audits catch a wrong program
  rests on the replay (65 of 66). A program making the same slip as a racer is still not
  tested.

**Settled cost: about 55 cents.** The counter read $605.603 before and $606.153 thirty
minutes after the run. The counter is shared with the owner's other projects. Credit left:
about $13.85.
