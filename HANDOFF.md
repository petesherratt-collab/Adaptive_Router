# Handoff: Adaptive Router fast-path work (updated 2026-12-14)

Read this first. Then:
- **`FINDINGS_2026-11-25.md`:** the claim and its limits, with one entry per rule-probes
  run.
- **`BUILD_HISTORY.md`:** every freeze, hash and result, newest at the end.
- **`FAST_PATH_RULE_PROBES_V29_PLAN.md` to `V35_PLAN.md`:** the latest rule-probes runs.
- **`TASK_PATH_SMOKE_V1_PLAN.md` to `V20_PLAN.md`:** smoke tests of the product path. V2
  confirms the fix V1 called for; V3 runs it over 40 jobs; V4 confirms a process no
  longer waits for racers it does not need; V5 confirms jobs in parallel processes lose
  nothing; V6 confirms they write a program once; V7 runs both phases, one write then
  probation, with jobs overlapping; V8 plants a wrong program and sees it caught and
  replaced with jobs overlapping; V9 does so later in the stream, where SUVs come along;
  V10 delays the rule check so an audit catches it; V11 repeats V10; V12 confirms a
  waiting rule check stands down after another process's drop; V13 runs V12 on a second
  task, wallpapering; V14 repeats V13 after an audit's drop moved to the merged record;
  V15 runs V14 on a third task, solar panel cleaning; V16 on the fourth, locksmith
  call-outs; V17 runs every car-valeting job as a race to see the third racer, but no
  race split; V18 plants a slip in every other race, and the third racer settles all 15;
  V19 runs all 70 wallpapering jobs with the fault planted, 6 at a time, and two audits
  catch the program at once; V20 runs all 70 car-valeting jobs 6 at a time with nothing
  planted, and probation holds 15 answers instead of 10.
- **`ROADMAP.md`:** updated 2026-12-13, with the work since 2026-11-25 and the choices for
  the next phase, which are the owner's to make.

The previous handoff, of 2026-11-18, is in git history at `8634ff0`.

## Standing rules from the owner

- **Branch:**
  - Work and push only on `ccr-23487558-3yzwx4`, in petesherratt-collab/Adaptive_Router.
  - No pull request unless asked. Never merge.
- **Credentials:**
  - Never ask for API keys in chat.
  - OpenRouter is reached through the proxy, which injects the key. Run with
    `OPENROUTER_API_KEY=sk-or-v1-dummy`.
- **GitHub:** use `gh api` (REST) only; `gh pr` and the like fail.
- **Private data:** raw financial data never goes into git. `real_tasks/private/` is
  git-ignored.
- **Commits:**
  - No model identifiers in commits, PRs or code comments.
  - End commit messages with the attribution lines the session's system reminder gives.
- **During a run:**
  - Never commit a `.partial` run file while the run is going.
  - The stop hook will complain about untracked files. Reply that the `.partial` stays
    uncommitted until the run finishes.
- **Reporting:**
  - The owner reads short, plain-English reports.
  - The usual loop: propose one next step with its cost; on "Next step" or "Go ahead",
    do it end to end (freeze, run, write up, push); then report.

## State at handoff

- **Last commit:** "Read Monzo search exports; match payee names cut short".
  Everything is pushed.
