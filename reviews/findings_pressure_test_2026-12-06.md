# Red-team run — 2026-12-06T23:25:05.092Z

**Mode:** vibe-app  ·  **Max rounds:** 3  ·  **Stop:** finding-severity (floor LOW)
**Config:** `/home/user/petesherratt-collab/pressure-test-loop/agents.argument.json`
**Proposer:** Argument proposer (openrouter · anthropic/claude-opus-4.8)
**Adversaries:** Argument attacker (openrouter · openai/gpt-5.5)

## Task
# Fast-path findings, 2026-11-25

This is the claim that the evidence from 15 to 25 November 2026 supports, and its
limits. Every number below comes from a frozen run. Plans, raw observations and
SHA-256 hashes are in the files named, and in `BUILD_HISTORY.md`.

## The claim

**When the same kind of job repeats, answering it with code that was adopted by
checking it against answers several models agreed on is much faster than asking
models each time, and at least as accurate. This holds on calculation-heavy jobs,
once a job type has repeated enough for a program to be adopted. It does not hold on
jobs that need many separate readings of text: there the program is more accurate,
but slower.**

Three rules held throughout:

- **No model judges.** Code is adopted only if, when run, it reproduces answers that
  the racing models agreed on.
- **The uncertainty flag works.** When the models reading a text disagree, the answer
  is flagged. Unflagged answers were right 94% to 99% of the time; flagged ones much
  less often.
- **Results are frozen in advance.** Every run's readings were fixed, and its files
  hashed, before its first provider call. Results on reused jobs are labelled
  descriptive; only runs on unseen jobs count as prospective.

## Evidence

| Run | Jobs | Kind | Result |
|---|---|---|---|
| Timing V1 | 30 single-step shapes | Prospective | Code served answers at **0.025 of a direct call's time**, +7.6 points more accurate. Supported |
| Timing V2 | 20 harder single-step shapes | Prospective | **0.011 of a direct call's time**, +4.5 points. Supported. One promoted function was wrong on an untested edge (`number_to_words(0)`) |
| Write-once V3 | Multi-step jobs, write the whole job once | Descriptive | 0.52 of the race's time |
| Write-once V4 | Unseen multi-step jobs | Prospective | Not supported: a half-penny rounding rule was implemented wrongly |
| Write-once V5 | Unseen jobs, with edge-case probes | Prospective | **0.50 of the race's time, +2.1 points. Supported.** All 222 program answers were right |
| Write-once V5, back to back | Same jobs, jobs not waiting for learning | Descriptive | **0.65 of the race's time** over 30 jobs per type. Programs went live after 11 to 22 jobs |
| Planned jobs V1 to V3 | Models planning the steps | Mixed | Superseded: lost every later comparison, and did worst on hard jobs (−22 points) |
| Hard jobs V6 | Unseen jobs with about 7 readings each | Prospective | Not supported: 1.11 of the race's time |
| Reading fixes V1 | Batching, narrower races | Descriptive | Cut calls to a seventh but lost 3.8 points and was no faster. The flag separated answers (unflagged 94% right, flagged 18%) |
| Flag fallback V1 | Re-decide flagged answers by majority | Descriptive | Accuracy +4.4 over the race, at 1.42 times its time. The fallback itself added nothing |
| Race alongside V1 | Program and race started together | Descriptive | +4.4 points, at 1.30 times the race's time |
| Agreement race V1 | Race until two models agree, no program | Descriptive | +1.25 points (not significant), 1.24 times the race's time. This showed the program, not agreement, is the source of the accuracy gain on reading-heavy jobs |
| **Long stream V1** | The same 4 calculation-heavy shapes, 50 jobs each, back to back | Descriptive | Time **0.66 of the race's** (0.62 to 0.72); correctness +1.0 (−2.0 to +4.0), exactly on the bound, so not supported under the frozen rule. Program answers 129/129 right; jobs 21 to 50 at 0.61 of the race's time |
| **Fast adoption V1** | The same 200 jobs: R, P and P with more learning workers (L) | Descriptive | The fix did not bring adoption sooner (earlier on 1 of 4 shapes). **L against R: 0.68, +1.0 (0.0 to +2.0), supported.** P against R in the same run: 0.64, +2.5 (+2.0 to +3.5) |
| **Phase C V1** | 8 unseen shapes, both kinds, back to back, 20 jobs each | **Prospective** | **Not supported** overall: 1.18 times the race's time. Programs went live only at jobs 11 to 14 of 20. After adoption: calculation-heavy jobs at **0.64 of the race's time, 31/31 right**; reading-heavy jobs 1.34 times. Program answers 83/83 right. Unflagged answers 99% right |

**Real data:**
- **Monzo transaction categories:** 94.9% right with the hybrid, against 84.6% for
  code alone and 63.6% for models alone (`REAL_BANK_V1_PLAN.md`).
- **change-signals:** labels changes on company web pages daily through this router.
  Its frozen router criterion is read on 2027-01-05.

## Limits

- **Repetition is the price of the speed.** A program is adopted only after the race
  has produced agreed answers to check it against. When jobs arrive one at a time,
  that takes 2 to 4 jobs. Back to back it took 11 to 22, because writing and checking
  a program takes longer than a dozen jobs take to arrive. A job type seen only a
  handful of times never pays off.
- **Reading-heavy jobs are slower.** No variant tried made the program faster than the
  race on jobs with many readings. The variants were batching, narrower races,
  majority readings, a flag fallback, and racing alongside. The trade is accuracy
  (+3 to +7 points on the V6 jobs) for 1.1 to 1.4 times the time.
- **Checking is not proof.** Adoption means the program reproduces the agreed
  examples. One adopted function was wrong on an edge case no example covered
  (Timing V2). Edge-case probes were added after that, and since then no adopted
  program has been seen to be wrong. That is evidence, not a guarantee. Since
  2026-11-25 every new program is also on probation: each of its first 10 answers is
  re-checked against a race in the background, and the program is dropped on the
  first disagreement. A planted bug that the adoption checks missed was caught after
  one wrong answer.
- **The test jobs were built by the experimenter.** The shapes were designed before
  their data, and the prose was written by a model outside the race and checked by
  hand. Real repeated tasks are the stronger test; change-signals is the first that
  runs daily.
- **Five racing models, one provider route (OpenRouter).** Rate limits (274 errors in
  Phase C) and model changes affect timing.

## What did not work

- **Models planning the steps:** worst on every comparison after the first.
- **Batching readings into one call, and racing fewer models:** cheaper, but less
  accurate.
- **Re-deciding flagged answers, by majority or by a second race:** slower, and no more
  accurate.
- **Writing the program on first sight (`write_early`):** not faster in Phase C, and it
  failed to adopt for one shape.
- **Waiting for two models to agree, without a program:** about 1 point more accurate,
  which is not significant, at 1.24 times the time.

## Open

- **Longer back-to-back streams (answered 2026-11-25).** Over 50 jobs per shape the router
  took 0.66 of the race's time. Its accuracy interval touched the −2 point bound, so the
  frozen test was not passed. Every program answer was right.
- **Can programs be adopted sooner when jobs arrive back to back?** More workers did
  not help (fast adoption V1). The delay is the end-to-end time to collect agreed
  examples and write and probe a program, about 20 to 30 s. It varies from run to run
  (11 to 21 jobs on the same jobs).
- **On real data:** how much of change-signals' cosmetic-or-not step becomes code. Read
  on 2027-01-05. On 2026-12-06 two synthesis faults were found and fixed: the writer's
  token limit, and retries on repeated errors. A live attempt on its 49 agreed answers
  reproduced only 29, so this judgement may not be codeable. See `BUILD_HISTORY.md`.


---

## Round 1

### Draft — Argument proposer

_(round 1: the attacker reviews the submitted artifact directly; no rebuttal yet)_

### Critique — Argument attacker  ·  🔧 attack stands (HIGH)

## Finding 1

**Breakpoint** — “Every number below comes from a frozen run. Plans, raw observations and SHA-256 hashes are in the files named…” followed by the evidence table of timing, accuracy, support status, confidence intervals, and “significant/not significant” claims.

**Failure class** — Evidence gap

**Attack transcript** — I tried to verify the load-bearing empirical claims from the artifact itself: what the jobs were, how accuracy was scored, what the denominators were, how timing was measured, what “supported” meant, what statistical rule produced the intervals, and whether the prospective/descriptive labels were assigned before seeing outcomes. The artifact does not provide the underlying observations or enough method detail to reproduce or audit those claims; it points to external files not included in the submitted material. That leaves the core quantitative case resting on reported conclusions rather than inspectable evidence.

**Severity** — High. The central thesis depends on the reported timing and accuracy results. Without the underlying data or enough methodology inside the artifact, the evidence cannot carry the weight placed on it.

---

## Finding 2

**Breakpoint** — Main claim: “When the same kind of job repeats, answering it with code … is much faster than asking models each time, and at least as accurate. This holds on calculation-heavy jobs…” contrasted with the “Limits” section: “The test jobs were built by the experimenter…” and “Real repeated tasks are the stronger test; change-signals is the first that runs daily.”

**Failure class** — Scope overreach

**Attack transcript** — The claim is phrased as a general result about repeated calculation-heavy jobs, but the artifact’s own limitations say the main test jobs were experimenter-built synthetic shapes. The real-world evidence is thin: Monzo categories are reported only as a headline percentage, and change-signals is not yet validated here and may not be codeable, since “a live attempt on its 49 agreed answers reproduced only 29.” The artifact therefore has evidence for a narrower claim: this worked on these constructed repeated tasks and perhaps one real classification task. It does not yet establish the broader repeated-job proposition.