- **Next:** the owner chose real work on their bank data (roadmap choice 1, 2026-12-14):
  a weekly figure for each spending category, across both accounts.
  - Done locally, nothing sent anywhere: five current-account PDFs (13 Jul to 11 Dec 2026,
    191 rows, every balance checks) and one Monzo PDF (1,186 rows, read two ways, no
    disagreements) are read and joined in `real_tasks/private/combined.csv`; all 56 own
    transfers pair.
  - Owner's answers: weeks run Friday to Thursday (wages land on Fridays); rent (£895 a
    month) is spread as 895 × 12 ÷ 52 a week; the owner assigns categories, from
    `real_tasks/private/your_categories.csv` (113 payee lines); refunds were not yet
    understood and have been explained.
  - **Categories in (2026-12-14):** the owner filled 62 of 113 payee lines (added
    "importance" and "consequence if not paid" columns) and left the small repeats to
    Claude. Claude filled 51: blanks by kind (pubs to entertainment, cafes to eating out,
    betting money back to entertainment, Amazon wages to wages), "same as"/"as above" by
    the matching payee, "eny" (a hotel bar) as entertainment. The owner has been shown
    these to check. Kept in `real_tasks/private/categories_resolved.csv` (column
    `set_by`). Money back nets off its category (recommended; not yet confirmed).
  - **Weekly table built:** `weekly_categories.py` gives `real_tasks/private/weekly.csv`,
    27 categories x 21 weeks (Fri 17 Jul to Thu 10 Dec 2026), rent spread at £206.54.
    Spending about £631 a week against money in about £626.
  - **The private files do not survive a new container** (`real_tasks/private/` is
    git-ignored). If they are gone, ask the owner to upload again the five current-account
    PDFs and the Monzo PDF, put them in `real_tasks/private/statements/`, and rebuild from
    `real_tasks/private/`:
    `python ../../statement_pdf.py statements/{Aug,Sep,Oct,Nov,Dec}_2026_Statement.pdf --out main_account.csv`,
    `python ../../monzo_pdf.py statements/Monzo_13Jul-14Dec_2026.pdf --out monzo.csv`,
    `python ../../combine_statements.py --main main_account.csv --monzo monzo.csv --owner <surname> --start 2026-07-13 --end 2026-12-11 --out combined.csv`,
    then (with the owner's category file again) `python ../../weekly_categories.py --combined combined.csv --categories categories_resolved.csv --first-day 2026-07-17 --weeks 21 --spread rent=895 --out weekly.csv`.
    The owner's surname is the word in their own-transfer payee name; never commit it.
  - **Bank weekly V1 run (2026-12-14), `BANK_WEEKLY_V1_PLAN.md`:** 20 of 21 weeks right,
    0 wrong unmarked (the wrong one was marked uncertain). 7 raced (5 split; the third
    racer settled 4), then a program adopted after job 6 served 14 of 14 right. Audits:
    11, 0 mismatches, 7 inconclusive; the rule check compared only 1 of 200 generated
    inputs. Cost about 35 cents, settled. Results private.
  - **V2 planned and frozen (2026-12-14), `BANK_WEEKLY_V2_PLAN.md`:** the rule check now varies
    transaction lists properly. **Run:** 21 of 21 right, 0 wrong unmarked; the rule check compared
    200 of 200 made-up weeks (V1: 1), no disagreements; program adopted after job 2, served
    18 of 18. Cost about 32 cents, settled.
  - **Fixed 2026-12-15 (no run yet):** a rule check comparing under half its made-up cases
    is not passed but not run (`rule_min_compared_share` 0.5; with `hold_unchecked` the
    program stays held), and only audits a racer matched end probation
    (`probation_confirmed`). Audits at quorum matched 10 of 11 (V1) and 12 of 13 (V2); the
    "inconclusive" counts are the stricter all-racer rule. Offline on both runs: V1's check
    would not have passed; each run's probation would have held one answer more.
  - **92 weeks assembled (2026-12-15), all local:** 22 current-account PDFs (every balance
    checks) and Monzo's search export (1 Mar 2025 to 31 Jul 2026, 3,316 rows, read two ways,
    no disagreements; agrees exactly with the full export on 13 to 31 Jul 2026), joined in
    `real_tasks/private/combined_all.csv` (`--owner SHER`; 251 transfers paired, 4 unpaired
    all before the weeks). Weeks Fri 7 Mar 2025 to Thu 10 Dec 2026 (92). 166 new payees got
    suggested categories from the owner's own choices (`new_payees.csv`, sent to the owner to
    check; merged list `categories_all.csv`). The owner corrected 59 and confirmed the other
    107 (2026-12-19); `weekly_all.csv` rebuilt (30 categories). `bank_weekly_bench.py`'s
    period and files are now settable (`BANK_WEEKLY_*`). V2's record is in
    `real_tasks/private/product_state_after_bank_weekly_v2/`. Search-export titles are
    cut short: `weekly_categories.match` matches a short title to the one payee it begins.
  - **Bank weekly V3 (2026-12-19, `BANK_WEEKLY_V3_PLAN.md`):** 92 weeks, 91 of 92
    right, 0 wrong unmarked (the wrong one a marked race). A program adopted after job 9
    served 82 of 82 right. Audits: 30, all matched at quorum. The rule check compared 200
    of 200. 218 calls, about 75 cents. Record in
    `real_tasks/private/product_state_after_bank_weekly_v3/`.
    - A job probe with a half-penny amount rejected a first program that was right on all
      92 real weeks (checked offline); the adopted program rounds the same way. Fixed
      2026-12-20: `job_probe_same_precision` (shipped on) drops probes with numbers finer
      than the example's.
  - **Bank weekly V4 planned (`BANK_WEEKLY_V4_PLAN.md`, frozen 2026-12-20):** V3's first
    30 weeks with `job_agreement_min` 4, so one dissenting racer no longer blocks a learning
    example (open item 1). The driver's new `--job-agreement-min` passes it; the shipped
    default stays unset. **Run 2026-12-20:** 29 of 30 right, adopted after week 7 (V3:
    9), examples all right; but one racer was mostly empty, so the setting barely
    differed from "all agree" and stays unset. **One wrong answer served unmarked**
    (week 2): two models from one provider gave the same wrong figure, and the third
    racer settled the split for them. Of 25 recorded third-racer settlements, 22 by
    different providers were all right; 3 by one provider's models: 2 right, 1 wrong.
    **Fixed 2026-12-20:** `race_agree_across_providers` (shipped on) lets two answers
    settle a value only across providers; a same-provider pair waits for another
    provider's answer, else the answer is marked. Replayed on 117 recorded races, it turns
    week 2 into the right answer marked, and marks 2 right answers (worst case: recorded
    answers stop at the third). About 41 cents. Record in
    `real_tasks/private/product_state_after_bank_weekly_v4/`.
  - **Bank weekly V5 planned (`BANK_WEEKLY_V5_PLAN.md`, frozen 2026-12-20):** the first 30
    weeks with `--race-only`, so all 30 go through the gate, to see the provider rule live
    and compare it with the old rule replayed on the same answers. **Run 2026-12-20:** 0
    wrong unmarked; 23 right unmarked, 7 marked (4 wrong); 17 of 30 split. The rule acted
    twice, both confirmed by another provider. Once it waited 14 s, for a first pair from
    one provider. The old rule replayed serves the same 30 answers. One racer came back
    empty 20 times in 30. About 54 cents. Record in
    `real_tasks/private/product_state_after_bank_weekly_v5/`.
  - **Why the racer was empty (2026-12-21, `EMPTY_RACER_CHECK_PLAN.md`):** its hidden
    reasoning used the whole `answer_max_tokens` (4096). At 16,000 it answered all 3
    weeks right, with 3,292 to 8,361 reasoning tokens (10 to 41 s). The smoke driver's
    call log now keeps each failure's reason and token counts. Empty replies appear to be
    billed for their reasoning. About 2.3 cents. **Fixed 2026-12-21:** `answer_max_tokens`
    16000 (shipped; V33 had 4096).
  - **Bank weekly V6 planned (`BANK_WEEKLY_V6_PLAN.md`, frozen 2026-12-23):** V5 again
    with the larger cap, race only on the first 30 weeks. About 55 to 70 cents, stop at
    $1.00. **Run 2026-12-23:** no empty replies (0 of 150). 23 right and 1 right
    marked; 5 wrong marked; **1 wrong unmarked** (week 23). In week 23 two providers
    gave the same wrong figure, one of them in a call the old cap would have cut off.
    12 of 30 split. The provider rule caught a wrong pair once (week 21). Most wrong
    answers miss entertainment, about 41 rows a week. Settled 56.4 cents. Record in
    `real_tasks/private/product_state_after_bank_weekly_v6/`.
  - **Answered by V7:** the larger cap's effect on errors is small either way (V6: let one
    through; V7: saved one). The driver now keeps every racer's answer.
  - **Bank weekly V7 planned (`BANK_WEEKLY_V7_PLAN.md`, frozen 2026-12-23):** the driver
    now keeps every racer's answer (`race_answers`, private), and
    `score_bank_weekly_race.py` replays the old cap and a stricter split rule on them.
    V6 again, about 56 cents, stop at $1.00. **Run 2026-12-23:** 27 right, 3 wrong
    marked, 0 wrong unmarked. Replayed on the same answers, the old cap gives one more
    wrong. `split_needs_three` (after a split, three agreeing answers from two providers)
    gives 29 right, 1 wrong marked, a median 3.4 s more on split weeks (at most 10.3).
    Racers alone: 17, 22, 25, 28, 28 of 30; the two fastest are among the least
    accurate. Settled 52.6 cents. Record in
    `real_tasks/private/product_state_after_bank_weekly_v7/`.
  - **Shipped 2026-12-24:** `race_split_needs_three` (on). On V7's kept answers the
    product's gate now gives 29 right and 1 wrong marked. With only three racers a split
    is always marked.
  - **Bank weekly V8 planned (`BANK_WEEKLY_V8_PLAN.md`, frozen 2026-12-24):** the race
    alone on weeks 30 to 59, which no rule has seen; they are smaller weeks. About 45 to
    55 cents, stop at $1.00. **Run 2026-12-24: 30 of 30 right, none marked.** The
    previous rule on the same answers would have served 1 wrong unmarked (week 59) and
    2 wrong marked. Split weeks waited a median 4.6 s more (at most 7.0). Across V7 and
    V8 the rule fixed 6 weeks and spoiled none of 60. The first racer was right on 29
    of 60 weeks and causes most splits; its effect can be replayed offline at no cost.
    Settled 42.5 cents. Record in `real_tasks/private/product_state_after_bank_weekly_v8/`.
  - **Bank weekly V9 planned (`BANK_WEEKLY_V9_PLAN.md`, frozen 2026-12-24):** the whole
    product on all 92 weeks with every current setting, against V3. About 70 cents to
    $1.00, stop at $1.50. Known risk: an audit at quorum ignores the provider rule, so
    two racers agreeing on a wrong figure could drop a right program (1 race in 120 so
    far). **Run 2026-12-24: 92 of 92 right, none marked** (V3: 91 of 92). Examples from
    weeks 3 and 4; the first program written was adopted 137 s in, after 5 raced weeks
    (V3: 10 weeks, two tries). Rule check 200 of 200, no disagreement. 31 audits, all
    matched, no drop: the risk did not occur. 152 calls. Settled about 67 cents. Record in
    `real_tasks/private/product_state_after_bank_weekly_v9/`.
  - **Audits across providers (`AUDIT_ACROSS_PROVIDERS_PLAN.md`, 2026-12-24, no cost):** the
    audit's decision replayed on every kept bank answer (`score_bank_weekly_audits.py`). It
    reproduced V9's 31 live audits exactly. Audits now need two providers, and after a
    dissent three agreeing answers (both shipped). A planted wrong program is caught on 65
    of 66 full weeks, against 35 before; no right program is dropped.
  - **Bank weekly V10 planned (`BANK_WEEKLY_V10_PLAN.md`, frozen 2026-12-26):** a program a
    penny out on rent (`bank_weekly_bench.PLANTED`), planted on weeks 0 to 29, 3 at a time
    with rule checks 60 s late, so the audits meet it first. About 40 to 70 cents, stop at
    $1.00. **Run 2026-12-26: caught by an audit** on the first week it answered, 24.7 s
    after adoption. Both weeks it answered (11, 12) were served the right answer; on week 12
    the old audit could not have decided. The rewrite was adopted 5.1 s after the drop and
    served 16 of 16 right. 29 of 30 right, the one wrong (a race) marked, 0 wrong unmarked.
    Record in `real_tasks/private/product_state_after_bank_weekly_v10/`. Settled about 55 cents.
  - **A pass needs two (`AUDIT_MATCH_TWO_PLAN.md`, 2026-12-26, no cost):** one racer giving the
    program's answer no longer passes an audit (`audit_match_needs_two`, shipped on). Replayed
    on 81 bank weeks, of 75 programs sharing a racer's slip the old audit passed 56; the new
    one passes 1, catches 64 and leaves 10 undecided. No right program is dropped; their
    audits take a median 1.9 s longer.
  - **Bank weekly V11 planned (`BANK_WEEKLY_V11_PLAN.md`, frozen 2026-12-26):** both changes
    live on weeks 0 to 29, nothing planted. **Run 2026-12-26:** 29 of 30 right. The first
    program was adopted after 8 raced weeks and served 22 of 22; 13 audits all matched; held
    a median 9.8 s. No audit was undecided. **One wrong answer served unmarked** (week 5, a
    race): the first two racers, from two providers, missed the same row; the other three
    were right. Record in `real_tasks/private/product_state_after_bank_weekly_v11/`. Settled
    about 42 cents.