**Severity** — High. The conclusion generalizes beyond the demonstrated domain, and the artifact itself acknowledges that real repeated tasks are the stronger test.

---

## Finding 3

**Breakpoint** — “No model judges. Code is adopted only if, when run, it reproduces answers that the racing models agreed on,” together with the headline claim “at least as accurate.”

**Failure class** — Evidence gap

**Attack transcript** — Reproducing answers that several models agreed on is not the same as being correct. Model agreement is an adoption criterion, not an independent ground truth. The artifact reports some “right” counts later, but it does not explain how correctness was independently established across the synthetic and reading-heavy jobs, who labeled it, whether labels were blind, or whether evaluation examples overlapped conceptually with adoption examples. The argument needs an independent accuracy standard; otherwise “at least as accurate” risks being measured against the same model consensus used to accept the code.

**Severity** — High. Accuracy is co-equal with speed in the thesis. If correctness is not independently established, the “at least as accurate” half of the claim is under-supported.

---

## Finding 4

**Breakpoint** — Reading-heavy part of the claim: “It does not hold on jobs that need many separate readings of text: there the program is more accurate, but slower,” and the evidence rows for Hard jobs V6, Reading fixes V1, Flag fallback V1, Race alongside V1, and Agreement race V1.

**Failure class** — Scope overreach

**Attack transcript** — The artifact’s evidence for reading-heavy jobs is mixed and mostly descriptive. The one clearly prospective reading-heavy row, Hard jobs V6, says only “Not supported: 1.11 of the race’s time” and does not state an accuracy gain in the table. Reading fixes V1 “lost 3.8 points,” directly cutting against the simple claim that the program is more accurate. The positive accuracy rows are descriptive variants. The “Limits” section later says the trade is “accuracy (+3 to +7 points on the V6 jobs) for 1.1 to 1.4 times the time,” but that supporting accuracy detail is not actually shown in the V6 row. The broad statement that reading-heavy programs are more accurate but slower outruns the evidence as presented.

**Severity** — Medium. The claim may be true in the hidden files, but in this artifact the reading-heavy evidence is not clean enough to support the categorical wording.

---

## Finding 5

**Breakpoint** — “Five racing models, one provider route (OpenRouter). Rate limits (274 errors in Phase C) and model changes affect timing.”

**Failure class** — Unaddressed counter-thesis

**Attack transcript** — The speed claim compares program routing against repeated model races, but the artifact admits a major timing confound: a single provider route with rate limits and 274 errors in Phase C. A live multi-model race is much more exposed to provider latency, queueing, retries, and model-route changes than local code execution. That creates a plausible alternative explanation for at least part of the measured speedup: the race baseline may have been degraded by provider infrastructure rather than intrinsically beaten by adopted programs. The artifact acknowledges the issue but does not quantify or control for it.

**Severity** — Medium. This does not refute the entire result, but it weakens the timing comparison, which is one of the thesis’s central claims.

---

## Finding 6

**Breakpoint** — “Agreement race V1 … +1.25 points (not significant), 1.24 times the race’s time. This showed the program, not agreement, is the source of the accuracy gain on reading-heavy jobs.”

**Failure class** — Logical fallacy — false cause / invalid causal inference

**Attack transcript** — A no-program agreement race showing a non-significant +1.25 points does not by itself show that “the program” is the source of the +4.4-point gain elsewhere. That conclusion requires a cleaner causal comparison controlling for task mix, selection effects, flagged cases, adoption filtering, and any other pipeline differences. The artifact moves from “agreement alone did not significantly improve accuracy in this descriptive run” to “therefore the program caused the accuracy gain,” which is stronger than the comparison establishes.

**Severity** — Medium. This is a local causal overclaim, not necessarily fatal to the whole artifact, but the stated inference does not follow.

---

## Finding 7

**Breakpoint** — “Fast Adoption V1 … L against R: 0.68, +1.0 (0.0 to +2.0), supported,” and “Long stream V1 … correctness +1.0 (−2.0 to +4.0), exactly on the bound, so not supported under the frozen rule.”

**Failure class** — Evidence gap

**Attack transcript** — The artifact uses pass/fail support labels, confidence intervals, and “not significant” language, but it never defines the frozen statistical rule. I cannot tell why an interval touching one bound is “not supported,” why +1.0 with interval 0.0 to +2.0 is “supported,” what margin is being tested, or whether multiple runs and variants were adjusted for. Since the argument leans on “supported” versus “not supported,” the decision rule needs to be explicit in the artifact.

**Severity** — Medium. The numerical conclusions may be valid, but the artifact does not give enough statistical rule detail to evaluate the labels it asks the reader to accept.

<<a094a7d2f0>> TOP-SEVERITY: HIGH <<a094a7d2f0>>

---

## Round 2

### Draft — Argument proposer

## Finding 1 — Evidence not reproducible from the artifact alone

**Rebuttal** — This finding treats the artifact as if it were meant to be the complete evidentiary record. It isn't, and it says so explicitly. The document is a findings summary that names its backing files — the plans, raw observations, and SHA-256 hashes in `BUILD_HISTORY.md` and the named `*_PLAN.md` files. The hashing-before-first-call discipline is precisely a mechanism for *auditability*: it lets a reader verify that readings and files were frozen before any provider call, which is the opposite of resting on unverifiable conclusions. The attacker is correct that you cannot fully re-audit from this page alone, but "the underlying data lives in named, hashed files not pasted into the summary" is a different situation from "the evidence is not inspectable." The summary points to inspectable evidence; it does not substitute for it.

**Basis** — The artifact states "Plans, raw observations and SHA-256 hashes are in the files named, and in `BUILD_HISTORY.md`," and describes the freezing protocol: "Every run's readings were fixed, and its files hashed, before its first provider call."

**Concession** — I concede the narrower, true version: as submitted in isolation, this page does not contain enough method detail (scoring procedure, interval computation) to independently reproduce the quantitative claims without the referenced files. A reader who cannot access those files must take the frozen-run discipline partly on trust. That limits what this single page can prove on its own.

## Finding 2 — Generalization beyond synthetic jobs

**Rebuttal** — The main claim is deliberately scoped, and the Limits section is not a retraction — it is the scoping doing its work. The claim already restricts itself to "calculation-heavy jobs, once a job type has repeated enough," and explicitly carves out reading-heavy jobs. The artifact names its own weakest link ("The test jobs were built by the experimenter," "Real repeated tasks are the stronger test") rather than hiding it. That is the hedge, not an admission of overreach.

**Basis** — The claim is bounded by job type and repetition; the Limits section flags experimenter-built shapes and names change-signals as the first daily real task, with its router criterion read on 2027-01-05 — i.e., the real-world test is pending, not claimed as won.

**Concession** — I concede the attacker's substantive point on the *word* "general." The real-world support is genuinely thin: Monzo is a single headline percentage and change-signals is unvalidated, with the artifact itself reporting that a live attempt reproduced only 29 of 49 agreed answers — evidence it "may not be codeable." The demonstrated result is strongest on constructed repeated calculation tasks plus one real classification task. I cannot claim the broad repeated-job proposition is established; the artifact supports a narrower claim and says as much.

## Finding 3 — Agreement is not ground truth

**Rebuttal** — The artifact anticipates exactly this and treats agreement and correctness as separate things. Adoption uses reproduction of agreed answers; *accuracy* is reported as separate "right" counts (129/129, 222/222, 83/83, 31/31) and as point differences against the race. Crucially, the artifact's own Agreement race V1 is designed to isolate this very confound — and the uncertainty flag demonstrates that agreement and correctness diverge: unflagged (agreed) answers were 94–99% right, flagged ones as low as 18%. If agreement were simply being relabelled as correctness, you could not observe agreed answers being wrong. The probation mechanism ("a planted bug … was caught after one wrong answer") also implies an independent correctness signal distinct from adoption agreement.

**Basis** — Separate right-counts in the table; the flag statistics (unflagged 94–99%, flagged 18%); the probation re-check against a background race; the planted-bug catch.

**Concession** — I concede the artifact does not, on this page, state *how* ground-truth labels were established — who labelled, whether labelling was blind, or whether evaluation examples were conceptually independent of adoption examples. That is a real gap: "at least as accurate" is only as strong as the independence of the correctness standard, and that standard's provenance is in the referenced files, not here. The point counts show agreement ≠ correctness, but they do not by themselves prove the correctness standard was independent of the adoption consensus.

## Finding 4 — Reading-heavy claim outruns the clean evidence

**Rebuttal** — The categorical wording ("more accurate, but slower") is supported in direction by multiple rows, not one: Flag fallback V1 (+4.4), Race alongside V1 (+4.4), and the Limits summary (+3 to +7 on V6). The attacker is right that the V6 *table row* shows only timing (1.11×) and omits the accuracy figure, but the Limits section attributes the +3 to +7 range specifically to "the V6 jobs" — so the accuracy claim for V6 is stated, just not duplicated in the row.

**Basis** — Multiple reading-heavy rows showing positive accuracy deltas; the Limits attribution of "+3 to +7 points on the V6 jobs"; the uniform finding that "No variant tried made the program faster than the race on jobs with many readings."

**Concession** — I concede the mix is messy. Reading fixes V1 genuinely *lost* 3.8 points, which cuts against a flat "more accurate" reading, and the strongest positive accuracy rows are descriptive, not prospective. The one clean prospective reading-heavy row (V6) reports only timing in the table. The categorical phrasing is tidier than the evidence; a more honest wording would be "across variants, reading-heavy programs traded speed for accuracy, with one fix-variant that lost accuracy."