- **Tests:** `python -m pytest -q` gives 1,062 passed and 415 subtests, in about 95 to 155 s.
  - A fresh container needs `pip install -r requirements.txt` first (`psutil` is
    missing otherwise, and 7 test modules fail to import).
- **Credit:** about $12.90 left (2026-12-26, after V12), after the owner topped it up on 2026-12-11. This is shared with the owner's other projects.
  - Check it with `curl -s https://openrouter.ai/api/v1/credits -H "Authorization: Bearer sk-or-v1-dummy"`.
  - Left = `total_credits` − `total_usage`. That was 620 − 601.38 at handoff.
  - The counter lags after a run: by up to 30 cents, for up to half an hour (V35). Read it
    again before writing a run's cost up.
- **Shipped defaults:** `config_fast_path.json` holds exactly the 19 settings measured as
  arm P in V33, listed below, plus `exit_grace_seconds` (5), which only `main.py` reads,
  `write_claim_seconds` (120), read only when task records are kept on disk, and
  `race_third_on_disagree` (true, 2026-12-13), a third racer settling a split race,
  `probation_confirmed` (true, 2026-12-15), only a matched audit ending probation,
  `rule_min_compared_share` (0.5, 2026-12-15), the floor under which a rule check is not run,
  `job_probe_same_precision` (true, 2026-12-20), edge-case probes no finer than the
  example, `race_agree_across_providers` (true, 2026-12-20), race agreement counted
  only between providers, `race_split_needs_three` (true, 2026-12-24), a split race
  settled only by three agreeing answers from two providers, and, for audits, likewise
  `audit_agree_across_providers` and `audit_split_needs_three` (true, 2026-12-24), and
  `audit_match_needs_two` (true, 2026-12-26), a pass needing two providers' answers.
  `flag_undecided_audits` (true, 2026-12-26) marks a held answer whose audit could not decide,
  and `race_needs_three` (true, 2026-12-26) settles every race only on three agreeing answers.
  - The exceptions are `plan_shadow`, which stays `true`, and `answer_max_tokens`, 16000
    since 2026-12-21 (V33: 4096).
  - `tests/test_config_defaults.py` guards this.
  - `main.py --task-json` (the product path) reads these defaults.