## Finding 5 — Single provider route as a timing confound

**Rebuttal** — The direction of this confound largely *protects* the thesis rather than threatening it, and the artifact's structure shows why. The speed claim is a ratio of program-routing time to race time within the *same* run on the *same* route — both the program path and the race path live behind the same OpenRouter route in a given run. Provider latency inflates the race baseline, but the program path that replaces race calls with code also benefits from not making those calls; the comparison is the point. The attacker's "degraded baseline" story would only undermine the claim if local code execution were somehow *also* slowed by the same provider errors — but code served from adoption does not make provider calls, so rate-limit errors cannot slow it. If anything the 274 Phase C errors are a reason the measured speedups are *conservative-adjacent*, not inflated in the program's favour by infrastructure artefacts.

**Basis** — Timing is reported as ratios of the race's time; code-served answers bypass provider calls by construction ("Code served answers"); the artifact names the 274 errors specifically under Phase C and flags the route as affecting timing.

**Concession** — I concede the artifact does not quantify or control the confound, and that cross-run timing comparisons (and the "real-time" relevance of the speedups) depend on provider conditions that could change. The acknowledgement is honest but unquantified.

## Finding 6 — "Program, not agreement, is the source" is a causal overclaim

**Rebuttal** — The inference is narrower than the attacker reads it. Agreement race V1 removes the program but keeps the multi-model racing, and gets only +1.25 (not significant). The programs elsewhere get a real gain. The logically available conclusion is that *agreement-until-consensus alone does not account for the gain* — which is what the sentence is doing: ruling out the most obvious alternative explanation (that you could get the accuracy just by racing to agreement without any adopted code). That is a legitimate control, not a bare post-hoc causal leap.

**Basis** — Agreement race V1 is explicitly a "no program" condition yielding a non-significant delta; the program-bearing runs show larger deltas.

**Concession** — I concede the *wording* "This showed the program … is the source" is stronger than the single descriptive comparison licenses. Ruling out one alternative (agreement-alone) is not the same as establishing the program as *the* source; task mix, flag handling, selection, and adoption filtering are not controlled across these runs. "Consistent with the program, not agreement, being the source" would be defensible; "showed" overstates it.

## Finding 7 — Undefined frozen statistical rule

**Rebuttal** — The artifact does apply the rule consistently and transparently enough to see its shape: a fixed accuracy margin with a confidence interval, where "supported" requires the interval to clear the margin and touching the bound fails. You can read the rule off the examples — Long stream V1 is "exactly on the bound, so not supported," and Fast adoption's L vs R (0.0 to +2.0) is supported while the symmetric-looking Long stream (−2.0 to +4.0) is not, because the latter's interval includes the −2 point failure region. The decision rule is being applied, not invented per-row.

**Basis** — The explicit "exactly on the bound, so not supported under the frozen rule" language; the consistent pairing of intervals with support labels; the statement that results are "frozen in advance."

**Concession** — I concede the rule is never stated. The margin value, the confidence level, the test used, and whether any multiple-comparison adjustment was made across the many runs and variants are all absent from the artifact. Since "supported / not supported" is load-bearing, a reader is asked to accept labels whose generating rule lives only in the referenced files. That is a genuine gap in the submitted page.

### Critique — Argument attacker  ·  🔧 attack stands (HIGH)

I drop the provider-route timing objection as a serious standing finding. The rebuttal lands there: within-run ratios against the same provider route substantially blunt the confound. At most it remains a Low external-validity caveat, not a material failure of the submitted claim.

## Standing Finding 1 — Quantitative evidence is not inspectable in the submitted artifact

- **Breakpoint** — “Every number below comes from a frozen run. Plans, raw observations and SHA-256 hashes are in the files named, and in `BUILD_HISTORY.md`,” followed by the table of timing, accuracy, and support/not-supported outcomes.

- **Failure class** — Evidence gap

- **Attack transcript** — I tried to verify the actual evidentiary chain behind the numbers: what the jobs were, how timing was measured, how accuracy was scored, how intervals were computed, what “supported” means operationally, and whether the hashes actually precommit to the relevant materials. The artifact tells me those things exist elsewhere, but they are not in the submitted material. A hash is not evidence unless I can inspect the hashed content. The rebuttal is right that this is not the same as “no evidence exists,” but for the artifact under review, the core numbers are asserted rather than auditable.

- **Severity** — **Medium**. The rebuttal narrows the defect: the artifact does name backing files and does not pretend to be the full record. But the submitted page still cannot carry the quantitative claims on its own, especially the timing/accuracy/support labels.

## Standing Finding 2 — “At least as accurate” depends on an unstated ground-truth standard

- **Breakpoint** — The central claim: “much faster than asking models each time, and at least as accurate”; also “Unflagged answers were right 94% to 99% of the time,” “All 222 program answers were right,” “Program answers 129/129 right,” and “Program answers 83/83 right.”

- **Failure class** — Evidence gap

- **Attack transcript** — I attacked the word “right.” Adoption is explicitly based on reproducing answers that racing models agreed on. That can be a useful adoption criterion, but it is not itself ground truth. The artifact then reports correctness rates, but does not say who or what established correctness, whether labels were independent of the model consensus, whether hand-checking was blind, or whether evaluation items were separated from adoption examples. The rebuttal correctly points out that agreement and correctness are treated as distinct in the prose, but that only pushes the question back: what independent correctness oracle produced the “right” counts?

- **Severity** — **High**. This is load-bearing. If the correctness standard is not independent and reliable, the “at least as accurate” half of the thesis is not established. The rebuttal concedes the missing provenance, so the finding stands.

## Standing Finding 3 — The statistical support rule is unstated

- **Breakpoint** — Rows labelled “Supported” or “Not supported,” especially: “Long stream V1… correctness +1.0 (−2.0 to +4.0), exactly on the bound, so not supported under the frozen rule” and “Fast adoption V1… +1.0 (0.0 to +2.0), supported.”

- **Failure class** — Evidence gap

- **Attack transcript** — I tried to reconstruct the decision rule from the examples. I can infer there is some frozen margin and interval criterion, but I cannot determine the confidence level, margin, statistical test, treatment of paired observations, or whether multiple comparisons across many runs/variants were adjusted. “Supported” is a conclusion, not merely a descriptive statistic, and the artifact does not state the rule that licenses it. The rebuttal’s “you can read the shape off the examples” is not enough; a reader should not have to reverse-engineer a statistical criterion that determines which findings count.

- **Severity** — **Medium**. This does not necessarily falsify the reported directions of effect, but it weakens the pass/fail claims and the paper’s repeated use of “supported.”

## Standing Finding 4 — The main claim still generalizes beyond the demonstrated domain

- **Breakpoint** — “When the same kind of job repeats… This holds on calculation-heavy jobs, once a job type has repeated enough…” contrasted with “The test jobs were built by the experimenter” and “Real repeated tasks are the stronger test; change-signals is the first that runs daily.”

- **Failure class** — Scope overreach

- **Attack transcript** — I pressed on the gap between “calculation-heavy jobs” as a class and the actual demonstrated base: constructed shapes, frozen runs, and limited real-data evidence. The artifact does include caveats, which helps. But the headline claim still reads as a class-level result about repeated calculation-heavy jobs, not merely about these constructed task families under this router and adoption procedure. The Monzo result is a single headline percentage, and change-signals is explicitly pending/problematic. The rebuttal mostly concedes this: the broad repeated-job proposition is not established.

- **Severity** — **Medium**. The Limits section prevents this from becoming High, because the artifact does acknowledge synthetic-task limits. But the central claim remains broader than the evidence actually shown.

## Standing Finding 5 — The reading-heavy conclusion is cleaner than the evidence

- **Breakpoint** — “It does not hold on jobs that need many separate readings of text: there the program is more accurate, but slower,” contrasted with “Reading fixes V1… lost 3.8 points and was no faster,” “Hard jobs V6… Not supported: 1.11 of the race’s time,” and mostly descriptive positive rows such as “Flag fallback V1” and “Race alongside V1.”

- **Failure class** — Scope overreach

- **Attack transcript** — I tested the categorical sentence “the program is more accurate, but slower” against the rows. The timing part is fairly well supported. The accuracy part is messier: one reading-heavy variant lost accuracy; the clean prospective V6 row reports timing but not the accuracy delta in the table; and the strongest positive accuracy rows are descriptive. The Limits section gives a +3 to +7 range on V6 jobs, but the artifact still compresses a mixed variant-by-variant story into a flat rule.

- **Severity** — **Medium**. The rebuttal lands partly: there is positive evidence in the document. But the categorical phrasing overstates the consistency and prospective strength of that evidence.

## Standing Finding 6 — “The program, not agreement, is the source” is a causal overclaim

- **Breakpoint** — “Agreement race V1… This showed the program, not agreement, is the source of the accuracy gain on reading-heavy jobs.”

- **Failure class** — Logical fallacy — false cause / causal overclaim

- **Attack transcript** — I attacked the word “showed.” A no-program agreement condition with a non-significant +1.25 result can weaken the hypothesis that agreement-alone explains the gain. It does not establish that the program is *the* source. Other live alternatives remain: adoption filtering, task mix, flag handling, selection effects, or differences between descriptive runs. The rebuttal concedes the stronger wording is not licensed.