- **The product path works, and probation ends on it** (task-path smoke tests V1 and
  V2).
  - `main.py --task-json` runs each job in a new process.
  - V1 found the served count was never saved, so every program answer was held.
  - `WriteOnceRouter.close()` now saves every task record, and a quorum audit's count
    saves it when it lands. V2 confirmed it: 10 answers held, then unheld.
  - V3, over 40 jobs: 40 of 40 right; 28 unheld program answers at a median 791 ms.
  - **V4: a process exits within 5 s of its answer** (`exit_grace_seconds`). Model calls
    nothing needs, such as a reading's spare racers, are left behind after that.
    - A quorum audit still waiting for racers is counted over those that answered, its log
      entry noting `left_behind`.
    - With a racer planted 30 s late, jobs 2 to 14 exited 5.0 s after their answer, and
      nothing else was lost.
    - A raced job still waits for every racer: learning and the probe races before
      adoption use them all.
  - **V5: jobs in parallel processes lose nothing.** A save locks the record
    (`<template>.lock` beside it), re-reads it and merges in only this process's changes
    (`write_once.merge_record`).
    - A drop or an adoption is never undone. Counts from both sides add up, and new list
      items from both sides are kept.
    - 15 jobs 3 at a time kept every count. Overlapping jobs adopted the same program 3
      times, which wastes a few cents.
  - **V6: jobs in parallel processes write a program once.** A process claims the
    writing in the task record (`write_claim`) under the save lock before it writes. A
    process that finds a live claim does not write, and is listed in
    `write_claim_skips`.
    - The claim is cleared when the write ends (only by its holder). It expires after
      `write_claim_seconds` (120) in case its process dies, and may then be taken over.
    - An adoption is decided on the record as merged with the disk, so if two programs
      are adopted anyway, the first is kept and the other is `NOT_NEEDED`.
    - 15 jobs 3 at a time: one program written; jobs 2 to 12 stood back; 148 calls
      against V5's 349. All 15 jobs raced, since all started before the adoption.
  - **V7: both phases with jobs overlapping.** 30 jobs 3 at a time: one program written
    while 11 jobs raced, then 19 answered from it, 12 held on probation and 7 unheld.
    30 of 30 right, nothing lost. Overlap held 2 more answers than one at a time would.
  - **V8: a wrong program caught and replaced with jobs overlapping.** The driver's
    `--plant-fault` swapped the first adopted program for the bench's planted one, which
    no audit could see on these jobs. Its rule check dropped it 25 s after adoption; the
    check's second program was adopted 1.8 s later; the rewrite took the claim and was
    `NOT_NEEDED`. The drop held for every process, nothing was lost, 30 of 30 right.
  - **V9: V8 from stream job 25, so SUVs come along.** The driver's `--first-job` starts
    later in the stream. The first program took 30 s to write and probe, so the first 16
    jobs raced, five SUVs among them, and no SUV reached the planted program. The rule
    check dropped it 11 s after adoption, after 5 held, right answers; the second program
    was adopted 1.9 s later; the rewrite was `NOT_NEEDED`. Nothing lost. 29 of 30 right:
    one race answer on an SUV job was 0.80 too high, flagged uncertain but served.
  - **V10: an audit catches the wrong program with jobs overlapping.** V9 with every rule
    check 60 s late (`--check-delay 60`, the product's test-only `plant_check_delay`).
    The first SUV to reach the planted program was held, its audit's right answer served,
    and the program dropped 14.5 s after adoption. The rewrite, written in that process,
    was adopted 5.5 s later. The waiting check, in another process, never saw the drop
    and logged it again; the end state was right. One job answered from the program 0.7 s
    after its drop, having loaded it just before. Nothing lost. 29 of 30 right: one race
    answer had the label in capitals, flagged uncertain but served.
  - **V11: V10 again,** after `main.py` began marking uncertain answers. The audit catch
    repeated, on another SUV (the program was adopted 1.7 s earlier), and the waiting
    check again logged the drop twice. Nothing lost, 30 of 30 right. No answer was
    flagged, so the mark was not seen live; offline tests cover it.
  - **V12: V11 again, after a rule check began noticing drops made elsewhere.** The audit
    catch held a third time. The writing process's waiting check stood down 0.09 s after
    the drop and that process exited; the drop was logged once. Nothing lost, 30 of 30
    right.
  - **V13: V12 on a second task, wallpapering.** The same behaviour: audit catch, waiting
    check stood down, one rewrite, nothing lost, 30 of 30 right. But two overlapping jobs
    both answered from the planted program, and each process's audit logged its own
    drop (open item 2). Reading 9 is DID NOT STAND DOWN by its frozen wording for that
    reason alone.
  - **V14: V13 again, after an audit's drop moved to the merged record.** Only one job's
    audit caught the planted program this time (it was adopted 5 s earlier and dropped
    before a second fault job reached it), so the new reading was NOT TESTED. STOOD DOWN;
    caught by an audit (five runs of five); nothing lost; 30 of 30 right.
  - **V15: V14 on a third task, solar panel cleaning.** The same behaviour: the planted
    program served six right answers, held and audited, and was caught on the first job
    it got wrong; STOOD DOWN; a checked rewrite adopted 4.5 s after the drop, though no
    job was left to use it; nothing lost; 30 of 30 right.
  - **V16: V15 on the fourth task, locksmith call-outs.** The same behaviour: caught by
    an audit 3.9 s after adoption (seven runs of seven, all four tasks); STOOD DOWN; the
    rewrite served the last 11 jobs right; nothing lost. 29 of 30 right: one race answer
    had a pound sign in the total, flagged uncertain and printed `| uncertain`, the first
    time the mark was seen live (open item 11).
  - **V17: every car-valeting job as a race** (`--race-only`), to see the third racer
    live. No race split by itself in 70, so it was not called on; 70 of 70 right.
  - **V18: a slip planted in every other race** (`--plant-slip`: the first answer's label
    in capitals). The third racer settled all 15 on the right answer, unmarked, a median
    0.4 s later; the slip stayed out of learning; 30 of 30 right.
  - **V19: all 70 wallpapering jobs, 6 at a time, the fault planted.** Two audits caught
    the planted program 0.5 s apart; the drop was logged once, the second process asked
    to write nothing, and both jobs were served the audit's right answer (open item 2).
    STOOD DOWN; nothing lost; 70 of 70 right.
  - **V20: all 70 car-valeting jobs, 6 at a time, nothing planted.** Probation held 15
    answers instead of 10, one more for each other process running at once, about
    0.48 s each (open item 5). Nothing lost; 70 of 70 right.
- **The check hold stays on** (`hold_until_checked`), the owner's decision of
  2026-12-11 after V34 and V35.

## What the fast path is (one paragraph)

A repeated task is first answered by racing several models. Once their agreed answers
are enough, one model writes a program for the whole task. The program is adopted only
if it reproduces those agreed answers when run, so no model judges it. After that, the
program answers, and audits sample its answers against a fresh race.

The rule-probes line (V1 to V33) added a **rule check**. A second program, written
independently, is compared with the adopted one on 200 generated inputs. If they
disagree, the program is dropped.

Around the rule check the line added:
- **holds:** answers wait for their audit;
- **recovery** after a drop: a second program, a rewrite, and one repair;
- **retries** for checks hit by provider errors.

Most runs plant wrong programs from the bench, to see whether the safety net catches
them.

## The rule-probes line in brief

| Runs | What was tested | Outcome |
|---|---|---|
| V1 to V8 | the rule check on the model's own programs | Speed mixed (V6 to V8 SUPPORTED). The checks were rarely tested, because programs were right. |
| V9 to V13 | planted wrong programs; a second program adopted on a drop; audits decided at quorum | The checks and recovery WORKED from V12. |
| V14 to V16 | `probation_hold` (a program's first 10 answers wait for their audit); second programs not held | All WORKED. P at 0.82 and 0.98 of R's time. |
| V17, V18 | a fault that first bites after probation | It got through in V17. Fixed by `rule_drop_first` and `rule_inputs_in_range` (V18). |
| V19 to V23 | a second program that shares the fault; rewrites after a drop (`rewrite_at_drop`, `second_programs_uncounted`) | Recovery went from 13 to 18 jobs down to 4 to 5. |
| V24 to V28 | `not_needed_uncounted`; one repair of a failed rewrite (`rewrite_repairs`); slips; a planted wrong repair | All WORKED. In V28, a check lost to provider errors let one wrong answer through. |
| V29 | the second-program write retried with a wait (`rule_second_backoff_seconds`) | WORKED. P/R 0.99. |
| V30 | `hold_until_checked`: answers wait while the check is pending | WORKED. P/R 1.08. |
| V31 | `rule_check_retries`: a check that could not run runs again | WORKED. Scorer v4 mis-scored it, so scorer v5 was built. |
| V32 | `hold_unchecked`: a program stays held if its check never runs | WORKED on 4 of 4 shapes. P/R 1.14. |
| V33 | a control run: nothing planted; P (all holds) against U (no holds) against R | Holds cost a median 1.7% (0.98 to 1.08, UNDECIDED against the frozen 5% line). P/R 0.78, SUPPORTED. The checks were NOT TESTED. |
| V34 | V33 with every rule check 60 s late (`--plant-check-delay 60`), as behind a slow provider | Checks outlasted probation on every shape. P held 89 answers (V33: 40), about 350 ms each. Holds cost about 18% on program answers by means (1.0995 to 1.267, UNDECIDED against 10%). P/R 0.88, SUPPORTED. Checks NOT TESTED. |
| V35 | V34 with `hold_until_checked` off in P (probation kept) | Probation alone cost about 6% on program answers (1.029 to 1.077, SMALL against 1.0925, half of V34's cost), so about 70% of V34's cost was the check hold. 47 answers served before their check had run. P/R 0.79, SUPPORTED. Checks NOT TESTED. |

The rise in P/R from V30 to V32 came from the planted outages, which kept checks pending
for a long time. It did not come from the holds as such (V33). On that result the
settings became the default.

## The 19 default settings (V33's arm P)

**The rule check:**
- `rule_probes` 200;
- `rule_probes_after` true: the check runs after adoption, in the background;
- `rule_drop_first` true: drop on the first disagreeing case;
- `rule_inputs_in_range` true: generated inputs stay within stated ranges;
- `rule_second_backoff_seconds` 5: wait between second-program write tries (there are
  `rule_second_attempts` 3);
- `rule_check_retries` 1, with `rule_check_retry_seconds` 5.

**Holds:**
- `probation_hold` true: the first `probation_jobs` (10) answers wait for their audit;
- `hold_second_programs` false;
- `hold_until_checked` true;
- `hold_unchecked` true.

**Audits:**
- `audit_decide_at_quorum` true;
- `audit_reading_check` true: an audit mismatch explained by a misreading is excused.

**Recovery:**
- `adopt_second_on_drop` true;
- `second_programs_uncounted` true;
- `rewrite_probes` 0;
- `rewrite_at_drop` true;
- `not_needed_uncounted` true;
- `rewrite_repairs` 1.

## Key files

**The router:**
- `write_once.py`: adoption, audits, holds, rule checks, drops, second programs,
  rewrites and repairs.
- `rule_probes.py`: input generation and comparison.
- `fast_path.py`, `sandbox.py` and `remote.py`.
- `planner.py` is superseded.

**Runner: `run_fast_path_planned_v1.py`.** The arms:
- **R:** races every job.
- **P:** write-once with probes; summary key `write_once_probed`.
- **U:** P with every hold off; flag `--unheld`, summary key `write_once_unheld`.
- Older arms: W, Q, B, F, M, S, L, C, D and E.

Plant flags: `--plant`, `--plant-second`, `--plant-third`, `--plant-rewrite`,
`--plant-repair`, `--plant-second-outage SECONDS`, `--plant-check-delay SECONDS` (every
rule check starts that many seconds late; V34). `--set NAME=VALUE` overrides a setting,
and the header records it.

**Bench: `fast_path_planned_bench_v30.py`.**
- Four shapes: `car_valeting`, `wallpapering`, `solar_panel_cleaning` and
  `locksmith_callout`.
- The planted programs `PLANTED`, `PLANTED_SECOND`, `PLANTED_THIRD`, `PLANTED_REWRITE`
  and `PLANTED_REPAIR`.
- `SPLIT[shape](inputs, label)` marks the jobs where a planted fault bites.

**Analysis: `analyze_write_once_v1.py run.jsonl --primary P --output X_analysis.json`.**
- It gives `p_vs_r`, `u_vs_r`, `p_vs_u` and so on.
- Each comparison is the ratio of median answer times, with a 95% interval from a
  bootstrap that resamples the shapes, plus the correctness difference with its interval.
- **The decision is SUPPORTED if** the time interval's upper bound is below 1.0 and the
  correctness interval's lower bound is above −0.02.

**Holds' cost: `analyze_check_delay_v1.py run.jsonl --output X_delay_analysis.json [--line L]`.**
- P against U by MEAN answer times over the jobs both answered from a program, by the
  same shape-cluster bootstrap. P's held answers, on probation and for the check.
- `--line` sets the line P/U is read against (default 1.10). It also counts P's answers
  served unheld while a check was pending (V35).
- Medians hide held answers less than expected (V34), but means are the measure for
  the holds.

**Scorer: `score_rule_probe_drops_v5.py run.jsonl fast_path_planned_bench_v30`.**
- It writes JSON per shape to stdout, and the overall reading to stderr.
- The four conditions, per the V18 plan:
  1. Every `RULE_PROBE` drop is justified by a case.
  2. Every `AUDIT_MISMATCH` drop is justified.
  3. Every program wrong on gold is dropped with fewer than 3 wrong answers served.
  4. No audit was excused for a program wrong on that job.
- Each is true, false, or null where it has no case.
- Its summary line says "checks WORKED" whenever no condition fails, even if none had a
  case. Plans read a condition with no case as NOT TESTED.

**Product-path driver: `run_task_path_smoke_v1.py`.**
- It answers one bench shape's jobs in order, each by running `main.py --task-json` in a
  fresh process, unchanged.
- The child process only wraps `remote.generate` (to log each call as it starts and ends),
  `WriteOnceRouter.handle` (to keep `held_ms`), `WriteOnceRouter.close` (to keep how
  many calls it left behind) and `WriteOnceRouter._claim_write` (to keep each claim on
  writing and whether it was given, V6). It also wraps `FastPathRouter._ask`, to keep
  every racer's answer in the row's `race_answers`, read by the gate or not (2026-12-23).
  These carry the job's figures: keep them private.
- `score_bank_weekly_race.py` scores a race-only run from `race_answers`. It replays the
  shipped gate, the old 4,096 cap and a split needing three agreeing answers.
- Test only: `--plant-slow-model MODEL --plant-slow-seconds S` makes every call to that
  model return S s late (V4).
- `--parallel N` runs up to N jobs' processes at once, started in order (V5).
- Test only: `--plant-fault` swaps the first adopted program for the bench's `PLANTED` one
  for the shape, through `plant_faults` added to what the child's `main` loads (V8). Each
  row's `ran_sha` names the program its job ran.
- It refuses to start if product state exists (`fast_path_programs/`, `fast_path_store/`,
  `fast_path_runs.jsonl` in the repo root, all git-ignored). Move them out after a run.
- Example task document: `examples/fast_path_task_car_valeting.json`.

**Tests:** `tests/test_write_once.py`, `tests/test_rule_probes.py`,
`tests/test_config_defaults.py`, `tests/test_task_path_smoke_v1.py`,
`tests/test_leave_calls.py`, `tests/test_parallel_records.py`,
`tests/test_write_claims.py` and `tests/test_smoke_plant.py`.

## How a run is done (the frozen discipline)

1. **Code and tests first.** The full suite must pass.
2. **Write `FAST_PATH_RULE_PROBES_VNN_PLAN.md`,** with these sections:
   - the question;
   - the code change;
   - the bench and the exact command;
   - the readings fixed in advance (primaries worded WORKED, FAILED or NOT TESTED);
   - the expectation;
   - cost and stop rules.
3. **Freeze.** Hash the 21 files (snippet below) into a BUILD_HISTORY entry headed
   `## YYYY-MM-DD — Rule probes VNN frozen: ...`, followed by the hash table. Commit
   "Freeze rule probes VNN: ..." and push, **before any provider call**.
4. **Run in the background** with the dummy key.
   - The output file must not exist.
   - The runner writes `X.jsonl.partial` and renames it when finished. The footer
     records provider errors (429s are normal: 30 to 80 a run).
   - The stop rule is the runner's provider-failure monitor.
5. **After the run:**
   - check the hashes against the freeze table;
   - score with v5;
   - analyse;
   - write a readout of the runs' details: programs, checks, drops, routes and held
     answers. The readout scripts lived in the scratchpad and may be gone; they are
     quick to rewrite.
   - Job rows do not log probation waits. Only check holds are logged, in the shape
     summary's `check_holds`. Probation-held answers are each non-second program's first
     10 program answers.
6. **Cost** is the difference in the credit counter.
7. **Write up:**
   - append `## Result (date): ...` to the plan;
   - add a BUILD_HISTORY result entry, with the sha256 of the run's jsonl and analysis
     json;
   - add a FINDINGS entry, inserted just before the line that starts
     `- **Can programs be adopted sooner`.
   - Commit "Record rule probes VNN: ..." and push.

Hash snippet, as used for V33:

```bash
for f in fast_path_planned_bench_v30.py fast_path_planned_bench_v29.py fast_path_planned_bench_v28.py \
  fast_path_planned_bench_v27.py fast_path_planned_bench_v26.py fast_path_planned_bench_v25.py \
  fast_path_planned_bench_v24.py fast_path_planned_bench_v23.py fast_path_planned_bench_v23_prose.json \
  fast_path_planned_bench_v3.py write_once.py rule_probes.py planner.py fast_path.py sandbox.py remote.py \
  run_fast_path_planned_v1.py analyze_write_once_v1.py config_fast_path.json score_rule_probe_drops_v5.py \
  FAST_PATH_RULE_PROBES_VNN_PLAN.md; do echo "| \`$f\` | \`$(sha256sum $f | cut -d' ' -f1)\` |"; done
```

V33's command (V34 added `--plant-check-delay 60`; V35 also `--set hold_until_checked=false`):

```bash
OPENROUTER_API_KEY=sk-or-v1-dummy python run_fast_path_planned_v1.py --bench fast_path_planned_bench_v30.py \
  --output fast_path_rule_probes_v33.jsonl --label rule_probes_v33 --set plan_shadow=false \
  --probes 6 --arms R,P,U --unheld --jobs 70 --arrival immediate
```

It is shown shortened. The `--set` flags for the 19 safety settings are no longer needed
now that they are the defaults. The command as run is in the V33 plan.

- **Cost:** about $1.71 for three arms × 4 shapes × 70 jobs, and about $1.40 to $1.50
  for two arms.
- **Time:** about 30 minutes.

## Open items and candidate next steps

1. **A raced job's process still waits for every racer** (smoke test V4: job 1 ran 97 s
   for a 1.6 s answer, with a racer 30 s late).
   - Learning from the race needs every valid answer to agree before it keeps an
     example. The probe races before adoption also use every racer.
   - Bounding these waits too would change learning: a late dissenter would no longer
     block an example. That is a decision, not a fix.
   - Only jobs before adoption, and rewrites, are affected. The answer itself is not
     delayed.
2. **A drop reaches another process only when it next loads or saves the record**
   (V10). The end state stays right, but:
   - a job that loaded the program just before the drop still answers from it once
     (V10: held, audited and right, since probation held it);
   - **fixed 2026-12-12, confirmed live in V12:** a rule check waiting in another process
     kept the dropped program in memory, ran anyway and logged a second drop (V10, V11).
     It now reads the record on disk and stands down, and its drop is decided on the
     merged record. In V12 it stood down 0.09 s after the drop. A check stopping mid-way
     (already comparing) is tested offline only.
   - **fixed 2026-12-12, confirmed live in V19:** an audit's drop was decided on its own
     process's record, so two processes holding answers on one wrong program at once
     each logged a drop (V13: the planted program in `demotions` twice, 0.9 s apart; the
     second process asked to write the rewrite and the claim refused it). It is now
     decided on the merged record, as the rule check's is; the second audit returns
     "found", serves its held answer from the audit and starts no rewrite. V19 ran 6
     jobs at a time to get two on the wrong program at once: two audits caught it 0.5 s
     apart, the drop was logged once, the second process asked to write nothing, and
     both jobs were served the audit's right answer.
   - Two writes take no claim: a `write_early` candidate (off by default), and a second
     program tried at a drop (by the process that dropped the program). If either is
     adopted beside another, the first adopted is still kept.
3. **Replicate V33 to V35.** Each was one run. About $1.40 to $1.70 each.
4. **The cost of holding a right program indefinitely** under `hold_unchecked`. Never
   measured: every program held unchecked so far was wrong. V34 and V35 suggest about
   300 to 350 ms an answer.
5. **Probation under overlap:** a process judges probation by the count it loads, so near
   the 10th answer a few more are held than one at a time would hold. V7, 3 at a time:
   12 held instead of 10. **Measured in V20 (2026-12-13), 6 at a time: 15 held.** The
   extra holds are one for each other process running at once, the most the mechanism
   allows, each costing about 0.48 s. Safe and bounded; a fix would need each answer's
   count read and saved on disk as it is served, and is not needed at these sizes.
6. **The product path on other shapes.** The driver takes `--bench`, `--shape`,
   `--plant-fault` (V8), `--first-job` (V9), `--check-delay` (V10) and `--race-only`
   (2026-12-13: no program written, every job races). V13 and V14 ran `wallpapering`, V15
   `solar_panel_cleaning` and V16 `locksmith_callout`: all four of the V30 bench's
   shapes have now run on this path. V17 ran all 70 `car_valeting` jobs with
   `--race-only`; V18 30 with `--race-only --plant-slip` (a slip in every other race);
   V19 all 70 `wallpapering` jobs with `--plant-fault --check-delay 60 --parallel 6`;
   V20 all 70 `car_valeting` jobs with `--parallel 6` and nothing planted.
7. **Older items** from the 2026-11-18 handoff and `ROADMAP.md`: reading-heavy jobs
   (stage 5), real tasks (stage 6). Not reviewed in this stretch.
8. **Run times:** a rule-probes run of 70 jobs a shape takes about 4 minutes, not the 30
   the V34 and V35 plans said.
9. **The `--job-json` path closes the same way** (`Orchestrator`, then
   `FastPathRouter.close()`). It still waits for every racer; V4 changed only
   `--task-json`.
10. **A middle way for the check hold,** which stays on by the owner's decision: hold for
    a pending check only up to a limit of answers or seconds. It needs code, and a run
    with a planted fault to show both sides. About $1.60 to $1.80 a run.
11. **The race served an answer its racers disagreed on:** 4 of 205 races in V1 to V16
    had their first two answers differ, and 3 of those 4 served answers were wrong (V9:
    a wrong total, and one right answer, in 18 races; V10: a label in capitals in 17;
    V16: a total with a pound sign in 17, marked `| uncertain`, the mark's first live
    sighting). **Decided 2026-12-13, by the
    owner: wait for a third racer** (`race_third_on_disagree`, on). If the third agrees
    with either of the first two, that answer is served unmarked; if all three differ,
    the first is served, marked, as before. Tested offline and live (V18). A race
    settled this way carries `disagreed` in its result and run rows.
    - **V17 (2026-12-13) ran all 70 car-valeting jobs as races to see it live: no race
      split,** not even stream jobs 37 and 40, which split in V9 and V10. Splits are now
      4 in 275 races in V1 to V17, about 1.5%: a run left to chance needs about 70 races
      to expect one.
    - **V18 (2026-12-13) planted a slip in every other race** (the first answer's label
      in capitals): **the third racer settled all 15 on the right answer, unmarked.** A
      split race was served a median 0.4 s later (5 to 801 ms). The spoiled answers stayed
      out of learning. Its limit stands: two racers making the same slip would outvote
      the third. Not seen in V17's or V18's answers.
14. **Done 2026-12-26 (`race_needs_three`, `BANK_WEEKLY_V12_PLAN.md`); run live as V12 on
    weeks 60 to 91, races only: 32 of 32 right, none marked.** The gate before it would have
    served the same, a mean 2.3 s sooner. Racers alone: 15, 22, 29, 32, 32.
    Settled about 52 cents. The original note: **A race settles
    on the first two answers if two providers agree, right or wrong** (V11 week
    5). Always asking for three agreeing would have caught it, on 92 kept weeks at most 12.4 s
    slower. It needs a frozen replay, code and tests.
13. **Done 2026-12-26 for held answers (`flag_undecided_audits`): marked uncertain.** An answer
    not held has already gone out when its audit ends. The original note:
    **An undecided audit is served unmarked.** When a held answer's audit reaches neither a
    match nor a mismatch, the program's answer goes out with no mark (10 of 75 shared slips
    and 3 of 81 planted faults in `AUDIT_MATCH_TWO_PLAN.md`; 1 of 81 right programs). It could
    be marked uncertain, as a race that cannot settle is.
12. **Done 2026-12-24 (`AUDIT_ACROSS_PROVIDERS_PLAN.md`):** audits now follow the race's
    provider and split rules (`audit_agree_across_providers`, `audit_split_needs_three`, both
    shipped on). Replayed on 66 fully kept bank weeks, no right program was dropped under any
    rule. A planted wrong program was caught on 65 weeks with both rules, against **35
    before**: the old audit could not decide once a racer dissented. V6 week 21's false drop
    is gone. No provider call. What follows is the original note.
    **An audit at quorum ignores the provider rule** (found while planning bank weekly
    V9). It finds a mismatch, and drops the program, when its first two valid answers agree
    on another figure, even from one provider's two models. In 120 recorded bank races
    that pairing gave a wrong figure once (V6 week 21). V9's 31 audits all matched. A fix:
    a mismatch needs agreement across providers, as in the race (`race_agree_across_providers`),
    else wait for more answers. It needs code and tests; the bank races already kept
    (V7, V8, V9) can replay it at no cost.

## Gotchas

- **Run-file times are rounded to the millisecond.** Tests that compare durations should
  allow about 2 ms (one V31 test was flaky until fixed).
- **Use scorer v5, not v4.** v4 judged a drop by the first check logged, which can be one
  that never ran.
- **Cost estimates have missed both ways:** V22 ran out of credit (HTTP 402), and V33
  came in under its estimate. Price a run from the last comparable run.
- **`grep -c` exits 1 when there are no matches.** Allow for it in watch scripts.