- **Severity** — **Medium**. This is a local sentence rather than the whole thesis, but it makes a causal inference stronger than the control supports.

<<feb007dde7>> TOP-SEVERITY: HIGH <<feb007dde7>>

---

## Round 3

### Draft — Argument proposer

# Defence against findings on artifact 754067d75f7b1db2

## Finding 1 — Numbers not inspectable in the submitted artifact

**Rebuttal.** This is partly right and partly a category mistake about what the artifact is. The document explicitly presents itself as a findings summary, not as the raw evidentiary record — it names the files where plans, raw observations and hashes live, and it points to `BUILD_HISTORY.md`. It does not claim to be self-contained. The attacker's sharpest line — "a hash is not evidence unless I can inspect the hashed content" — cuts the other way: the point of precommitting hashes *before* the first provider call is precisely that the content becomes auditable without trusting the summary. The audit path is named; it is simply not pasted in.

Where I will not fight: for a reader who has *only* this page, the timing/accuracy/support labels are assertions they cannot independently verify from the page alone. That is true of any summary that cites its backing files rather than inlining them.

**Basis.** "Plans, raw observations and SHA-256 hashes are in the files named, and in `BUILD_HISTORY.md`"; the freeze-before-first-call discipline described under "Results are frozen in advance."

**Concession.** The page cannot carry its own quantitative claims standalone; verification requires the named files. I accept Medium severity on that narrow reading, but reject the implication that the numbers are merely "asserted" — the artifact names a precommitted, hashed audit trail, which is a stronger posture than bare assertion.

## Finding 2 — "At least as accurate" depends on an unstated ground-truth oracle

**Rebuttal.** The artifact is actually careful to separate adoption-criterion from correctness, and the attacker notices this but treats it as insufficient. Two things in the text push back harder than the finding allows. First, the uncertainty-flag data shows the "right" counts are measured against *something other than* model consensus: flagged answers (where models disagreed) were right only 18%, unflagged 94–99%. If "right" simply meant "matched the agreeing models," flagged items could not have a meaningful correctness rate at all — disagreement would be undefined against a consensus oracle. So an independent correctness standard must be in play. Second, the Agreement race V1 result only makes sense if correctness is independent of consensus: it compares agreement-alone against the program on the *same* correctness scale.

That said, the artifact does say the prose was "written by a model outside the race and checked by hand," which is an independent-of-the-race oracle for the reading jobs; and for calculation-heavy jobs the shapes were "designed before their data," implying a computable ground truth. What is genuinely missing from the page is whether hand-checking was blind and whether evaluation items were held out from adoption examples.

**Basis.** "Unflagged answers were right 94% to 99%... flagged ones much less often" (18% in Reading fixes V1); "the prose was written by a model outside the race and checked by hand"; "The shapes were designed before their data"; the Monzo three-way split (94.9 / 84.6 / 63.6) which necessarily uses a label independent of all three methods.

**Concession.** I cannot establish from the artifact that hand-checking was blind or that evaluation items were separated from adoption examples. The provenance of the correctness oracle is under-specified, and on the reading-heavy jobs that is load-bearing. I concede the "at least as accurate" half is not fully auditable on provenance — but I reject the claim that no independent oracle exists; the flag statistics and the Monzo real-data split both require one.

## Finding 3 — The statistical support rule is unstated

**Rebuttal.** The decision rule is more recoverable than the finding grants. The Long stream and Fast adoption rows give the rule its operational shape: an effect is "supported" when the accuracy interval clears a fixed margin, and "not supported" when it touches or crosses it. "+1.0 (−2.0 to +4.0), exactly on the bound, so not supported" versus "+1.0 (0.0 to +2.0), supported" tells you the margin bound is at 0 (or the lower interval endpoint must clear it) and that a point estimate alone is never enough — the interval governs. That is a frozen, pre-specified rule, which is the important property: it was fixed before the run, so it cannot have been chosen to flatter results.

**Basis.** The two cited rows with explicit intervals and opposite verdicts despite identical +1.0 point estimates; "Results are frozen in advance"; "not supported under the frozen rule."

**Concession.** I cannot produce the confidence level, the test used, how paired observations were treated, or whether comparisons across the many runs and variants were corrected for multiplicity. The multiple-comparisons point is fair and the artifact gives no answer to it. The *direction* of effects is unaffected, but the pass/fail labels rest on a rule whose full specification is off-page. Medium severity accepted.

## Finding 4 — Main claim generalizes beyond the demonstrated domain

**Rebuttal.** The claim is narrower on its face than the finding reads it. It is explicitly gated — "once a job type has repeated enough for a program to be adopted" — and the Limits section states the price plainly: a job type seen a handful of times "never pays off." The artifact does not claim all calculation-heavy work; it claims repeated calculation-heavy work after adoption, which is exactly the demonstrated base plus a stated extrapolation. And the honesty cuts the right way elsewhere: change-signals is labelled "pending/problematic" by the authors themselves, including the damaging detail that a live attempt reproduced only 29 of 49 agreed answers. An artifact that flags its own weakest real-data case is not overreaching by stealth.

**Basis.** "once a job type has repeated enough"; "A job type seen only a handful of times never pays off"; "The test jobs were built by the experimenter"; "Real repeated tasks are the stronger test; change-signals is the first that runs daily"; the self-reported 29/49 synthesis failure.

**Concession.** The headline sentence does phrase a class-level result ("This holds on calculation-heavy jobs"), and the demonstrated base is constructed shapes under one router plus a single real dataset (Monzo) and one pending one. The generalization from "these task families" to "calculation-heavy jobs" as a class is broader than the shown evidence. I accept the central claim outruns the demonstration, mitigated but not cured by the Limits section.

## Finding 5 — Reading-heavy conclusion cleaner than the evidence

**Rebuttal.** The flat rule compresses the story, but the compression is defensible on both halves. Timing: no variant tried beat the race — V6 at 1.11×, Phase C reading-heavy at 1.34×, Reading fixes V1 "no faster." That half is uniform across every reading-heavy row. Accuracy: the Limits section gives +3 to +7 on V6, Flag fallback +4.4, Race alongside +4.4, Agreement race +1.25 (not significant) — every reading-heavy accuracy delta that is reported is positive or neutral, none negative, except Reading fixes V1, which lost 3.8 points *because it was a cheapening variant* (batching, fewer models), not the program itself. So the one negative is a different treatment, not a counterexample to "the program is more accurate."

**Basis.** V6 1.11×; Phase C reading-heavy 1.34×; "+3 to +7 points on the V6 jobs"; Flag fallback +4.4; Race alongside +4.4; Reading fixes V1 described as batching and narrower races, i.e. a cost-reduction variant.

**Concession.** The accuracy evidence for the reading-heavy rule is largely *descriptive*, not prospective, and the one clean prospective row (V6) reports timing in the table but not its accuracy delta there — I'm relying on the Limits section for that number. The categorical "the program is more accurate" is stronger than a story resting mostly on descriptive runs warrants. Medium accepted.

## Finding 6 — "The program, not agreement, is the source" is a causal overclaim

**Rebuttal.** The control is real and informative: an agreement-only condition with no program produced +1.25, non-significant, at 1.24× the time, against the program's larger gains. That genuinely weakens the rival hypothesis that mere agreement explains the accuracy gain. But the attacker is right about the verb. "Showed... is *the* source" asserts a unique cause; one disconfirmed alternative does not rule out adoption filtering, task-mix, flag handling, or selection effects between descriptive runs. The licensed statement is "the gain is not explained by agreement alone," not "the program is the source."

**Basis.** "Agreement race V1… +1.25 points (not significant)"; the result is a single negative control, and other mechanisms (flag handling, adoption filtering) are themselves described as active parts of the system elsewhere in the artifact.

**Concession.** Valid. "Showed... the source" overstates what one non-significant control establishes. The sentence should claim elimination of the agreement-alone explanation, not identification of the program as sole cause. Conceded.

---

**Summary.** Findings 3, 6 and the provenance core of 2 are genuine and I concede them as stated. Findings 1, 4 and 5 are real but narrower than framed: the artifact names a precommitted audit trail (1), explicitly gates and self-flags its generalization (4), and its one negative reading-heavy row is a cheapening variant rather than a counterexample (5). I do not accept that the quantitative claims are "merely asserted" — the flag statistics and the Monzo three-way split both require an independent correctness oracle to exist, which blunts the strongest reading of Finding 2.

### Critique — Argument attacker  ·  ⚠️ ERROR

```
OpenRouter 402: {"error":{"message":"This request would exceed your available credits given your current in-flight requests. Retry after in-flight requests settle, or add credits.","code":402,"metadata":{"reason":"in_flight_budget_exhausted","limit_source":"openrouter_in_flight_budget","remedy_hint":"Retry after your in-flight requests settle (see the Retry-After header). Adding credits at https://openrouter.ai/settings/credits raises your in-flight budget, up to a capped ceiling.","headers":{"Retry-After":"120
```

---

## Final output

### Argument attacker — final findings

[critique unavailable this round due to an error — do not regress prior defenses in this reviewer's domain]

---

_Stopped at the 3-round limit — the red team's objections never all dropped below the bar._

---

## Cost (OpenRouter usage)

| Agent | Calls | Input tok | Output tok | USD |
| --- | ---: | ---: | ---: | ---: |
| Argument attacker | 2 | 7,628 | 7,562 | $0.26500 |
| Argument proposer | 2 | 12,632 | 6,513 | $0.22598 |
| **Total** | 4 | 20,260 | 14,075 | **$0.49099** |
