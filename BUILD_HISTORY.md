# Adaptive Router build history

**Project path:** `/home/peter/adaptive-router`
**Updated:** 2026-09-22

This is the single history for Adaptive Router. It combines the narrative
project history (motivation, lessons, standing rules) with the dated engineering
record (what was built or measured, how it was verified, what remained
uncertain). It supersedes `ADAPTIVE_ROUTER_PROJECT_HISTORY.md`, whose full
content is preserved below.

Where an entry says **directly verified**, the claim comes from a command run
against this working tree for this record, and the command is named. Where it
says **reconstructed**, the claim comes from the superseded project history or
from telemetry written by an earlier session, and is not presented as a fresh
observation.

**Anchoring caveat.** Entries through the 2026-08-23 baseline predate valid
project-level Git history and remain anchored only to the command output named
in those entries. Later entries are anchored to Git commits and authenticated
artifact hashes where recorded. The later-resolution notes under the 2026-08-23
gotchas document when project-level version control and ignore rules were
established.

---

## Standing rules

Operative constraints, not history. Reconstructed from the project history and
carried forward unchanged.

1. **Do not move thresholds merely to make a preferred model pass.**
2. **Smallest model is not the goal; smallest adequate model is.**
3. **Local success means only that inference executed** unless quality is
   separately established.
4. **TTFT is not equivalent to intellectual task difficulty.**
5. **Warm and cold model behaviour must be distinguished.**
6. **Generation throughput may reveal hardware limits more clearly than TTFT.**
7. **Swap occupancy is not current memory pressure.**
8. **RAM gates should account for model residency.**
9. **A deterministic validator can reject a computationally healthy model for
   good reason.**
10. **Do not introduce an LLM judge merely because semantic validation is
    difficult.**
11. **The SHA probe remains observational** until it demonstrates predictive
    value.
12. **Do not assume local inference is more energy-efficient than datacentre
    inference. Measure it.**
13. **Use energy per successful task, not merely energy per request.**
14. **Routing overhead and failed local attempts count toward the true cost.**
15. **Keep observed facts, deterministic derivations, and interpretations
    explicitly separate.**
16. **Preserve failed hypotheses and negative results;** they are part of the
    instrument's history.

### Core methodological principle

Inherited from the earlier CCC work:

> Where ordinary deterministic code can make a decision from observable
> evidence, do not introduce an LLM judge.

Routing decisions should be inspectable, reproducible, and falsifiable. Always
distinguish **directly observed** facts, **deterministically derived** results,
and **inferences** about task difficulty or semantic quality. Do not quietly
turn an inference into telemetry.

---

## Project background

Reconstructed from the superseded project history.

### Purpose

Adaptive Router began as a small experimental deterministic local→remote LLM
router for a low-spec Linux laptop. The original motivation was **cost**: avoid
paying for expensive remote/frontier inference when a much smaller local model
can perform the task adequately.

It has since acquired a second, potentially more important research motivation:
**energy and computational right-sizing**. The emerging question is:

> Can deterministic routing assign each task to the smallest computational tier
> that can complete it adequately, reducing unnecessary compute, cost, and
> potentially energy consumption?

This remains an experimental harness, not a production gateway.

### Initial architecture

``` text
request
  ↓
deterministic task classification
  ↓
local model attempt
  ↓
runtime telemetry + deterministic validation
  ├── acceptable → return local answer
  └── unacceptable → escalate to remote model
```

Local inference uses Ollama. Remote inference is intended to use OpenRouter.
During early experimentation OpenRouter was deliberately left unconfigured so
that remote fallback could not hide mistakes in local routing.

### Hardware constraint

The development laptop is severely constrained: CPU-only, roughly 4 GB RAM,
roughly 511 MB swap, Ollama available locally. This constraint has been useful
experimentally because differences between model sizes become very visible.

### Routing signals

The harness developed deterministic telemetry including CPU load, available
RAM, RAM percentage, swap occupancy, current swap activity, SHA workload probe
latency, local model residency, model size, TTFT, total inference time,
generation tokens/sec, chars/sec, and the deterministic validator result. Every
routing decision has an explicit reason code.

### The validator problem

There is no honest generic deterministic validator for open-ended prose or
general question answering. Current validator states are `PASS`, `FAIL`, and
`NOT_APPLICABLE`. Do not solve this inconvenience by casually introducing an LLM
judge. The open research question remains:

> How far can deterministic routing get before subjective semantic quality
> becomes unavoidable?

### Energy reframing

The project began with radical API cost tiers in mind. The broader hypothesis is
now computational right-sizing:

> Frontier-scale computation should not be spent on tasks that a much smaller
> computational tier can perform adequately.

This is especially relevant to agentic systems. An apparently simple user
request such as email summarisation may generate many internal inference calls
for classification, extraction, summarisation, planning, and checking. Using a
frontier model for every internal operation can magnify unnecessary computation.

A future router could conceptually allocate across several tiers:

``` text
deterministic code
→ tiny model
→ small model
→ medium model
→ large model
→ frontier model
```

The agent determines **what work needs doing**; the router determines **how much
model capability each step deserves**.

**Energy gotcha: local does not automatically mean greener.** Do not equate
`local = low energy` with `remote = high energy`. An old CPU grinding
inefficiently for a long time could consume more energy per successful task than
highly optimised accelerator inference in a datacentre. The energy claim must be
measured rather than assumed. A better target metric is **energy per successful
task** rather than energy per request.

Likewise, energy savings at the task level do not automatically imply lower
total societal energy demand. Cheaper inference may induce more inference demand
(a rebound/Jevons effect). The defensible research hypothesis is narrower:

> For a fixed quality threshold, deterministic adaptive routing can reduce the
> computation and potentially the energy required per successfully completed AI
> task compared with always using a frontier model.

### Relationship to WayfinderRouter

WayfinderRouter reconnaissance found an existing deterministic local/cloud
router with TTFT, throughput, health signals, shadow routing, calibration,
Wilson intervals, and explicit evidence discipline. Its architecture differs
materially:

``` text
Wayfinder:
prompt evidence → deterministic complexity score → choose local/cloud
→ runtime telemetry manages deployment

Adaptive Router:
local attempt → observe actual runtime evidence → deterministic validation
→ accept or escalate
```

Do not fork Wayfinder. Keep this harness small. Useful concepts borrowed
include deterministic SHA-256 shadow sampling, explicit reason codes, bounded
evidence, minimum sample sizes before trusting rates, Wilson intervals,
abstention / `NOT_APPLICABLE`, and strict separation of observation from
inference.

---

## 2026-08-10 – 2026-08-18 — v0.1 harness and model tier experiments

**Reconstructed** from the superseded project history and from telemetry written
by those sessions. Figures below were not re-measured for this record.

### Objective

Establish whether a tiny local model on constrained CPU-only hardware can own
any task class outright, using deterministic gates and validators rather than a
difficulty estimate or an LLM judge.

### Changes

Built the v0.1 harness: deterministic classifier, Ollama local leg, OpenRouter
remote leg (intentionally unconfigured), system and runtime telemetry, health
gates, task-specific validators, deterministic shadow sampling, JSONL logging,
and a statistics reporter with minimum sample sizes and Wilson intervals.

### Verification

Model experiments, all reconstructed:

**Qwen3 4B** — `qwen3:4b` effectively froze the laptop. *Lesson:* a 4B model is
not a viable default local worker on this hardware.

**Qwen3 0.6B** — ran, but default reasoning/thinking produced a large reasoning
trace for a trivial rewrite. *Lesson:* reasoning mode can itself distort latency
measurements and waste computation on simple tasks.

**Gemma 3 1B** — noticeably better prose than the smallest models, but CPU
inference far too slow for interactive use.

``` text
cold: TTFT ~38.8 s | total ~127.3 s | TPS ~0.92
warm: TTFT ~24.3 s | total ~177.0 s | TPS ~0.91
```

Residency improved TTFT but did essentially nothing for sustained generation
throughput. *Lesson:* CPU generation speed, rather than model loading, is the
binding constraint for Gemma 1B on this laptop.

**Gemma 3 270M, cold** — controlled prompt
`Rewrite: The weather was bad but I went outside anyway.`

``` text
resident: false | TTFT 10.71 s | total 27.18 s | TPS 5.83
available RAM ~1756 MB | active swap: none
```

Escalated on `TTFT_EXCEEDED`. Roughly six times the generation throughput of 1B.

**Gemma 3 270M, warm/resident** — model preloaded into Ollama. Direct output for
the controlled rewrite included several alternatives claiming that it rained,
that the rain stopped, or that the weather stayed dry: altered or invented facts
rather than a faithful rewrite.

``` text
resident: true | model size ~326 MB | TTFT 1.75 s | total 15.82 s | TPS 6.18
active swap: none
```

Computational thresholds comfortably satisfied. The router nevertheless
escalated on `VALIDATOR_FAILED`, with `rewrite_shape_v1: FAIL`.

This is an important result: the model was fast enough, but its output was not
acceptable for the task. The subsequent remote execution failed only because the
OpenRouter key remained intentionally unconfigured.

### Decisions

**Smallest model is not the objective.** Do not optimise for *use the smallest
model*; optimise for *use the smallest model that reliably satisfies the task*.
A tiny model that consumes little compute but produces an unusable answer is not
efficient. If its failure causes retries or escalation, it may actually waste
computation. This distinction is central to both the cost and energy versions of
the project.

A useful conceptual decomposition:

``` text
execution_success
performance_acceptable
semantic_quality
routing_success
```

These are not the same thing. For the warm Gemma 270M rewrite experiment:

``` text
execution_success:       PASS
performance_acceptable:  PASS
validator:               FAIL
semantic_quality:        poor by human inspection
routing decision:        correctly escalated
```

**Emerging quality–compute frontier:**

``` text
Gemma 270M   computationally viable | ~6 tok/s warm | weak for open-ended rewriting
Gemma 1B     better language quality | ~0.91 tok/s  | too slow for interactive use
4B class     effectively unusable on this hardware
```

The useful question is therefore not which model is "best", but which **task
classes** each computational tier can own reliably. Likely candidates for 270M
testing include structured extraction, formatting, classification, and
mechanical transformations — attractive because deterministic validators can
often establish correctness.

**Do not** optimise the rewrite prompt or loosen thresholds to make Gemma 270M
pass. The warm 270M result has already established that the model is
computationally viable but unreliable for the controlled rewrite.

### Gotchas

#### 1. Swap occupancy is not swap pressure

- **Observed:** an early design treated absolute swap usage as a hard gate.
  **Source:** reconstructed.
- **Why surprising or dangerous:** Linux can retain old pages in swap after
  memory pressure has disappeared, so occupancy alone rejects local inference on
  a machine that is no longer under pressure.
- **Resolution or containment:** the router distinguishes swap occupancy from
  current swap activity. High historical occupancy alone does not block local
  inference; active swap-out pressure can.

#### 2. A universal RAM threshold ignores model residency

- **Observed:** a single available-RAM threshold was too crude. **Source:**
  reconstructed.
- **Why surprising or dangerous:** if a model is already resident, much of its
  loading cost has already been paid; rejecting it for falling below a *pre-load*
  threshold escalates work that would have run cheaply.
- **Resolution or containment:** the router checks Ollama residency and does not
  reject a resident model solely on available RAM. If residency cannot be
  confirmed, it conservatively treats the model as not resident.

#### 3. TTFT is not task difficulty

- **Observed:** cold model loading can dominate time-to-first-token. **Source:**
  reconstructed.
- **Why surprising or dangerous:** high TTFT could be misread as evidence that a
  task is intellectually difficult, turning an inference into telemetry.
- **Resolution or containment:** Ollama's separate load, prompt-evaluation,
  evaluation, and total durations are potentially more informative and should be
  preferred.

#### 4. The SHA probe may not matter

- **Observed:** the proof-of-work-style SHA probe was intended as an external
  measure of machine load. Ordinary system and Ollama telemetry have so far been
  more directly useful. **Source:** reconstructed.
- **Resolution or containment:** it remains logged but observational.
- **Open risk:** it must not influence routing unless evidence demonstrates
  predictive value.

---

## 2026-08-23 — Combine histories and record baseline state

### Objective

Merge the narrative project history into this build history so the project has a
single record, and capture the verified state of the harness before any further
experimental work, so that later threshold or validator changes have a fixed
point to be compared against.

No routing behaviour, threshold, validator, or configuration value was changed.

### Changes

**Directly verified:** created `BUILD_HISTORY.md` (this file), absorbing the full
content of `ADAPTIVE_ROUTER_PROJECT_HISTORY.md`, which was then removed. A copy
of the superseded file was retained outside the project at
`/tmp/claude-1000/-home-peters/2bec48f7-32ca-4696-8aa4-b762eb7e1148/scratchpad/ADAPTIVE_ROUTER_PROJECT_HISTORY.md.bak`.
No source file, test, or configuration value was created, modified, or deleted.

### Verification

**Directly verified**, from commands run on 2026-08-23 in
`/home/peters/adaptive-router`:

- `.venv/bin/python -m unittest discover -s tests` — 35 tests, OK, 0.190s.
- Source inventory: `local.py` 64, `main.py` 65, `probe.py` 10, `remote.py` 33,
  `router.py` 84, `shadow.py` 8, `stats.py` 70, `telemetry.py` 30,
  `validators.py` 57 lines. Seven test modules under `tests/`.
- `runs.jsonl` holds 32 records spanning `2026-08-10T21:01:44Z` to
  `2026-08-18T12:56:14Z`.

**Directly verified**, telemetry aggregates computed from those 32 records:

| Field | Distribution |
| --- | --- |
| `task_class` | `extract_structured` 18, `unknown` 8, `rewrite` 6 |
| `decision.route` | remote 20, local 12 |
| `decision.reason` | `REMOTE_ERROR` 20, `LOCAL_ACCEPTED` 12 |
| `decision.trigger` | `REMOTE_DEFAULT_TASK` 8, `TTFT_EXCEEDED` 5, `VALIDATOR_FAILED` 5, `LOW_RAM` 2, absent 12 |
| `validator` | `json_structure_v1` PASS 12 / FAIL 4, `rewrite_shape_v1` FAIL 1, `unsupported` NOT_APPLICABLE 15 |

Local inference was attempted in 22 of 32 runs.

**Directly verified**, configuration in force at the time of these runs, from
`config.json`: local `gemma3:270m` via Ollama at `http://localhost:11434`,
timeout 45s; remote model literal `CHANGE_ME` via OpenRouter, timeout 90s;
`minimum_available_ram_mb` 1500, `active_swap_out_pages_threshold` 0,
`maximum_ttft_ms` 8000, `minimum_generation_rate` 1.5,
`summarise_max_input_chars` 12000; shadow enabled with execute false at 0.05
sample rate; probe enabled at 50000 iterations; `minimum_evidence_count` 30 over
a 7-day baseline.

### Decisions

1. Maintain a single combined history in this file. This reverses the decision
   recorded earlier the same day to keep the narrative and engineering records
   separate; the operator directed the merge, and the superseded file was
   removed rather than left to diverge.
2. Record the baseline before changing anything, so that any later movement in
   pass rates can be attributed to a specific change rather than to drift.
3. Leave `remote.model` as `CHANGE_ME`. Per the project history this is
   deliberate: an unconfigured remote leg prevents remote fallback from masking
   local routing mistakes. The resulting `REMOTE_ERROR` on all 20 remote routes
   is expected behaviour, not a defect.
4. Do not treat the `json_structure_v1` 12/4 split as established evidence. At
   18 `extract_structured` observations it is below the project's own
   `minimum_evidence_count` of 30.

### Gotchas

#### 1. The project is not under version control

- **Observed:** `git status` in `/home/peters/adaptive-router` fails with
  `fatal: not a git repository (or any of the parent directories): .git`.
  `/home/peters/.git` exists but is an empty directory containing no Git
  objects, so the upward search finds nothing usable. **Source:** directly
  verified, 2026-08-23.
- **Why surprising or dangerous:** the environment banner for a session started
  in `/home/peters` can report the home directory as a Git repository on the
  strength of that empty stub. An operator may believe work is being tracked
  when no history is being recorded at all. Experimental telemetry in
  `runs.jsonl` cannot be tied to the code revision that produced it.
- **Diagnosis:** `ls -a /home/peters/.git` returns only `.` and `..`.
- **Resolution or containment:** none applied. Version control was raised and
  deferred by the operator; findings are to be recorded in this file and
  published to GitHub only when judged usable.
- **Open risk:** telemetry rows remain unattributable to a code revision, and a
  future `git init` run from `/home/peters` would silently adopt the empty stub
  as a home-directory repository.
- **Later resolution:** the project is now under Git/GitHub version control.

#### 2. A live API key sits beside an absent ignore file

- **Observed:** `.env` is present (20 bytes) alongside `.env.example`, and no
  `.gitignore` exists in the project. `.venv/` and `__pycache__/` are also
  present with no ignore rule. **Source:** directly verified, 2026-08-23.
- **Why surprising or dangerous:** the project's stated intent is to publish to
  GitHub once findings are usable. A first `git add .` at that moment would
  stage the OpenRouter key, and the README's instruction not to commit `.env` is
  not currently enforced by anything mechanical.
- **Diagnosis:** directory listing shows `.env` with no sibling `.gitignore`.
- **Resolution or containment:** none applied yet. A `.gitignore` covering
  `.env`, `.venv/`, and `__pycache__/` must be written before the first
  `git add` in this project, not after.
- **Open risk:** the sequencing depends on remembering it at commit time.
- **Later resolution:** `.gitignore` now protects `.env`, virtual environments,
  caches, and run logs.

#### 3. Remote-route reason codes overwrite their trigger

- **Observed:** in all 20 remote routes, `decision.reason` is `REMOTE_ERROR`
  while the originating gate is preserved separately in `decision.trigger`.
  **Source:** directly verified from `runs.jsonl`, 2026-08-23.
- **Why surprising or dangerous:** counting `decision.reason` alone across the
  current log makes every escalation look like a remote transport failure and
  makes the local gates appear never to have fired. The routing signal of
  interest lives in `decision.trigger`.
- **Diagnosis:** `router.py` sets `final_reason` to `REMOTE_ERROR` when the
  remote call fails, retaining the initiating reason under `trigger`.
- **Resolution or containment:** analysis of escalation causes must read
  `decision.trigger`, falling back to `decision.reason` only for local routes,
  where `trigger` is absent by design (12 of 32 records).
- **Open risk:** any future summary that groups by `reason` will misreport
  escalation causes for as long as the remote leg stays unconfigured.

---

## 2026-08-24 — Simulation Zero v1 — ProDesk / Gemma 3 270M

### Environment

- Host: HP ProDesk 400 G2.5 SFF, Linux Mint
- Model: `gemma3:270m` via Ollama
- Model resident during measured run
- Benchmark: 10 deterministic tasks × 3 repetitions = 30 observations
- No LLM judge
- Corrected benchmark/oracle frozen before execution
- Full pre-run test suite: 45 passed, 6 subtests passed
- `py_compile` passed
- `git diff --check` passed

### Results

- Overall: 17/30 oracle-correct (56.7%)
- `extract_person`: 3/3
- `extract_event`: 3/3
- `extract_order`: 3/3
- `classify_sentiment`: 3/3
- `classify_priority`: 2/3
- `format_json`: 3/3
- `format_bullets`: 0/3
- `format_labels`: 0/3
- `transform_reverse`: 0/3
- `transform_slug`: 0/3

### Important observation

`classify_priority`'s failure was inspected directly:

- rep 1 raw `"High\n"` → normalized `"high"` → PASS
- rep 2 raw `"High\n"` → normalized `"high"` → PASS
- rep 3 raw `"Low"` → normalized `"low"` → FAIL

Therefore this is an observed model failure, not a normalization/oracle failure.

### Performance observation

Warm resident inference on the ProDesk showed TTFT in the inspected tail
roughly 40–130 ms and generation roughly 60–80 tok/s. Do not generalize these
figures beyond the inspected records; calculate full-run statistics separately.

### Preserved evidence

`benchmark_runs_prodesk_simzero_v1.jsonl`

SHA-256:
`802003f86282bef7b8a918b3d05b0f9f34749bb70bd6da12d7413a1a8afe8670`

### Interpretation

The 270M model shows a strongly task-dependent capability boundary. It was
perfect on the three structured-extraction tasks and JSON formatting, nearly
perfect on classification, but failed every observed exact bullet,
label-formatting, character-reversal, and slug-transformation task. Do not
infer general task-class capability from 3 repetitions per task.

## Open questions carried forward

**Immediate.** Gemma 270M is fast enough when resident but failed the rewrite
validator. Which narrow, deterministically verifiable task classes can it
reliably own on this hardware? Answer experimentally before changing the
architecture. `extract_structured` is nearest to answerable, needing 12 further
observations to reach the minimum evidence count of 30.

**Next experimental direction.** A small benchmark across narrow task classes
with deterministic validators — JSON extraction, classification, formatting,
mechanical transformation, and short summarisation where an objective constraint
can be checked. For each model/task pair record runtime telemetry, validator
result, and a human verdict of good / usable / bad. Do not automate
routing-table learning yet; first establis
---

## 2026-08-25 — Simulation Zero v2 result and failure audit

### Environment and design

- Host: HP ProDesk 400 G2.5 SFF, Linux Mint
- Model: `gemma3:270m` via Ollama
- Benchmark: 30 deterministic tasks × 5 repetitions = 150 observations
- Model resident during the measured run
- Remote fallback deliberately unavailable
- No LLM judge or semantic output repair
- Benchmark and oracle frozen before execution
- Pre-run verification: 46 tests passed, 6 subtests passed
- `py_compile` and `git diff --check` passed

### Frozen strict-oracle result

- Overall: 66/150 = 44.0%
- Structured extraction: 35/45 = 77.8%
- Classification: 16/30 = 53.3%
- Formatting: 15/45 = 33.3%
- Transformation: 0/30
- Empty outputs: 2

Median measured performance:

- TTFT: 42.699 ms
- Total time: 262.133 ms
- Generation rate: 56.510 tokens/s

This performance is dramatically faster than the earlier low-resource laptop
condition. Deployment performance and task capability must therefore be treated
as separate dimensions.

### Fine-grained capability boundary

The aggregate task classes concealed sharp differences:

- Sentiment classification: 15/15
- Priority classification: 1/15
- JSON formatting: 15/15
- Markdown bullets and key:value labels: 0/30
- Deterministic transformations: 0/30

Seven extraction tasks achieved 5/5. Two initially recorded 0/5.

### Post-run failure audit

The frozen benchmark result was not changed.

`extract_person_2` accounted for five recorded failures. Every output preserved
the source value `Dr. Grace Hopper`, while the oracle expected `Grace Hopper`.
Because the prompt did not instruct removal of honorifics, these five failures
were classified as benchmark/specification defects rather than model-capability
failures.

The separate post-hoc specification-adjusted interpretation is therefore:

- Overall: 71/150 = 47.3%
- Structured extraction: 40/45 = 88.9%

These adjusted figures do not replace the frozen strict-oracle result.

`extract_event_2` was a genuine systematic failure: all five outputs selected
the explicitly irrelevant calendar header instead of the event description.

Representative inspection confirmed genuine exact-instruction failures across
bullet formatting, key:value labels, and all six deterministic transformation
tasks. The two empty generations were correctly represented with unavailable
TTFT and tokens-per-second values.

Priority classification produced strong observed failures, especially for the
face-valid low- and high-priority examples. However, future benchmarks must
define an operational severity rubric rather than relying only on intuitive
low/medium/high semantics.

No normalization, oracle-implementation, or telemetry defect was demonstrated
by the audit.

### Preserved evidence

`benchmark_runs_simzero_v2.jsonl`

- Bytes: 80,476
- SHA-256:
  `5637130c56894a0263c534bb87c5037901f0e535df28e658f68d5e85c03f7f6e`

`benchmark_summary_simzero_v2.json`

- Bytes: 4,086
- SHA-256:
  `ab878c4e4320c602da41c0e16f0ed8341f0f6e23e8c372883708bf23b71346b3`

The independent audit interpretation is recorded in
`SIMULATION_ZERO_V2_AUDIT.md`.

### Resolution of the previous immediate question

The v2 experiment supplies the requested minimum evidence for several narrow
task capabilities. Gemma 3 270M is a credible local candidate for exact JSON
formatting, sentiment classification, and many structured-extraction patterns.
It is not supported for priority classification, bullet/label formatting, or
deterministic string transformations.

This is a capability map, not a scalar easy-to-hard hierarchy and not yet a
production routing policy.

### Next experiment

Proceed to an offline routing-policy simulation using the frozen empirical
observations. Compare:

1. always local
2. always remote/frontier
3. coarse task-class routing
4. fine-grained empirical capability routing

Measure task success, unnecessary escalations, missed escalations, latency,
monetary cost, and a clearly labelled compute/energy proxy. Do not yet build a
learned or agentic router.

---

## 2026-08-25 — Routing Simulation Zero v1

The first offline routing-policy replay was completed over the 150 frozen
Simulation Zero v2 observations. No local or remote model was called.

Four deterministic policies were compared:

1. always local
2. always remote
3. coarse task-class routing
4. fine capability-family routing

Coarse and fine routing each sent 75/150 observations remotely. Under the frozen
strict interpretation, fine routing retained 65 local passes versus 51 for
coarse routing, reduced missed escalations from 24 to 10, and reduced
unnecessary escalations from 15 to 1.

Under the audited interpretation, fine routing retained 70 local passes versus
56 for coarse routing, reduced missed escalations from 19 to 5, and again
reduced unnecessary escalations from 15 to 1.

Remote success was not measured. Sensitivity analysis used explicitly
counterfactual uniform remote-success assumptions of 80%, 90%, 95%, and 100%.
No monetary cost, remote latency, compute, or energy result was claimed.
Remote-call count is a routing-volume proxy only.

The fine policy was designed after inspecting the same benchmark. The result is
therefore an in-sample replay, not evidence of out-of-sample generalization.

Result document: `ROUTING_SIMULATION_ZERO_V1.md`

- SHA-256:
  `a701d1a9c14f11201fb469e629136fb15f1861d56615d92709ea2a6bdf376f23`

The next evidentiary step is a paired remote benchmark on the same frozen tasks,
followed by replay using measured task-dependent remote outcomes rather than a
uniform assumed success rate.
## 2026-08-25 — Measured OpenRouter Luna baseline

A paired remote benchmark was completed over the same frozen 30 tasks × 5
repetitions used for Gemma 3 270M Simulation Zero v2.

### Frozen execution

- Gateway: OpenRouter
- Requested and returned model: `openai/gpt-5.6-luna`
- Code revision:
  `a844984b1141c67ac499f5d48dac0872248994d3`
- Temperature: 0
- Maximum completion tokens: 256
- No automatic retries
- Reported cost stop: USD 0.10
- 150 unique observations recorded

### Frozen strict result

- Overall: 128/150 = 85.3%
- Structured extraction: 38/45 = 84.4%
- Classification: 25/30 = 83.3%
- Formatting: 35/45 = 77.8%
- Transformation: 30/30 = 100%
- Successful responses: 148/150
- Empty outputs: 2
- Median request time: 1,847.455 ms
- Total reported cost: USD 0.005432
- Total tokens: 9,280

All 148 successful responses were directly routed through OpenRouter region
`LHR`, selected OpenAI on attempt 1, and returned
`openai/gpt-5.6-luna`. No cached or cache-write tokens were reported.

### Failure audit

The frozen result was not changed.

The two empty observations were a `ConnectionError` and `ReadTimeout`, both on
`extract_person_2`. They were retained without retry as availability failures.

Fifteen successful strict failures were classified as specification defects:

- five correct `extract_event_2` outputs differed only in unrequested
  capitalization;
- five `format_labels_contact` outputs followed the prompt's literal
  `key:value` syntax while the oracle silently required spaces;
- five `format_labels_ticket` outputs used the supplied human-readable label
  while the oracle silently required lowercase snake case.

Five `classify_priority_medium` outputs remain indeterminate because no
operational priority rubric was supplied.

Separate post-hoc interpretations:

- specification-adjusted: 143/150 = 95.3%
- specification-adjusted excluding the five indeterminate observations:
  143/145 = 98.6%
- successful unambiguous observations after adjustment: 143/143

These do not replace the frozen 128/150 result.

Result audit: `REMOTE_BENCHMARK_LUNA_V1_AUDIT.md`

- SHA-256:
  `bda54936fdff880dfd96a018c9716d205a8f12862a3a2f139b2532b699e994ed`

### Next analysis

Replay always-local, always-remote, coarse-class, and fine-capability policies
using paired measured local and remote outcomes. Retain both strict and audited
interpretations. Do not use the earlier uniform remote-success assumption as
the principal result.
## 2026-08-25 — Measured paired routing simulation v1

The four routing policies were replayed over 150 exactly paired local and remote
observations. This replaced the earlier hypothetical remote-success assumptions
with measured Gemma 3 270M and GPT-5.6 Luna outcomes.

### Strict replay

| Policy | Passes | Remote calls | Reported remote cost |
|---|---:|---:|---:|
| Always local | 66/150 | 0 | $0 |
| Always remote | 128/150 | 150 | $0.005432 |
| Coarse class | 116/150 | 75 | $0.0027282 |
| Fine capability | 125/150 | 75 | $0.0024892 |

### Audited replay

| Policy | Passes | Remote calls |
|---|---:|---:|
| Always local | 71/150 | 0 |
| Always remote | 143/150 | 150 |
| Coarse class | 131/150 | 75 |
| Fine capability | 140/150 | 75 |

Fine routing used 50% fewer remote calls than always remote while remaining two
percentage points behind its success rate under both interpretations.

Relative to always remote, fine routing reduced:

- reported remote cost by approximately 54.2%;
- median selected time from 1,847.455 ms to 990.314 ms;
- summed selected work from 438.850 s to 204.695 s.

At the same 75-call remote budget, fine routing exceeded coarse routing by nine
passes under both interpretations and reduced unnecessary escalations from 15
to 1.

The fine policy selected neither of the two measured remote transport failures.
Under the audited interpretation, always remote produced two harmful
escalations because the paired local observations passed while the remote calls
failed.

No energy reduction is claimed because neither local electricity nor remote
energy consumption was measured.

This remains an in-sample replay: the fine capability map was designed after
inspecting the local benchmark. The next experiment must evaluate the frozen
policy on a newly specified out-of-sample suite.

Result document: `ROUTING_SIMULATION_PAIRED_V1.md`

- SHA-256:
  `52813cdfcd0f09b2dc33a2e1d7c81fa1613fba0e8758363219762d178b92e7da`

---

## 2026-08-26 — Out-of-sample paired routing validation v1

### Preregistered design

A genuinely new benchmark was frozen before model execution:

- 40 new tasks
- 7 explicit capability families
- 5 repetitions per task and model
- 200 local observations
- 200 remote observations
- 200 paired `(task_id, repetition)` keys
- deterministic strict oracle
- no LLM judge or semantic repair

The frozen fine policy routed structured extraction, sentiment, and JSON
formatting locally. Priority, Markdown bullets, key/value labels, and
deterministic transformations were routed remotely.

The primary descriptive criterion required:

1. exactly 100 rather than 200 remote calls; and
2. a fine-routing strict pass rate no more than five percentage points below
   always remote.

### Frozen evidence

Benchmark:

- `benchmark_oos_v1.json`
- SHA-256:
  `6e255b2d44599f49a1cda82f989b110a015c16c55da54ea6501f4b8cb18fa295`

Execution runner:

- revision:
  `50387be90fca40cf6f3f9467106a09abdc9a3c71`

Local observations:

- `benchmark_runs_oos_local_v1.jsonl`
- 200 observations
- SHA-256:
  `425fa9328781ff2e53f69ce0a054531e106be3a6ed1380c148e35ec3d47c8ca0`

Remote observations:

- `benchmark_runs_oos_openrouter_luna_v1.jsonl`
- 200 observations
- SHA-256:
  `cd2029a23d73bbef0287b3028d3c97b9ecad44613f091448972bdd551398caae`

Both evidence files contain the same 200 unique paired keys and record the same
benchmark hash and execution-runner revision.

### Strict result

| Policy | Passes | Pass rate | Remote calls |
|---|---:|---:|---:|
| Always local | 78/200 | 39.0% | 0 |
| Always remote | 200/200 | 100.0% | 200 |
| Coarse task class | 157/200 | 78.5% | 100 |
| Fine capability | 171/200 | 85.5% | 100 |

Fine routing halved remote calls but lost 14.5 percentage points relative to
always remote. It therefore failed the preregistered five-point tolerance.

The paired task-cluster bootstrap sensitivity analysis used all five
repetitions within each sampled task:

- samples: 6,000
- seed: `20260826`
- fine minus always-remote estimate: -14.5 percentage points
- percentile 95% interval: [-25.0, -5.5] percentage points

This is not a formal non-inferiority result.

### Capability-family result

| Capability family | Local | Remote |
|---|---:|---:|
| Structured extraction | 40/50 | 50/50 |
| Sentiment | 10/25 | 25/25 |
| JSON formatting | 21/25 | 25/25 |
| Priority | 7/25 | 25/25 |
| Markdown bullets | 0/25 | 25/25 |
| Key/value labels | 0/25 | 25/25 |
| Transformation | 0/25 | 25/25 |

Fine routing improved on coarse routing by 14 observations, showing that
fine-grained capability distinctions generalized better than broad task
classes. However, the earlier sentiment result did not generalize: only 10 of
25 new sentiment observations passed locally.

### Failure audit

The fine policy incurred 29 misses:

- 15 sentiment-label failures
- 10 structured-extraction schema/type failures
- 4 JSON numeric-type failures

The prompts contained explicit rubrics, required keys, and numeric-type
instructions. Inspection found no defensible specification, normalization,
oracle, transport, or instrumentation correction.

Accordingly, the audited interpretation equals the frozen strict result.

All 16 empty local outputs occurred in Markdown-bullet or transformation
tasks, which the fine policy routed remotely. OpenRouter Luna returned 200
successful responses, 200 strict passes, and no empty outputs.

The complete audit is preserved in `OOS_VALIDATION_V1_AUDIT.md`.

### Cost and latency observations

Reported OpenRouter cost:

- always remote: USD 0.00664640
- fine routing: USD 0.00321820
- reduction: approximately 51.6%

Measured median selected total time:

- always remote: 1,690.078 ms
- fine routing: 1,115.469 ms

Summed sequential selected work:

- always remote: 476,651.369 ms
- fine routing: 327,977.701 ms

These are not direct energy measurements. No energy reduction is inferred.

### Disclosed procedural deviations

The OOS-specific analysis code was not committed before model execution,
although the suite, routing policy, execution runner, validators, and tests
were committed.

The preregistration required a fixed bootstrap seed but omitted the numeric
value. The date-derived seed `20260826` was selected after data collection.

Neither deviation changed the frozen observations or strict point estimates,
but the analysis must not be described as fully code-preregistered.

### Conclusion and next direction

The fixed fine capability policy is rejected as sufficiently reliable under
the preregistered criterion.

The result demonstrates three important points:

1. routing at capability-family level outperforms routing at broad task-class
   level;
2. strong in-sample performance can fail to generalize even for apparently
   narrow deterministic tasks;
3. a routing policy needs uncertainty, evidence thresholds, and
   within-family heterogeneity rather than a permanent binary capability map.

The next experiment should not immediately redefine the policy around these
40 observed tasks. First quantify task-level uncertainty and compare
conservative evidence-thresholded routing rules using nested or additional
held-out data.

## 2026-08-27 — The production validator was weaker than the benchmark oracle

### Category

`INSTRUMENTATION ISSUE`, in the live routing gate rather than in the
benchmark. No model-capability conclusion changes. No frozen evidence,
benchmark specification, oracle, or analysis output is modified by this
entry or by the accompanying code change.

### What was found

Replaying the frozen out-of-sample local outputs through the *live router's*
`validators.validate` showed that `json_structure_v1` returned `PASS` on all
10 structured-extraction observations that the benchmark oracle recorded as
strict failures.

The cause was a silent degradation. The required-key extractor was:

``` text
(?:required keys?|keys?)\s*[:=]\s*([\w, ]+)
```

The frozen prompts say `Required keys exactly: city, temperature_c,
condition`. The word `exactly` sits between `keys` and the colon, so the
pattern captured nothing, `required` became `[]`, and the key check was
skipped entirely. The validator then fell through to "did this parse as
JSON" and reported `PASS`.

The defect is not principally the regex. It is that a validator could
report `PASS` on a materially weaker guarantee than its name asserted, and
left no trace of having done so: `detail` was `None` on the pass path, so
no run log could distinguish "three required keys checked" from "no keys
checked".

This is the exact failure the project's measurement rules exist to prevent:

> Never allow a weak validator to support a stronger claim than it measures.

### Why the benchmark did not catch it

The benchmark oracle compares against frozen expected values and never
calls `validators.validate`. The live router calls `validators.validate`
and never sees an expected value. The two paths had drifted apart with no
test comparing them. The 200 OOS observations therefore measured a
validation layer the router does not use.

### Second finding: inconsistent fence normalization

`extract_structured` stripped one outer ```json fence; the `format` JSON
path called bare `json.loads`. Consequently `oos_json_server` was rejected
by the live validator — but for the wrong reason. The fence broke the
parse; the actual defect was the port emitted as the string `"8443"`. The
same output unfenced passed.

### Changes made

1. `required_keys()` separates *declaration* from *extraction*. A prompt
   that mentions keys but whose key list cannot be parsed now fails closed
   with the explicit reason `REQUIRED_KEYS_UNPARSED` and escalates, rather
   than passing on a degraded check.
2. Every applicable pass records the keys actually checked
   (`CHECKED_KEYS=...` plus a `checked_keys` field), and a pass on a prompt
   with no key specification is labelled `NO_KEY_SPECIFICATION`.
3. One outer JSON fence is now stripped identically on both the
   `extract_structured` and `format` JSON paths.
4. `MISSING_REQUIRED_KEYS` names the missing keys, and a non-object JSON
   value under a key requirement gets its own `NOT_A_JSON_OBJECT` code.
5. `ValidationResult` carries `value_types_checked`, which is `False`
   everywhere, because no current validator has an explicit deterministic
   schema.
6. `_normalize_structured_json` is retained as an alias with identical
   behaviour so the frozen benchmark harness is untouched.
7. Regression tests in `tests/test_validator_scope.py` use the verbatim
   frozen prompts and outputs for `temperature`/`temperature_c`, numeric
   `42`, and numeric `8443`.

### Measured effect, including the part that got worse

Against the frozen local evidence, false accepts among observations the
fine policy routed locally:

``` text
before: 10   (5 oos_extract_weather, 5 oos_extract_device)
after:   9   (5 oos_extract_device, 4 oos_json_server)
```

Newly rejected correct outputs: 0.

The five `oos_extract_weather` false accepts are genuinely fixed: the wrong
key name is now caught. The four `oos_json_server` observations moved the
other way. They were previously rejected only because the fence broke the
parse. Removing that accident exposes that the validator never had any
means of catching a string-typed port.

The headline count barely moves, and that is the honest result. The
underlying limitation — no value-type checking — is unchanged and was never
fixable without a schema. What changed is that the validator no longer
claims more than it checked. A `PASS` that was silently worthless is now
either a `FAIL` or a `PASS` that discloses its own scope.

### Standing consequence

The remaining nine are all value-type defects. Closing them requires an
explicit deterministic schema per task, supplied to the validator rather
than inferred from prompt prose. Until such a schema exists, a local
`LOCAL_ACCEPTED` on a structured-extraction task establishes required-key
presence and JSON syntax only, and must not be read as task correctness.

Recorded gap, not yet addressed: `router.classify()` has no `classification`
task class, so `validate()` returns `NOT_APPLICABLE` for sentiment and
priority prompts. The capability family with the worst measured local
performance currently has no deterministic gate at all.

---

## 2026-08-27 – 2026-08-28 — Local Model Scaling comparison v1

### Objective and frozen design

Measure how capability and latency changed from Gemma 3 270M to 1B and 4B on
the same frozen out-of-sample suite, without changing tasks, repetitions,
strict oracle, routing thresholds, or post-generation gate definitions.

- Benchmark: 40 tasks × 5 repetitions = 200 observations per model
- Frozen 270M baseline: 200 observations
- New execution: 1B and 4B, 200 observations each
- Total comparison: 600 observations
- No LLM judge, semantic repair, or retry
- Benchmark SHA-256:
  `6e255b2d44599f49a1cda82f989b110a015c16c55da54ea6501f4b8cb18fa295`
- Plan SHA-256:
  `97359083cc1f4b2352ea383e02076cc8ba6170336499d745be4f15742bf98363`
- Pre-execution amendment SHA-256:
  `f10c2a890a8e543e97bb80f53a8dabcbe3d5633caeafc40fe3cfef8bcbace71f`

The execution package was committed at `2538ac9` before either new model run.
The six canonical evidence and analysis outputs were committed together at
`8a8b459`. The independent audit was later merged through PR #2.

### Strict result

| Model | Strict passes | Pass rate | Change from 270M |
|---|---:|---:|---:|
| Gemma 3 270M | 78/200 | 39.0% | baseline |
| Gemma 3 1B | 99/200 | 49.5% | +10.5 percentage points |
| Gemma 3 4B | 158/200 | 79.0% | +40.0 percentage points |

Paired against 270M, 1B gained 41 passes and lost 20, for a net gain of 21.
4B gained 94 and lost 14, for a net gain of 80. The improvement was therefore
large but not monotonic at every paired observation or task.

### Post-generation gate result

| Model | Gate survivors | False accepts | Correct outputs rejected |
|---|---:|---:|---:|
| Gemma 3 270M | 176/200 | 98 | 0 |
| Gemma 3 1B | 198/200 | 100 | 1 |
| Gemma 3 4B | 196/200 | 42 | 4 |

The larger model materially improved strict correctness, but the live gates
did not establish correctness. At 4B they still accepted 42 strict failures
and rejected four correct outputs. The validators were principally
shape/health gates, and some frozen task classes had no applicable validator.

Resident 4B median latency was approximately 4.27 seconds. This establishes a
real local accuracy–latency frontier on the measured ProDesk, not a universal
model-size rule and not an energy result.

### Preserved outputs

| Artifact | SHA-256 |
|---|---|
| `benchmark_runs_scaling_gemma3_1b_v1.jsonl` | `a3bde560ccf875658f9129c3eaa321b51c6c29f3f5a7096d9a97eca070310622` |
| `benchmark_summary_scaling_gemma3_1b_v1.json` | `bcddf854832a83ca6a04d2dbc633877cadea68567d7b934b900a4172cccc58ab` |
| `benchmark_runs_scaling_gemma3_4b_v1.jsonl` | `c0576396252f39523840ca1d970648a84ec03960ca746451a10c0ef83b6cb676` |
| `benchmark_summary_scaling_gemma3_4b_v1.json` | `1cc8daec80df9d443f39d2d95040bcfe325dc91a0531ecf1cd9dacf16159d4a3` |
| `local_model_scaling_v1.json` | `e93fc2be593256ffce0e7f5dcd587a21c7916d6611651dc1c626c285beb7e0ca` |
| `local_model_scaling_v1.csv` | `24c2bcec0110475f033329015d4fbca051116af1656ca83f61dbe320d62371ab` |

Audit: `LOCAL_MODEL_SCALING_V1_AUDIT.md`

- SHA-256:
  `ed70eb18229c2a5aadab1999ae5855406ff202ccea026ff0372311409608f1ee`

### Decision

Do not choose a local tier from model accuracy alone. Model capability,
resident latency, gate coverage, and the cost of false acceptance are separate
axes. The immediate problem exposed by scaling was validator capability, not
the absence of another model size.

---

## 2026-08-28 – 2026-08-31 — Validator Contract Replay v1

### Objective and scope

Retrospectively replay all 600 frozen local observations through explicit
deterministic task contracts and ask how many baseline false accepts those
contracts would have caught. No model or network call was made.

The experiment deliberately separated:

1. raw contract conformance;
2. operational baseline/counterfactual gate survival; and
3. frozen-oracle correctness.

The contracts could not receive expected answers, oracle correctness,
normalized output, or recorded benchmark-validator results.

### Frozen chain

| Role | Commit |
|---|---|
| Plan | `99927cf` |
| Implementation, contracts and tests | `c1fb5e0` |
| Canonical JSON/CSV results | `0cbb019` |
| Audit | `36c332b` |
| Merge to main | `b8286b8` |

| Artifact | SHA-256 |
|---|---|
| Plan | `ac7cb2ee4b47ee07c4a0a63b122d56ce47d49dffb88ff82e19fd9a32d638edf0` |
| Contract file | `ea585eaf7775426ca9d58e8b8276a7bc18d7789545f84bb370aae6ac4ce6a1f0` |
| Canonical JSON | `45c4a04438adc1761de54f130b231b562c5b60c14fcfd9a75c3f90b7761a05ed` |
| Canonical CSV | `d33b0e92f7984893f4ea936d18a960ae35bbbc51a1cdaabc559bc086d4a33ad0` |
| Audit | `68bdf9f47b76938ac56b2bb02dc4f754158cc2d8ca7374b4dfc3465df0280f42` |

### Result

| Scope | Baseline false accepts | Caught | Remaining | Newly rejected correct |
|---|---:|---:|---:|---:|
| Gemma 3 270M | 98 | 61 | 37 | 0 |
| Gemma 3 1B | 100 | 79 | 21 | 2 |
| Gemma 3 4B | 42 | 27 | 15 | 10 |
| **Overall** | **240** | **167** | **73** | **12** |

The contracts caught 167 of 240 retained baseline false accepts (69.6%).
Counterfactual survivors fell from 570 to 391 and counterfactual false accepts
fell from 240 to 73. No incorrect observation rejected by the baseline gate
was newly admitted.

### What the aggregate concealed

**Classification.** All 150 sentiment/priority outputs used permitted labels,
but 56 were oracle-incorrect. Permitted-label conformance is not semantic
correctness. These 56 cases account for most of the 73 remaining false
accepts.

**Ambiguous server port.** The frozen `oos_json_server` contract accepted both
numeric `8443` and string `"8443"`, because the prompt did not specify the JSON
type. Nine false accepts therefore remained across the three models, including
all five 4B observations. Tightening the type after seeing the outcomes would
reverse the frozen `TYPE_UNSPECIFIED_BY_PROMPT` ruling.

**Transformations.** Executable exact contracts caught all 62 baseline false
accepts in the transformation family, but also rejected all 12 newly rejected
correct outputs. Each differed from the computed result only by one trailing
newline. The strict raw-output contract and the benchmark oracle had different
whitespace semantics.

### Interpretation boundaries and procedural disclosure

The contracts were designed after the model evidence existed, although the
plan and contract file were frozen and hashed before the canonical replay.
The 69.6% catch rate is therefore retrospective evidence about these 600
observations, not an unbiased prospective estimate for unseen work.

A discarded pre-commit test version briefly exercised internal write mode
against the real frozen evidence using temporary paths. No canonical output
was retained from that execution. The canonical result was produced only
after implementation commit `c1fb5e0`; the deviation is disclosed in the
audit rather than omitted.

Audit: `VALIDATOR_CONTRACT_REPLAY_V1_AUDIT.md`

### Decision and next boundary

Explicit deterministic contracts materially improve acceptance reliability
where the task supplies checkable structure or an executable operation. They
do not solve semantic classification, and exact contracts can reject correct
outputs when their normalization differs from the benchmark.

The next capability claim must be prospective: freeze contracts before
collecting a fresh suite. Classification needs either a separately evaluated
deterministic semantic classifier or escalation; permitted-label validation
alone must never be presented as correctness. Any numeric-only server-port
contract belongs in a successor specification rather than a post-hoc change.

---

## 2026-08-31 – 2026-09-01 — Prospective Contract Validation v1/v2

### Objective

Test prospectively specified deterministic output contracts as an additional
gate on top of the Adaptive Router's legacy validator and telemetry gate.

The primary question was:

> When the legacy router gate accepts an LLM output that is actually wrong,
> how often can a deterministic contract catch that false accept?

Unlike Validator Contract Replay v1, the tasks, prompts, contracts,
implementation and analysis procedure were frozen before the canonical V2
model outputs existed.

The experiment used:

* Gemma 3 270M, 1B and 4B
* 40 tasks per model
* 5 repetitions per task
* 200 observations per model
* 600 observations overall
* temperature 0
* maximum 256 output tokens
* no retries
* no prompt repair
* no skipped failures
* no model or stratum interleaving

The four cohorts were:

1. A — structural schema;
2. B — format conformance;
3. C — label conformance, reported separately; and
4. D — deterministic execution, reported separately as bypassable work.

The primary A+B estimand contained 20 tasks × 5 repetitions × 3 models =
300 observations.

### V1 execution incident

V1 was halted after completing the 270M stratum because the frozen runner
contained a protocol-instrument contradiction.

Every standalone model invocation required all canonical output paths to be
absent. The subsequent 1B invocation therefore failed because the legitimate
completed 270M files already existed.

V1 was formally classified:

> PARTIAL / EXECUTION HALTED DUE TO FROZEN PROTOCOL-INSTRUMENT CONTRADICTION

The completed V1 270M evidence was sealed and retained. It was not used to
tune V2.

V2 used new task IDs, prompts, literals and oracle values.

### V2 state-machine correction

V2 replaced the contradictory preflight with a frozen monotonic state machine:

```text
EMPTY
  ->
270M_COMPLETE
  ->
1B_COMPLETE
  ->
4B_COMPLETE
  ->
ANALYZED
```

Before a later stratum could run:

* every previous stratum had to exist;
* every previous stratum had to authenticate;
* completed strata were immutable;
* current and future outputs had to be absent; and
* partial files blocked execution.

A completed canonical stratum could not be overwritten, appended, resumed or
rerun.

The real canonical experiment successfully traversed:

```text
EMPTY -> 270M_COMPLETE -> 1B_COMPLETE -> 4B_COMPLETE -> ANALYZED
```

The specific V1 failure mode was therefore eliminated prospectively rather
than repaired after observing V2 results.

Focused V2 tests passed 23/23. The synthetic dry-run produced 600 rows while
making zero generation requests and creating zero canonical outputs. The
critical synthetic transition from `270M_COMPLETE` to the 1B preflight passed.

### Frozen chain

| Role                           | Commit                                     |
| ------------------------------ | ------------------------------------------ |
| V1 design freeze               | `9021d4b2c51d05f247c7d3f04c087a62ad789d03` |
| V1 implementation freeze       | `34f5f1f3451524325d98fb8d672fd03baebb8747` |
| V1 halted results and incident | `5837f2a8b8bd0ead1a21b9af231d8ecfec2902db` |
| V2 design freeze               | `d7de1d5eeab6c3a3fc58554c46e1fa68388c0136` |
| V2 implementation freeze       | `fb2d68f3c18dc080f276151386b8a92878701c91` |
| V2 canonical results freeze    | `e84a7a21d9e492d4e562d2ef9f4973caef8c2136` |

V2 frozen design hashes:

| Artifact                                     | SHA-256                                                            |
| -------------------------------------------- | ------------------------------------------------------------------ |
| `PROSPECTIVE_CONTRACT_VALIDATION_V2_PLAN.md` | `5eb789d210360e5ade44755cfdc3a1e54f3f67f08d95f3f11a66da33a0a62528` |
| `benchmark_prospective_contract_v2.json`     | `9932a510ed5592801b8a2bc3ab4cc3dbbebd3042a3b434fe6d683e48daf50e27` |
| `validator_contracts_prospective_v2.json`    | `cfbb36c1d9c3dc2ecc755348ffc9e4ca620d56220501b0879580a0f4d6868007` |

### Primary result

All 300 primary generations completed successfully.

| Stage                         | Accepted | Correct | Incorrect |
| ----------------------------- | -------: | ------: | --------: |
| Legacy baseline gate          |      274 |      99 |       175 |
| After deterministic contracts |      130 |      99 |        31 |

The prospective contracts caught 144 of the 175 baseline false accepts:

```text
144 / 175 = 82.2857%
```

Primary false-accept catch rate:

```text
82.3%
```

No baseline-correct survivor was rejected:

```text
0 / 99
```

No incorrect output rejected by the baseline gate was newly admitted.

The wrong-answer share among accepted outputs fell from:

```text
175 / 274 = 63.9%
```

to:

```text
31 / 130 = 23.8%
```

### Frozen bootstrap

The analysis used a deterministic 10,000-draw task-cluster bootstrap:

* namespace: `prospective_contract_validation_v2`
* seed: `20260901`
* 20 primary tasks sampled with replacement
* all five repetitions and all three model strata carried together
* SHA-256 counter sampler
* Hyndman-Fan Type 7 percentiles
* 2.5% and 97.5% bounds

The 95% interval for the primary false-accept catch rate was:

```text
63.9%–96.7%
```

All 10,000 draws were defined.

The historical retrospective result of 69.6% lies inside this interval.
The prospective experiment therefore supports replication of a large
false-accept reduction. It does not establish superiority, equivalence or
non-inferiority relative to the retrospective result.

### Result by model

| Model        | Primary correctness | Baseline false accepts | Caught | Remaining | Catch rate | Correct rejected |
| ------------ | ------------------: | ---------------------: | -----: | --------: | ---------: | ---------------: |
| Gemma 3 270M |              10/100 |                     80 |     70 |        10 |      87.5% |                0 |
| Gemma 3 1B   |              25/100 |                     65 |     49 |        16 |      75.4% |                0 |
| Gemma 3 4B   |              70/100 |                     30 |     25 |         5 |      83.3% |                0 |

Increasing model size materially reduced the underlying error burden:

```text
270M: 10% correct
1B:   25% correct
4B:   70% correct
```

Deterministic contracts nevertheless caught false accepts at all three model
sizes.

No model-specific significance test was preregistered. The differences between
the three catch rates must not be described as statistically meaningful without
a new explicitly defined analysis.

### Result by primary contract type

| Contract type   | Baseline false accepts | Caught | Catch rate |
| --------------- | ---------------------: | -----: | ---------: |
| Bullet format   |                     45 |     45 |       100% |
| Label format    |                     60 |     59 |     98.33% |
| JSON format     |                     35 |     25 |     71.43% |
| Structured JSON |                     35 |     15 |     42.86% |

By primary cohort:

| Cohort             | Baseline false accepts | Caught | Remaining | Catch rate |
| ------------------ | ---------------------: | -----: | --------: | ---------: |
| Format conformance |                    105 |    104 |         1 |     99.05% |
| Structural schema  |                     70 |     40 |        30 |     57.14% |

The contracts were strongest when incorrect output created an observable
format or structural violation. They were weaker when an incorrect answer
could still satisfy the declared schema.

No baseline-correct survivor was rejected in any primary contract type.

### C — semantic boundary

Label conformance was reported separately from the primary result.

| Observations | Oracle-correct | Baseline false accepts | Caught | Remaining |
| -----------: | -------------: | ---------------------: | -----: | --------: |
|          150 |            100 |                     50 |      5 |        45 |

Catch rate:

```text
5 / 50 = 10%
```

All 45 remaining errors were wrong-but-permitted labels.

A permitted-label contract can establish whether an output belongs to the
allowed label set. It cannot establish which permitted label is semantically
correct.

This was an intended boundary condition and prevents the primary finding from
being presented as a general solution to semantic correctness.

### D — deterministic bypass

Deterministic execution was also reported separately from the primary result.

| Observations | Oracle-correct | Baseline false accepts | Caught | Remaining |
| -----------: | -------------: | ---------------------: | -----: | --------: |
|          150 |             15 |                    135 |    135 |         0 |

By construction, the deterministic executor and oracle compute the same
function, so their exact agreement carries no information about validator
effectiveness. The cohort demonstrates that these mechanical transformations
are executable in code and should bypass generative inference.

D must not be folded into the primary contract-validator headline.

### Preserved canonical V2 outputs

| Artifact                                                     | SHA-256                                                            |
| ------------------------------------------------------------ | ------------------------------------------------------------------ |
| `benchmark_prospective_contract_v2_gemma3_270m.jsonl`        | `ff99425c76877758971784db03b9943c49ee9aa94b03034b112bfeb74ad2ef1e` |
| `benchmark_prospective_contract_v2_gemma3_270m_summary.json` | `bc79ab6594b85e81319fda75a6a6c7832740997d423c7d042b58d74adb1d2d6b` |
| `benchmark_prospective_contract_v2_gemma3_1b.jsonl`          | `51ef79b72e4ac02d2aa12b039c606550978dc87d8df15069a9f6a93356ab7052` |
| `benchmark_prospective_contract_v2_gemma3_1b_summary.json`   | `a5c80d6c2b5780f5296309df3766c97f755ca43487df2cedcec4091376bdff90` |
| `benchmark_prospective_contract_v2_gemma3_4b.jsonl`          | `a9102caa11242cb275f3956e26daddd0e3be5f6f2fbae47533c8375289de9c18` |
| `benchmark_prospective_contract_v2_gemma3_4b_summary.json`   | `e95efa983d4e0f6fc3db4cf23633062b517b4fbe60aa7a3fa8a7845045f3b8ca` |
| `prospective_contract_validation_v2_analysis.json`           | `c6d5dda2398072ee1f6c8ab0a539672ee321edf0d7013b80202ffb6c0379e159` |
| `prospective_contract_validation_v2_analysis.csv`            | `a8f35a6ddd4dfddeb4ceecc1da8894c6e49e1b4e0db37b1935a07d9910a1c995` |

These canonical artifacts are sealed. They must not be modified or rerun.

### Architectural interpretation

The experiment supports a three-layer Adaptive Router architecture:

1. **Model capability** reduces how often the model is wrong.
2. **Deterministic contracts** reduce how often observable wrong outputs are
   accepted.
3. **Deterministic execution** bypasses the model for work ordinary code can
   perform exactly.

Increasing model capability and deterministic contract validation are
complementary controls. Neither substitutes for the other.

### Interpretation boundaries

The experiment does not establish that:

* contracts make outputs 82.3% correct;
* deterministic contracts solve semantic correctness;
* the prospective result is significantly better than the historical 69.6%;
* model-specific catch rates differ significantly;
* zero observed correct rejections proves that the true rejection rate is zero;
* contracts reduce cost or energy per successful task; or
* the router can yet select the best contract for arbitrary unseen work.

The evidence is limited to three sizes of one local model family, 20 primary
constructed tasks, five repetitions per task and temperature-zero generation.
The task-cluster interval is consequently broad.

### Decision and next phase

Prospective Contract Validation V2 is complete.

No further canonical model execution is required, and no canonical evidence or
analysis artifact is to be changed.

The next phase is public research communication:

* concise methodology;
* experiment lineage;
* result graphs;
* architectural implications;
* semantic-boundary and deterministic-bypass findings;
* limitations; and
* reproducibility references.

A self-contained public case-study draft has been prepared outside the
canonical experiment. It is not part of the V2 evidence freeze. Before any
repository or public release, every displayed count, percentage, interval,
filename and hash must be checked byte-for-byte against the sealed canonical
analysis artifacts.

No new model experiment should begin until its intended research question has
been explicitly defined.

---

## 2026-09-02 — Repository repair and measured paired routing replay v1

### V1 regression repair

An external repository review reproduced all published Prospective Contract
Validation V2 headline figures from the raw JSONL, then identified one
permanent failure in the full test suite.

The V1 dry-run test still expected a successful empty-output preflight after
the halted 270M evidence had been sealed in the repository. The frozen V1
runner correctly refused those existing canonical paths, so the test encoded
the same protocol-instrument contradiction documented in
`PROSPECTIVE_CONTRACT_VALIDATION_V1_EXECUTION_INCIDENT.md`.

PR #7 replaced that impossible expectation with a regression test asserting
that:

- the sealed V1 270M evidence blocks the superseded dry run;
- both canonical filenames appear in the failure; and
- no generation request occurs.

The repair did not modify V1 semantics or any sealed evidence. The same PR
tightened the public V2 case study by stating that Cohort D executor/oracle
agreement is exact by construction, identifying structured JSON as the source
of 20 of 31 remaining primary false accepts, and qualifying the 0/99 observed
correct-rejection result.

Merge commit: `857d6db`

Full repository result after the repair: 256 tests passed.

### Measured replay objective

Replace Routing Simulation Zero v1's uniform assumed remote-success rates with
the 150 paired outcomes actually measured for Gemma 3 270M and OpenRouter Luna.
No model or network request was made.

| Input | SHA-256 |
|---|---|
| `benchmark_runs_simzero_v2.jsonl` | `5637130c56894a0263c534bb87c5037901f0e535df28e658f68d5e85c03f7f6e` |
| `benchmark_runs_openrouter_luna_v1.jsonl` | `341d203f34f3789e489329030895970e719483334e42d2ac144080516e3c0405` |

All 150 task/repetition keys paired exactly. The committed implementation used
for canonical output was `773a63333bfcce031b991ae24ebc3615cf60b6ff`.
The two result files were committed together at `120df2b`.

### Paired overlap

| Interpretation | Both correct | Local only | Remote only | Neither | Oracle selector ceiling |
|---|---:|---:|---:|---:|---:|
| Strict | 66 | 0 | 62 | 22 | 128/150 |
| Audited | 69 | 2 | 74 | 5 | 145/150 |

Under the strict oracle, local correctness was a subset of remote correctness.
The two audited local-only observations corresponded to remote transport
failures, not a demonstrated local capability advantage.

### Policy result

| Interpretation | Policy | Passes | Remote calls | Reported remote cost | Median selected time |
|---|---|---:|---:|---:|---:|
| Strict | Always local | 66/150 | 0 | $0 | 262.133 ms |
| Strict | Always remote | 128/150 | 150 | $0.0054320 | 1,847.455 ms |
| Strict | Coarse class | 116/150 | 75 | $0.0027282 | 966.929 ms |
| Strict | Fine capability | 125/150 | 75 | $0.0024892 | 990.314 ms |
| Audited | Always local | 71/150 | 0 | $0 | 262.133 ms |
| Audited | Always remote | 143/150 | 150 | $0.0054320 | 1,847.455 ms |
| Audited | Coarse class | 131/150 | 75 | $0.0027282 | 966.929 ms |
| Audited | Fine capability | 140/150 | 75 | $0.0024892 | 990.314 ms |

At the same 75-call budget, fine routing gained nine passes over coarse routing
under both interpretations. Relative to always remote, fine routing used 50%
fewer remote calls, reduced recorded remote cost by approximately 54.2%, and
lost three passes, or 2.0 percentage points.

The latency values replay one selected route and do not represent a live
local-first fallback. Reported OpenRouter cost is not an energy measurement.

### Preserved outputs

| Artifact | SHA-256 |
|---|---|
| `routing_simulation_measured_v1.json` | `8eb3a3514e544d10594bf0fd82223293347340c4619400acaa7e9e20a41622ed` |
| `routing_simulation_measured_v1.csv` | `8e2d6ef34678840390bd7ca36e7c163644e6fa634d33b3427731455eb2713d53` |

Result document: `ROUTING_SIMULATION_MEASURED_V1.md`

### Decision

The measured replay is promising enough to continue but does not validate the
270M fine policy for deployment. It is in-sample with respect to local
capability selection and omits the later scaling, contract, and deterministic
executor components.

The next product phase is an explicit end-to-end router design combining direct
deterministic execution, an empirically selected local tier, task contracts,
OpenRouter escalation, and defined remote failure handling. That complete
policy requires a fresh prospective evaluation of final user-visible outcomes.
---

## 2026-09-02 — Runtime v0.2 contract-routing product slice

### Objective

Turn the accumulated routing, scaling, contract-validation and deterministic-
executor evidence into a first usable runtime slice. This was product
implementation, not a new benchmark and not a claim that the complete router
policy is deployment-ready.

Branch: `feature/runtime-v0.2-contract-routing`

Base commit: `e986714`

### Implemented boundary

- Added strict `runtime_request_v1` request documents.
- Added exact-key and declared-type JSON contracts, bullet and label-format
  contracts, and remote-only classification-label contracts.
- Added allowlisted deterministic operations that bypass both Ollama and
  OpenRouter.
- Changed legacy validation to fail closed: `NOT_APPLICABLE` now escalates
  instead of accepting local output.
- Applied explicit contracts to final successful remote responses as well as
  local responses. A nonconforming final response is withheld under
  `REMOTE_CONTRACT_FAILED`.
- Added bounded OpenRouter retries for timeouts, connection failures, HTTP
  408/429 and HTTP 5xx. Authentication/client failures and malformed success
  responses are not retried.
- Changed the checked-in remote model from the unusable `CHANGE_ME` placeholder
  to the measured `openai/gpt-5.6-luna` model.
- Aligned live Ollama generation with the frozen prospective settings:
  temperature zero, 256 maximum output tokens and persistent residency.
- Aligned JSON outer-fence normalization with Prospective Contract Validation
  V2.
- Added end-to-end `decision.total_ms` telemetry without logging prompts,
  answers or deterministic source literals.

### Verification

Final pre-PR local result:

```text
14 focused runtime-contract tests passed
295 full repository tests passed
suite_exit=0
```

The seven pre-existing untracked audit/review artifacts were not staged,
modified or deleted.

### Bounded live smoke observations

These were ordinary live checks against the development branch. Their
`runs.jsonl` records remain local and uncommitted; they are not canonical
benchmark evidence.

| Path | Visible result | Route/provider time | Cost | Interpretation |
|---|---|---:|---:|---|
| Legacy unknown prompt | exact requested text | Luna 1,410 ms | $0.0000194 | Direct remote path, one attempt |
| Initial structured request | correct remote JSON after local parse rejection | local 7,085 ms + remote 2,271 ms | $0.0000418 | Safety worked, but local-first fallback imposed at least 9.36 s provider time |
| Aligned structured request | fenced JSON with `name` and `count` | 714 ms end to end; local 569 ms | $0 | Local contract path, no remote call |
| Classification contract | `positive` | 1,445 ms end to end; Luna 1,306 ms | $0.0000128 | Direct remote; final label-membership contract passed |

The aligned structured output visibly matched the supplied example, but the
runtime gate established only exact keys and JSON value types. It did not
establish semantic truth. Likewise, label membership does not establish that
the selected label is semantically correct.

The large difference between the two local structured runs is not attributed
to one cause. Residency/warm state, generation settings and contract
normalization changed between them. These smokes were not a controlled paired
experiment.

### Development incidents before merge

One remote edit inserted a literal `\\n` into Python source and prevented the
new modules from importing. Focused execution exposed it; commit `c5e7f2e`
restored valid syntax.

End-to-end latency instrumentation initially referenced `time.perf_counter()`
without importing `time`. The live request aborted before metrics collection,
model calls or logging. Commit `17d6a77` added the import, and router tests
require `decision.total_ms` on every recorded route.

A new regression test then showed that uppercase permitted-label declarations
were not rejected by the request schema. Commits `0af6d17` and `49e80ab`
closed that boundary and added malformed nested-value cases.

None of these defects reached `main`, altered sealed evidence or produced a
canonical result.

### Decision and next boundary

Runtime v0.2 now demonstrates three functioning user-visible paths:
deterministic execution, contract-gated local inference and contract-checked
OpenRouter routing. The slice is suitable for pull-request review.

It is not yet a validated adaptive policy. In particular, structured JSON can
contain semantically wrong but schema-conforming values, and local-first
fallback can be much slower than direct remote routing. After merge, the next
phase must define and freeze the automatic pre-routing policy, then evaluate
the assembled runtime prospectively on fresh tasks. Percentages from earlier
unpaired suites must not be combined as if they were observations from this
runtime.

---

## 2026-09-02 – 2026-09-03 — Runtime v0.2 prospective evaluation v1

### Objective and frozen boundary

Evaluate the released v0.2 product runtime end to end on fresh,
deterministically scored requests. The primary question was whether the
assembled runtime returned correct final user-visible results while reducing
OpenRouter use relative to always-remote execution.

The suite contained 40 tasks with three repetitions each:

| Cohort | Tasks | Runtime observations | Runtime path |
|---|---:|---:|---|
| Deterministic | 10 | 30 | Python executor; neither provider |
| Structural JSON | 12 | 36 | Local first; contract-gated fallback |
| Line format | 8 | 24 | Local first; contract-gated fallback |
| Classification | 10 | 30 | Direct OpenRouter |
| **Total** | **40** | **120** | |

Each of the 90 generative observations retained one local and one remote
provider output. The actual runtime output supplied an arm where possible and
only the missing provider arm was run as a control. Canonical execution
therefore made exactly 90 logical Ollama calls, 90 logical OpenRouter calls and
30 deterministic executions. There were no experiment-level retries,
replacement tasks or skipped failures.

Frozen identities:

| Item | Identity |
|---|---|
| Released runtime | tag `v0.2.0`, commit `307a47389fea10df38623bc2f238a14a11081269` |
| Execution implementation | `18b04a27a64dbd8fffa841d36be9394285562610` |
| Local model | `gemma3:270m`, Q8_0 digest `e7d36fb2c3b3293cfe56d55889867a064b3a2b22e98335f2e6e8a387e081d6be` |
| Remote model | `openai/gpt-5.6-luna` |
| Plan SHA-256 | `d051be7261d708d3adef7f807b8899ca02b88c11531e4f9b3e28eb4ef3c3de98` |
| Benchmark SHA-256 | `384a64905d6bee062a51444442752737911d2c5c5b96a14eba0164a35c7c8acb` |
| Config SHA-256 | `0ca3fb1cae7ae78798ff9566f72fe3a70bf45c0d5f184acc1360ee96c0d44522` |

Before execution, 22 focused tests and all 317 repository tests passed. The
synthetic dry run exercised all 120 observations, 90 synthetic local calls and
90 synthetic remote calls while making zero provider requests and creating
zero repository outputs. The metadata-only preflight authenticated the
revision, input hashes, provider identities and empty output state without
making a generation request.

### Canonical execution

The one-shot execution completed successfully with exit status zero:

| Measure | Result |
|---|---:|
| Runtime observations | 120 |
| Final outputs correct | 117/120 |
| Accepted errors | 3 |
| Withheld outputs | 0 |
| Local logical calls | 90 |
| Remote logical calls | 90 |
| Remote HTTP attempts | 90 |
| Internal remote retries | 0 |
| Total reported remote-control cost | USD 0.0032856 |

The evidence was committed at `8509d2b`; the canonical analysis was committed
separately at `487e6b3`.

### Generative policy result

The 30 deterministic observations were all correct and made no provider call.
They demonstrate the released bypass path, not model routing or validator
effectiveness.

For the 90 generative observations:

| Policy or provider | Correct | Remote calls | Median time |
|---|---:|---:|---:|
| Released v0.2 runtime | 87/90 | 69 | 2,316.095 ms |
| Paired always local | 36/90 | 0 | 539.214 ms |
| Paired always remote | 90/90 | 90 | 1,948.776 ms |

Provider overlap was:

| Both correct | Local only | Remote only | Neither |
|---:|---:|---:|---:|
| 36 | 0 | 54 | 0 |

Local correctness was therefore a strict subset of remote correctness in this
suite. The runtime avoided 21 remote calls but lost three correct results
relative to always remote. The task-cluster bootstrap used 10,000 frozen
SHA-256-defined draws with zero undefined draws. Its 95% interval was 90%–100%
for runtime correctness and -10 to 0 percentage points for runtime minus
always-remote correctness.

Actual runtime remote calls reported USD 0.0024438, USD 0.0008418 less than
the paired always-remote total, a reduction of approximately 25.6%. This is
reported provider cost only. Local energy and local monetary cost were not
measured.

The runtime median was about 367 ms slower than the paired direct-remote
median. This is consistent with local-first failures paying local work before
fallback, but the difference between medians is descriptive and is not a
paired latency estimate.

### Where the policy worked and failed

| Cohort | Runtime correct | Local accepted | Remote calls | Accepted errors |
|---|---:|---:|---:|---:|
| Structural JSON | 36/36 | 18 | 18 | 0 |
| Line format | 21/24 | 3 | 21 | 3 |
| Classification | 30/30 | 0 | 30 | 0 |

All three accepted errors were `bullet_format` outputs. The local provider
was oracle-incorrect on all 24 line-format observations, but three wrong bullet
outputs passed the deterministic shape contract and were returned. The
`label_format` gate rejected all 12 local outputs and escalated them.

Structural JSON was the only measured local-first cohort that saved remote
calls without losing correctness: 18 of 36 outputs were accepted locally and
all 36 final results were correct. This does not establish semantic JSON
correctness generally; the contracts can still accept wrong values that have
the declared keys and types.

Classification routed directly remote and was correct on all 30 observations.
Although the paired local control happened to be correct on 18, label
membership cannot determine which permitted label is semantically correct, so
the runtime did not use those local outputs.

### Preserved artifacts

| Artifact | SHA-256 |
|---|---|
| `runtime_v0_2_prospective_v1_runs.jsonl` | `a4554f6df094f05a7a4dbd19e260f60a09d6a725405117f8585343b1e6a9f3c5` |
| `runtime_v0_2_prospective_v1_router_telemetry.jsonl` | `ff8088c218ec261c3d51789207b9ec2ab70415384533ae8dee93c23f3c6fe6e6` |
| `runtime_v0_2_prospective_v1_summary.json` | `4157d30e5e92cc495d4aa6309565a06c50d4e2d1cbf1f3435fac8d49f4e979db` |
| `runtime_v0_2_prospective_v1_analysis.json` | `b901a005e0e6e760e41648a194f8c8be659de218b9caef8a51ba114e83b5b848` |
| `runtime_v0_2_prospective_v1_analysis.csv` | `7d5504530d2f2840544f351458b162fb004d59a39d065f8c468fd7f052ce87b9` |

These outputs are sealed and must not be modified, regenerated or used to tune
a claim about this same prospective suite.

### Procedural disclosures

Before the first provider request, an accidental command-output footer was
removed from the plan, an incorrect frozen config hash caused a fail-closed
test and was corrected, and metadata preflight environment loading was fixed.
Focused regression tests were added. None of these pre-execution incidents
created canonical output or called a provider.

After evidence was sealed, the analysis program was invoked without
`--write` under the mistaken assumption that this was a dry run. That
invocation actually created the two canonical analysis files. A subsequent
`--write` invocation correctly refused to overwrite them with
`ANALYSIS_ALREADY_EXISTS`. The files from the first successful invocation
were retained, hashed and committed without regeneration.

After the canonical outputs were committed, the full repository suite exposed
a lifecycle regression in
`test_metadata_preflight_makes_no_generation_request`. The test still required
the execution preflight to report `EMPTY`, although the now-sealed evidence
correctly makes that state impossible. PR #10 had already been opened when the
failure was observed. The test was split into a mocked-empty positive report
test and a repository-state regression test proving that sealed evidence raises
`OUTPUT_STATE_NOT_EMPTY` before model metadata lookup or either provider
generation function. The runner and all canonical artifacts remained
unchanged.

### Decision and next boundary

Runtime v0.2 is functioning software, but this prospective result does not
validate its local-first policy as a generally preferable default. In this
suite it exchanged three correct answers and higher median latency for 21
avoided remote calls and about USD 0.00084 in reported API cost.

No v0.2 thresholds, prompts or contracts are changed from these same outcomes.
A successor v0.3 should preserve deterministic bypass, retain direct remote
routing for semantic classification, and prevent unproven local acceptances
from reaching users. Candidate local paths should begin in shadow mode and
earn task-specific authority prospectively. The first concrete safety change
is to remove `bullet_format` from user-visible local acceptance; all measured
local bullet outputs were wrong despite three passing the shape contract.

Structural JSON remains a candidate for narrowly bounded local use because it
saved 18 remote calls without an observed final error here, but its contracts
establish shape and declared types rather than semantic truth. It requires
additional prospective evidence before a broader deployment claim.

---

## 2026-09-03 – 2026-09-06 — Runtime v0.3 safe-routing product boundary

### Objective

Convert the prospective v0.2 result into a safer default product policy. The
v0.2 runtime avoided 21 of 90 generative remote calls but returned three local
bullet-content errors that the shape contract accepted. The paired remote arm
was correct on all 90 generative observations. v0.3 therefore treats contract
conformance as a necessary output check, not sufficient authority to expose an
unproven local generation.

Branch: `feature/runtime-v0.3-safe-routing`

Base commit: `21d4b9f`

### Implemented boundary

- Generative runtime contracts now route to OpenRouter by default.
- Legacy tasks that were formerly local eligible also route remote under the
  checked-in policy.
- Deterministic executor requests continue to bypass both providers.
- `classification_labels` remains explicitly remote-only.
- Added stable reason `SAFE_REMOTE_POLICY` for generative requests retained on
  the authoritative remote path.
- Added `routing.allow_user_visible_local`, defaulting to `false`. The old
  local-first path remains available only as an explicit operator override for
  controlled comparison and rollback.
- Implemented actual opt-in shadow execution. A request must be selected by the
  deterministic sampler and both `shadow.enabled` and `shadow.execute` must
  be true.
- The remote result is fixed before shadow execution. Shadow output is never
  returned, supplied to OpenRouter, or written to telemetry. Only provider
  metadata and contract-conformance status are retained.
- Shadow failure or nonconformance cannot change or withhold the authoritative
  remote result.
- Local health and residency gates still apply before an enabled shadow model
  call. Shadow execution is synchronous and therefore adds measurement latency
  when enabled; it remains disabled in the checked-in configuration.

### Frozen-config lifecycle repair

The released v0.2 prospective instrument authenticated the mutable live
`config.json` directly. Adding the v0.3 policy field would therefore have made
the historical full-suite hash test fail even though the sealed evidence was
unchanged.

The exact v0.2 configuration bytes were preserved as
`config_runtime_v0_2_prospective_v1.json`. The historical instrument now
authenticates that immutable snapshot under the original SHA-256
`0ca3fb1cae7ae78798ff9566f72fe3a70bf45c0d5f184acc1360ee96c0d44522`.
No plan, benchmark, evidence, summary, or analysis artifact was modified.

The first full v0.3 suite then exposed a second compatibility boundary:
the preserved v0.2 file correctly omitted the new flag, while the v0.3 router
correctly interprets an absent flag as fail-safe remote-only. The historical
synthetic replay consequently made 90 remote calls instead of reproducing
v0.2's expected 30. The v0.2 runner now adds
`allow_user_visible_local=true` only to its in-memory replay configuration
after reading the authenticated bytes. A focused regression test requires both
the absent field in the frozen file and the explicit compatibility value in
memory. This changes neither the frozen hash nor production v0.3 policy.

### Bounded live smoke observations

These checks used the development branch and are not canonical benchmark
evidence.

| Path | Outcome | Provider behavior | End-to-end time |
|---|---|---|---:|
| Structured JSON, shipped configuration | Remote JSON passed exact-key/type contract | Remote authoritative; local not attempted; shadow not selected | 2,395.695 ms |
| Structured JSON, temporary forced shadow sample | Remote JSON remained authoritative; local shadow also passed shape/type contract | One remote call and one local shadow call; no shadow text logged | 3,591.143 ms |

The forced shadow observation recorded a resident 325,666,733-byte local model,
228.110 ms TTFT, 674.402 ms local total time and 53.509 tokens/second. Those
figures describe one warm live observation and establish no latency or
correctness distribution.

Both outputs visibly matched the example answer. The validators established
only exact JSON keys and declared value types; they did not establish semantic
truth.

### Final pre-PR verification

```text
24 focused v0.2 prospective compatibility tests passed
324 full repository tests passed
suite_exit=0
```

The preserved v0.2 configuration retained SHA-256
`0ca3fb1cae7ae78798ff9566f72fe3a70bf45c0d5f184acc1360ee96c0d44522`.
`git diff --check` passed. The seven pre-existing untracked audit and review
artifacts were not staged, modified or deleted.

### Decision and next boundary

v0.3 is a safety correction, not evidence that adaptive routing is solved.
The shipped runtime now provides useful deterministic execution and
contract-checked remote generation without exposing local candidates that have
not earned authority.

The next experimental step is prospective shadow collection on explicitly
defined task families. Any future user-visible local route must be justified by
fresh, paired evidence with task-specific correctness oracles, false-accept
limits, latency and cost accounting, and a precommitted promotion rule. Shape
contracts alone cannot promote a capability.

---

## 2026-09-08 — Runtime v0.3 structural-JSON shadow evaluation V1 halted

### Objective

Prospectively test whether `gemma3:270m` could earn narrowly bounded
user-visible authority for structural JSON while released runtime v0.3
continued to return the OpenRouter result. The frozen suite specified 40 fresh
tasks, three repetitions, paired remote and local-shadow arms, exact recursive
JSON oracles, and a zero-local-accepted-error promotion rule.

Branch: `experiment/runtime-v0.3-shadow-json-v1`

Design freeze: `2ad263e249b06127267e041fe51cd1a73250bf1d`

Execution implementation: `560be38853aeae60b1fdc4e04bf8d5c3436dfde6`

### Pre-execution verification

Nineteen focused tests and all 343 repository tests passed. The synthetic dry
run completed all 120 observations with 10,000 bootstrap draws, made zero
provider network requests, and created no repository output. Metadata preflight
authenticated the frozen plan, benchmark, config, implementation revision,
local model, remote model, and empty output state.

### Execution incident

The one-shot provider execution halted at observation 48 with
`PROVIDER_ARM_FAILURE`. It retained 47 completed paired rows and 48 router
telemetry rows. The failed observation was `select_06`, repetition 3.

The authoritative remote arm received HTTP 200 but recorded
`OPENROUTER_RESPONSE_INVALID`, with one attempt and no retry. The response ID,
finish reasons, usage, cost, and router metadata were absent. This establishes a
runtime response-schema failure but does not identify whether OpenRouter, an
upstream provider, an intermediary, or an unhandled legitimate response variant
was responsible.

The local shadow arm completed successfully and passed its structural contract.
The router nevertheless recorded `REMOTE_ERROR` and did not substitute the
shadow output. This is the intended remote-authoritative safety behavior.

Partial evidence was preserved at
`9dd9952ca9498f82d2e380b5e256bada6aafa3e9`:

| Artifact | Rows | SHA-256 |
|---|---:|---|
| `runtime_v0_3_shadow_json_v1_runs.jsonl.partial` | 47 | `a0611b82b1e28ccb992158631c7a15a5877b6b46dfa8b6323a0f8e3ab038ecf5` |
| `runtime_v0_3_shadow_json_v1_router_telemetry.jsonl.partial` | 48 | `0a087031de14ea823ba8f5ccd33e4be48fb8c388a0485a319df7a5871da4b289` |

No canonical result or analysis files were created. The partials were not
deleted, repaired, resumed, or promoted to canonical evidence.

### Decision and next boundary

V1 is **incomplete and promotion is blocked** under its precommitted stop rule.
The 47 completed rows are diagnostic evidence, not the planned 120-observation
effectiveness estimate. No local-model promotion or rejection claim is made
from them.

A successor must be a separately frozen V2 with fresh tasks. Its plan must
decide prospectively how malformed HTTP-200 remote responses are handled and
should consider a canonical failure manifest. V1 must not be rerun or resumed.
See `RUNTIME_V0_3_SHADOW_JSON_V1_EXECUTION_INCIDENT.md`.


## 2026-09-08 — Runtime v0.3 structural-JSON shadow V2 framing reconciliation

### Scope

After the V2 runner and analyzer were implemented but before any provider
generation request, a second framing review identified useful clarifications
around logical calls, HTTP attempts, fallback latency, and missing cost
metadata. Two attempted executions stopped at frozen-plan authentication after
the plan had been modified locally; both stopped before model or provider
generation. The uncommitted review was preserved at SHA-256
`16ce80fe9cc12b25f8cc38046238f462ef4d39fba77f27e2fac60fd097455256`
before the tracked files were restored.

### Reconciliation

- Completed evidence now requires exactly 120 local and 120 remote logical
  calls. Remote HTTP attempts are separately reconciled from `attempt_count`
  and must total 120..240; `retry_count` must equal `attempt_count - 1`.
- Counterfactual local-first latency is calculated per observation. A local
  contract pass uses local latency; a local failure or rejection uses local plus
  remote latency to represent sequential fallback.
- Promotion retains the authoritative remote-provider median as its latency
  comparator. Actual runtime latency includes synchronous shadow measurement
  overhead and is reported descriptively rather than used as the baseline.
- Successful remote results require finite reported cost. A failed provider
  result may have unavailable cost, as occurred in V1; it remains a measured
  outcome but consumes a frozen conservative USD 0.001 reserve. Reported and
  reserved costs remain separate, and their sum governs the USD 0.03 stop rule.
- Provider and decision latencies must be finite, non-negative, non-Boolean
  numbers. Primary denominators, logical calls, HTTP attempts, and analysis
  input artifacts are explicit.

### Gotchas

Making null cost fatal would have recreated the V1 failure mode for an
`OPENROUTER_RESPONSE_INVALID` result. Treating it as zero would instead make
the spending limit unenforceable. The conservative reserve preserves the
service outcome without granting free budget. Comparing local-first fallback
against end-to-end shadow runtime would also favor promotion because that
runtime deliberately pays for both arms; the remote-provider arm is the cleaner
deployable baseline.

The reconciled plan SHA-256 is
`d33b1c4c611b815313d8b27fcd04ec29a4fbc62465e7ed80f30564c12af441a3`.
Focused compilation, 27 V2 tests, and the synthetic 120-observation dry run
passed without network requests or repository outputs. Full-suite and live
preflight verification remain required before execution.

## 2026-09-08 — Runtime v0.3 structural-JSON shadow V2 result

### Scope and execution

V2 was a separately frozen, one-shot prospective evaluation of the released
remote-authoritative v0.3 runtime and a non-authoritative local shadow. It used
40 fresh structural-JSON tasks across four predeclared strata, with three
repetitions each: 120 ordered observations and one paired local and remote
logical call per observation.

Before execution, 27 focused V2 tests and all 370 repository tests passed. The
synthetic dry run completed 120 observations with 10,000 bootstrap draws,
made zero provider network requests, and created no repository outputs.
Metadata preflight authenticated the plan, benchmark, config, implementation
revision, both model identities, and an empty output state.

The single sealed provider execution completed successfully. It captured 120
runs and 120 router telemetry rows, exactly 120 local logical calls, exactly 120
remote logical calls, and 120 remote HTTP attempts. All local calls completed.
The remote arm completed 118 calls successfully and retained two
`OPENROUTER_RESPONSE_INVALID` outcomes rather than aborting the experiment.
Both unreported failed-call costs consumed the frozen USD 0.001 reserve.

Execution evidence was committed at
`803d71d`:

| Artifact | Rows | SHA-256 |
|---|---:|---|
| `runtime_v0_3_shadow_json_v2_runs.jsonl` | 120 | `1b846bb04cbf335d8bce8b37e5d94cb509a4a06f9a476408023ee7cf80060702` |
| `runtime_v0_3_shadow_json_v2_router_telemetry.jsonl` | 120 | `333a073ab9c50aaa4aafed2f1bc09e65bff49fa7bf45960db016d50a1ae16ba6` |
| `runtime_v0_3_shadow_json_v2_summary.json` | — | `d2a1a1f1d007ebb226f1fadb3df63e7e8248d0ff7514414b35fdec5bfd5c2a6e` |

The authenticated analysis was committed at
`9929c39`:

| Artifact | Rows | SHA-256 |
|---|---:|---|
| `runtime_v0_3_shadow_json_v2_analysis.json` | — | `b4a93b8ecee9dc45d17dc281c903cd5a1629ef7f95edc42433562438e0393160` |
| `runtime_v0_3_shadow_json_v2_analysis.csv` | 6 | `196d9d7f31192dd150c77e244e22e3beda32e104021b10421e4e58573cd2b09b` |

Frozen identities:

| Input | SHA-256 |
|---|---|
| Plan | `d33b1c4c611b815313d8b27fcd04ec29a4fbc62465e7ed80f30564c12af441a3` |
| Benchmark | `b160537b15f25941227d9381c0bee625f2af8ed385463b1608a6568f1079e278` |
| Config | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| Implementation | `ca9f915d4f25b25113faa11ef33d8b2db903a679` |

### Primary result

The precommitted decision is **`DO_NOT_PROMOTE`**.

The authoritative runtime was correct on 105/120 observations (87.5%). The
local arm was correct on 16/120 (13.3%). A local-first counterfactual that
accepted every local contract PASS and otherwise fell back to remote was
correct on 83/120 (69.2%), 22 fewer correct observations than the released
runtime.

The local contract passed 39 outputs, but 23 of those accepted outputs were
wrong: an accepted-error rate of 23/39 (59.0%). Its exact one-sided 95%
Clopper-Pearson upper bound was 72.3%, far above the precommitted 5% ceiling.
The counterfactual avoided 39 remote logical calls; the task-cluster bootstrap
95% interval was 23..57, and the point estimate did not reach the required 60.
The bootstrap 95% interval for counterfactual-minus-runtime correctness rate
was -30.8 to -7.5 percentage points.

Median measured latencies were 992.9 ms for the paired local arm, 2916.0 ms
for the remote provider arm, 3610.4 ms for deployable sequential local-first
fallback, and 4202.3 ms for the actual synchronous-shadow runtime. The
counterfactual therefore failed its deployable comparison with direct remote
service even though it was faster than the deliberately two-arm shadow
runtime.

Reported remote cost was USD 0.0109828. Two remote failures had no reported
cost and consumed USD 0.002 of frozen conservative reserve, for USD 0.0129828
total budget accounting, below the USD 0.03 ceiling.

### Stratum results

| Stratum | Remote correct | Local correct | Local PASS | Accepted errors | Counterfactual correct |
|---|---:|---:|---:|---:|---:|
| Flat scalar | 30/30 | 7/30 | 13/30 | 6 | 24/30 |
| Nested collection | 19/30 | 0/30 | 5/30 | 5 | 15/30 |
| Record selection | 27/30 | 0/30 | 9/30 | 9 | 18/30 |
| Type boundary | 29/30 | 9/30 | 12/30 | 3 | 26/30 |
| **Overall** | **105/120** | **16/120** | **39/120** | **23** | **83/120** |

The local model produced no correct answer in either nested collection or
record selection. Every locally correct result was also remotely correct:
overlap was 16 both-correct, zero local-only, 89 remote-only, and 15 neither.
There is no measured correctness niche in this suite where local rescued a
remote error.

### Promotion criteria

Only evidence completeness and absence of instrumentation/execution failure
passed. Six substantive criteria failed:

- local accepted errors were 23 rather than zero;
- local contract passes were 39 rather than at least 60;
- the accepted-error upper bound was 72.3% rather than at most 5%;
- counterfactual correctness was 83 rather than at least the runtime's 105;
- avoided remote calls were 39 rather than at least 60; and
- counterfactual median request latency was 3610.4 ms rather than at most the
  2916.0 ms remote-provider median.

### Decision and runtime boundary

Structural-JSON local authority remains disabled. The released v0.3
remote-authoritative policy is retained for these generative contracts. Local
shadow measurement may continue for research, but local contract conformance
must not be treated as evidence of semantic correctness or as authorization to
serve the local result.

This does not establish that local routing is impossible. It establishes that
this model, validator, task distribution, and local-PASS policy do not meet the
frozen promotion standard. A successor must change and freeze a substantive
candidate before collecting fresh evidence; it must not tune a decision rule on
these V2 outcomes and present that reuse as prospective validation.

### Gotchas

V2's most important success is methodological rather than promotional. The V1
malformed HTTP-200 condition recurred twice, but the prospectively defined V2
failure representation retained both outcomes and allowed the sealed suite to
complete without treating unknown cost as zero.

The superficially attractive 992.9 ms local-arm median is not a deployable
request-latency result. Because 81 observations would reject or fail local,
real local-first fallback waits for local before remote; its median was 3610.4
ms, slower than direct remote. Likewise, 39 contract passes are not 39 safe
savings: 23 were semantic errors. The experiment again demonstrates that
structural validity and semantic correctness are different quantities.

## 2026-09-08 — Runtime v0.3 structural-JSON retrospective error analysis V1

### Scope and authentication

After V2 rejected local authority, a separate retrospective protocol examined
why the local model failed and whether any deployable, oracle-free subgroup
deserved a fresh prospective test. The protocol had no promotion authority,
forbade provider generation requests and runtime-policy changes, and fixed the
input hashes, recursive error taxonomy, task-cluster treatment, exhaustive
subgroup inventory, and candidate screen before implementation.

The analyzer authenticated the frozen protocol and all five committed V2
inputs, then re-ran the sealed V2 analysis and required exact agreement. It
reconciled all 120 observations, 40 task IDs, three repetitions per task,
contracts, strata, telemetry, model identity, ordering, and published totals.
The analysis made zero provider network requests and did not mutate the sealed
V2 evidence.

Implementation and tests were committed at `b1073b2` and `33ce24d`. Fourteen
focused tests initially covered hash failure, duplicate JSON keys, recursive
JSON Pointer classification, primary-class precedence, task clustering,
subgroup exhaustiveness, candidate-screen success and failure fixtures,
oracle-feature exclusion, dry-run immutability, and output non-overwrite. All
384 repository tests then passed on the execution host.

### Error structure

The local provider completed all 120 calls, but only 16 outputs were
oracle-correct. The structural contract passed 39 outputs: 16 correct and 23
incorrect. It rejected 81 outputs, all of which were incorrect. Contract PASS
therefore preserved every correct local result in this suite but did not
separate safe from unsafe accepted outputs.

Mutually exclusive primary row classes were:

| Primary class | Rows |
|---|---:|
| Exact | 16 |
| Scalar type | 33 |
| Container type | 23 |
| Member set | 21 |
| Scalar value | 18 |
| Unparseable candidate | 9 |

Recursive comparison recorded every value-free JSON Pointer difference. Leaf
counts were 85 scalar-value differences, 40 scalar-type differences, 38
container-type differences, 24 missing members, 9 unexpected members, and 4
array-length differences. Leaf totals exceed erroneous rows because one output
may differ at several paths.

Failure was predominantly stable rather than repetition noise. Of the 40 task
clusters, 34 were wrong in all three repetitions, five were correct in all
three, and one had mixed correctness. Canonical local output was identical
across all three repetitions for 33 tasks and had two variants for seven.

### Exhaustive subgroup screen

The analyzer printed all 42 predeclared subgroup rules:

- contract PASS alone;
- four contract-PASS single-stratum rules;
- all 15 non-empty contract-PASS stratum allowlists;
- four pre-output stratum rules;
- 17 declared contract-signature groups; and
- one explicitly non-deployable three-repetition unanimity rule.

Every subgroup was labelled retrospective and reported accepted rows, distinct
task clusters, accepted errors, exact one-sided uncertainty, avoided calls, and
counterfactual correctness. None had zero accepted errors, so no subgroup could
pass even the first substantive safety boundary. The frozen result was
**`NO_RULE_CANDIDATE`**.

The permitted interpretation is **`MODEL_CHANGE_CANDIDATE`**: Gemma 3 270M is
inadequate on this distribution, without evidence that any particular
replacement will succeed. No validator-change candidate was claimed because no
specified oracle-free deterministic check was tested that both rejected an
accepted error and retained a correct PASS. No deterministic-executor claim was
generalized from the templated benchmark.

### Canonical artifacts

The canonical offline outputs were committed at `a439e61`:

| Artifact | Rows | SHA-256 |
|---|---:|---|
| `runtime_v0_3_json_error_analysis_v1.json` | — | `2201a4eab785393754f0ca768566eba060c7ccab3f8d72d28c932b87b3dcd973` |
| `runtime_v0_3_json_error_analysis_v1.csv` | 83 | `fa672ca460adc0b58053f5c66a4734065c3df99f41c26afb2be4b8406df7f241` |
| `RUNTIME_V0_3_JSON_ERROR_ANALYSIS_V1.md` | 78 | `e7e8680742479cc49ba27ccb5fe547eae2852aec1297abaf37b20987b0b953c2` |

The JSON contains all 120 value-free row classifications, task summaries,
authenticated overlap totals, and the complete subgroup inventory. The CSV
contains 40 task rows and 42 subgroup rows plus its header. The Markdown report
separates observations, deterministic derivations, candidate hypotheses, and
prohibited claims.

### Decision and next boundary

This analysis closes the current 270M structural-JSON local-authority line. It
does not rescue V2, alter v0.3, or authorize a tuned routing rule. A successor
experiment must freeze a substantively changed candidate—most plausibly a
different local model—against fresh tasks before collecting outcomes.

### Gotchas

The 120 rows represent only 40 independent task clusters. Treating repetitions
as independent tasks would exaggerate the apparent evidence. Exhaustively
reporting subgroup combinations prevents selective omission but cannot remove
the post-selection bias of a retrospective search.

The first artifact commit followed a `git diff --cached --check` warning about
two Markdown hard-break spaces because the shell sequence did not stop on the
non-zero check. The generator, regression test, and committed report were
corrected in `8baa252`, `b97b7be`, and `6cd8716`. Fifteen focused tests then
passed, `git diff --check` was silent, and the corrected Markdown hash above was
verified. Future multi-command release sequences should stop explicitly when a
verification command fails rather than relying on visual inspection of output.

## 2026-09-09 — Runtime v0.3 structural-JSON 1B shadow V1 frozen

### Scope

The sealed 270M V2 result and retrospective error review supported a model-change hypothesis but no deployable rule. A successor prospective experiment was therefore frozen for `gemma3:1b` while leaving runtime v0.3 remote-authoritative and live `config.json` unchanged.

The model identity was captured from Ollama's local metadata API: digest `8648f39daa8fbf5b18c7b4e6a8fb4990c692751d49917417b8842ca5758e7ffc`, 999.89M parameters, Q4_K_M, and package size 815319791 bytes. Metadata collection made no generation request.

### Frozen artifacts

- `benchmark_runtime_v0_3_shadow_json_1b_v1.json`: 40 fresh tasks, three repetitions, 120 observations, with ten tasks in each of the four established structural-JSON strata. Exact task identifiers, prompts, and complete expected JSON objects were checked against shadow V1 and V2. SHA-256: `54fd3f5c253dbe0bf7b558c8cba807bfc341c48187df04a2815ec5153b1a60d1`.
- `config_runtime_v0_3_shadow_json_1b_v1.json`: experiment-only remote-authoritative configuration with 1B shadow execution at sample rate 1.0. SHA-256: `0285d0b79dba88c2f6714b1c9742910fd9508b24115e4defa3ee65df87a4192c`.
- `RUNTIME_V0_3_SHADOW_JSON_1B_V1_PLAN.md`: prospective protocol frozen before implementation or provider execution. SHA-256: `a608ac5b5a5d77061992c75a44425428aa05dbce90b1e1e6a2467da050ec0ee1`.

### Decision boundary

Promotion requires zero local accepted errors, at least 60 local contract passes, an exact one-sided 95% accepted-error upper bound no greater than 0.05, counterfactual correctness no worse than actual runtime, at least 60 avoided remote logical calls, and counterfactual request median latency no worse than actual runtime request latency. All 120 paired observations and their budgets, identities, and telemetry must authenticate.

The experiment screens 1B independently. Because it does not pair 1B and 270M on the same fresh tasks, it cannot support a causal model-size comparison. It does not validate retrospective V2 subgroups or alter the shipped policy.

### Gotchas

The 1B model's larger package and slower likely inference do not count against it until measured under the frozen latency rule; assumed performance must not leak into implementation or task replacement. Conversely, improved conformance would not be enough: contract PASS remains distinct from recursive semantic correctness.

## 2026-09-09 — Runtime v0.3 structural-JSON 1B shadow V1 result

### Execution and authentication

The prospective 1B shadow experiment completed all 120 ordered observations
against the frozen 40-task benchmark with three repetitions per task. The
released runtime remained remote-authoritative while `gemma3:1b` executed as
a non-serving shadow arm. All 120 remote logical calls and all 120 local logical
calls completed successfully. The remote arm used 120 HTTP attempts with no
retries or provider failures.

Before execution, 28 focused tests and all 413 repository tests passed. Dry-run
and preflight made zero provider generation requests, reported empty output
state, and authenticated the frozen benchmark, config, plan, implementation,
and local model identity. A copied benchmark-date check initially caused
`BENCHMARK_IDENTITY_MISMATCH`; commit `7beda34` corrected the adapter from
the inherited 2026-09-08 date to the frozen 2026-09-09 date without changing
the plan, benchmark, config, or collected evidence.

Execution evidence was committed at `f06cc46`:

| Artifact | Rows | SHA-256 |
|---|---:|---|
| `runtime_v0_3_shadow_json_1b_v1_runs.jsonl` | 120 | `6fc99afd2ee7be1f3ecabef728dd561d6280dc441860db0560f0e27c731d2e52` |
| `runtime_v0_3_shadow_json_1b_v1_router_telemetry.jsonl` | 120 | `28192c78b1fba0979478b0281e8e20f8e7085dac413cbb11bdd66e995d3cf03a` |
| `runtime_v0_3_shadow_json_1b_v1_summary.json` | — | `973fddf899148b059c4cebc243ec38f457b30fbd3bde0a7e93dd1c42f5e70b87` |

The authenticated analysis was committed at `503adea`:

| Artifact | Rows | SHA-256 |
|---|---:|---|
| `runtime_v0_3_shadow_json_1b_v1_analysis.json` | — | `55a0f7bfae13cc3990193fe9e3d1a5ffa34dbdd7d936ac3831c1e78d31fa0966` |
| `runtime_v0_3_shadow_json_1b_v1_analysis.csv` | 6 | `025f402bf18e0acad2f93061e0845314ead53db231dd46db4f9ae3987072161d` |

Frozen identities were plan
`a608ac5b5a5d77061992c75a44425428aa05dbce90b1e1e6a2467da050ec0ee1`,
benchmark
`54fd3f5c253dbe0bf7b558c8cba807bfc341c48187df04a2815ec5153b1a60d1`,
config
`0285d0b79dba88c2f6714b1c9742910fd9508b24115e4defa3ee65df87a4192c`,
and implementation
`7beda3493e70a5b3719a67d6ae06be06a794174c`.

### Primary result

The precommitted decision is **`DO_NOT_PROMOTE`**.

The authoritative runtime was correct on 105/120 observations (87.5%). The
local 1B arm was correct on 43/120 (35.8%). A local-first counterfactual that
served every local contract PASS and otherwise fell back to remote was correct
on 88/120 (73.3%), 17 fewer correct observations than the released runtime.

The local contract passed exactly 60 outputs, meeting the minimum volume
threshold, but 17 of those accepted outputs were wrong. The accepted-error rate
was 17/60 (28.3%), and its exact one-sided 95% Clopper-Pearson upper bound was
39.4%, far above the precommitted 5% ceiling. The counterfactual avoided exactly
60 remote logical calls; its task-cluster bootstrap 95% interval was 42..78.
The bootstrap 95% interval for counterfactual-minus-runtime correctness rate
was -25.0 to -5.0 percentage points.

Median measured latencies were 3173.0 ms for the paired local arm, 2509.0 ms
for the remote provider arm, 4874.6 ms for deployable sequential local-first
fallback, and 5855.8 ms for the actual synchronous-shadow runtime. The frozen
comparison with actual runtime request latency therefore passed, but it did not
offset the safety and correctness failures.

Reported remote cost was USD 0.0117774. No remote result required reserved
failure cost, and total accounting remained below the USD 0.03 ceiling.

### Stratum results

| Stratum | Remote correct | Local correct | Local PASS | Accepted errors | Counterfactual correct |
|---|---:|---:|---:|---:|---:|
| Flat scalar | 30/30 | 12/30 | 19/30 | 7 | 23/30 |
| Nested collection | 18/30 | 3/30 | 9/30 | 6 | 12/30 |
| Record selection | 27/30 | 12/30 | 15/30 | 3 | 24/30 |
| Type boundary | 30/30 | 16/30 | 17/30 | 1 | 29/30 |
| **Overall** | **105/120** | **43/120** | **60/120** | **17** | **88/120** |

Every locally correct result was also remotely correct. Overlap was 43
both-correct, zero local-only, 62 remote-only, and 15 neither. The experiment
therefore found no measured observation where local authority rescued a remote
error.

### Promotion criteria and decision

Evidence completeness, absence of instrumentation or execution failure, at
least 60 local contract passes, at least 60 avoided remote calls, and the
frozen request-latency comparison passed. Three substantive criteria failed:

- local accepted errors were 17 rather than zero;
- the accepted-error upper bound was 39.4% rather than at most 5%; and
- counterfactual correctness was 88 rather than at least the runtime's 105.

Structural-JSON local authority remains disabled. Runtime v0.3 remains
remote-authoritative for these contracts. The 1B model improved the independent
screen enough to reach the volume thresholds, but structural conformance still
did not provide a safe semantic routing boundary.

### Gotchas

The 1B and 270M experiments used different fresh task sets. The higher 1B local
correct count and contract-PASS count are descriptively encouraging, but they
cannot be attributed causally to model size. A direct model comparison would
require a separately frozen paired design.

The lower counterfactual median than the synchronous-shadow runtime does not
mean local-first was faster than direct remote service: the remote provider-arm
median was 2509.0 ms. More importantly, 17 of the 60 apparent remote-call
savings would have served semantically wrong local outputs. Meeting the savings
count exactly did not make those savings safe.

## 2026-09-09 — Source-aware JSON verifier V1 developmental candidate

### Research decision

The structural-JSON local-authority line based only on exact keys and declared
types is closed for now. Runtime v0.3 remains remote-authoritative, and a 4B
prospective shadow run is deferred. The 1B result showed that increased
contract-PASS volume did not provide a safe semantic boundary: 17 of 60
contract-accepted outputs were wrong, and no local-only correct observation was
measured.

The next candidate changes the acceptance mechanism rather than merely the
model size. `source_aware_json.py` is an offline proof-carrying extraction
prototype. In its deliberately narrow V1 scope, the caller authenticates UTF-8
source bytes, declares ordered record boundaries, supplies a selector literal
that must identify exactly one record, and declares flat scalar output keys and
types. An untrusted candidate supplies field byte spans. Deterministic code
checks that every span lies in the selected record and reconstructs the output
from the source bytes.

### Boundary

This component is not integrated into `runtime_contracts.py`, `router.py` or
`config.json`. It has no promotion authority, makes no provider request, and
does not alter or rerun sealed evidence. A PASS establishes bounded source
grounding and record consistency, not arbitrary semantic correctness.

The full protocol and limitations are recorded in
`SOURCE_AWARE_JSON_VERIFIER_V1_PLAN.md`. Synthetic adversarial tests cover
fabrication, wrong-record selection, cross-record splicing, proof-set drift,
type substitution, selector ambiguity, malformed spans, UTF-8 boundaries,
nested values, duplicate JSON keys and source authentication.

Developmental review also preserves an executable negative boundary. When two
same-typed values are swapped between output fields but both cited spans are
authentic and inside the selected record, V1 accepts them. Source occurrence is
therefore stronger than shape/type conformance but is still not field-role
correctness. V1 does not justify a prospective model experiment or a runtime
integration.

### Verification

- `python -m unittest tests.test_source_aware_json -v` — 20 tests passed.
- `python -m unittest discover -s tests` — 433 tests passed.
- `python -m py_compile source_aware_json.py tests/test_source_aware_json.py`
  passed.
- `git diff --check` passed.
- No provider generation request was made.

| Artifact | SHA-256 |
|---|---|
| `SOURCE_AWARE_JSON_VERIFIER_V1_PLAN.md` | `a25c0bbc1cb546a280d0036fced154088dec090d29f423e782408fb9fd82d492` |
| `source_aware_json.py` | `4e747b30d769837d70043636726ddddb045953bc7f2121e5f3d4ac8006b05dbd` |
| `tests/test_source_aware_json.py` | `fccb7d1b4309d60cec40f7476fec99e872a6573b028d84c78b3e111f746bc23e` |

The first local commit command followed a successful hash check with
`git diff --cached --check`, which correctly reported four Markdown hard-break
spaces. Because the shell sequence did not stop on that non-zero exit, it
created an unpushed commit. The whitespace and plan hash were corrected, the
checks were rerun with explicit stop-on-error behavior, and the unpushed commit
was amended before publication. No provider call, sealed-artifact change or
runtime-policy change occurred.

### Next boundary

Before any prospective model experiment, review whether the trusted record
segmentation and selector already make the workload deterministically
executable. The same-type field-role limitation means further constraints are
required; if those constraints identify the field values mechanically, route
the work to deterministic code rather than an LLM. Only if a nontrivial and
deterministically verifiable model role remains should a successor be frozen on
fresh tasks and compare deployable local-first latency with direct remote
service.

---

## 2026-09-22 — Initial research-cycle endpoint

The initial local-authority research cycle is closed. Runtime v0.3 remains remote-authoritative for generative work, deterministic operations continue to bypass models, and local generation retains no user-visible authority.

The decisive 1B shadow experiment met its volume and potential-savings thresholds but failed safety and correctness: 43/120 local correct, 60/120 contract passes, 17 accepted errors, a 39.4% one-sided accepted-error upper bound, and an 88/120 local-first counterfactual against 105/120 for the runtime. Its 4874.6 ms deployable median also exceeded the 2509.0 ms direct remote median. Every locally correct observation was also remotely correct.

No 4B structural-JSON promotion experiment will be started in this cycle. Source-aware verification remains a negative boundary, and the documentation-only verifiable-witness design remains paused without implementation or promotion authority.

The diverged leakage investigation is preserved at `preserve/local-main-leakage-2026-09-20` (`d2cccad`) and was not merged into canonical history. The bundle SHA-256 is `214d3c81c6b9b42126d90fbc55f3aa15defa12e18d97bca3d2e201cd1e76f675`; the untracked-artifact archive SHA-256 is `f42c40cc87404c0355c60322bf3cfeff63e9d6f9cc76c882d286f9d37dd128f8`.

This endpoint is documentation only. It changes no runtime source, configuration, sealed benchmark, evidence or analysis; makes no provider request; and grants no new authority. Full reasoning and reopening conditions are recorded in `RESEARCH_ENDPOINT_2026-09-22.md`.

---

## 2026-11-15 — Fast path V1 developmental build

The project is reopened on a substantively different question from the closed
local-authority cycle. The objective is answer time for repeated single-step
tasks; cost is dropped as a parameter. Deterministic code is the fast route,
several remote models are raced for everything else, and code written on the
fly must pass an execution-only gate before it serves an answer. Runtime v0.3
and its remote-authoritative policy are unchanged; `router.py` and
`config.json` were not edited.

### Added

- `sandbox.py`: static screen plus restricted subprocess execution.
- `fast_path.py`: request schema, shape store, model race, agreement examples,
  background synthesis, promotion gate, audit and demotion.
- `main.py`: `--fast-request-json` and `--fast-status`.
- `config_fast_path.json`: separate from `config.json`, which sealed runners read.
- `vendor/ccc_code_items.py`: the 16 CCC code items, vendored byte-identical
  from `petesherratt-collab/jev-ccc-probe` at `c5ba7e3` and hash-pinned.
- `fast_path_gold_items_v1.py`: 28 fresh items to the same recipe. Draft, not
  frozen. Expected values were written from the specifications, not derived
  from the references.
- `evaluate_fast_path_gate.py`, `fast_path_gate_dev_v1.json`,
  `fast_path_gate_fresh_v1.json`: provider-free gate measurement.
- `run_fast_path_gold.py`: collector for model and synthesiser fail rates. Not run.

### Design decisions

- The routing decision is a lookup, never a model call, so nothing slow sits
  in front of the answer.
- The first parseable racer wins; agreement is evaluated afterwards and only
  feeds learning.
- Following the CCC finding that a judge shown a conclusion tends to adopt it,
  no model judges a candidate function and the synthesiser never sees examples.
- Caller-supplied examples outrank model agreement. Two contradictory
  model-agreement examples cancel.
- A provider failure during synthesis does not consume a bounded attempt.

### Gate measurement

Mean share of k-example subsets that accepted the single-bug variant:
development set 50.5%, 21.2%, 3.8% for k = 1, 2, 3; fresh set 66.5%, 42.4%,
25.7%, 14.5%, 7.3%, 3.0%, 0.8%, 0.0% for k = 1 to 8. No reference was
rejected. Zero at the top of each range is forced by construction. The
default `min_gate_examples` was raised from 4 to 8 after the fresh result; it
is an operating setting, not a validated threshold.

### Verification

- `python -m unittest discover -s tests` — 472 tests passed.
- `python fast_path_gold_items_v1.py` — self-verify passed for 28 items.
- `git diff --check` passed.
- No provider generation request was made. OpenRouter was not reachable from
  the build environment and no key was present.

### Next boundary

Review and freeze the fresh bank, choose the race roster, then run
`run_fast_path_gold.py` once to obtain per-model fail rates, the rate at which
two models agree on a wrong answer, and the synthesiser's fail rate. An
answer-time comparison against direct single-model service needs its own
frozen plan with repeated task shapes.

---

## 2026-11-16 — Fast path development gold run

First provider run on the fast-path line, made from a cloud session through a
dedicated `adaptive-router` environment. Status: development only. The bank
`fast_path_gold_items_v1.py` (SHA-256 `c14f31f7…e0b921`) had not been reviewed
or frozen and the roster was chosen on the day, so nothing here is a
prospective result.

Roster: `openai/gpt-5.6-luna`, `openai/gpt-6-luna`,
`anthropic/claude-haiku-5.5`, `google/gemini-3.8-flash`,
`deepseek/deepseek-v4.1-flash`; synthesis by `openai/gpt-6-luna`. 1,255 answer
calls and 28 synthesis calls, no retries, no provider failures on synthesis.

- Wrong or unusable answers per model out of 251: 3, 3, 84, 5, 10 in roster
  order. 77 of the 84 and 9 of the 10 were unparseable or empty responses.
- Unanimous valid answers: 240 cases, all correct. Non-unanimous: 11.
- Replayed fastest-valid race: median 716 ms, 90th percentile 1053 ms, one
  wrong answer. Best accurate single model: median 1049 ms.
- Synthesis: 27 of 28 gold-correct. The failure (`slugify`, missing
  `import re`) fails all examples and is rejected by the gate.

Artifacts: `fast_path_gold_dev_run_v1.jsonl`,
`fast_path_gold_dev_run_v1_summary.json`. `config_fast_path.json` now carries
the roster. No runtime v0.3 source or sealed artifact changed.

---

## 2026-11-16 — Answer prompt revision and timing plan draft

The development run showed that most unusable answers were format failures:
one model reasoned in prose before its answer, and two returned empty content
when reasoning consumed the 256-token limit.

- `build_answer_prompt` now lists each argument on its own line and requires a
  final `ANSWER: <JSON>` line. `parse_answer` reads the last `ANSWER:` line, or
  a reply that is a single JSON value. It never extracts a value from prose.
- `fast_path.answer_max_tokens` (1024) replaces the inherited 256 for answers.
- Tuning used only the vendored CCC items, 60 cases by five models. Wrong or
  unusable answers: 7 of 300 before, 0 of 300 after. Median latencies did not
  rise materially. The 28-item bank was not re-run.
- `run_fast_path_gold.py` now records the answer token limit and a hash of the
  answer prompt template in its header.
- `FAST_PATH_TIMING_V1_PLAN.md` drafts a three-arm timing experiment. It is
  not frozen and authorizes nothing. Both existing banks are development
  evidence, so it requires a new benchmark.

Verification: full unit suite passed; `git diff --check` passed.

---

## 2026-11-16 — Fast-path timing V1 freeze

The timing experiment is frozen before any provider call against its
benchmark. The owner accepted the proposed workload size, criteria and
arrival assumption in session. The 30-shape benchmark was written by the
assistant and was not reviewed by the owner before the freeze.

Added: `fast_path_timing_bench_v1.py` (30 shapes, 30 seeded requests each, no
overlap with either earlier bank), `run_fast_path_timing_v1.py`,
`analyze_fast_path_timing_v1.py`, `tests/test_fast_path_timing.py`, a
`synthesis_enabled` setting for the race-only arm and `FastPathRouter.close`.

A live smoke test on three development-bank shapes with 12 requests each
completed without error: two shapes were promoted at request index 7 and then
served from code at a median of 28 ms; the third reached only 7 agreed
examples because the five models were not unanimous on 5 of 12 requests.
That output is not evidence for this experiment and was not committed.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_timing_bench_v1.py` | `e36398997f733a6deaf611e1f7541572ab4f39e68e1f983546c0044dd552848d` |
| `config_fast_path.json` | `1f14f980657cc059a3ad5955fe30fb7e13f4b924fbdf341057c9501c016d986f` |
| `fast_path.py` | `b6f4c739fdd17911daf85a85bc424ecb19faccfd16310b917014c15b97060ea2` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `4efc49ab45e68d09f026e75fca9e3aff2780fac8682b3b27f7fa983eda51afc2` |
| `run_fast_path_timing_v1.py` | `68c96d073103a29e7d857a0141ad096b0c4962dd36e4b3d8751b4888e191fe64` |
| `analyze_fast_path_timing_v1.py` | `b8175ab605d53390c03567fc6e3f3f351a726748617aea6929a5026aa87cc1e8` |
| `FAST_PATH_TIMING_V1_PLAN.md` | `011887d3686609ecbe360a5b82844979e3cee920349a41929009906c86c7b313` |

Verification: full unit suite passed; `python fast_path_timing_bench_v1.py`
self-verify passed; `git diff --check` passed.

---

## 2026-11-16 — Fast-path timing V1 primary result

The frozen primary run completed in one attempt with no early stop, no
incident and no unanswered request in any arm. Frozen-criteria decision:
`SUPPORTED`.

| Arm | Correct | Median ms | 90th pct ms | Mean ms |
|---|---:|---:|---:|---:|
| A. Direct | 824/900 | 1198 | 3205 | 1651 |
| B. Race only | 884/900 | 864 | 1125 | 891 |
| C. Fast path | 892/900 | 30 | 961 | 290 |

- Time ratio C/A 0.0254, shape-cluster bootstrap 95% interval 0.0238 to 0.0267.
- Correctness C minus A +0.0756, interval +0.0378 to +0.1189.
- 30 of 30 shapes promoted on the first synthesis attempt; promotion index
  median 7, maximum 16. Zero gold-wrong functions, zero demotions, zero wrong
  stored examples, zero wrong code-served answers out of 629.
- Fast-path model-route requests: 271, of which 8 wrong, in three shapes.
- Arm A errors were concentrated in counting and arithmetic shapes.
- Race winners in arm B: `claude-haiku-5.5` 585, `deepseek-v4.1-flash` 275,
  `gpt-5.6-luna` 39, `gemini-3.8-flash` 1.
- Background learning in arm C totalled about 1,166 s, untimed by design.

Limits: 30 task clusters; constructed pure-function tasks; benchmark not
owner-reviewed before the freeze; favourable arrival model. The benchmark is
now used; later runs on it are descriptive sensitivity runs only.

| Artifact | SHA-256 |
|---|---|
| `fast_path_timing_v1_primary.jsonl` | `e47435883c4004e282ffa69c410388f23904dbcb6ec543bf5bea5daf0d4002db` |
| `fast_path_timing_v1_primary_analysis.json` | `328e98481cc42ce29a0648ff2493e7c1d3311e5f4ae116dce8943d780af25a0a` |

---

## 2026-11-16 — Timing V1 sensitivity: immediate arrival

`run_fast_path_timing_v1.py` gained `--arrival immediate`, which stops
draining background learning between requests and records the gap since the
previous request of the same arm. The default is unchanged. The runner and
analysis hashes therefore differ from the freeze entry; the primary evidence
was produced by the frozen versions and re-analyses to the same figures.

One descriptive run on the already-used benchmark, label `arrival_immediate`:

- Fast path: 892/900 correct, median 33 ms, mean 337 ms, 573 code-served.
- Direct: 815/900 correct (22 unanswered), median 1233 ms. Race: 882/900, 853 ms.
- Ratio C/A 0.0265 (interval 0.0245 to 0.0280); correctness +0.0856.
- First code-served index: median 10, range 9 to 19 (primary: median 8, max 17).
- 30 of 30 promoted first attempt; no wrong function, example or demotion.
- Gap between consecutive fast-path requests: median 2.2 s, 10th pct 0 s.

Not a prospective result. Arrival faster than about two seconds is untested.

| Artifact | SHA-256 |
|---|---|
| `fast_path_timing_v1_arrival_immediate.jsonl` | `b8814cfbf2531467cf22d15cd653729953137b25df2b27b54c2653ed1bcc414b` |
| `fast_path_timing_v1_arrival_immediate_analysis.json` | `4e8a31650452dcd262b4981c99eec2daeefb7300b0e5079255928138e0e633e4` |

---

## 2026-11-16 — Timing V1 `min_gate_examples=4` run invalidated

The second sensitivity run lost its provider partway: the OpenRouter account
ran out of credits and returned HTTP 402. The direct arm is missing 451 of 900
answers, so no comparison from this run is valid. Details, the limited
descriptive reading and follow-up are in
`FAST_PATH_TIMING_V1_GATE4_EXECUTION_INCIDENT.md`. The evidence file is kept
unaltered. Provider calls on this line are paused until credit is added.

---

## 2026-11-16 — Runner hardening and `min_gate_examples=4` rerun

After the credit incident `run_fast_path_timing_v1.py` gained a
`ProviderMonitor`: it tallies provider errors, stops at once on HTTP 401 or
402, and stops when more than half of the last 100 calls fail. Direct-arm rows
record their error and the footer carries the tally. A stopped run keeps its
`.partial` name with status `PROVIDER_FAILURE_STOP`.

The owner added credit and the run was repeated from the start, label
`min_gate_examples_4_rerun`. 6,545 provider calls, 13 invalid responses, no
unanswered request in any arm.

- Fast path: 895/900 correct, median 31 ms, mean 158 ms, 768 code-served.
- Direct: 829/900, median 1183 ms. Race only: 884/900, median 844 ms.
- Ratio C/A 0.0260 (interval 0.0241 to 0.0270); correctness +0.0733.
- First code-served index: median 4, latest 8 (primary: 8 and 17).
- 30 of 30 promoted first attempt; no wrong function, example or demotion.
- All 5 wrong fast-path answers came from the model race.

No synthesised function was wrong in any run so far, so these runs do not
test the gate's ability to reject one. Descriptive only.

| Artifact | SHA-256 |
|---|---|
| `fast_path_timing_v1_gate4_rerun.jsonl` | `e50063042646580aa47906ee64b7354ead13b6f6aa588d7d3352f541cd984816` |
| `fast_path_timing_v1_gate4_rerun_analysis.json` | `aa75436f8dd8eb92de4f41dc69494790f7a90415b471560ed32be3e1a985eecf` |

---

## 2026-11-16 — Fast-path timing V2 (harder shapes) freeze

The V1 runs never produced a wrong synthesised function, so they could not
exercise the gate or the audit. `fast_path_timing_bench_v2_hard.py` adds 20
error-prone shapes and `FAST_PATH_TIMING_V2_HARD_PLAN.md` freezes one primary
run on them under the V1 rules and criteria. No provider call has touched
this benchmark. The benchmark was not owner-reviewed before the freeze.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_timing_bench_v2_hard.py` | `54abf8668ef51d5a9acf8d11366102b9b086a72bb5497339129e33cf9f4446a9` |
| `fast_path_timing_bench_v1.py` | `e36398997f733a6deaf611e1f7541572ab4f39e68e1f983546c0044dd552848d` |
| `config_fast_path.json` | `1f14f980657cc059a3ad5955fe30fb7e13f4b924fbdf341057c9501c016d986f` |
| `fast_path.py` | `b6f4c739fdd17911daf85a85bc424ecb19faccfd16310b917014c15b97060ea2` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `4efc49ab45e68d09f026e75fca9e3aff2780fac8682b3b27f7fa983eda51afc2` |
| `run_fast_path_timing_v1.py` | `afe13bde696a309dd29a97378f9883104cd9fae9a346c1c4cfc855e30d55a2bf` |
| `analyze_fast_path_timing_v1.py` | `b01b8fab99b0f3724d7789bf2caa87e51e59137e6da49dc50fd998e792523b9a` |
| `FAST_PATH_TIMING_V2_HARD_PLAN.md` | `94d17a7d64f40939988d59e077a6a03eba71d762b3699f9e81e17cce781f6601` |

Verification: full unit suite passed; benchmark self-verify and standard
library cross-checks passed; `git diff --check` passed.

---

## 2026-11-16 — Fast-path timing V2 (harder shapes) result

The frozen run completed in one attempt: 4,766 provider calls, 61 invalid
responses, no early stop. Frozen-criteria decision: `SUPPORTED`.

| Arm | Correct | Median ms | 90th pct ms | Mean ms |
|---|---:|---:|---:|---:|
| A. Direct | 571/600 (2 unanswered) | 2964 | 4951 | 2987 |
| B. Race only | 593/600 | 1161 | 2157 | 1344 |
| C. Fast path | 598/600 | 32 | 1660 | 458 |

- Ratio C/A 0.0109 (interval 0.0094 to 0.0147); correctness +0.045
  (interval +0.020 to +0.075).
- 20 of 20 shapes promoted; promotion index median 7, latest 14 (`luhn_valid`,
  8 disagreements). 418 code-served answers, none wrong. No wrong stored
  example, no demotion. Both wrong fast-path answers came from the race.

Readings fixed in advance:

- First synthesised function gold-wrong and rejected by the gate: one,
  `eval_expression`, a syntax error rejected statically; the retry passed.
- Gold-wrong function promoted: one, `number_to_words`. It returns '' for 0.
  It differs from the reference on exactly 1 of the 10,000 inputs in range.
  It passed the gate on 8 examples and was never demoted. Wrong answers
  served: 0, because 0 was not in the request stream.
- Shapes never promoted: none.

No gate failure as the plan defines it. The latent fault shows the limit of
example-based promotion and of auditing only the inputs that arrive.

| Artifact | SHA-256 |
|---|---|
| `fast_path_timing_v2_hard_primary.jsonl` | `550c110445435754eeb39ba5ef45a6933dedb41db6889157ca207486fa6b36eb` |
| `fast_path_timing_v2_hard_primary_analysis.json` | `c69166f9e581b4213753cf84f4d8493df77966e69074de238bc7593edb19915e` |

---

## 2026-11-16 — Boundary probing before promotion

Chosen by the owner over an independent-implementation comparison, as the
response to the latent `number_to_words` fault promoted in the V2 run.

Added to `fast_path.py`: `build_probe_prompt`, `parse_probes`,
`propose_probes`, `answer_probes` and a probe step that runs once per shape
before the first synthesis attempt. New settings: `probe_enabled`,
`probe_model` (`google/gemini-3.8-flash`), `max_probes` (12),
`probe_max_tokens` (4096). Probe examples carry source `probe_agreement`.
`run_fast_path_timing_v1.py` now verifies stored examples against the
reference directly, because probe inputs lie outside the request stream.
`evaluate_fast_path_probes.py` measures probing on items with a buggy variant.

Results, all descriptive:

- Replay of the promoted wrong function: 12 probes proposed, 12 agreed, wrong
  function rejected on input 0, reference passed all 12.
- First 44-item evaluation invalid: 18 probe replies truncated at 1,024
  tokens. Kept as `fast_path_probe_eval_v1.jsonl`.
- Second 44-item evaluation: 516 probes, 502 agreed, 14 disputed. Buggy
  variants rejected 42 of 44. One accepted because no probe exposed an
  order-dependent fault; one untested because the probe reply was unusable.
  One reference rejected, `caesar_decode`, where the vendored reference
  shifts uppercase letters contrary to its specification.
- After that run an unparseable probe reply is retried once.

| Artifact | SHA-256 |
|---|---|
| `fast_path_probe_eval_v2.jsonl` | `3b2b6743286adb1304c146c6895a7d98fc8aad60c2ceaffb81fadb98487f6670` |
| `fast_path_probe_eval_v1.jsonl` | `a2a2a8537c45f090a006a2fd933a02e047cd84c3b444992d66cedf5aac519489` |
| `fast_path_probe_case_number_to_words_result.jsonl` | `fd79903ba58e452e70618ae2b6f1280f974584c26c2f7ade531c45f3b425024c` |

---

## 2026-11-16 — Harder benchmark with probing enabled (descriptive)

Label `probes_enabled`, benchmark already used once. 5,925 provider calls, 62
invalid responses, no unanswered request.

| Arm | Correct | Median ms | Mean ms |
|---|---:|---:|---:|
| A. Direct | 572/600 | 2791 | 2800 |
| B. Race only | 595/600 | 1166 | 1340 |
| C. Fast path | 598/600 | 33 | 437 |

- 20 of 20 shapes promoted on the first attempt, gate examples 18 to 20.
  Promotion index median 7, latest 12. First code-served index median 8.
- Every promoted function gold-correct. No demotion.
- Probes: 240 proposed, 234 unanimous, 6 disputed, 0 wrong against the
  reference, 0 outside the reference's domain.
- 425 code-served answers, none wrong. Background work about 1,443 s.
- No synthesised function was wrong in this run, so no probe rejection
  occurred; the run shows probing did not obstruct promotion or answer time.

| Artifact | SHA-256 |
|---|---|
| `fast_path_timing_v2_hard_probes.jsonl` | `796c59372613fc27ecbf0b3c7f6d142e2d2fd20272437ff1f61797733a806fa5` |
| `fast_path_timing_v2_hard_probes_analysis.json` | `4b45ee0ce969eb8da690e9ae8184bad0974ee2939b1ecdf9709ce17adef66181` |

---

## 2026-11-16 — Multi-step jobs, first build

The owner chose to move from single-step tasks to multi-step jobs. The first
stage keeps the plan in the caller's hands: the orchestrator executes a
declared plan and decides nothing except, by lookup, whether a step can be
answered by promoted code. A model-written plan is deferred.

Added: `pipeline.py` (job schema, validation, concurrent step execution,
metadata-only job log), `tests/test_pipeline.py`, `main.py --job-json`,
`examples/fast_path_job_ticket_triage.json`, and a `learn` argument to
`FastPathRouter.handle` so judgement steps are raced without being stored.

Reasoning for the two step kinds: a whole job that is a pure function would
simply be promoted as one function by the single-step fast path. Decomposition
earns its place only for mixed jobs, where some steps need a model and the
rest can go down to code. Letting a judgement step learn would invite a
keyword heuristic that reproduces a handful of examples; declaring the kind
prevents that. Discovering the kind automatically is not attempted.

Change to learning: `probe_after_examples` (3) lets the probe step run before
`min_gate_examples` arrived examples exist, with probe answers counting toward
the minimum. Found in the first live demonstration, where a rule over twelve
possible inputs reached only seven distinct examples in sixteen jobs and was
never promoted. This changes single-step behaviour too; the recorded timing
runs predate it.

Live demonstration (no gold, not evidence): 16 ticket-triage jobs. Jobs 1 to 3
ran every step on the race, 2.3 to 2.8 s. From job 4 all three function steps
ran as code and jobs took 0.86 to 1.66 s. One synthesised function was
rejected by the gate and its retry promoted, in the earlier of two demo runs.

Verification: full unit suite passed; `git diff --check` passed.

---

## 2026-11-16 — Fast-path jobs V1 freeze

`FAST_PATH_JOBS_V1_PLAN.md` freezes one four-arm run on
`fast_path_jobs_bench_v1.py`: 12 mixed job shapes, 20 jobs each, gold by
construction. Arms: one direct whole-job call, a whole-job race, the step
pipeline on the race, and the step pipeline over the fast path.

Added: `pipeline.build_job_prompt`, `FastPathRouter.race_prompt`,
`run_fast_path_jobs_v1.py`, `analyze_fast_path_jobs_v1.py`,
`tests/test_fast_path_jobs.py`. No provider call has touched the benchmark.
A live smoke test used one six-job shape outside it and is not evidence.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_jobs_bench_v1.py` | `68e092a8990939b876baabb7a4c611bae7ac07c1558b977d95cfd0dfa4fd13b4` |
| `config_fast_path.json` | `39cf0ef944193465e62c08001b423220b37a738a2ee9fddd7e28b9c0c32e7cc6` |
| `fast_path.py` | `bfae3e002d5ab8ebe23b1c5fa020e023fdc17fefde09fcf33f59e109bc331623` |
| `pipeline.py` | `bca87fc09cb826de1b6e5376b4eb38102ac0d5f5025662181d87bb472eed679d` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `4efc49ab45e68d09f026e75fca9e3aff2780fac8682b3b27f7fa983eda51afc2` |
| `run_fast_path_timing_v1.py` | `c1c242d8da450dd037848596648b0ec763f737ef957ddc0e22f703d7aea61ea5` |
| `run_fast_path_jobs_v1.py` | `f7398118495f8db27e902848cabd05e9e03f59389ef55666d85e74e010743289` |
| `analyze_fast_path_timing_v1.py` | `b01b8fab99b0f3724d7789bf2caa87e51e59137e6da49dc50fd998e792523b9a` |
| `analyze_fast_path_jobs_v1.py` | `68cd5ff613647929428e2e8ac9bdb1aea959e47711cd4d8ac01997e079e78004` |
| `FAST_PATH_JOBS_V1_PLAN.md` | `8a32094866ce0995390a0fef1462ac45d98bbb600cf66c62c72b32b66879745b` |

Verification: full unit suite passed; benchmark self-verify passed;
`git diff --check` passed.

---

## 2026-11-16 — Fast-path jobs V1 result

The frozen run completed in one attempt: 10,708 provider calls, 8 invalid
responses, no unanswered job. Frozen-criteria decision: `NOT_SUPPORTED`.

| Arm | Correct | Median ms | Mean ms |
|---|---:|---:|---:|
| A. Direct whole job | 234/240 | 2218 | 2269 |
| R. Whole-job race | 238/240 | 1233 | 1240 |
| B. Pipeline, race only | 238/240 | 2616 | 2614 |
| C. Pipeline, fast path | 240/240 | 1115 | 1402 |

- C/A time ratio 0.502, interval 0.416 to 0.784: fails the 0.75 limit.
  Correctness C minus A +0.025, interval 0.000 to +0.054: meets the margin.
- C/R 0.904 (0.800 to 1.284), correctness +0.008. B/A 1.179 (1.010 to 1.533).
  R/A 0.556 (0.469 to 0.740).
- Arm C steps: 447 function steps on code (median 26 ms, 0 wrong), 133
  function steps on the race (0 wrong), 380 judgement steps (0 wrong).
  Arm B: 4 wrong function steps of 580, 0 wrong judgement steps of 380.
- 27 of 29 function steps promoted, 0 gold-wrong, 0 demotions, 0 wrong
  examples, 0 judgement shapes stored.
- Not promoted: `store_aisle.aisle` (3 examples) and `greeting.hello` (4):
  domains smaller than `min_gate_examples`.
- Fixed-in-advance shapes: `dial_code` C median 1847 ms against R 1165 ms;
  `triple_code` C 1108 ms against R 1341 ms, and correct 20/20 against 18/20.
- After the fifth job of each shape, medians were A 2205, R 1220, B 2620,
  C 1050 ms.

Reading: decomposition without code is a cost; with code it roughly halves
time against one model but does not beat a whole-job race on this workload.
A fixed minimum example count cannot be met by a function whose whole domain
is smaller than that count.

| Artifact | SHA-256 |
|---|---|
| `fast_path_jobs_v1_primary.jsonl` | `a9b35987181a775c74ebadcf61280313bc9a88a0bd810cb6fc63efcde5eb30f5` |
| `fast_path_jobs_v1_primary_analysis.json` | `ed636371abc96d88aee1f7ce3a66d9198a655830c6e506e70ac71d7ed4cca349` |

---

## 2026-11-17 — Saturation rule and jobs V1 rerun

`fast_path.py` gained `_gate_minimum`: a shape whose last `saturation_window`
agreed inputs were all already stored may go to synthesis, and pass the gate,
with as few as `saturation_min_examples` examples. Each agreed observation
updates `repeat_streak`. Settings 5 and 2. Promotions under the rule carry
`gate.saturated`.

Descriptive rerun of jobs V1, label `saturation`: 10,700 provider calls, 8
invalid responses, no unanswered job. Correct A 233, R 239, B 240, C 240 of
240; medians 2205, 1071, 2266, 963 ms. C/A 0.437 (0.381 to 0.568); C/R 0.900
(0.797 to 1.298). 28 of 29 function steps promoted, all gold-correct; two
under saturation. `shipping_estimate.zone` was not promoted: one probe
example, unanimous across five models, contradicts the reference, and both
synthesis attempts were rejected at 12 of 13 examples. One wrong stored
example in total. The runner now records wrong examples with the reference
value.

| Artifact | SHA-256 |
|---|---|
| `fast_path_jobs_v1_saturation.jsonl` | `fecc89582efef69ececedb5437178e36dd45a18ea1557f03da730744da56a129` |
| `fast_path_jobs_v1_saturation_analysis.json` | `a52be2a75b5284f4b171ace998b81e5c83b89c3b4abfa5a091ee213dc673eb04` |

---

## 2026-11-17 — Fast-path jobs V2 (larger jobs) freeze

`FAST_PATH_JOBS_V2_LARGE_PLAN.md` freezes one four-arm run on
`fast_path_jobs_bench_v2_large.py`: 7 job shapes of 7 steps each, 15 jobs per
shape, long structured inputs. The primary comparison is the step pipeline
over the fast path against the whole-job race, the arm it could not beat in
V1. Settings changes since jobs V1: `answer_max_tokens` 1024 to 4096 for every
arm, and the saturation rule enabled. `analyze_fast_path_jobs_v1.py` gained
`--baseline` and `--time-limit`. No provider call has touched this benchmark.
Provider credit at the freeze: about $16.70.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_jobs_bench_v2_large.py` | `0821ca5e659feaa0980daef76d31117332ab643ab193bfc0f19cf15b12726f3e` |
| `fast_path_jobs_bench_v1.py` | `68e092a8990939b876baabb7a4c611bae7ac07c1558b977d95cfd0dfa4fd13b4` |
| `config_fast_path.json` | `7713a63fad7297eb16192b97500b52dbd0400cecb5476f52d7dbad110dc2494c` |
| `fast_path.py` | `5ec148e775d334871f20e9bccfb7b919c4a150e73679b39339f2272e21c64a04` |
| `pipeline.py` | `bca87fc09cb826de1b6e5376b4eb38102ac0d5f5025662181d87bb472eed679d` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `4efc49ab45e68d09f026e75fca9e3aff2780fac8682b3b27f7fa983eda51afc2` |
| `run_fast_path_timing_v1.py` | `c1c242d8da450dd037848596648b0ec763f737ef957ddc0e22f703d7aea61ea5` |
| `run_fast_path_jobs_v1.py` | `3a06f6a10e00169adae33ac43c4a669e333785968b9ae6de3426e05382d2b109` |
| `analyze_fast_path_timing_v1.py` | `b01b8fab99b0f3724d7789bf2caa87e51e59137e6da49dc50fd998e792523b9a` |
| `analyze_fast_path_jobs_v1.py` | `46aaf4797fc1844c9b084737604334ba284cc8ddcc1a97737be831a3e74268e7` |
| `FAST_PATH_JOBS_V2_LARGE_PLAN.md` | `ebde07340a4fedcc1fdd2f0deab9561303905e6fefcb9fdbe3c1f2de0c0bba57` |

Verification: full unit suite passed; benchmark self-verify passed;
`git diff --check` passed.

---

## 2026-11-17 — Fast-path jobs V2 (larger jobs) result

The frozen run completed in one attempt: 8,357 provider calls, 20 invalid
responses, no unanswered job. Decision under the frozen criteria, arm C
against arm R: `SUPPORTED`.

| Arm | Correct | Median ms | Mean ms |
|---|---:|---:|---:|
| A. Direct whole job | 99/105 | 3786 | 3969 |
| R. Whole-job race | 105/105 | 2791 | 2800 |
| B. Pipeline, race only | 104/105 | 5317 | 5531 |
| C. Pipeline, fast path | 105/105 | 1129 | 2155 |

- C/R 0.405 (0.340 to 0.877); correctness 0.000 (0.000 to 0.000).
- C/A 0.298 (0.228 to 0.660); +0.057. R/A 0.737. B/A 1.405 (1.087 to 1.812).
- Arm A errors: `stock_reorder` 5, `grade_report` 1. Arm B: one wrong job,
  first wrong step a function step on the race.
- 39 of 41 function steps promoted. `thread_digest.span`: both synthesised
  functions rejected by the gate. `stock_reorder.order_line`: one unanimous
  example in fifteen jobs, never synthesised.
- `log_triage.worst` is reported gold-wrong by the analysis; it fails only the
  benchmark's hand-written tests, whose log lines lack the 'HH:MM:SS' field the
  specification requires. It matched gold on every stream input.
- Three wrong stored examples, all probe answers where the reference is
  weaker than or silent relative to the specification: a negative amount in
  `invoice_audit.summary`, a quoted CSV field in `order_batch.rows`, a hyphen
  in a name in `meeting_actions.actions`. In that step one synthesis attempt
  was rejected at 13 of 14 before a later one was promoted; which example it
  failed was not recorded.

| Artifact | SHA-256 |
|---|---|
| `fast_path_jobs_v2_large_primary.jsonl` | `0e42c2f0c90dbefb0cc78061b3f45ee0b32ba347e0fef566f927582871de77c6` |
| `fast_path_jobs_v2_large_primary_analysis.json` | `845504cdf1b601a00fd5693a0225520fae8a5bbcf965e31976e7ce34e855b777` |

---

## 2026-11-17 — The router writes its own plans: build and freeze

The owner chose model-written plans as the next step. `planner.py` adds a
`PlanningRouter`: whole-task racing until a template has `plan_examples`
agreed answers, a planner model writing a step plan from the description and
input names, adoption only when the plan reproduces every agreed answer in a
trial run through the step pipeline, and an audit that drops a plan when a
fresh race agrees on something else. `FastPathRouter.start_prompt_race`
exposes every racer's answer. New settings: `planner_model`
(`openai/gpt-6-luna`), `planner_max_tokens` 8192, `plan_examples` 3,
`max_plan_attempts` 2, `plan_audit_rate` 0.1.

`fast_path_planned_bench_v1.py` gives each of the seven large-job shapes one
plain-language description. A live smoke run on two shapes, seven jobs each,
adopted a plan for both on the first attempt; every answer in every arm but one
direct call was correct. Not evidence.

`FAST_PATH_PLANNED_V1_PLAN.md` freezes one descriptive run. Provider credit at
the freeze: about $11.60.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v1.py` | `f45bae98a0d8b305ece27c5d831f4db09190d7327ad6d96933d3e8502132dda2` |
| `fast_path_jobs_bench_v2_large.py` | `0821ca5e659feaa0980daef76d31117332ab643ab193bfc0f19cf15b12726f3e` |
| `config_fast_path.json` | `ce3fb332fa510b89fa0db96087f2850b5fbf79e1540d8c6a07a51893893c9a4a` |
| `fast_path.py` | `b51396aac1deb7a14fdb12dfb365065f5e9099e21e7f4640e0d24ca08cc88302` |
| `pipeline.py` | `bca87fc09cb826de1b6e5376b4eb38102ac0d5f5025662181d87bb472eed679d` |
| `planner.py` | `9f9236703e29acf82912f6c081a2c0fa678cc03b4d641a71d099c827cda44139` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `4efc49ab45e68d09f026e75fca9e3aff2780fac8682b3b27f7fa983eda51afc2` |
| `run_fast_path_planned_v1.py` | `d5d24d842885037df4dc6464c7641db73b9dca69ac7770371647d4513951de0d` |
| `analyze_fast_path_planned_v1.py` | `5c57588248bbaa6358262b95c9383654d9db9d590f3396486688533852dc4d99` |
| `FAST_PATH_PLANNED_V1_PLAN.md` | `e15a816f68e86d7abd4b6a49906c0b1467a9cdde2a369efb443d253240b8fc8d` |

Verification: full unit suite passed (536 tests); description self-verify
passed; `git diff --check` passed.

---

## 2026-11-17 — Planned jobs V1 result

The frozen descriptive run completed in one attempt: 3,489 provider calls, 5
invalid responses, no unanswered job. Decision, C against R: `NOT_SUPPORTED`.

| Arm | Correct | Median ms | Mean ms |
|---|---:|---:|---:|
| A. Direct | 96/105 | 3823 | 3962 |
| R. Whole-task race | 103/105 | 2528 | 2504 |
| C. Planning router | 105/105 | 1986 | 1999 |

- C/R 0.786 (0.466 to 1.000): upper bound not below 1.0. C minus R +0.019
  (0.000 to +0.038). C/A 0.520 (0.310 to 0.668), +0.086.
- Plans adopted for 6 of 7 shapes, first plan-served job index 3 or 4.
  Attempts: 6 adopted, 2 rejected by trial (1/3 and 0/3 matched), 2 invalid.
- `order_batch`: both plans refused as `INVALID_STEP_TASK:INVALID_SIGNATURE`.
  The plan text was not kept, so which signature failed is unknown.
- Arm C routes: 69 jobs on a plan (median 1553 ms, all correct), 36 on the
  race (median 2768 ms, all correct). After adoption, medians A 3823, R 2422,
  C 1553 ms.
- Plan steps: 19 function (16 promoted), 7 judgement. Step executions:
  181 function on code, 36 function on the race, 80 judgement. No wrong job
  example, no plan demotion.

| Artifact | SHA-256 |
|---|---|
| `fast_path_planned_v1.jsonl` | `4c462b877dfb4129289e1dff877f9678bd54eebc4458c608d6f4be663a8d83a1` |
| `fast_path_planned_v1_analysis.json` | `913cda0eed7f53654084dc5f4830ab8aad408ae2c559a6050e8a79167a72d25d` |

---

## 2026-11-17 — Planner fixes and rerun authorised

At the owner's request: signature tidying and one retry with the refusal reason
in `planner.py` (`normalise_signature`, `plan_retries`), refused and rejected
plans kept in the record, and `plan_examples` lowered from 3 to 2. Recorded as
amendment 1 to `FAST_PATH_PLANNED_V1_PLAN.md`. Full suite passed (539 tests).
Credit before the rerun: about $9.45.

| Changed file | SHA-256 |
|---|---|
| `config_fast_path.json` | `b3ca27f9c3e828074293a51cc5a1530e73302998998a8d084dbcb99fef9cf06a` |
| `planner.py` | `8366396755502fcd320ffa6a22860afdb0ab5d5dd1375e051eb53a05aaa986a5` |
| `FAST_PATH_PLANNED_V1_PLAN.md` | `38a2e1a14014fa7791391cde991ee3f9c83acdd0dd9780627ace3c44a8193f5e` |

---

## 2026-11-17 — Planned jobs V1 rerun with fixes

Label `planned_v1_fixes`: 3,060 provider calls, 2 invalid responses, no
unanswered job. Decision: `NOT_SUPPORTED`.

| Arm | Correct | Median ms | Mean ms |
|---|---:|---:|---:|
| A. Direct | 101/105 | 3736 | 3941 |
| R. Whole-task race | 102/105 | 2391 | 2419 |
| C. Planning router | 103/105 | 2009 | 2249 |

- C/R 0.841 (0.716 to 1.087); C minus R +0.010 (-0.019 to +0.038).
- 8 plan attempts, all adopted on first try (one shape twice, after an audit
  demotion). No refused plan, so the validator fix and retry were not used.
- Plan steps 16 function (12 promoted), 8 judgement. Step executions: 130
  function on code, 80 function on the race, 101 judgement.
- Arm C routes: 88 plan jobs (87 correct, median 1862 ms), 17 race jobs
  (16 correct, median 2487 ms). After adoption: A 3709, R 2391, C 1867 ms.
- Wrong in C: `meeting_actions` job 0 on the race (overdue count 2 for 4);
  `invoice_audit` job 5 on a plan, final model step returned null. The audit
  then dropped that plan; a second plan was adopted.

| Artifact | SHA-256 |
|---|---|
| `fast_path_planned_v1_fixes.jsonl` | `c3b5a6c06db7198bc5bd107bbd4cc975683543d88119efbd4089932d8d6a75a2` |
| `fast_path_planned_v1_fixes_analysis.json` | `e8c413b24886d668478d1f8afc34ce7638dc70d52fc83c965a239e24541f08c5` |

---

## 2026-11-17 — Planner steering and speed feedback

The owner asked to steer the planner to smaller steps and asked whether any
feedback mechanism existed. Until now feedback covered correctness only (the
plan trial and the audit). Added: small-step guidance in `build_plan_prompt`;
`build_refine_prompt` and `PlanningRouter._maybe_refine`, which after
`refine_after_jobs` plan-served jobs reports to the planner which function
steps became code and which are still on the models, and adopts a revised plan
only if it passes the trial. Refinement attempts carry `kind: refine` and do
not count toward `max_plan_attempts`. Recorded as amendment 2. Full suite
passed. Credit before the run: about $7.05.

| Changed file | SHA-256 |
|---|---|
| `config_fast_path.json` | `64b85380071e693613b97697d31a48111ceab67fd0a9de5f907f520be124cca9` |
| `planner.py` | `06e432f3159fb0bd76c568ca2e163c9d143e7b2eae93979e2b7831fe7c7f7231` |
| `FAST_PATH_PLANNED_V1_PLAN.md` | `c499d3c22ddced01be3e183e01ae6eb65d301cb77a09cb322b3b085c46726262` |

---

## 2026-11-17 — Planned jobs V1, third run: steering and speed feedback

Label `planned_v1_steer`: 9,088 provider calls, 4 invalid responses, 26 HTTP
429 responses, no unanswered job. Decision: `NOT_SUPPORTED`.

| Arm | Correct | Median ms | Mean ms |
|---|---:|---:|---:|
| A. Direct | 95/105 | 3675 | 3904 |
| R. Whole-task race | 104/105 | 2429 | 2435 |
| C. Planning router | 105/105 | 1370 | 2225 |

- C/R 0.564 (0.397 to 1.091); C minus R +0.010 (0.000 to +0.029).
  C/A 0.373 (0.249 to 0.713).
- 13 plan attempts: 12 adopted, 1 rejected by trial (meeting_actions, 1 of 2).
  5 of them were speed refinements, all adopted, each after 4 jobs.
- Final plans: 83 function steps (79 promoted), 8 judgement. Step executions:
  768 function on code, 168 function on the race, 101 judgement.
- Last five jobs per shape: medians A 3723, R 2375, C 969 ms.
- `order_batch` C median 3900 ms against R 2683 ms: a 16-step plan with three
  function steps never promoted.

| Artifact | SHA-256 |
|---|---|
| `fast_path_planned_v1_steer.jsonl` | `b3f728f19cd548383af279e7826edd29ed7addfc8734ee75ee8335dbfa52ff05` |
| `fast_path_planned_v1_steer_analysis.json` | `9e912b76017943b20bc99fbd86d793af0b61607cc03a0cbe3883b96571ce0dbb` |

---

## 2026-11-17 — Planned jobs V2 freeze: prospective test on fresh jobs

The owner added credit and asked to continue. `fast_path_planned_bench_v2.py`
adds 7 new job shapes with plain-language descriptions and reference
functions qualified by hand-worked tests. `FAST_PATH_PLANNED_V2_PLAN.md`
freezes one prospective run of the planning router (steering and speed
feedback on) against the whole-task race. No provider call has touched these
jobs.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v2.py` | `a48b7995948e089d53ca40cf8b241e6111e78c273f5fa39853c742250091b4fb` |
| `config_fast_path.json` | `64b85380071e693613b97697d31a48111ceab67fd0a9de5f907f520be124cca9` |
| `fast_path.py` | `b51396aac1deb7a14fdb12dfb365065f5e9099e21e7f4640e0d24ca08cc88302` |
| `pipeline.py` | `bca87fc09cb826de1b6e5376b4eb38102ac0d5f5025662181d87bb472eed679d` |
| `planner.py` | `06e432f3159fb0bd76c568ca2e163c9d143e7b2eae93979e2b7831fe7c7f7231` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `4efc49ab45e68d09f026e75fca9e3aff2780fac8682b3b27f7fa983eda51afc2` |
| `run_fast_path_planned_v1.py` | `d5d24d842885037df4dc6464c7641db73b9dca69ac7770371647d4513951de0d` |
| `analyze_fast_path_planned_v1.py` | `5c57588248bbaa6358262b95c9383654d9db9d590f3396486688533852dc4d99` |
| `FAST_PATH_PLANNED_V2_PLAN.md` | `274701454f923abf1e9ef14e695c00c102043100fa0275554c03698fbc8ba1af` |

Verification: full unit suite passed; benchmark self-verify passed.

---

## 2026-11-17 — Planned jobs V2 result: supported on fresh jobs

The frozen prospective run completed in one attempt: 8,061 provider calls, 11
invalid responses, no unanswered job. Decision: `SUPPORTED`.

| Arm | Correct | Median ms | Mean ms |
|---|---:|---:|---:|
| A. Direct | 98/105 | 4275 | 4355 |
| R. Whole-task race | 102/105 | 2469 | 2552 |
| C. Planning router | 104/105 | 1534 | 2090 |

- C/R 0.621 (0.412 to 0.919); C minus R +0.019 (-0.019 to +0.067).
  C/A 0.359 (0.229 to 0.587); +0.057.
- 13 plan attempts: 12 adopted, 1 rejected (playlist refinement, 0 of 2).
  Six were speed refinements. No plan demotion, no wrong job example.
- Plan-served jobs 84, all correct, median 1261 ms. Race-served 21, 20
  correct (pick_list job 1 wrong).
- First plan-served job index: 2 for four shapes, 3 for two, 7 for
  timesheet (5 whole-task disagreements delayed its examples).
- Final plans: 74 function steps (70 promoted), 7 judgement. Step executions:
  689 function on code, 152 function on the race, 84 judgement.
- Last five jobs per shape: A 4623, R 2486, C 1063 ms.

| Artifact | SHA-256 |
|---|---|
| `fast_path_planned_v2_primary.jsonl` | `58419c3b641273822f1f819655c587323985239af8dd46bd01f8f246993f8139` |
| `fast_path_planned_v2_primary_analysis.json` | `062baa8b50c49431c45d6e4d1d8e6feb93f8effd881af8469ec7d4a310e9fbf2` |

---

## 2026-11-17 — Majority agreement, usage metering, immediate arrival

The owner asked to work through the listed next steps in order. Step 1 (real
tasks) waits on tasks from the owner; steps 2 and 3 start now.

- `PlanningRouter._agreement` takes an optional minimum: with
  `job_agreement_min` set, an answer given by at least that many racers, and by
  more than any other answer, counts as agreed. Default `null` keeps
  unanimity.
- `run_fast_path_planned_v1.py` wraps each arm's provider calls in a
  `UsageMeter` and writes calls and tokens per arm to each shape summary; the
  analysis sums them. `--arrival immediate` stops draining background work
  between jobs.
- Follow-up runs recorded in `FAST_PATH_PLANNED_V2_PLAN.md`.

Full suite passed (549 tests).

| Changed file | SHA-256 |
|---|---|
| `config_fast_path.json` | `0943897831b3793de717042cbda97a4470d49c327821ed079f7c97ac349bf41a` |
| `planner.py` | `98e5917acce35e5fbdef78d30b0904c1e1f2c18d370d5aca35ba4725fb73ce4e` |
| `run_fast_path_planned_v1.py` | `c27f73ab4e5f4fe9e751e7842848c612de2212c1e1b761ec4e17a149e9270f78` |
| `analyze_fast_path_planned_v1.py` | `644089f209b8eec130d250a2631f91c49e1f3a057f477120bd9b054afe964c4a` |
| `FAST_PATH_PLANNED_V2_PLAN.md` | `360a1786e7e0132b40724ba353645ca96585efa970f12e8221d385fe6137c85b` |

---

## 2026-11-17 — Follow-up 1: majority agreement (descriptive)

Label `majority`, `job_agreement_min` 4: 9,592 provider calls, no unanswered
job. Correct A 96, R 100, C 105 of 105. Medians A 4090, R 2585, C 1865 ms.
C/R 0.721 (0.472 to 1.024); C minus R +0.048 (+0.019 to +0.086).

- First plan job index 2 for five shapes, 3 for two; `timesheet` 2 (job 3)
  against 7 (job 8) under unanimity. No wrong job example, no demotion.
- 14 plan attempts: 12 adopted, 2 rejected (one first plan, one refinement).
- Final plans: 86 function steps (83 promoted), 7 judgement.
- Usage per arm: A 105 calls, 50,566 prompt and 27,932 completion tokens;
  R 525 calls, 281,442 and 358,348; C 8,962 calls, 2,020,135 and 1,393,248.
- Last five jobs per shape: A 3908, R 2641, C 967 ms.

Decision for follow-up 2: keep `job_agreement_min` 4, which brought plans
earlier with no observed safety cost.

| Artifact | SHA-256 |
|---|---|
| `fast_path_planned_v2_majority.jsonl` | `acf2741db820ff701f382ac6e1c317a60f5dc5cb4a17e69fa2264ae9fd46e477` |
| `fast_path_planned_v2_majority_analysis.json` | `416c0c875508cb688e2f97e2dd51a51d93753f172bdcd81b0650cd5fb656e2bd` |

---

## 2026-11-17 — Follow-up 2: back-to-back arrival (descriptive)

Label `immediate`, `job_agreement_min` 4, `--arrival immediate`: 7,266 provider
calls, 7 HTTP 429 and 3 invalid responses, no unanswered job.

- Correct A 96, R 100, C 99 of 105. Medians A 4074, R 2579, C 3117 ms;
  C 90th percentile 14,150 ms. C/R 1.209 (1.053 to 1.568); C minus R -0.010
  (-0.086 to +0.057). Both criteria fail.
- Arm C routes: 44 plan jobs (43 correct, median 6581 ms), 61 race jobs
  (56 correct). First plan job index 5 to 13; `expense_claims` none.
- 14 plan attempts: 10 adopted, 4 rejected. Final plans 78 function steps,
  36 promoted. Step executions: 127 function on code, 251 on the race.
- First wrong plan-served answer of any run: `bank_statement` job index 9.
- Usage: A 105 calls, R 525, C 6,636 (1,713,420 prompt and 1,279,034
  completion tokens).

Finding: adoption is gated on correctness only. Under live arrival a plan is
adopted while most of its steps are still raced one by one, which makes jobs
slower than a single whole-task race.

| Artifact | SHA-256 |
|---|---|
| `fast_path_planned_v2_immediate.jsonl` | `84642a8fe9f752f82b3998c36e5943c5aefd672193da75f45fa8485ac2d6d2a1` |
| `fast_path_planned_v2_immediate_analysis.json` | `db532fa5af5310d86dab9d62180e77f9a63c37ce983a64a45d4d29bfab0723d8` |

---

## 2026-11-17 — Shadow plans: go live only when fast

The owner chose to test a fix for the back-to-back result. `PlanningRouter`
now adopts a plan in shadow mode when `plan_shadow` is set: the whole-task race
keeps answering, `_shadow` runs the plan on each live job's inputs off the
answer path, drops the plan on an agreed mismatch, and switches it live once
its last `plan_live_window` runs each beat `plan_live_ratio` times the median
race time recorded for the template. Refinement counts shadow runs as uses.
Shape summaries record the plan's mode and shadow timings. Full suite passed
(552 tests). Credit before the run: about $11.85.

| Changed file | SHA-256 |
|---|---|
| `config_fast_path.json` | `eff69a362c563b90abce44cd08e442cac38beb0df66f9aa898e35573c1c1b066` |
| `planner.py` | `8e76fbb9146c106d61f9c4884fa75db7969349f5188980734952215451959f00` |
| `run_fast_path_planned_v1.py` | `6aeca26a05da142d6d7efe4400b805127f1bdc4cfe5bc550cd3c7d118efdc9f2` |
| `FAST_PATH_PLANNED_V2_PLAN.md` | `74b138f3b7f80426ba0b54da58cf77c9e3a83d00fbee078fa0787797c650a612` |

---

## 2026-11-17 — Follow-up 3: shadow plans under back-to-back arrival

Label `shadow`: 7,946 provider calls, 108 HTTP 429 and 12 invalid responses,
no unanswered job. Correct A 98, R 101, C 98 of 105. Medians A 4020, R 2451,
C 2834 ms; C 90th percentile 13,753 ms. C/R 1.157 (1.065 to 1.279); C minus R
-0.029 (-0.067 to 0.000).

- All 105 arm-C jobs answered by the race; no plan reached live mode.
  Recorded shadow-run times 6.2 to 43.4 s; race medians per shape 2.2 to
  4.5 s. One plan dropped on a shadow mismatch (`playlist`).
- 14 plan attempts: 12 adopted into shadow, 2 refinements rejected. Final
  plans 87 function steps, 30 promoted.
- Last five jobs per shape: A 4147, R 2506, C 7967 ms.
- Cause found in code: `FastPathRouter._models` is one pool used by the live
  race and by all background work, so background calls delay live ones.

| Artifact | SHA-256 |
|---|---|
| `fast_path_planned_v2_shadow.jsonl` | `1759f1f78dd41e9f2c88921840a1658f860ff8fda26d98d3605790dedb71bd5b` |
| `fast_path_planned_v2_shadow_analysis.json` | `7d8ba0651ceab2b9addb08e9e0822dcf8de88edc5acb95234f8c7d01d1c5b775` |

---

## 2026-11-17 — Live/background isolation and the real-tasks format (no provider calls)

The owner chose to keep the remaining credit (about $7.65) for a test on real
tasks. Meanwhile, two fixes for the second back-to-back flaw, tested against
fake models only:

- `FastPathRouter` has a separate background model pool
  (`background_model_workers`, default as large as the live pool) and a
  `background_context`; everything submitted through `_submit` runs in it.
  `pipeline.Orchestrator(background=True)` runs a job's steps on the
  background pool. `PlanningRouter` uses such an orchestrator for plan trials
  and shadow runs, and runs its own background work in the same context. A
  test checks that whole-task answers run on live threads and every step run
  on background threads.
- `PlanningRouter` allows one shadow run per task at a time; a run that would
  queue is skipped and counted in `shadow_skipped`.

These are not yet measured on live traffic.

For the owner's tasks: `real_tasks/` with a README describing the JSON format,
a made-up `example_invoice_check.json`, and `fast_path_real_bench.py`, which
loads every non-example file as a job shape for the planned-jobs runner and
explains format errors. Full suite passed.

| Changed file | SHA-256 |
|---|---|
| `fast_path.py` | `fe034b1b0fc35799017548e5dd7d9f090659676e756c32af9153b962d4f956f2` |
| `pipeline.py` | `fecc96aee7349fbf2229dad47207c7467a76c884fec281dd596d35185f528e83` |
| `planner.py` | `941d7f2baaa04caa7f92b5ae369760e3a10f6a0acdf2e925c87b6807aa3dccb3` |
| `fast_path_real_bench.py` | `cb24a842075f25b52d4fd601be560f88b7f150ab85f769e544c1a182c5471425` |
| `real_tasks/README.md` | `c6ec342711818564d90ed4e4e1adb003ea4fc2acafe205c60d73e7df58351e9c` |
| `real_tasks/example_invoice_check.json` | `5a9940bddd45ba86f013aa70f8a56e2dede4ee13cb00f14b670e71bc8bdcd1bd` |

---

## 2026-11-17 — Ceiling arm, frozen before its run

The owner pointed out that no run had a code-only arm and specified a ceiling
arm: hand-written code for the mechanical work, reading steps raced as arm C
races its judgement steps, drained arrival, per-arm metering, and the reading
of a perfect score stated in advance. Added `fast_path_ceiling_v1.py`
(reading steps for the seven fresh shapes) and arm D in
`run_fast_path_planned_v1.py` (`--ceiling`) and in the analysis
(`ceiling`: reading accuracy, C against D, medians of the first three and the
later jobs). Recorded as follow-up 4 in `FAST_PATH_PLANNED_V2_PLAN.md`. The
owner chose a full paired run (about $4 of $7.65). Full suite passed.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_ceiling_v1.py` | `a166f9e727199adffc9bb6ecf9137f28732c74c0375c7f21c291ba14c6c669e7` |
| `run_fast_path_planned_v1.py` | `47ae8affb3032d303bced2227b32a90885521661729a579ac558b9b33d58522d` |
| `analyze_fast_path_planned_v1.py` | `e9f83ace806fd733628076e6382ddb3fd08bdb0701788ab5aff7a16dfb5453d9` |
| `planner.py` | `941d7f2baaa04caa7f92b5ae369760e3a10f6a0acdf2e925c87b6807aa3dccb3` |
| `fast_path.py` | `fe034b1b0fc35799017548e5dd7d9f090659676e756c32af9153b962d4f956f2` |
| `pipeline.py` | `fecc96aee7349fbf2229dad47207c7467a76c884fec281dd596d35185f528e83` |
| `config_fast_path.json` | `eff69a362c563b90abce44cd08e442cac38beb0df66f9aa898e35573c1c1b066` |
| `FAST_PATH_PLANNED_V2_PLAN.md` | `347ca922f14c51d948bda3682bb00050997da80ec426db8a056c036eaa6decd8` |

---

## 2026-11-17 — Follow-up 4: ceiling arm result

Label `ceiling`: 9,337 provider calls, 8 invalid responses, no unanswered job.

| Arm | Correct | Median ms | Calls | Prompt tokens | Completion tokens |
|---|---:|---:|---:|---:|---:|
| A | 96/105 | 3891 | 105 | 50,566 | 28,193 |
| R | 98/105 | 2360 | 525 | 281,438 | 362,227 |
| C | 104/105 | 2146 | 8,182 | 1,833,042 | 1,290,226 |
| D | 105/105 | 834 | 525 | 91,516 | 18,679 |

- D reading steps correct 105/105. C/D 2.574 (1.590 to 3.534).
- Medians, first three jobs per shape: R 2385, C 2533, D 834; later jobs:
  R 2347, C 1956, D 838; last five: A 3908, R 2491, C 1198, D 870.
- Arm C, same settings as the frozen run: C/R 0.909 (0.535 to 1.245);
  correctness +0.057 (+0.010 to +0.133). All 7 shapes planned; 13 attempts all
  adopted; 80 function steps, 72 promoted. One wrong C answer, from the race.
- Not recorded as a decision: the frozen run's decision stands, and this
  descriptive re-run shows its time margin varies widely between runs.

| Artifact | SHA-256 |
|---|---|
| `fast_path_planned_v2_ceiling.jsonl` | `b708475aa1d2f8c6989791cdd53269935e788bb8980b503cbfaa62001e5840a7` |
| `fast_path_planned_v2_ceiling_analysis.json` | `f37b88d4a74ef0b10233655a29f4c655162b28576f330b88061c38f78ab81afc` |

---

## 2026-11-17 — Follow-up 5 authorised: isolation fixes under live traffic

The owner asked for both the real-task test and a live run of the isolation
fixes. The real-task test waits on tasks from the owner. Follow-up 5 recorded
in `FAST_PATH_PLANNED_V2_PLAN.md`. Credit before the run: about $20.95.

| File | SHA-256 |
|---|---|
| `fast_path.py` | `fe034b1b0fc35799017548e5dd7d9f090659676e756c32af9153b962d4f956f2` |
| `pipeline.py` | `fecc96aee7349fbf2229dad47207c7467a76c884fec281dd596d35185f528e83` |
| `planner.py` | `941d7f2baaa04caa7f92b5ae369760e3a10f6a0acdf2e925c87b6807aa3dccb3` |
| `config_fast_path.json` | `eff69a362c563b90abce44cd08e442cac38beb0df66f9aa898e35573c1c1b066` |
| `run_fast_path_planned_v1.py` | `47ae8affb3032d303bced2227b32a90885521661729a579ac558b9b33d58522d` |
| `FAST_PATH_PLANNED_V2_PLAN.md` | `42726e1a0475dfdcc41fc492651cd0cac5d7466dd734a4c9d8cca1843b453468` |

---

## 2026-11-17 — Follow-up 5: isolation fixes under live traffic

Label `isolated`: 6,660 provider calls, 6 invalid responses, no HTTP 429, no
unanswered job. Correct A 102, R 101, C 103, D 105. Medians A 3620, R 2448,
C 2432, D 838 ms. C/R 0.993 (0.963 to 1.075); correctness +0.019 (-0.019 to
+0.067). D reading 105/105; C/D 2.903.

- All 105 arm-C jobs answered by the race; C race-route median 2432 ms against
  R 2448 ms. Last five jobs per shape: R 2432, C 2386 ms.
- 11 plan attempts, all adopted into shadow; one dropped on a shadow mismatch
  (`playlist`). Six shadow runs finished in total, 4.9 to 47.2 s; none went
  live. 74 function steps, 38 promoted.
- Usage: C 5,505 calls (1,403,966 prompt and 1,158,966 completion tokens).

Reading: the pool separation removed the slowdown of the live path seen in
follow-up 3. Within 15 back-to-back jobs per shape, learning does not finish,
so the shadow rule never lets a plan serve.

| Artifact | SHA-256 |
|---|---|
| `fast_path_planned_v2_isolated.jsonl` | `1bea144dbcab2988276bbc10bde692b6318952477cb897ea96fcd585c27233e1` |
| `fast_path_planned_v2_isolated_analysis.json` | `dc7e98daa6d7f08adf2628a8140d2c29ba7afaa80020720dd7638821e7ae50f8` |

---

## 2026-11-17 — Write-up and spreadsheet brought up to date; follow-up 6 recorded

The owner has no real tasks to supply, so the real-task test is dropped. The
shared write-up gained a section on live traffic and the ceiling and corrected
limits; the spreadsheet gained five follow-up rows and a Ceiling sheet.
`run_fast_path_planned_v1.py` now takes several `--set` overrides and
`--jobs N`. Follow-up 6 (`long_stream`) recorded before its run. Credit
before the run: about $17.40.

| File | SHA-256 |
|---|---|
| `run_fast_path_planned_v1.py` | `53676003b38dcc69536957ffc7c3bb79515c75da06cd7ea7276fceb204c4a7e1` |
| `config_fast_path.json` | `eff69a362c563b90abce44cd08e442cac38beb0df66f9aa898e35573c1c1b066` |
| `planner.py` | `941d7f2baaa04caa7f92b5ae369760e3a10f6a0acdf2e925c87b6807aa3dccb3` |
| `fast_path.py` | `fe034b1b0fc35799017548e5dd7d9f090659676e756c32af9153b962d4f956f2` |
| `FAST_PATH_PLANNED_V2_PLAN.md` | `fb200f5655592fe5d6bcaa505740eb60ab755b3d9549096e0b9185510d1ee01a` |

---

## 2026-11-17 — Follow-up 6: long stream, cheaper learning

Label `long_stream`: four shapes, 40 jobs each, back to back, `max_probes` 4,
`job_agreement_min` 4, shadow plans, separate pools, ceiling arm. 7,025
provider calls, 7 invalid responses, no unanswered job.

| Arm | Correct | Median ms | Calls | Prompt tokens | Completion tokens |
|---|---:|---:|---:|---:|---:|
| A | 143/160 | 4014 | 160 | 81,152 | 47,835 |
| R | 149/160 | 2755 | 800 | 449,463 | 604,715 |
| C | 151/160 | 2239 | 5,265 | 1,451,151 | 1,221,962 |
| D | 160/160 | 836 | 800 | 140,799 | 30,938 |

- Live from job index 19 (`timesheet`, after 6 shadow runs), 24
  (`survey_scores`, after 3), 33 (`shipment_tracking`, after 12).
  `expense_claims` stayed in shadow: 17 of 20 function steps promoted, shadow
  runs 2.8 to 15.2 s against a race median of 2651 ms.
- Arm C routes: 44 plan jobs (43 correct, median 1602 ms), 116 race jobs
  (108 correct, median 2661 ms). After each shape went live: C 1678, 1789,
  845 ms; R 3110, 3261, 1900 ms; D 836, 819, 831 ms.
- C/R 0.813 (0.696 to 1.000); C minus R +0.012 (0.000 to +0.037).
  D reading 160/160; C/D 2.678.
- 9 plan attempts: 6 adopted, 3 rejected (1 plan, 2 refinements).

| Artifact | SHA-256 |
|---|---|
| `fast_path_planned_v2_long.jsonl` | `844adab42aada6d993f03a276a5d9ab75c4b68e5bf8d037636834fdcafe4cc6c` |
| `fast_path_planned_v2_long_analysis.json` | `5c6d921486826f87ea02d5c07631ee6ace1ee0e9814823e0d24a62e5daf47fe7` |

---

## 2026-11-17 — Follow-up 7 frozen: cheaper learning (handoff item 1)

New session, working through the handoff's open items in order at the owner's
request. `FastPathRouter` gains an optional `learning_models` roster: function
steps learned in the background (step races in plan trials and shadow runs,
and probe answers) ask only these models; live answers, live plan steps and
judgement steps keep the full roster. Default `null` keeps earlier behaviour.
`UsageMeter` now meters calls and tokens by purpose, and the analysis reports
them. Full suite passed (562 tests). Recorded as follow-up 7 in
`FAST_PATH_PLANNED_V2_PLAN.md`. Credit before the run: about $13.25.

| File | SHA-256 |
|---|---|
| `fast_path.py` | `01262b2e97fc24c494340a4224e81782ca85eae88510219d9d171b90ad087d89` |
| `planner.py` | `941d7f2baaa04caa7f92b5ae369760e3a10f6a0acdf2e925c87b6807aa3dccb3` |
| `pipeline.py` | `fecc96aee7349fbf2229dad47207c7467a76c884fec281dd596d35185f528e83` |
| `config_fast_path.json` | `785e0a8b2ba76b6be33d5ebdfb2c4b3533f27b70cbd16a77ef9bd9c01b3f42df` |
| `run_fast_path_planned_v1.py` | `e6696d96bfd20d1278b1ea98e58055fcde34b9f49ab10dc716b35548a3d684ce` |
| `analyze_fast_path_planned_v1.py` | `7f8c08f7b4eebddbb7c46be623be2e1456f36140b2161d3daea51a9ea7cf497e` |
| `FAST_PATH_PLANNED_V2_PLAN.md` | `e43d80fd7cb1e73b73dda43f198d1068c11d4c07e1aa96413e4f3c143222c2d9` |

---

## 2026-11-17 — Planned jobs V3 stage 1 frozen: new shapes and code-only rules, before any text exists

Handoff items 2 and 4 share one benchmark (`FAST_PATH_PLANNED_V3_PLAN.md`):
8 new, more varied job shapes, and keyword reading rules for a code-only arm,
written from the descriptions alone. Recorded here before the reading texts
are generated, so the rules cannot have been fitted to them. Follow-up 7 was
running meanwhile; nothing here touches its files.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `fast_path_code_only_v1.py` | `843a14b6496b675c01ea8f1f43a9c1916209142a93bd6c63ca3dea7bc101a9f5` |
| `fast_path_ceiling_v3.py` | `4420adde077c3d03c186f207a6b77f6d71c05a937d5c6360cd9806a90a6959a6` |
| `make_bench_v3_prose.py` | `ac306989534241c9f413f870596520193bbb9159ed60011396cfa7cafebed868` |
| `FAST_PATH_PLANNED_V3_PLAN.md` | `e19b8177286dd2ee196342082ea2d94d02994489eaada0e01792e45f04e46809` |

---

## 2026-11-17 — Follow-up 7: cheaper learning with a two-model learning roster

Label `lean_learning`: as follow-up 6 plus `learning_models`
`["google/gemini-3.8-flash", "openai/gpt-5.6-luna"]`. 4,866 provider calls
(follow-up 6: 7,025), 3 HTTP 429 and 2 invalid responses, no unanswered job.

| Arm | Correct | Median ms | Calls | Prompt tokens | Completion tokens |
|---|---:|---:|---:|---:|---:|
| A | 143/160 | 3631 | 160 | 81,152 | 47,431 |
| R | 148/160 | 2830 | 800 | 449,450 | 604,161 |
| C | 148/160 | 2759 | 3,106 | 951,053 | 1,100,486 |
| D | 160/160 | 854 | 800 | 140,795 | 30,229 |

- Arm C by purpose: whole-task races 720 calls, step and probe answers 2,217,
  probe proposals 74, synthesis 85, plans 10. Learning calls (everything but
  the whole-task race) about 2,386, against an estimated 4,660 in follow-up 6
  (not metered by purpose; its 116 race-routed jobs and a few audits account
  for about 600 of its 5,265 calls).
- Money did not fall: about $4.45 for this run against about $4.15 for
  follow-up 6. The learning pair includes the roster's most expensive model
  per token (`google/gemini-3.8-flash`, $0.75 and $3.75 per million prompt and
  completion tokens; `openai/gpt-6-luna` and `anthropic/claude-haiku-5.5` are
  $0.10 and $0.50), so fewer calls did not mean less spend. Cost is not an
  objective, but the remaining credit is a limit.
- Plans live: `expense_claims` from job index 30 (after 9 shadow runs, all
  15 function steps promoted; it never went live in follow-up 6),
  `survey_scores` from job index 34 (after 13). `shipment_tracking` stayed in shadow
  (25 of 26 function steps promoted; the unpromoted `action` step kept shadow
  runs at 2.1 to 4.4 s against a race median of 2.0 s). `timesheet` lost its
  plan to a shadow mismatch and had no attempts left. 16 plan-served jobs (all
  correct, median 1029 ms) against 44 in follow-up 6.
- C/R 0.975 (0.936 to 1.034); C minus R 0.000 (-0.050 to +0.038). Wrong job
  examples 0. D reading 160/160.

Reading: the learning roster cut learning calls by about half, as intended,
but neither time nor money improved in this run. Which plans the planner
writes, and whether one step resists promotion, varied more between the two
runs than anything the roster changed. One run per setting cannot separate
the two. A cheaper pair by price (for example `openai/gpt-6-luna` with
`deepseek/deepseek-v4.1-flash`, 240 of 251 agreed in the development data,
1 agreed and wrong) is untested.

| Artifact | SHA-256 |
|---|---|
| `fast_path_planned_v2_lean.jsonl` | `ad843e7d6aa69c10b862c52c289604854abe19893f222f6b4b1055d49bd58a11` |
| `fast_path_planned_v2_lean_analysis.json` | `c1cf18797b379ae53ad9dd2fd0c4955d47e8ec78c4fa7bfc352cce8644d8ee71` |

---

## 2026-11-17 — V3 reading texts generated and hand-checked (before any rule is scored)

`make_bench_v3_prose.py` (hash above) wrote 12 texts per label, 324 in all,
with one call per shape to `mistralai/mistral-large-4-0`. The assistant read
every text against its planted label before any rule or model saw it:
none excluded, 7 borderline texts kept with reasons (recorded in the file).
The sensor notes all name their site outright, and the delivery notes mostly
name a city and postcode; the urgency, department, diet, issue, request and
formality texts mostly do not use the label word.

| File | SHA-256 |
|---|---|
| `fast_path_planned_bench_v3_prose.json` | `efaf393f643cb108d10ecd0bd170856f5cf5149a249c01a5c6341044b9005cf4` |

---

## 2026-11-17 — Code-only rules scored on unseen text; V3 run frozen (stage 2)

Handoff item 2. `score_code_only_v1.py` scored the frozen keyword rules on the
hand-checked texts, with no provider call: 293 of 324 distinct texts (90.4%),
220 of 240 jobs on the 30-job stream. Perfect on urgency and site, weakest on
library requests (39/48) and diets (29/36). Details in `code_only_v1_scores.json`
and `FAST_PATH_PLANNED_V3_PLAN.md`.

Runner and analysis gain arm E (code only: rules plus reference code, no
model, never metered) and its summary (reading accuracy per shape; R, C and D
against E). Stage 2 of `FAST_PATH_PLANNED_V3_PLAN.md` frozen: 8 shapes, 20
jobs each, arms A, R, C, D, E, drained arrival, plans live on adoption. Full
suite passed (568 tests). Credit at the freeze: about $8.75.

| Frozen file | SHA-256 |
|---|---|
| `fast_path.py` | `01262b2e97fc24c494340a4224e81782ca85eae88510219d9d171b90ad087d89` |
| `planner.py` | `941d7f2baaa04caa7f92b5ae369760e3a10f6a0acdf2e925c87b6807aa3dccb3` |
| `pipeline.py` | `fecc96aee7349fbf2229dad47207c7467a76c884fec281dd596d35185f528e83` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `4efc49ab45e68d09f026e75fca9e3aff2780fac8682b3b27f7fa983eda51afc2` |
| `config_fast_path.json` | `785e0a8b2ba76b6be33d5ebdfb2c4b3533f27b70cbd16a77ef9bd9c01b3f42df` |
| `run_fast_path_planned_v1.py` | `6913fe3d017e0a9ba31f27ad37a29bd3295833439f036db8bc6697d6f20fe44e` |
| `analyze_fast_path_planned_v1.py` | `548f0ab690bd0b5cfcf16b2a72a11e15daa9010c56aaed449d1106c6525792d3` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `fast_path_planned_bench_v3_prose.json` | `efaf393f643cb108d10ecd0bd170856f5cf5149a249c01a5c6341044b9005cf4` |
| `fast_path_ceiling_v3.py` | `4420adde077c3d03c186f207a6b77f6d71c05a937d5c6360cd9806a90a6959a6` |
| `fast_path_code_only_v1.py` | `843a14b6496b675c01ea8f1f43a9c1916209142a93bd6c63ca3dea7bc101a9f5` |
| `score_code_only_v1.py` | `77140d74e9838a11c80e643453490b7ffc8573e8d749abc31be0fe4946fa7088` |
| `code_only_v1_scores.json` | `690ca3e75ff2c9142781976a2bec4816042f22130fcf695b550f726c444e5c3f` |
| `FAST_PATH_PLANNED_V3_PLAN.md` | `468c2348cd0b51cb37cef479ec123c57ef78948e32185f13cc4774861abb1514` |

---

## 2026-11-17 — Planned jobs V3 primary result (prospective; handoff items 2 and 4)

Label `v3_primary`: 8 fresh shapes, 20 jobs each, arms A, R, C, D, E, drained
arrival, plans live on adoption. 10,153 provider calls, 14 invalid responses,
no unanswered job. Cost about $2.43.

| Arm | Correct | Median ms | Last five ms | Calls | Prompt tokens | Completion tokens |
|---|---:|---:|---:|---:|---:|---:|
| A | 153/160 | 3086 | 3210 | 160 | 68,026 | 28,327 |
| R | 155/160 | 1957 | 1834 | 800 | 375,371 | 420,438 |
| C | 158/160 | 2078 | 1186 | 8,393 | 1,833,375 | 1,185,950 |
| D | 160/160 | 872 | 870 | 800 | 154,682 | 40,847 |
| E | 148/160 | 0.16 | 0.15 | 0 | 0 | 0 |

**Primary decision: NOT SUPPORTED.** C/R 1.062 (0.684 to 1.440): the time
criterion fails. C minus R +0.019 (+0.006 to +0.037): the correctness
criterion holds.

- Plans adopted for 7 of 8 shapes, all from job index 2; 126 plan-served jobs,
  all correct (median 1861 ms). `fleet_fuel` had both plans rejected and ran
  on the race throughout (its two wrong C answers came from the race). 15 plan
  attempts: 12 adopted, 3 rejected. 70 function steps, 62 promoted. No wrong
  job example, no demotion.
- Shapes where C was slower than R, with the reason in their records:
  `library_loans` (3343 against 2036 ms; three date-arithmetic steps,
  `overdue`, `days`, `most_title`, never promoted and raced in a chain),
  `room_bookings` (2264 against 1885; three floor-lookup steps unpromoted),
  `fleet_fuel` (no plan), and `ticket_queue` and `event_rsvps` before their
  steps were promoted. Where every step was promoted, C ran at about 0.8 to
  1.1 s against the race's 1.6 to 2.7 s.
- Ceiling: D reading 160/160; C/D 2.38 (1.54 to 3.33).
- Code-only test (fixed in advance): E 148/160, exactly as stage 1 predicted.
  C minus E +0.063 (+0.013 to +0.113): **C beats code**. D minus E +0.075
  (+0.038 to +0.119): **models read better than the rules**. R minus E +0.044
  (-0.006 to +0.094): the race does **not** clear the bar. E is about 10,000
  times faster than any model arm.

| Artifact | SHA-256 |
|---|---|
| `fast_path_planned_v3_primary.jsonl` | `0c9a5b7835e658c6d9fade95c3929aefc479839acbb3ab8455f4629fe356fb57` |
| `fast_path_planned_v3_primary_analysis.json` | `2af7cea26a5e75b1508169ad63c389a59ae392237ca47c16e3040a87cac0e67d` |

---

## 2026-11-18 — Write-once arm frozen (next step 1 of 3)

At the owner's request (credit topped up to about $10.50), the competitor the
planning router has to beat: `write_once.py`, a router that has one model
write the whole job once and keeps it only if it reproduces two agreed answers.
The runner gains arm W and `--arms`; `analyze_write_once_v1.py` analyses it.
Full suite passed. Plan: `FAST_PATH_WRITE_ONCE_V1_PLAN.md`.

| Frozen file | SHA-256 |
|---|---|
| `write_once.py` | `4f222c320a16269357d5aa45fa11a7e7f08edf196496b2aab026fe4e911f0ce2` |
| `run_fast_path_planned_v1.py` | `3f27601a162bfe3ed8e5ff59ce7f11e6054126ef864fdf3fe3759f520a864751` |
| `analyze_write_once_v1.py` | `a4eaf4b591bdabe17cf571d1328bd402fb5c2406ed2820e5d249867c7267f3df` |
| `analyze_fast_path_planned_v1.py` | `ac7a63d137d0f2eb21923e26e1bcd7738bda574b54f2d7288708a0c934d230a5` |
| `config_fast_path.json` | `785e0a8b2ba76b6be33d5ebdfb2c4b3533f27b70cbd16a77ef9bd9c01b3f42df` |
| `fast_path.py` | `01262b2e97fc24c494340a4224e81782ca85eae88510219d9d171b90ad087d89` |
| `planner.py` | `941d7f2baaa04caa7f92b5ae369760e3a10f6a0acdf2e925c87b6807aa3dccb3` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `fast_path_planned_bench_v3_prose.json` | `efaf393f643cb108d10ecd0bd170856f5cf5149a249c01a5c6341044b9005cf4` |
| `fast_path_ceiling_v3.py` | `4420adde077c3d03c186f207a6b77f6d71c05a937d5c6360cd9806a90a6959a6` |
| `fast_path_code_only_v1.py` | `843a14b6496b675c01ea8f1f43a9c1916209142a93bd6c63ca3dea7bc101a9f5` |
| `FAST_PATH_WRITE_ONCE_V1_PLAN.md` | `bd40c172c69c19b40591e83a736a702f8ee31617d2dbfe61922450edd0b792a1` |

---

## 2026-11-18 — Write-once arm result (descriptive)

Label `write_once_v1`: V3 jobs (8 shapes, 20 each), arms R, D, E, W, drained.
2,548 provider calls, 3 invalid responses, no unanswered job. Cost about $1.23.

| Arm | Correct | Median ms | Last five ms | Calls | Prompt tokens | Completion tokens |
|---|---:|---:|---:|---:|---:|---:|
| R | 155/160 | 1963 | 1866 | 800 | 374,422 | 415,263 |
| D | 160/160 | 925 | 925 | 800 | 154,688 | 45,288 |
| E | 148/160 | 0.17 | 0.17 | 0 | 0 | 0 |
| W | 156/160 | 1018 | 1002 | 948 | 227,352 | 147,728 |
| C (V3 primary, other run) | 158/160 | 2078 | 1186 | 8,393 | 1,833,375 | 1,185,950 |

- **Every shape adopted a program at its first attempt**, at job index 2
  (four shapes), 3 (two), 4 and 5. Each program had one reading step and 16
  to 50 lines of code. No demotion. 134 program-served jobs, 133 correct
  (median 977 ms); the one wrong answer was a reading, not code: the
  borderline `recipe_scaling` text flagged in the hand check ("No steak or
  salmon...") read as 'any' under the program's own, vaguer reading spec.
  The three other wrong W answers came from the race before adoption.
- W/R 0.519 (0.423 to 0.613); W minus R +0.006 (-0.013 to +0.025).
  W/D 1.10 (1.05 to 1.22); W minus D -0.025 (-0.050 to -0.006).
  W minus E +0.050 (-0.006 to +0.106).
- Against the planning router on the same jobs (other run, descriptive): W
  answered faster (1018 against 2078 ms median), went to code on every shape
  where C left `fleet_fuel` unplanned and three shapes with unpromoted steps,
  and made 948 calls against 8,393.

Reading: writing the job once, checked against two agreed answers, beat
learning it step by step on every measure except a small correctness margin,
and came within 10% of the hand-written ceiling. The planning router's
step-by-step learning is not justified on jobs like these.

| Artifact | SHA-256 |
|---|---|
| `fast_path_write_once_v1.jsonl` | `a3415cfecea27dcf7ccc726b0ed61d0d7f6f5a6c11442d11cd8e10545815ee82` |
| `fast_path_write_once_v1_analysis.json` | `5dcff012e82474c5a625c91b411ae6d00f981c4e57c2a09636924e89c4fd2151` |

---

## 2026-11-18 — Repair V1 frozen (next step 2 of 3)

`repair_attempts` (default 0) and per-step learning diagnostics, tested with
fake models; full suite passed. Plan: `FAST_PATH_REPAIR_V1_PLAN.md`.

| Frozen file | SHA-256 |
|---|---|
| `fast_path.py` | `753fef2c26534cabd0f6efbc7a2da0baf64b0ba3e2ac2572e2cd4217e2886caa` |
| `planner.py` | `941d7f2baaa04caa7f92b5ae369760e3a10f6a0acdf2e925c87b6807aa3dccb3` |
| `pipeline.py` | `fecc96aee7349fbf2229dad47207c7467a76c884fec281dd596d35185f528e83` |
| `config_fast_path.json` | `6d994e62ef672619a88aeb909032ea9681766decf274152e2b64d99d027cda10` |
| `run_fast_path_planned_v1.py` | `949b6dae148988ab4d55a8394aac1c343c29b2ccb0b082a01e744a99151541c7` |
| `FAST_PATH_REPAIR_V1_PLAN.md` | `7a1c0af0ef0a668468a87cffb193d27a2225d90d198ee79b7824478d1bf9742c` |

---

## 2026-11-18 — Repair V1 result (descriptive)

Label `repair_v1`: `library_loans`, `room_bookings`, `event_rsvps`, 20 jobs
each, arms R and C, `repair_attempts` 1. 4,375 provider calls, 6 invalid
responses. Cost about $1.47.

| Shape | C median (this run) | C median (V3 primary) | R median | C promoted |
|---|---:|---:|---:|---:|
| `library_loans` | 983 | 3343 | 2062 | 10/10 |
| `room_bookings` | 1434 | 2264 | 1920 | 11/12 |
| `event_rsvps` | 1826 | 1795 | 1793 | 11/12 |

- **Why steps stay on the models** (new diagnostics): each stuck step had
  plenty of agreed examples (28, with 12 agreed probes and no racer
  disagreement) and failed the gate on mismatches: 12 of 15 and 12 of 16
  examples matched on both blind attempts.
- **The repair did not help.** Two repairs were tried
  (`room_duration_pairs`, `maybe_entries`); shown two failing cases, the
  rewritten code matched fewer examples (6 of 17 and 10 of 17). Neither was
  promoted. No repair was needed in `library_loans`.
- The speed gains against the V3 primary run come from the planner writing
  different plans this time (every `library_loans` step was promoted), not
  from repair. Run-to-run variation in plans again dominates.
- All 60 C answers and all 60 R answers correct.

Reading: the stuck steps return structured values (lists of pairs or rows)
whose exact form the racers agree on but the code writer does not reproduce
from the spec. The fix would lie in the plan's step specs or in agreeing on a
canonical form, not in showing failures to the code writer. Given the
write-once result, this line is not worth pursuing further now.

| Artifact | SHA-256 |
|---|---|
| `fast_path_repair_v1.jsonl` | `59ae3d512287e934e14e7088be503382d27114f120f981aeb852ea2e08082f7c` |
| `fast_path_repair_v1_analysis.json` | `d31a159f21e2d3d393eedaea30ad464298040585ecc99e221a8e68e6b43978dd` |

---

## 2026-11-18 — Write-once V2 stage 1 frozen: unseen jobs and rules before any text exists

At the owner's request (estimated cost about $5.20 of $7.80). Plan:
`FAST_PATH_WRITE_ONCE_V2_PLAN.md`.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v4.py` | `7bdc4dc5a86c3e1710e3076c9ccf8f87fd7236ec6cd5851995caf550cfe2679d` |
| `fast_path_code_only_v2.py` | `37be79b8d1ff4bc45cb49e623612a280f3c658ba745e86bf27a4a0709c993ae2` |
| `fast_path_ceiling_v4.py` | `bcab5bb6034e1849397ad116d8e39030cc06673a749ff0691a8373c2bce61e82` |
| `make_bench_v4_prose.py` | `0a6a4b5080b9bda60858b56532757a94cb7f87252d526f5a9096a7c58b578f01` |
| `FAST_PATH_WRITE_ONCE_V2_PLAN.md` | `81c5829758ad8fbee89ba77399972b7542d75f80f8ce8ade15ed63d176b93dc9` |

Amendment before any text was kept: the first generation stopped at
`energy_meter` on a provider failure (`OPENROUTER_RESPONSE_INVALID`) and,
by design, saved nothing; the three shapes it had received were never read.
`make_bench_v4_prose.py` now retries a failed call (up to three attempts)
instead of stopping. The prompt is unchanged. New hash: `25f1ab5b6a1c8dbfa8c392e409f68669d386a662d04e50a7ef8d3b1f30c4ffc2`.

V4 texts generated (12 per label, 360 in all) and hand-checked before any
rule or model read them: 1 excluded (`flight_delays` information[3], which
fits rebook too), 2 borderline kept with reasons.

| File | SHA-256 |
|---|---|
| `fast_path_planned_bench_v4_prose.json` | `8b12829bdf1e69825d610c06940eaf6f7ede074b2894c47b843b4399ff3d4b7d` |

---

## 2026-11-18 — Write-once V2 stage 2 frozen

Rules v2 scored offline: 308/359 texts, 127/160 stream labels. Runs frozen in
`FAST_PATH_WRITE_ONCE_V2_PLAN.md`; the analysis gains a decision for W
against R and W/C, C/R pairs. Credit at the freeze: about $7.75.

| Frozen file | SHA-256 |
|---|---|
| `write_once.py` | `4f222c320a16269357d5aa45fa11a7e7f08edf196496b2aab026fe4e911f0ce2` |
| `run_fast_path_planned_v1.py` | `949b6dae148988ab4d55a8394aac1c343c29b2ccb0b082a01e744a99151541c7` |
| `analyze_write_once_v1.py` | `766c1365f4e2e1c8e5d552bcd6c4e9689ffd8fb5e2445c3adbc80700a150670f` |
| `config_fast_path.json` | `6d994e62ef672619a88aeb909032ea9681766decf274152e2b64d99d027cda10` |
| `fast_path.py` | `753fef2c26534cabd0f6efbc7a2da0baf64b0ba3e2ac2572e2cd4217e2886caa` |
| `planner.py` | `941d7f2baaa04caa7f92b5ae369760e3a10f6a0acdf2e925c87b6807aa3dccb3` |
| `fast_path_planned_bench_v4.py` | `7bdc4dc5a86c3e1710e3076c9ccf8f87fd7236ec6cd5851995caf550cfe2679d` |
| `fast_path_planned_bench_v4_prose.json` | `8b12829bdf1e69825d610c06940eaf6f7ede074b2894c47b843b4399ff3d4b7d` |
| `fast_path_ceiling_v4.py` | `bcab5bb6034e1849397ad116d8e39030cc06673a749ff0691a8373c2bce61e82` |
| `fast_path_code_only_v2.py` | `37be79b8d1ff4bc45cb49e623612a280f3c658ba745e86bf27a4a0709c993ae2` |
| `FAST_PATH_WRITE_ONCE_V2_PLAN.md` | `3b413a2b037f3accb4ce57e6e77dc53c5a3deafae21596c8e76019550558a7ec` |

---

## 2026-11-18 — Write-once V2 run 1 result (prospective)

Label `write_once_v2_primary`: V4 jobs (8 unseen shapes, 20 each), arms R, C,
D, E, W, drained. 14,206 provider calls, 40 invalid responses, no unanswered
job. **Cost about $5.62, against an estimate of $3.80** (arm C made 11,627
calls).

| Arm | Correct | Median ms | Last five ms | Calls |
|---|---:|---:|---:|---:|
| R | 153/160 | 2296 | 2416 | 800 |
| C | 150/160 | 1753 | 1074 | 11,627 |
| D | 159/160 | 912 | 926 | 800 |
| E | 127/160 | 0.14 | 0.16 | 0 |
| W | 151/160 | 963 | 910 | 979 |

**Primary decision: NOT SUPPORTED.** W/R 0.419 (0.352 to 0.468): the time
criterion holds. W minus R -0.013 (-0.100 to +0.050): the correctness
criterion fails.

- W adopted a program for every shape at its first attempt (job index 2 or
  3). 139 program-served jobs, 132 correct. Of the 7 wrong: 5 were code, all
  in `wine_orders`, where the program rounded the discounted value instead
  of the discount, which differs only when the discount ends in exactly half
  a cent, a case neither trial example contained. An audit caught the first
  such program and dropped it; the second had the same fault. 2 were
  readings (a cot request, a conference-room note), under the program's own
  reading specs.
- C's plans made the same rounding error on the same `wine_orders` jobs
  (C 14/20 there). The whole-task race got all 20 right.
- W against C: 0.55 of C's time (0.42 to 0.80), correctness +0.006 (0.000 to
  +0.019), with 1/12 of the calls. C against R: 0.76 (0.48 to 0.99),
  correctness -0.019 (-0.106 to +0.044).
- W against D: 1.06 of the ceiling's time (0.99 to 1.12), -0.050 (-0.125 to
  0.000). W and C against E: W +0.150 (-0.025 to +0.319); neither interval is
  wholly above zero, because the rules were right on `wine_orders` where the
  code-based arms were not.

Reading: on unseen jobs writing the job once was again about twice as fast as
the race and beat step learning on time, calls and correctness, but code
checked against two agreed answers can carry an edge-case rule error that the
race does not make. The two-example trial is too thin for rounding rules; the
probes the fast path uses for single steps would be the natural guard.

| Artifact | SHA-256 |
|---|---|
| `fast_path_write_once_v2_primary.jsonl` | `9223f62d65cd58aac9c43c1d89965da514c30ad2016ce2b6b2e2c3cebb40092e` |
| `fast_path_write_once_v2_primary_analysis.json` | `951ff93341bbe09b1c0abfaae39b223bf95efc64c84200102398682f710a91d4` |

---

## 2026-11-18 — Write-once V3 stage 1 frozen: probes and fresh unseen jobs

Owner topped up to about $13 and chose: edge-case probes for write-once
(`program_probes`, arm P in the runner), then a fresh prospective test with
jobs drained and back to back. Estimated cost about $4.20. Full suite passed.
Plan: `FAST_PATH_WRITE_ONCE_V3_PLAN.md`.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v5.py` | `917d653eac9cdd9b07b6b9509af298b4ae00e04e878fdf8551fe341dbbf44c55` |
| `fast_path_ceiling_v5.py` | `9e74e0302fff403da8c00ac6d1b35faec3edbd3ad96ea50f797fd687e8ebe620` |
| `make_bench_v5_prose.py` | `6a4143b8d034e9c83570bbc9732d21f46631e37a7390d4f78dfcd31ce42e15d1` |
| `write_once.py` | `a9add6feeab325a90b7c9c9afc79b0d819d11f98ef9405c4fcaf8c4772a62d7f` |
| `FAST_PATH_WRITE_ONCE_V3_PLAN.md` | `96e824456c8c3ce0724a5c839026b5ab4b0e549057609d4b6484e41164f56886` |

---

## 2026-11-18 — Write-once V3: texts hand-checked; runs frozen

V5 texts generated (324) and hand-checked before any model read them: 3
excluded, 4 borderline kept. Runs frozen in `FAST_PATH_WRITE_ONCE_V3_PLAN.md`.
Credit at the freeze: about $11.90.

| Frozen file | SHA-256 |
|---|---|
| `write_once.py` | `a9add6feeab325a90b7c9c9afc79b0d819d11f98ef9405c4fcaf8c4772a62d7f` |
| `run_fast_path_planned_v1.py` | `40c154947af6d6a8c62f25230f70e2cc99e2d1fa5b515fe6f4a4690fc646e30a` |
| `analyze_write_once_v1.py` | `4f52663c636a2d17a76bbc1edf9da6dde1e49ba102e94e5ac1e7e97353946cbf` |
| `config_fast_path.json` | `6d994e62ef672619a88aeb909032ea9681766decf274152e2b64d99d027cda10` |
| `fast_path.py` | `753fef2c26534cabd0f6efbc7a2da0baf64b0ba3e2ac2572e2cd4217e2886caa` |
| `fast_path_planned_bench_v5.py` | `917d653eac9cdd9b07b6b9509af298b4ae00e04e878fdf8551fe341dbbf44c55` |
| `fast_path_planned_bench_v5_prose.json` | `408e3b4b22cae81fda3246b7cce7a6059ea3f500c938d601dc5f1be43d1fd5a4` |
| `fast_path_ceiling_v5.py` | `9e74e0302fff403da8c00ac6d1b35faec3edbd3ad96ea50f797fd687e8ebe620` |
| `FAST_PATH_WRITE_ONCE_V3_PLAN.md` | `40cf04c1428e0635b3cfe1318808c3d05923ae515c19c65fbbdefb494b417e12` |

---

## 2026-11-18 — Write-once V3 run 1 result (prospective)

Label `write_once_v3_primary`: V5 jobs (8 unseen shapes, 30 each), arms R, D, W,
P (write once with 6 edge-case probes), drained. 5,651 provider calls, 2
invalid responses. Cost about $2.34.

| Arm | Correct | Median ms | Calls | Prompt tokens | Completion tokens |
|---|---:|---:|---:|---:|---:|
| R | 233/240 | 1925 | 1,200 | 519,379 | 556,581 |
| D | 240/240 | 931 | 1,200 | 229,928 | 74,583 |
| W | 240/240 | 948 | 1,385 | 312,361 | 159,795 |
| P | 238/240 | 961 | 1,866 | 451,967 | 266,605 |

**Primary decision: SUPPORTED.** P/R 0.499 (0.449 to 0.577); P minus R +0.021
(0.000 to +0.054).

- P adopted a program for every shape at its first attempt (job index 2, and
  4 for `shared_bills`). 222 program-served jobs, all correct; its two wrong
  answers came from the race before adoption. Probes: 48 proposed, 46 agreed
  by the racers, **0 failed**: no program was rejected by a probe.
- W (no probes) was also right on all 240 jobs; two of its first programs
  (`train_fares`, `reading_challenge`) failed the two-example trial and the
  second attempts were adopted. W/R 0.493 (0.456 to 0.529), +0.029 (+0.004 to
  +0.063).
- P against W: time 1.01 (0.96 to 1.12), correctness -0.008 (-0.025 to 0.000),
  about 35% more calls. P against D: 1.03 (0.98 to 1.14).

Reading: on fresh unseen jobs written with rounding, tie and threshold rules,
writing the job once was twice as fast as the race, at least as accurate, and
level with the hand-written ceiling. The probes caught nothing here, so this
run shows they are cheap, not that they help; the V4 rounding failure remains
their only motivating case.

| Artifact | SHA-256 |
|---|---|
| `fast_path_write_once_v3_primary.jsonl` | `76081c55e7814211f0c9081f4e766b0fbf7841bad5718eadf2354f7519b8c4db` |
| `fast_path_write_once_v3_primary_analysis.json` | `81fa6f983f79fe6bc3a560f7eda06db971ca8ea27194f551468bab0df33bd9da` |

---

## 2026-11-18 — Write-once V3 run 2: jobs back to back (descriptive)

Label `write_once_v3_immediate`: the same V5 jobs, arms R and P,
`--arrival immediate`. 3,036 provider calls, 2 invalid responses. Cost about
$2.11.

| Arm | Correct | Median ms | Last five ms | Calls |
|---|---:|---:|---:|---:|
| R | 239/240 | 1966 | 1889 | 1,200 |
| P | 237/240 | 1273 | 931 | 1,836 |

- P/R 0.647 (0.536 to 0.743); P minus R -0.008 (-0.017 to 0.000).
- Programs went live at job index 10 to 21 (median 13), against 2 to 4 with
  drained arrival: writing a program, trying it and running its probes takes
  longer than ten jobs arriving back to back. Until then the race answered.
- 129 program-served jobs, all correct (median 914 ms against the race's 2,015
  ms over the same jobs); the 3 wrong P answers came from the race. Probes:
  47 agreed, 0 failed.

Reading: under live traffic write-once still saves about a third of the time
over 30 jobs, and once live it runs at the ceiling's speed. Its start-up cost
is a fixed delay of about a dozen jobs, far shorter than the planning
router's 20 to 35 jobs, or never, in follow-ups 5 to 7.

| Artifact | SHA-256 |
|---|---|
| `fast_path_write_once_v3_immediate.jsonl` | `d0d63ebb366187b8a0f8369a191df4a1e3938f2e28431ab8c906a35005e5c84e` |
| `fast_path_write_once_v3_immediate_analysis.json` | `b6d19846fb7561793213740b89dbfa352b84eccebd62add2c672037e00b0fc3c` |

---

## 2026-11-18 — Write-once becomes the multi-step path (no provider calls)

At the owner's request (steps 1 to 3, with the planner on hard jobs; balance
about $17.39):

- `write_once.py`: programs and templates kept on disk (`store_dir`); readings
  may be made on every item of a list of texts or of a text field of a list of
  objects (`"each": true`, `"field"`), giving a list of labels; optional
  `write_early`: the first program is written and probed when a template is
  first seen, in parallel with the race, and tried on the examples as soon as
  they exist. Default behaviour otherwise unchanged.
- `main.py --task-json PATH` answers a plain-language `fast_path_task_v1`
  document through `WriteOnceRouter` (programs in `fast_path_programs/`).
- `config_fast_path.json`: `program_probes` 6 (probes on by default),
  `write_early` false until tested.
- `planner.py` marked superseded; kept for the record and for jobs a model
  cannot write whole.
- The runner pins arm W to no probes and no early writing, so earlier runs
  remain comparable, and gains arm Q (`--early`: probes plus early writing).

Full suite passed.

---

## 2026-11-18 — Hard jobs V1 stage 1 frozen, before any text exists

Plan: `FAST_PATH_HARD_JOBS_V1_PLAN.md`. The runner's ceiling arm reads every
item of a list when the reading has an `item_field`. Full suite passed.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v6.py` | `c4250db625cdce4dbd385314163ec0fcfc096666c27cba5bc8c67f61159f196d` |
| `fast_path_ceiling_v6.py` | `20fda45f20174a57dc9e3cbfd15130a6d8a8601054a9fec4f215e59d14a24084` |
| `make_bench_v6_prose.py` | `e7d3d885d45e52b17ad259184948de63df7b1d041f5afcf9f0c9b97f0b4ef498` |
| `write_once.py` | `16dbbae4096222fe95fb1633a1695e3556b31f7f643b72a16aa64111c769c1bd` |
| `run_fast_path_planned_v1.py` | `3e8741cc2701aa89eda9a94594a98fc3316fab0914c8e08dc6d6d0967f1944df` |
| `FAST_PATH_HARD_JOBS_V1_PLAN.md` | `51ea61289d06b139da5c24fa88534e676831ad977d23e81a3292f87a1fb0a68b` |

Amendment before any V6 text was kept: generation stopped at `menu_check`
after three `OPENROUTER_RESPONSE_INVALID` replies. The raw reply showed why:
the writer now reasons before answering and ran out of its 8,192-token limit
with no text. `make_bench_v6_prose.py` now allows 32,000 tokens and 600 s
per call and saves each finished shape to a `.partial` file so a failure
loses nothing. The four shapes received before the stop were never read and
were discarded. The prompt is unchanged. New hash: `bdb51a320dc06bd1b32c1db58bb0281bb5df70db947286a6eceb6f17330da2ba`.

---

## 2026-11-18 — Hard jobs V1: texts hand-checked; runs frozen

V6 texts generated (336) and hand-checked before any model read them: 13
excluded (two-allergen dishes), 4 borderline kept. Runs frozen in
`FAST_PATH_HARD_JOBS_V1_PLAN.md`. Credit at the freeze: about $17.

| Frozen file | SHA-256 |
|---|---|
| `write_once.py` | `16dbbae4096222fe95fb1633a1695e3556b31f7f643b72a16aa64111c769c1bd` |
| `run_fast_path_planned_v1.py` | `3e8741cc2701aa89eda9a94594a98fc3316fab0914c8e08dc6d6d0967f1944df` |
| `analyze_write_once_v1.py` | `8db4c3af8d0cac541af6dcc8806b56da042e2d440e7fbfe9480051be27ed1cfc` |
| `config_fast_path.json` | `2b94990b93115c29f80ca8035518f396d186dba1a8d353b2546d56d55c599577` |
| `fast_path.py` | `753fef2c26534cabd0f6efbc7a2da0baf64b0ba3e2ac2572e2cd4217e2886caa` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `pipeline.py` | `fecc96aee7349fbf2229dad47207c7467a76c884fec281dd596d35185f528e83` |
| `fast_path_planned_bench_v6.py` | `c4250db625cdce4dbd385314163ec0fcfc096666c27cba5bc8c67f61159f196d` |
| `fast_path_planned_bench_v6_prose.json` | `7e0ada753a1f1bbf589739d9fec3a640e81d2ec2eacb6a698f18a8c8a51ca1cb` |
| `fast_path_ceiling_v6.py` | `20fda45f20174a57dc9e3cbfd15130a6d8a8601054a9fec4f215e59d14a24084` |
| `FAST_PATH_HARD_JOBS_V1_PLAN.md` | `1ac6a9fa516e5b9b69dfe8a4c2f7e91dae579a501e4b5fc417185a13933e72ea` |

---

## 2026-11-18 — Hard jobs V1 run A result (prospective)

Label `hard_v1_primary`: V6 jobs (8 shapes, 20 each, about 7.4 readings per
job), arms R, C, D, P, drained. 30,807 provider calls, 208 invalid responses.
**Cost about $12.90, against an estimate of $6** (arm C: 18,178 calls and
8.4 million tokens). Run B is not started; the owner is asked first.

| Arm | Correct | Median ms | 90th pct ms | Calls |
|---|---:|---:|---:|---:|
| R | 143/160 | 2245 | 3202 | 800 |
| C | 108/160 | 2891 | 19741 | 18,178 |
| D | 140/160 | 1806 | 3130 | 5,895 |
| P | 143/160 | 2492 | 3941 | 5,934 |

**Primary decision: NOT SUPPORTED.** P/R 1.110 (1.017 to 1.195): slower than
the race. P minus R 0.000 (-0.038 to +0.038): the correctness bound also fails.

- **The planning router did not win where it was expected to: it did worst.**
  C against P: correctness -0.219 (-0.388 to -0.075), time 1.16 (0.93 to
  5.56), with three times P's calls. Its plans were wrong on most jobs of
  `applicant_screen` (6/20), `expense_lines` (9/20) and `review_digest`
  (16/20), and its unpromoted steps gave 12 to 18 s medians on three shapes.
- **Why write-once lost time here:** each reading of each item is its own
  race, run in parallel, so a job waits for the slowest of about seven races;
  the whole-task race waits for one. With one reading per job (V3 to V5) this
  did not arise. P was 1.38 times the ceiling's time even though both read
  per item: P also waited on the race before adoption and on program checks.
- Write-once adopted programs for 7 of 8 shapes (job index 2 to 4);
  `expense_lines` had both programs rejected on the trial and ran on the race
  throughout. 117 program-served jobs, 106 correct; most wrong answers were in
  `incident_log`, which every arm found hard (R 7/20, D 8/20, P 8/20, C 6/20):
  one misread severity among about seven notes flips the escalation rule.
- Probes ran only where some input is not read (3 shapes); none failed.

Reading: on jobs with many readings per job, writing the job once keeps its
accuracy but loses its speed advantage, because per-item reading races add a
max-of-N wait. Step-by-step planning does not help; it is the least accurate
and by far the most expensive arm. Batching a job's readings into one call is
the obvious next fix.

| Artifact | SHA-256 |
|---|---|
| `fast_path_hard_v1_primary.jsonl` | `8b772f509b9f5866205a91a603c4bb844b6e041b1a9ba03cd514fdcccd7634fc` |
| `fast_path_hard_v1_primary_analysis.json` | `8399c67bbcff543a6e23842cee47474e100fc8055cb7d90076834b4d2cb3f5ac` |

---

## 2026-11-20 — Reading fixes for many-reading jobs (no provider calls)

At the owner's request, the three open items from the hard-jobs result, all
opt-in settings of `WriteOnceRouter` (defaults unchanged), tested with fake
models only:

- `batch_readings`: a reading over a list is one race whose answer is a list
  of labels; an answer of the wrong length or with an unknown label is not
  used and the race waits for the next. Aim: remove the wait for the slowest
  of about seven per-item races.
- `uncertainty_gate`: readings and whole-task answers wait for a second valid
  answer and are flagged `uncertain` when the two differ (or only one comes).
  The answer is still returned; the flag goes with it.
- `adaptive_width` (`{"width": 2, "after": 5}`): after five races of a reading
  in which every valid answer agreed, race only the two models that won it
  most often; any disagreement restores the full roster. Idea from the SAGE
  preprint as summarised in the RAG survey the owner shared; not verified
  against the paper.

The runner gains arm B (`--fixes`: write once with probes plus all three) and
records each answer's `uncertain` flag; the analysis reports B against R and
P and accuracy of flagged against unflagged answers. Pull requests opened for
both repositories (Adaptive_Router #19, evolab #1). Full suite passed (618
tests).

---

## 2026-11-20 — Reading fixes V1 frozen

Plan: `FAST_PATH_READING_FIXES_V1_PLAN.md`. Credit at the freeze: about $14.20.

| Frozen file | SHA-256 |
|---|---|
| `write_once.py` | `a131c3afe9eb3407cc67f14915ab0d1920f11fee86542ae66072d64c0bab4ba1` |
| `run_fast_path_planned_v1.py` | `cb5052f891bba36b1e1ae7b2e75593102d0b16807204bfe4ad455c2278a274a1` |
| `analyze_write_once_v1.py` | `5db4340d3b6a9b29ace42df11fed5e25c78b036c5e984314d2f0db6358f82f2a` |
| `config_fast_path.json` | `2b94990b93115c29f80ca8035518f396d186dba1a8d353b2546d56d55c599577` |
| `fast_path.py` | `753fef2c26534cabd0f6efbc7a2da0baf64b0ba3e2ac2572e2cd4217e2886caa` |
| `fast_path_planned_bench_v6.py` | `c4250db625cdce4dbd385314163ec0fcfc096666c27cba5bc8c67f61159f196d` |
| `fast_path_planned_bench_v6_prose.json` | `7e0ada753a1f1bbf589739d9fec3a640e81d2ec2eacb6a698f18a8c8a51ca1cb` |
| `FAST_PATH_READING_FIXES_V1_PLAN.md` | `2b19740dfc253faf71b3e7480b2e8736d1a95f788d1146d37fec5382d1ed153d` |

---

## 2026-11-20 — Reading fixes V1 result (descriptive)

Label `reading_fixes_v1`: V6 hard jobs (8 shapes, 20 each), arms R, P, B,
drained. 7,502 provider calls, 10 invalid responses. Cost about $2.97
(estimate $6).

| Arm | Correct | Median ms | 90th pct ms | Calls | Prompt tokens | Completion tokens |
|---|---:|---:|---:|---:|---:|---:|
| R | 144/160 | 2261 | 3030 | 800 | 413,521 | 448,822 |
| P | 147/160 | 2595 | 4223 | 5,862 | 1,335,069 | 623,493 |
| B | 138/160 | 2289 | 3564 | 840 | 359,045 | 311,282 |

- **Speed and calls:** B used 840 calls against P's 5,862 (a seventh) and
  cut P's time to 0.88 (0.73 to 1.10), but was no faster than the race: B/R
  1.01 (0.79 to 1.27). The speed advantage is not restored.
- **Accuracy fell:** B minus R -0.038 (-0.088 to -0.006); B minus P -0.056
  (-0.156 to +0.019). Most of the loss is `incident_log` (B 4/20, P 11/20,
  R 8/20) and `expense_lines` (B 17, P 20): reading all items in one call,
  or on two models, reads severities less well than racing each item. This run
  cannot separate batching from the narrower race.
- **The uncertainty flag works:** 17 of B's answers were flagged and only 3
  of those were right (18%); unflagged answers were right 135 of 143 times
  (94%). The flag caught 14 of B's 22 wrong answers (64%).
- Programs adopted: B 8 of 8 shapes (one invalid first program); P 7 of 8
  (`menu_check` rejected twice).

Reading: batching and narrow races make write-once cheap on many-reading jobs
but cost accuracy and do not beat the race on time. The uncertainty gate is
the useful part: it separates answers that are almost always right from ones
that are mostly wrong.

| Artifact | SHA-256 |
|---|---|
| `fast_path_reading_fixes_v1.jsonl` | `9fd275219631ea37ee68b7b201614594ca8d53c955d37822218df9c67cbe2e4c` |
| `fast_path_reading_fixes_v1_analysis.json` | `4025ba86ccc29d08dade79070043e185b7a8a6ab7ac552b8c3e7ebdf4432782a` |

---

## 2026-11-21 — Real task V1 frozen: the owner's bank transactions

First run on real work. Plan: `REAL_BANK_V1_PLAN.md`. The export itself is not
committed; its SHA-256 is recorded so the run can be tied to it:
`07f1d2eb3aef7abcc02ad7010b629017774d85aa4cab5884770f2eb1b08b8e46`. `.gitignore` gains `real_tasks/private/`.

| Frozen file | SHA-256 |
|---|---|
| `real_bank_categorise_v1.py` | `984df867d1755491cb1649d30ba5fc837ec181d0378aea1a03df655792e80e39` |
| `REAL_BANK_V1_PLAN.md` | `8fa76cec0e441d195b3b9e05d1e7a944008713932c25f41b13348b9ed4baea00` |
| `fast_path.py` | `753fef2c26534cabd0f6efbc7a2da0baf64b0ba3e2ac2572e2cd4217e2886caa` |
| `config_fast_path.json` | `2b94990b93115c29f80ca8035518f396d186dba1a8d353b2546d56d55c599577` |

---

## 2026-11-21 — Real task V1 result: bank transaction categories

475 provider calls, all titles answered. Cost about $0.25. Test: 1,934
transactions from 2026-03-01, scored against Monzo's own category.

| Arm | Correct | Accuracy | Transactions needing a model | Mean time per transaction |
|---|---:|---:|---:|---:|
| E. Code only (training table, unseen to `general`) | 1,636 | 84.6% | 0 | 0 ms |
| M. Models only (race per merchant) | 1,230 | 63.6% | 1,934 | 1,070 ms |
| H. Hybrid (table, unseen merchants to the race) | 1,836 | 94.9% | 303 | 200 ms |
| H2. Hybrid that keeps learning | 1,820 | 94.1% | 59 | 39 ms |

- **Code first, models for the new, wins**: the hybrids beat code alone by
  about 10 points and models alone by about 31, and need a model for 3% (H2)
  to 16% (H) of transactions.
- Models alone are poor here because the categories follow Monzo's and the
  owner's filing conventions, which a merchant's name does not reveal: the
  largest disagreements were entertainment read as transport (241
  transactions), eating out as general (197) and entertainment as eating out
  (123). On merchants unseen in training the race was right for 208 of 303
  transactions (69%), still far better than the code-only fallback.
- The racers all agreed on 68 of the 95 merchants. Median race 1.2 s.
- Prediction held except the order of the hybrids: H2 was 16 transactions
  behind H, because a merchant's first Monzo category, which H2 then reuses,
  was sometimes not its usual one.

Only aggregate figures are committed (`real_bank_v1_summary.json`, no
merchant names); per-merchant detail is in the git-ignored
`real_tasks/private/`.

| Artifact | SHA-256 |
|---|---|
| `real_bank_v1_summary.json` | `91eb2e26f00fc2ab3e06c46cdfd0c2769c35f4f8d863fd2219a8fe0fb94c6e8c` |

---

## 2026-11-25 — Decision rules, answer cache, flag fallback (no provider calls)

- `fast_path.decide()`: the rules "first" and "majority". With majority, a tie or any
  dissent is flagged.
- `write_once` gains two settings:
  - `decision: "majority"`, for readings and whole-task races;
  - `flag_fallback`: a flagged program answer is served from a decided whole-task
    race.
- `answer_cache`: serves an exact input's agreed answer without a race. It is off by
  default.
- The runner gains arms F and M (`--flagged`), and the analysis gains F and M
  comparisons and a fallback summary.
- Tests: 637 pass.

Reason: the change-signals labeller (the owner's real daily task, restarted 2026-11-25)
showed one fast outlier model creating a "sell" label that four of five models rejected.

## 2026-11-25 — Flag fallback V1 frozen (Phase B)

Plan: `FAST_PATH_FLAG_FALLBACK_V1_PLAN.md`. Credit at the freeze: $10.85.

| Frozen file | SHA-256 |
|---|---|
| `write_once.py` | `aea8eb0fb4476b9094a1387b66f602044cafb293b8e771b8d042132f6c85c116` |
| `run_fast_path_planned_v1.py` | `621501e9978fc4340652a476c5011595c2348b63f1c48f714009f00b04023158` |
| `analyze_write_once_v1.py` | `7645a4d4be8897633e9404fb2f5dbb1ff7837a78d3b8d903c835fc4e0084932c` |
| `config_fast_path.json` | `b1a26ee68d335790895d1913ab9fc8ed2ef009465e67e9768f8588b5d44cd54b` |
| `fast_path.py` | `d02ccdff7d5440e9bb9ac385df5d5f75c9f3872032e5884786732b1ea6d560a1` |
| `fast_path_planned_bench_v6.py` | `c4250db625cdce4dbd385314163ec0fcfc096666c27cba5bc8c67f61159f196d` |
| `fast_path_planned_bench_v6_prose.json` | `7e0ada753a1f1bbf589739d9fec3a640e81d2ec2eacb6a698f18a8c8a51ca1cb` |
| `FAST_PATH_FLAG_FALLBACK_V1_PLAN.md` | `4d71ed42cb8a694a4485916ebacbc800b5546ceddfb47e48b2eb7186e9c1b7a0` |

## 2026-11-25 — Flag fallback V1 result (descriptive)

Label `flag_fallback_v1`: V6 hard jobs (8 shapes, 20 each), arms R, F and M, drained.
14,331 provider calls, 8 invalid responses. Cost about $4.30 (estimate $6.20).
Credit left: $6.55.

| Arm | Correct | Median ms | 90th pct ms | Calls |
|---|---:|---:|---:|---:|
| R | 140/160 | 2279 | 2944 | 800 |
| F | 147/160 | 3237 | 5605 | 6,663 |
| M | 148/160 | 8447 | 16975 | 6,868 |

- **F against R, served accuracy:** +4.4 points (+1.2 to +8.7). The frozen criterion
  (lower bound above −2 points) is **met**.
- **F against R, time:** 1.42 (1.29 to 1.61). F is slower.
- **F's fallback:** 9 of 140 program answers were flagged (6.4%). The fallback got 5 of
  9 right; the program would have got the same 5. Median 30 s. Unflagged program
  answers were right 126 of 131 times (96%).
- **M against R:** +5.0 points (+0.6 to +9.4), at 3.7 times R's time. M's flag:
  unflagged 119/122 right, flagged 29/38.

Reading: the flag filters well and the program is accurate. A majority re-decision of
flagged answers adds time but not accuracy on these jobs. Majority suits one-off
judgement steps, not every reading.

| Artifact | SHA-256 |
|---|---|
| `fast_path_flag_fallback_v1.jsonl` | `a62bfbf8dc8f544e0e60e72fe87c0999a663bb99f11c7bf9b0850edebd316c4f` |
| `fast_path_flag_fallback_v1_analysis.json` | `9817a71aef82486a17a0c25c927fef10d88fb817bea77a5488d8f08720108f57` |

## 2026-11-25 — Needs review and race alongside (no provider calls)

- `write_once` gains two options:
  - `flag_fallback: "review"`: a flagged answer is returned marked `needs_review`,
    with no retry.
  - `race_alongside`: the whole-task race and the program start together, and the
    first trusted answer is served. Trusted means an unflagged program answer, or two
    racing models agreeing.
- The runner gains arm S (`--alongside`).
- Tests: 655 pass.

## 2026-11-25 — Race alongside V1 frozen

Plan: `FAST_PATH_ALONGSIDE_V1_PLAN.md`. Credit at the freeze: $26.53.

| Frozen file | SHA-256 |
|---|---|
| `write_once.py` | `ab65b4dc3bdf8bddbdc2696cf4f795b59159b99c4d1c0d105dcf94441da3d5c1` |
| `run_fast_path_planned_v1.py` | `0b59e4e1a5b5d39d643c672dc9a8af385c578aa0582579f300bc79126d2dffc2` |
| `analyze_write_once_v1.py` | `fd085da9c3ed9f1edd5fe19cf4b40f22e3094080eddb83f0c69cfe553fbbd6ac` |
| `config_fast_path.json` | `b1a26ee68d335790895d1913ab9fc8ed2ef009465e67e9768f8588b5d44cd54b` |
| `fast_path.py` | `d02ccdff7d5440e9bb9ac385df5d5f75c9f3872032e5884786732b1ea6d560a1` |
| `fast_path_planned_bench_v6.py` | `c4250db625cdce4dbd385314163ec0fcfc096666c27cba5bc8c67f61159f196d` |
| `fast_path_planned_bench_v6_prose.json` | `7e0ada753a1f1bbf589739d9fec3a640e81d2ec2eacb6a698f18a8c8a51ca1cb` |
| `FAST_PATH_ALONGSIDE_V1_PLAN.md` | `ae25e42658ff6f4439327c174f2830cd44c26c1c41ba2855acfd2f6616264384` |

## 2026-11-25 — Race alongside V1 result (descriptive)

Label `alongside_v1`: V6 hard jobs, arms R and S, drained. 8,063 provider calls,
including 56 rate-limit errors and 11 invalid responses. Cost about $3.08 (estimate
$4.70). Credit left: $23.45.

| Arm | Correct | Median ms | 90th pct ms | Calls |
|---|---:|---:|---:|---:|
| R | 140/160 | 2262 | 2984 | 800 |
| S | 147/160 | 2931 | 4345 | 7,263 |

- **S against R:** correctness +4.4 points (0.0 to +10.0), which meets the bound.
  Time 1.30 (1.23 to 1.40), which does not. The speed advantage is not restored.
- **S's routes:**
  - race, after two models agreed (including about 20 jobs before a program existed):
    137 answers, 129 right;
  - program: 23 answers, 18 right.
- **Reading:** on these jobs the accuracy gain comes mainly from waiting for two racers
  to agree. The written program adds little once that is done. A race-until-two-agree
  arm with no program would separate the two causes.

| Artifact | SHA-256 |
|---|---|
| `fast_path_alongside_v1.jsonl` | `da03694d38aa2de15a3e8d9242c35f3c5298c564126bc755b21e5b73c86b224f` |
| `fast_path_alongside_v1_analysis.json` | `a05cc1d4e3d9cdbcd45325dda5a8d4e7283161169029753232e70a671532bc0c` |

## 2026-11-25 — Agreement rule and arm G (no provider calls)

`fast_path.decide()` gains the rule "agreement": it returns the first answer two models
agree on, and otherwise falls back to the majority, flagged. The runner gains arm G
(`--agreement`): a whole-task race to agreement, with no program. Tests: 658 pass.

## 2026-11-25 — Agreement race V1 frozen

Plan: `FAST_PATH_AGREEMENT_V1_PLAN.md`. Credit at the freeze: $23.45.

| Frozen file | SHA-256 |
|---|---|
| `fast_path.py` | `36d46393af4c1377e0aa6bc8750db143a4a87da4e406542ec719fe74af128aca` |
| `run_fast_path_planned_v1.py` | `cf738a1d8157efd2c7c726c2eddb883645cf2acc770780d89426c173a991e975` |
| `analyze_write_once_v1.py` | `861a418a16cf8b0dc288132a332350fb1b6e8b26cfd2a29a85b6a778dc830b81` |
| `config_fast_path.json` | `b1a26ee68d335790895d1913ab9fc8ed2ef009465e67e9768f8588b5d44cd54b` |
| `fast_path_planned_bench_v6.py` | `c4250db625cdce4dbd385314163ec0fcfc096666c27cba5bc8c67f61159f196d` |
| `fast_path_planned_bench_v6_prose.json` | `7e0ada753a1f1bbf589739d9fec3a640e81d2ec2eacb6a698f18a8c8a51ca1cb` |
| `FAST_PATH_AGREEMENT_V1_PLAN.md` | `7018572ff6c7b692c925b37340c70aec3edf049377c0914662d79a39d015325b` |

## 2026-11-25 — Agreement race V1 result (descriptive)

Label `agreement_v1`: V6 hard jobs, arms R and G, drained. 1,600 provider calls,
11 invalid responses. Cost about $1.77 (estimate $2.10). Credit left: $21.68.

| Arm | Correct | Median ms | 90th pct ms |
|---|---:|---:|---:|
| R | 142/160 | 2276 | 3062 |
| G | 144/160 | 2813 | 3870 |

- **G against R:** +1.25 points (−3.1 to +6.3), at 1.24 times R's time (1.18 to 1.34).
  **Not confirmed:** agreement alone does not give the gain.
- **Correction:** race alongside V1's reading ("the gain comes mainly from agreement")
  was confounded by which jobs the race won. Across runs, the program arms score
  147 to 148 and the races 140 to 144. The written program is the source of the
  accuracy gain on these jobs, at 1.1 to 1.4 times the race's time.

| Artifact | SHA-256 |
|---|---|
| `fast_path_agreement_v1.jsonl` | `dab8c7ea6510e6198fbe2547596b9e3c6ecc826eefb52205d3e7a610c4307f28` |
| `fast_path_agreement_v1_analysis.json` | `3faae5ec7ca710a4ce289d25d50ba45a854023f92d163c30f6fa4aa56e742e13` |

---

## 2026-11-25 — Phase C bench V7 frozen (before its prose)

`fast_path_planned_bench_v7.py` contains eight new job shapes, none of them used
before, in two families:

- **One reading, calculation-heavy:** `parcel_postage`, `room_booking`,
  `tip_split`, `library_fines`. Each has one note, plus half-up rounding, caps,
  thresholds and ties.
- **Many readings, every list item read:** `ticket_triage`, `shopping_receipt`,
  `repair_requests`, `party_replies`.

The reference functions are checked against hand-worked cases. The prose is written
next, by `make_bench_v7_prose.py` with `mistralai/mistral-large-4-0`, a model outside
the race roster. `analyze_phase_c.py` adds the per-family comparisons. Tests: 661 pass.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v7.py` | `8239bebf7982ee7c846033d38d64d1e47de6308d5a28a70602e77703d0b726c0` |
| `make_bench_v7_prose.py` | `c6789a69e415183724dd8960fc47b99a8679c221ac2a83a54c2e1c5509fcf8df` |
| `analyze_phase_c.py` | `c38ba05e9bee2c04780ea37abe4fb8a0dd80efb5a2b093871c4d9b3286be4c77` |

## 2026-11-25 — V7 prose written and hand checked; Phase C V1 frozen

- **Prose:** written by `mistralai/mistral-large-4-0` (12 texts per label).
- **Hand check:** all 288 texts read against their labels. One was excluded
  (party_replies / maybe: "Tentatively yes…", which could fairly be read as a yes).
  The bench's SHA-256 is unchanged since its freeze.
- **Plan:** `FAST_PATH_PHASE_C_V1_PLAN.md` (prospective).
- **Credit at the freeze:** $21.50.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v7.py` | `8239bebf7982ee7c846033d38d64d1e47de6308d5a28a70602e77703d0b726c0` |
| `fast_path_planned_bench_v7_prose.json` | `8ae92d04867117e261984bd397d944959e5840113d286742c6846e018399df8f` |
| `write_once.py` | `ab65b4dc3bdf8bddbdc2696cf4f795b59159b99c4d1c0d105dcf94441da3d5c1` |
| `fast_path.py` | `36d46393af4c1377e0aa6bc8750db143a4a87da4e406542ec719fe74af128aca` |
| `run_fast_path_planned_v1.py` | `cf738a1d8157efd2c7c726c2eddb883645cf2acc770780d89426c173a991e975` |
| `analyze_write_once_v1.py` | `861a418a16cf8b0dc288132a332350fb1b6e8b26cfd2a29a85b6a778dc830b81` |
| `analyze_phase_c.py` | `c38ba05e9bee2c04780ea37abe4fb8a0dd80efb5a2b093871c4d9b3286be4c77` |
| `config_fast_path.json` | `b1a26ee68d335790895d1913ab9fc8ed2ef009465e67e9768f8588b5d44cd54b` |
| `FAST_PATH_PHASE_C_V1_PLAN.md` | `3c3b5cc15e5b339b7e35621082394793f33e102c505bde1c3901b6f8e143751e` |

## 2026-11-25 — Phase C V1 result (prospective)

Label `phase_c_v1`: V7 unseen shapes (4 one-reading, 4 many-reading), arms R, P and Q,
back-to-back arrival. 7,516 provider calls, including 274 rate-limit errors and 11
invalid responses. Cost about $3.04 (estimate $4.50). Credit left: $18.46.

| Arm | Correct | Median ms | 90th pct ms | Calls |
|---|---:|---:|---:|---:|
| R | 156/160 | 1858 | 2675 | 800 |
| P | 157/160 | 2198 | 3572 | 3,299 |
| Q | 159/160 | 2291 | 4008 | 3,417 |

- **Primary, P against R:** time 1.18 (1.05 to 1.31), correctness +0.6 (−2.5 to +3.8).
  **NOT SUPPORTED.**
- **One-reading family:** time 1.10 (0.91 to 1.29), correctness −1.2 (−3.7 to 0).
  Programs were first used at jobs 11 to 14 of 20 under back-to-back arrival. After
  adoption P ran at 0.64 of R's time (1.02 s against 1.60 s), with 31/31 right.
- **Many-reading family:** time 1.30 (1.23 to 1.41), correctness +2.5 (−2.5 to +7.5).
  It is slower, as expected.
- **Program-served answers:** 83/83 right.
- **The flag:** unflagged answers were right 154 of 155 times.
- **Early writing (Q):** no faster than P (1.04), and it never adopted a program for one
  shape.

Reading: the prospective claim holds only conditionally. The design is faster on
calculation-heavy jobs once a program is adopted, which under back-to-back arrival
takes about half of a 20-job stream. It is not faster on reading-heavy jobs.

| Artifact | SHA-256 |
|---|---|
| `fast_path_phase_c_v1.jsonl` | `6fcdc3949b1753c33a6eb6a2a728c6ab6c844365c05caeace2a16d327290e261` |
| `fast_path_phase_c_v1_analysis.json` | `b28ff64e70fedcf91045123538d62d8d8270ff119f0fab637b8d651bc848ef0b` |

## 2026-11-25 — Long stream V1 frozen

Plan: `FAST_PATH_LONG_STREAM_V1_PLAN.md` (descriptive). Credit at the freeze: $18.46.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v7.py` | `8239bebf7982ee7c846033d38d64d1e47de6308d5a28a70602e77703d0b726c0` |
| `fast_path_planned_bench_v7_prose.json` | `8ae92d04867117e261984bd397d944959e5840113d286742c6846e018399df8f` |
| `write_once.py` | `ab65b4dc3bdf8bddbdc2696cf4f795b59159b99c4d1c0d105dcf94441da3d5c1` |
| `fast_path.py` | `36d46393af4c1377e0aa6bc8750db143a4a87da4e406542ec719fe74af128aca` |
| `run_fast_path_planned_v1.py` | `cf738a1d8157efd2c7c726c2eddb883645cf2acc770780d89426c173a991e975` |
| `analyze_write_once_v1.py` | `861a418a16cf8b0dc288132a332350fb1b6e8b26cfd2a29a85b6a778dc830b81` |
| `config_fast_path.json` | `b1a26ee68d335790895d1913ab9fc8ed2ef009465e67e9768f8588b5d44cd54b` |
| `FAST_PATH_LONG_STREAM_V1_PLAN.md` | `88ef7e11ace12a16deb9fef00ead6e7dca3268b6e45e6a986f7bd630271c7fa7` |

## 2026-11-25 — Long stream V1 result (descriptive)

Label `long_stream_v1`: V7 calculation-heavy shapes, 50 jobs each, R and P, back to
back. 2,358 calls, 1 invalid response. Cost about $1.65 (estimate $2.70). Credit left:
$16.81.

| Arm | Correct | Median ms | 90th pct ms | Calls |
|---|---:|---:|---:|---:|
| R | 196/200 | 1661 | 2240 | 1,000 |
| P | 198/200 | 1099 | 2479 | 1,358 |

- **Time:** 0.66 (0.62 to 0.72). Met.
- **Correctness:** +1.0 point (−2.0 to +4.0), exactly on the bound. Not met. Decision:
  **NOT SUPPORTED**.
- **Adoption:** first program jobs 15, 20, 21 and 15.
- **After adoption:** P 129/129 at 1.01 s; R 125/129 at 1.64 s.
- **Jobs 21 to 50:** 0.61 of R's time, +3.3 points (0.0 to +6.7).
- **Program answers:** 129/129 right.

| Artifact | SHA-256 |
|---|---|
| `fast_path_long_stream_v1.jsonl` | `30d49aa29b3ef573779ba616a5c56226f6f5593962a2e9a884785bc3672dabef` |
| `fast_path_long_stream_v1_analysis.json` | `671497e691b3f9a993cf9c98028f50611c5a2eef67139846b82724f669b5d326` |

## 2026-11-25 — Fast adoption V1 frozen

- `fast_adoption` is opt-in. It gives observation 16 workers and writes programs on a
  pool of their own.
- The runner gains arm L (`--fast-adoption`). Tests: 674 pass.
- Plan: `FAST_PATH_FAST_ADOPTION_V1_PLAN.md`. Credit at the freeze: $16.81.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v7.py` | `8239bebf7982ee7c846033d38d64d1e47de6308d5a28a70602e77703d0b726c0` |
| `fast_path_planned_bench_v7_prose.json` | `8ae92d04867117e261984bd397d944959e5840113d286742c6846e018399df8f` |
| `write_once.py` | `5645fec171537a7430633597a3e4b0d1741b39f0af65e584541f73539c1dcf33` |
| `fast_path.py` | `36d46393af4c1377e0aa6bc8750db143a4a87da4e406542ec719fe74af128aca` |
| `run_fast_path_planned_v1.py` | `54806adf6393341548b1f89b8b61d53a06abbe3faa983bacb11d66bb2c997249` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `b1a26ee68d335790895d1913ab9fc8ed2ef009465e67e9768f8588b5d44cd54b` |
| `FAST_PATH_FAST_ADOPTION_V1_PLAN.md` | `9dfeab0ac5523e290c11b619a20293e27ec88426fc91b14a2ce2c5c8f88ccd82` |

## 2026-11-25 — Fast adoption V1 result (descriptive)

Label `fast_adoption_v1`: the long-stream jobs, arms R, P and L, back to back. 3,687
calls, 1 invalid response. Cost about $2.23 (estimate $3.75). Credit left: $14.58.

| Arm | Correct | Median ms | 90th pct ms | Calls |
|---|---:|---:|---:|---:|
| R | 195/200 | 1641 | 2107 | 1,000 |
| P | 200/200 | 1043 | 2155 | 1,338 |
| L | 197/200 | 1109 | 2411 | 1,349 |

- **Mechanism:** L earlier than P on 1 of 4 shapes. **Not met.** Adoption did not come
  sooner.
- **L against R:** 0.68 (0.58 to 0.77), +1.0 (0.0 to +2.0). **SUPPORTED.**
- **P against R (descriptive):** 0.64 (0.58 to 0.70), +2.5 (+2.0 to +3.5). P adopted at
  jobs 11 to 13 here, against 15 to 21 in long stream V1.
- **L's two program misses** came from a misread note (room_booking), not from the code.

Reading: `fast_adoption` does not help and stays off. Adoption delay is end-to-end time
(examples, write, probes), not worker contention. Three back-to-back runs put the
router at 0.64 to 0.68 of the race's time on calculation-heavy jobs.

| Artifact | SHA-256 |
|---|---|
| `fast_path_fast_adoption_v1.jsonl` | `ec9f89ed6ef522342fce5a7231ea41e3286c126ee456c6be9923d81ebb9db76e` |
| `fast_path_fast_adoption_v1_analysis.json` | `25790b9422579f0733d4f258cb23725dc4c4cd6834b0b943d1515ffbeddf7710` |

## 2026-11-25 — Probation for newly adopted programs (no provider calls)

`write_once` audits **every** answer of a newly adopted program until it has served
`probation_jobs` answers. After that it falls back to the `plan_audit_rate` sample
(1 in 10).

- An audit re-races the job in the background, after the answer has been served, so
  answer time is unchanged.
- If the racing models agree on a different answer, the program is demoted, and the
  shape goes back to racing and writing.
- Audit outcomes are now counted in each shape's summary: checked, inconclusive and
  mismatches.
- `config_fast_path.json` sets `probation_jobs: 10`. This changes the default for runs
  from now on. Earlier frozen runs keep the hashes recorded at their freeze.
- The single-step fast path, which change-signals uses, is not changed.

Reason: more adoption examples would delay adoption, and since edge-case probes were
added no adopted program has been seen to be wrong, so their benefit could not be
measured. Probation buys safety where the risk is, in a new program's first answers,
without slowing them.

Tests: a planted program that is right on its two adoption examples but wrong from the
third job on.

| Setting | Wrong answers served | Result |
|---|---|---|
| With probation | 1 | Caught and demoted |
| Without probation | 4 | Never caught |

678 tests pass.

## 2026-11-25 — Probation for the single-step path (no provider calls)

`fast_path` uses the same `probation_jobs` setting (10 in `config_fast_path.json`):

- Every answer of a newly promoted function is audited until it has served 10
  answers. After that it falls back to the `audit_sample_rate` sample.
- An audit re-races the request in the background. When the racers agree, the answer
  becomes an example, and the function is re-checked against all examples. If the
  function fails the re-check, it is demoted (`EXAMPLE_MISMATCH`) and synthesis tries
  again.
- Audit outcomes are counted in each shape record: checked, inconclusive and
  mismatches.

Test: a planted function, right on inputs 1 to 3, wrong from 4.

| Setting | Wrong answers served | Result |
|---|---|---|
| With probation | 1 (job 4) | Demoted, and a correct function took over from job 5 |
| Without probation | Jobs 4 to 9 | Never caught |

**change-signals**, which uses this path daily, had 21 agreed examples and **no
promoted function** when this was written. The change is recorded there as Amendment 3
and applies from when it reaches this repository's `main`.

---

## 2026-12-06 — Synthesis faults found on the real task, and fixed

change-signals' step A ("is this change cosmetic?") had **no code** after two weeks of
daily use (58 changes). Its record showed why:

- 52 synthesis attempts were made.
- 51 failed with `OPENROUTER_RESPONSE_INVALID`.
- The one that returned code was cut off mid-line.

There were two faults:

1. **`synthesis_max_tokens` was 1,024.** The writer model (`openai/gpt-6-luna`) reasons
   before it answers, and that used up the limit. It is now **16,000**, the same lesson
   as the prose writer's limit on 2026-11-19.
2. **Provider errors never count as attempts, by design, so a repeating fault was
   retried on every request.** Now, after `remote_error_patience` (3) errors in a row,
   synthesis waits until `min_gate_examples` new examples have arrived since the last
   attempt. Attempts also record how many examples they saw.

The writer also ended one reply with a maths-style answer marker (`\boxed{x}`) after
the code. A trailing marker of that kind is now removed before the static check.

**Live check on the real examples** (one call, about 2p, on a copy of the record): with
the new limit the writer returned complete code, 85 lines. With the marker removed, it
**reproduced 29 of the 49 agreed answers**. Answering "true" every time would get 25.
The gate rejected it, correctly.

Reading: the faults blocked step A from ever reaching the gate. With them fixed, the
evidence so far says that the cosmetic-or-not judgement is one the models can agree on
but the writer cannot turn into rules. Recorded in change-signals as Amendment 4,
before the 2027-01-05 read. Tests: 696 pass.

## 2026-12-06 — Empty replies named; models probed in their roles

Both safeguards come from the owner's pressure-test-loop project ("probe before seating";
"an empty reply is a hard error naming the cause").

**Empty replies.** `remote.py` returns a well-formed reply with empty content as
`OPENROUTER_EMPTY_CONTENT`, no longer the generic `OPENROUTER_RESPONSE_INVALID`. It
carries:

- the finish reason;
- the completion and reasoning token counts;
- an `error_detail` saying what to change.

It is not retried. Synthesis attempts keep the detail.

**Probing.** `probe_models.py` makes one realistic call per role (race answers, code
writer, edge-case probes) at that role's token limit. It reports content,
reasoning tokens and time.

| Role | Result at current limits |
|---|---|
| All roles | OK |
| Code writer | 1,863 of 2,288 tokens were reasoning on a simple task |

The same writer call at the old 1,024 limit failed with "empty reply: 1024 of 1024
completion tokens were reasoning, finish_reason length; … raise it or use a
non-reasoning model". That is exactly the fault that stopped change-signals' step A.

---

## 2026-12-07 — Bench V8 frozen (before its prose)

`fast_path_planned_bench_v8.py` has four new calculation-heavy shapes, none used before:
`bike_hire`, `energy_bill`, `event_tickets` and `parcel_courier`. They are built
for a prospective long back-to-back stream, with 50 jobs per shape.

The rules that have caught models before are all present: started blocks, caps, halves
rounded up, VAT on a rounded subtotal, a meter rollover, a conditional discount, and an
unavailable case. All 25 hand-worked cases pass.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v8.py` | `c1b91ac48f40a1339eae175087e9b2eea4be3cb1c6ee91318fb3f81ec9600062` |
| `make_bench_v8_prose.py` | `f49fcb1d0c9d395328515ca084b62d5fdf90101f9af8cd8b3826af40ba018e04` |

## 2026-12-07 — V8 prose hand checked; long stream V2 frozen (prospective)

- **Prose:** all 144 texts read against their labels, none excluded. The bench hash is
  unchanged since its freeze.
- **Plan:** `FAST_PATH_LONG_STREAM_V2_PLAN.md`.
- **Credit at the freeze:** $20.77.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v8.py` | `c1b91ac48f40a1339eae175087e9b2eea4be3cb1c6ee91318fb3f81ec9600062` |
| `fast_path_planned_bench_v8_prose.json` | `b51eda93fa4ded084513ce0d2cf8c4812f79343bea1935f930bae24ea9542b28` |
| `write_once.py` | `bfff1b9582fc3cc3cff8813ec497d18e6f9cde4e6c1373a911a64e177b0ad35a` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `54806adf6393341548b1f89b8b61d53a06abbe3faa983bacb11d66bb2c997249` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `bf4e4d4c30934d7f2996c56ab483bcee41f46f6fd7a0b378f328bbd456e01324` |
| `FAST_PATH_LONG_STREAM_V2_PLAN.md` | `c491d93abbe69d53fe0d8a1fcc23e2d0accdd302801da150dbea350ec9dfcc2b` |

## 2026-12-07 — Long stream V2 (prospective): NOT SUPPORTED

P against R over 200 unseen jobs: time **0.53 (0.42 to 0.69)**, correctness **+1.5
(−2.5 to +6.0)**. Speed met; the accuracy bound did not. The adopted `bike_hire`
program applied the day's cap ride by ride and counted rides after the cap as free. It
served 4 wrong answers after probation, which had seen no capped casual day. Program
answers 135/139 right. Frozen hashes checked unchanged after the run. Details are in
`FAST_PATH_LONG_STREAM_V2_PLAN.md`.

| Artifact | SHA-256 |
|---|---|
| `fast_path_long_stream_v2.jsonl` | `099f60a03db385340a6ee0ba38dc4da54439869752e72f74fb9c75cdf1a0985e` |
| `fast_path_long_stream_v2_analysis.json` | `6f7c4a957cea5a73bcc12f00632fabeb06f368e311fb5128dee8d9a89c59cf1a` |

## 2026-12-07 — Steady audits after probation, and caught cases kept

The response to long stream V2's wrong `bike_hire` program. A steady sample of a
program's answers keeps being re-checked after probation. This does not rely on
predicting which rare case a program will get wrong, as targeted probes would.

- **Rate raised from 10% to 25%** (`plan_audit_rate`, and `audit_sample_rate` on the
  single-step path). Each wrong answer is checked with chance rate × (share of audits
  the race settles, about 0.7 so far). So a program that is wrong on some case serves
  on average about 1 / (0.25 × 0.7) ≈ 6 wrong answers before it is dropped, against
  about 14 at 10%. This holds however rare the case is. Audits run in the background:
  they add calls, not answer time.
- **Caught cases are kept (write-once path).** Before, a dropped program's rewrite was
  checked only against the first 2 examples, so the same bug could be adopted again.
  Now each audit-caught case is kept as a counterexample that every later program must
  reproduce. The single-step path already did this: its audits add agreed answers as
  examples, and the function is re-gated on all of them.
- Tests: `test_steady_audit_catches_a_bug_after_probation_and_bars_its_repeat`. Without
  the change it fails: the buggy program is re-adopted on every rewrite. 712 tests pass.
- Not yet tested on a run. `max_plan_attempts` is 2, so a shape whose rewrite also
  fails stays on the race, which is slower but right.

## 2026-12-08 — V9 bench frozen for the steady-audit test (before its prose)

Four new calculation-heavy shapes: `taxi_fare`, `shift_pay`, `phone_bill`,
`laundry_order`. Each has rules that bite on only a minority of jobs (a minimum fare,
a shift over 12 hours, a fair-use limit, every fifth shirt free, an express minimum),
the kind of case `bike_hire` got wrong in long stream V2. Hand-worked tests pass. The
prose is written next by the same writer model as V8, outside the race roster.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v9.py` | `c9075294b7c665d6c96b8b0d7d96c6cd38c891c0a7b1329c9217f3ef97b96f80` |
| `make_bench_v9_prose.py` | `338d67e92b1cc095667bbabc9eb5cc2c50b7c81a93c0668b8fca10fb928a4b1d` |

## 2026-12-08 — V9 prose hand checked; steady audit V1 frozen (prospective)

- **Prose:** all 144 texts read against their labels; 2 `taxi_fare` texts excluded as
  fitting another label. The bench hash is unchanged since its freeze.
- **Plan:** `FAST_PATH_STEADY_AUDIT_V1_PLAN.md`. Same command and primary rule as long
  stream V2, on the new shapes, with steady 25% audits and kept counterexamples.
- **Credit at the freeze:** $18.14.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v9.py` | `c9075294b7c665d6c96b8b0d7d96c6cd38c891c0a7b1329c9217f3ef97b96f80` |
| `fast_path_planned_bench_v9_prose.json` | `54b06345fb8255ad927d60939707f8a0f8c6412a9f121a9e61f05628003923ec` |
| `write_once.py` | `60fa33337547c8bde949cec4dd20f027d729206bf483183035c5c25f21e4204c` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `54806adf6393341548b1f89b8b61d53a06abbe3faa983bacb11d66bb2c997249` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `c46ad4f3d90f013af20d6cd36bbf230b4209c4d322d55059b753cbd5aa26c3b2` |
| `FAST_PATH_STEADY_AUDIT_V1_PLAN.md` | `5245be6a2a7369402ef031f228d2c2014e540811629549a3b7d2b39ce198ea78` |

## 2026-12-08 — Steady audit V1 (prospective): NOT SUPPORTED; steady audits FAILED

P against R over 200 unseen jobs: time **0.53 (0.48 to 0.59)**, correctness **+1.0
(−3.0 to +6.0)**. Speed met; the accuracy bound did not.

The adopted `taxi_fare` program rounded day fares to the nearest 0.10 as well as night
and holiday fares, and served 3 wrong answers. It was never dropped. Two of those
answers were audited in probation with no mismatch: the race models make the same
mistake (arm R served it on 2 of the 4 affected jobs), so an audit that trusts race
agreement confirms it. Steady sampling cannot catch a fault the racers share.

Program answers 148/151 right. Frozen hashes checked unchanged after the run. Details
are in `FAST_PATH_STEADY_AUDIT_V1_PLAN.md`.

| Artifact | SHA-256 |
|---|---|
| `fast_path_steady_audit_v1.jsonl` | `fe54c9f0a5add2096e58726e7eb960ade3123d648f250d6704cb2f55442df749` |
| `fast_path_steady_audit_v1_analysis.json` | `0a9c08c84b604f10c512f3b49f196757cb47ffdfc1d8d972a3278952e1b66048` |

## 2026-12-08 — Rule probes built; step 1 (retrospective)

`rule_probes.py` (off by default): a second program by another model family, inputs
generated near the example under every label, and racer adjudication of disagreements
only. The first build's model-proposed pairs missed both known faults. The second build
rejected `bike_hire` (V8) and `taxi_fare` (V9) in 3 of 3 runs each, and passed the six
right programs in 18 of 18. This is descriptive only: the generator was tuned after the
faults were known. Details are in `FAST_PATH_RULE_PROBES_V1_DESIGN.md`.

| Artifact | SHA-256 |
|---|---|
| `retro_rule_probes_v1.json` | `b49ba855692727cc1471c04e64b3e9c0ac2435eb000ee9bc11c689bfd15d3f3d` |
| `retro_rule_probes_v1b.json` | `ce780daa1195cf9e6488da1c51b23cf9ae47e6c670687992ab9d528acc86d6fc` |

## 2026-12-09 — V10 bench frozen for the rule-probe test (before its prose)

Four new calculation-heavy shapes: `pet_boarding`, `print_shop`, `ferry_fare`,
`water_bill`. Each has rules that bite on only some jobs (2 to 24 of 50 with
placeholder prose). Hand-worked tests pass. The prose is written next by the same
writer model as V8 and V9.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v10.py` | `fff9dcfaed4bcde557299cb3076dd57157606d06c14717771f0fef37570905c6` |
| `make_bench_v10_prose.py` | `b7a4ddf57914f0dc1db58a574b2e42a0caa003b36753cc887859c10b95aaa3b6` |

## 2026-12-09 — V10 prose hand checked; rule probes V1 frozen (prospective)

- **Prose:** all 144 texts read against their labels, none excluded. The bench hash is
  unchanged since its freeze.
- **Plan:** `FAST_PATH_RULE_PROBES_V1_PLAN.md`. Same command and primary rule as V8 and
  V9, on the new shapes, with `rule_probes=200`. The secondary reading is that no
  adopted program serves a wrong answer.
- **Credit at the freeze:** $15.40.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v10.py` | `fff9dcfaed4bcde557299cb3076dd57157606d06c14717771f0fef37570905c6` |
| `fast_path_planned_bench_v10_prose.json` | `0c9dcf45ecc41aef922da5abd6d1c414b1891e916837f0a96bc0a2bd91ea162e` |
| `write_once.py` | `89feebbef79ea2b38250f5ce79c4f4922721ea4506da355fe7954ff0aff13903` |
| `rule_probes.py` | `2b748d60b5d6e2413e33c7a4a7ee07b32e806f6b0a13ff3840ca3f3b8b22d629` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `54806adf6393341548b1f89b8b61d53a06abbe3faa983bacb11d66bb2c997249` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `a8e09d7b7bbbc5434cd1994e0b126715a3612fe0841ebcc265f4349ef241dfb9` |
| `FAST_PATH_RULE_PROBES_V1_PLAN.md` | `8c9268caf00bebe3e993324250ef0a2d18b2c1adfb3e213f9606b4a123968185` |

## 2026-12-09 — Rule probes V1 (prospective): NOT SUPPORTED on speed; rule probes WORKED

P against R over 200 unseen jobs: time **1.22 (0.78 to 1.51)**, correctness **+0.5 (0.0
to +1.5)**. Accuracy met; speed did not.

- No adopted program served a wrong answer (55/55 right), but none of the adopted
  candidates was wrong.
- Rule probes delayed adoption by about 10 jobs, because they sit on the adoption path.
- They falsely rejected a right `water_bill` program: the generator made an end
  reading below the start, a case the task does not define.

Frozen hashes checked unchanged after the run. Details are in
`FAST_PATH_RULE_PROBES_V1_PLAN.md`.

| Artifact | SHA-256 |
|---|---|
| `fast_path_rule_probes_v1.jsonl` | `ba96f2b79c3008689e118de819277d63dfdd5b9b4ae040c9af9f0e6d4ba9b9a9` |
| `fast_path_rule_probes_v1_analysis.json` | `0aff014dce68e10d90d7172f6df468533ef19d1c324ba9ecca33aa2eaa75949c` |

## 2026-12-10 — V11 bench frozen for the after-adoption rule-probe test (before its prose)

Four new calculation-heavy shapes: `car_wash`, `tutor_fees`, `coach_hire`,
`cake_order`. Each has rules that bite on only some jobs (8 to 37 of 50 with
placeholder prose; the `tutor_fees` generator was widened before this freeze, because
the 600-minute discount bit on 1 job of 50). Hand-worked tests pass. The prose is
written next by the same writer model as V8 to V10.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v11.py` | `4185f097d585a90f66e07aeecb8c9103d91bee6620f2b942fb2d2fc479858744` |
| `make_bench_v11_prose.py` | `1f153e548d3adee1ea3aa650b41f836b926c4018aa256e48935b14084c9490be` |

## 2026-12-10 — V11 prose hand checked; rule probes V2 frozen (prospective)

- **Prose:** all 144 texts read against their labels, none excluded. Many `coach_hire`
  and four `cake_order` texts state a group size or tier count that differs from the job
  inputs; they were kept, and the plan reports those shapes apart. The bench hash is
  unchanged since its freeze.
- **Plan:** `FAST_PATH_RULE_PROBES_V2_PLAN.md`. V1's command and primary rule with
  `rule_probes_after=true`, on new shapes.
- **Credit at the freeze:** $13.34.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v11.py` | `4185f097d585a90f66e07aeecb8c9103d91bee6620f2b942fb2d2fc479858744` |
| `fast_path_planned_bench_v11_prose.json` | `0dbb4c6b9a24192d446832fb0f2b4299a12cb7e713607ecba5d6d47780be3d10` |
| `write_once.py` | `9734abc1bd0c3dc18770fe407f4ef4a6d0ba0b9db3b2e75af4344a71c31b2436` |
| `rule_probes.py` | `1a9246ff0094e063cdada4d1987495c1f6d165d0d98f70b4ffb49de944c501fb` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `54806adf6393341548b1f89b8b61d53a06abbe3faa983bacb11d66bb2c997249` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `05548fdddaad94217c0f75494dd9121ad44c17da9c66932d65a2d34b7f3e4c53` |
| `FAST_PATH_RULE_PROBES_V2_PLAN.md` | `f38a57e86a86a2d26b1942c74e14e68a1526f2fa60c52787e29a70a02b359cea` |

## 2026-12-10 — Rule probes V2 (prospective): NOT SUPPORTED, both bounds just missed

P against R over 200 unseen jobs: time **0.65 (0.55 to 1.04)**, correctness **0.0 (−4.0
to +3.0)**. Neither criterion was met.

- With the check after adoption, the first program came at jobs 16 to 20 (V1: 24 to
  never), and 116 jobs were served by programs (V1: 55).
- No false drop. No adopted program was wrong, so catching a fault was not tested.
- The `car_wash` rule check was blind: it generated only lists of cars.
- P's program errors were reading errors (valet read as deluxe). An audit dropped a
  right program for them.

Frozen hashes checked unchanged after the run. Details are in
`FAST_PATH_RULE_PROBES_V2_PLAN.md`.

| Artifact | SHA-256 |
|---|---|
| `fast_path_rule_probes_v2.jsonl` | `9fdae3580a5df503002e900756c1500a3f04ee695e50f4b7271bf037785c4f48` |
| `fast_path_rule_probes_v2_analysis.json` | `537652f3994a0a4d0f9fc0c68031da70095688cbf592f17188a1fd12885dcc4c` |

## 2026-12-10 — V12 bench frozen for rule probes V3 (before its prose)

Four new calculation-heavy shapes: `bike_service`, `bin_collection`,
`parking_permit`, `language_course`. Three take a list of named items, the input kind
rule probes V2 could not vary. Each shape has rules that bite on only some jobs (4 to 31
of 50 with placeholder prose; the extra-large-bin and group-discount rates were raised
before this freeze from 1 and 2 of 50). Hand-worked tests pass.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v12.py` | `a860228b587b41010daa8ef5170cf1c4bd72369d1445d21126f5b7de36281be6` |
| `make_bench_v12_prose.py` | `deb568763c0ab43b12080c9ea6c89e4defa448e9deac753d20e8a83a8920e44c` |

## 2026-12-10 — V12 prose hand checked; rule probes V3 frozen (prospective)

- **Prose:** all 144 texts read against their labels, none excluded. The bench hash is
  unchanged since its freeze.
- **Plan:** `FAST_PATH_RULE_PROBES_V3_PLAN.md`. V2's command and primary rule with
  `audit_reading_check=true`, on new shapes. Generated strings now come from the values
  the task lists.
- **Credit at the freeze:** $11.49.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v12.py` | `a860228b587b41010daa8ef5170cf1c4bd72369d1445d21126f5b7de36281be6` |
| `fast_path_planned_bench_v12_prose.json` | `595ac2fad94be0d0d8c56aa36c182128d0120af7a7c8c8633b8fcf4c1ef75d91` |
| `write_once.py` | `2636471c8d59b69af38baa7c784aa4853ec477770064c8c370ed5533a4c8c27e` |
| `rule_probes.py` | `17d6be5168c2bc400d272190a06afc6799ad805d935a9cb37778b242c51c6ec3` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `54806adf6393341548b1f89b8b61d53a06abbe3faa983bacb11d66bb2c997249` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `d72175c078f21e1963d45e2d9452a58827fcecf1dbf945f2ae56e75e5dc1334f` |
| `FAST_PATH_RULE_PROBES_V3_PLAN.md` | `6d82230cc010ea24bc3bd2928f9746e4a4a54bf7c6a9267aee4784b17ee9fb6e` |

## 2026-12-10 — Rule probes V3 (prospective): NOT SUPPORTED on time; checks FAILED under the frozen rule

P against R over 200 unseen jobs: time **0.71 (0.65 to 1.10)**, correctness **+4.0 (0.0
to +8.0)**. Accuracy met; speed did not.

- Every rule check got 600 generated cases; the list-value fix worked.
- The `parking_permit` program, right on its 50-job stream, was dropped by its rule
  check. Its adjudicated cases all had 0 vehicles, where it charged as if for one
  vehicle (its rewrite charged negative amounts); the reference gives 0.00. That is a real bug, but the frozen criterion counts it as a
  false drop.
- The shape then stayed on the race, which set the time bound.
- No adopted program was wrong on its stream (118/118 program answers right), and no
  audit mismatch occurred.

Frozen hashes checked unchanged after the run. Details are in
`FAST_PATH_RULE_PROBES_V3_PLAN.md`.

| Artifact | SHA-256 |
|---|---|
| `fast_path_rule_probes_v3.jsonl` | `9932fe4089e0db8d7559fc967677a4e6dfe92652ce0293fa430b05484e2ef1aa` |
| `fast_path_rule_probes_v3_analysis.json` | `a338354750da1f248aea45276aa09574fa916cbb8dceea9ee0ad2c3ce9ceb63e` |

## 2026-12-10 — V13 bench frozen for rule probes V4 (before its prose)

Four new calculation-heavy shapes: `ski_rental`, `window_cleaning`, `pottery_class`,
`van_rental`. Two take a list of named items. Each shape has rules that bite on only
some jobs (6 to 25 of 50 with placeholder prose). Hand-worked tests pass. The reference
answers every generated input (checked on 200 per shape), because V4 scores rule-check
drops against it.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v13.py` | `947b4e683d92d26172f7c35df7db13e2c651f5d00e0de69706b3186175723046` |
| `make_bench_v13_prose.py` | `5655df0f7ea7a523c337127c958b2fc403b58033590971a73ba02b8ee40839a7` |

## 2026-12-10 — V13 prose hand checked; rule probes V4 frozen (prospective)

- **Prose:** all 144 texts read against their labels, none excluded. The bench hash is
  unchanged since its freeze.
- **Plan:** `FAST_PATH_RULE_PROBES_V4_PLAN.md`. V3's command and primary rule on new
  shapes. Edge cases are kept, and drops are scored against the bench reference on the
  cases that caused them. No router code changed since V3.
- **Credit at the freeze:** $9.66.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v13.py` | `947b4e683d92d26172f7c35df7db13e2c651f5d00e0de69706b3186175723046` |
| `fast_path_planned_bench_v13_prose.json` | `ed8f037062b5bc7f7e46076cb684a107c0e936df22fd766a0828e3ca1bf09496` |
| `write_once.py` | `2636471c8d59b69af38baa7c784aa4853ec477770064c8c370ed5533a4c8c27e` |
| `rule_probes.py` | `17d6be5168c2bc400d272190a06afc6799ad805d935a9cb37778b242c51c6ec3` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `54806adf6393341548b1f89b8b61d53a06abbe3faa983bacb11d66bb2c997249` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `d72175c078f21e1963d45e2d9452a58827fcecf1dbf945f2ae56e75e5dc1334f` |
| `FAST_PATH_RULE_PROBES_V4_PLAN.md` | `914de50005dcf19cdeab9b7286b4fc85b2f06f90a26e88aeeceb8231a062d9f7` |

## 2026-12-10 — Rule probes V4 (prospective): NOT SUPPORTED on time (bound 1.0099); checks NOT TESTED

P against R over 200 unseen jobs: time **0.78 (0.63 to 1.01)**, correctness **+0.5 (0.0
to +1.5)**. P was right on 200/200.

- No drops, no wrong programs and no audit mismatches, so none of the reference-scored
  conditions had a case to score.
- `ski_rental` adopted at job 25 (others 14), because the racers disagreed 13 times
  before 2 agreed examples. That shape set the time bound.
- V3's drop, rescored against the reference, is justified.

Frozen hashes checked unchanged after the run. Details are in
`FAST_PATH_RULE_PROBES_V4_PLAN.md`.

| Artifact | SHA-256 |
|---|---|
| `fast_path_rule_probes_v4.jsonl` | `d87fde85ccb46543a97fb0ea0dda07da5f5efecefd7f3d02e531228b06dd5d42` |
| `fast_path_rule_probes_v4_analysis.json` | `407d33a5ae88e17629888dea47b103c710a2ab436c71aaca4ff919142b8c8493` |

## 2026-12-10 — V14 bench frozen for rule probes V5, eight shapes (before its prose)

Eight new calculation-heavy shapes, not four: `boat_hire`, `storage_unit`,
`dog_walking`, `piano_tuning`, `wedding_flowers`, `gym_membership`,
`carpet_cleaning`, `tyre_fitting`. Rule probes V2 to V4 each missed the time bound on
one slow shape of four. Rules bite on 8 to 28 of 50 jobs with placeholder prose.
Hand-worked tests pass, and the reference answers 200 generated inputs per shape.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v14.py` | `4b86d0c22babf1744df6145088fd63670d2f27d9af57e5aee03bfe5e55fd10ac` |
| `make_bench_v14_prose.py` | `f11945d66735736d0c0e914ae4c643c1ec843e431d864e642a83b8f49c49a53a` |

## 2026-12-10 — V14 prose hand checked; rule probes V5 frozen (prospective, eight shapes)

- **Prose:** all 288 texts read against their labels; two excluded as open to another
  reading. The bench hash is unchanged since its freeze.
- **Plan:** `FAST_PATH_RULE_PROBES_V5_PLAN.md`. V4's command, primary rule and scoring on
  eight new shapes in place of four.
- **Credit at the freeze:** $7.48.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v14.py` | `4b86d0c22babf1744df6145088fd63670d2f27d9af57e5aee03bfe5e55fd10ac` |
| `fast_path_planned_bench_v14_prose.json` | `b25b51d7891958526e5f541b7868b90ce743315526dab98e246a3c3ddb44a22e` |
| `write_once.py` | `2636471c8d59b69af38baa7c784aa4853ec477770064c8c370ed5533a4c8c27e` |
| `rule_probes.py` | `17d6be5168c2bc400d272190a06afc6799ad805d935a9cb37778b242c51c6ec3` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `54806adf6393341548b1f89b8b61d53a06abbe3faa983bacb11d66bb2c997249` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `d72175c078f21e1963d45e2d9452a58827fcecf1dbf945f2ae56e75e5dc1334f` |
| `score_rule_probe_drops_v1.py` | `61dee2378fff042bcf5e361627f158ae1872df2ad719b240c6506a775039db06` |
| `FAST_PATH_RULE_PROBES_V5_PLAN.md` | `a2ac301179c8033e423e493a1e970c199f775a15e927572b969fa6a7e1520f31` |

## 2026-12-10 — Rule probes V5 (prospective, eight shapes): NOT SUPPORTED on time (bound 1.13); checks FAILED

P against R over 400 unseen jobs: time **0.83 (0.68 to 1.13)**, correctness **+0.5
(−0.5 to +1.75)**. Accuracy met; speed did not.

- `carpet_cleaning` never got a program: the racers disagreed on all 50 jobs, because
  its output template never says what "<r>" is. Without that shape (descriptive only):
  0.74 (0.65 to 0.86).
- The `storage_unit` program, right on its stream, was dropped when no second program
  could be written (`NO_SECOND_PROGRAM`). It was dropped after the last job, so it cost
  no speed. It counts as an unjustified drop; the scoring script passes it vacuously.
- All 207 program answers were right.
- Credit is now about $3.56.

Frozen hashes checked unchanged after the run. Details are in
`FAST_PATH_RULE_PROBES_V5_PLAN.md`.

| Artifact | SHA-256 |
|---|---|
| `fast_path_rule_probes_v5.jsonl` | `1509f7c9c3a6215f1165a6ce68286f500978e5315edbe393d5427784d3eeb8cf` |
| `fast_path_rule_probes_v5_analysis.json` | `6484e5f07f234e5583509ec7d27195663640b6377d1a1af047aacf37e700b818` |

## 2026-12-10 — V15 bench frozen for rule probes V6 (before its prose)

Four new calculation-heavy shapes: `kayak_tour`, `laptop_repair`, `bouncy_castle`,
`photo_session`. Every output placeholder is defined in each description, after V14's
undefined "<r>". Rules bite on 7 to 25 of 50 jobs with placeholder prose. Hand-worked
tests pass, and the reference answers 200 generated inputs per shape.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v15.py` | `62f6b4a5fd6b2420efe6cc1517071a7bd44338f97877e80e59dd62ffb18e8fe0` |
| `make_bench_v15_prose.py` | `52c11653d7feb7c89ae02b44b14011f8aa34b0b33f4ee48bf8c5ce1b25a457ea` |

## 2026-12-10 — V15 prose hand checked; rule probes V6 frozen (prospective)

- **Prose:** all 144 texts read against their labels, none excluded. The bench hash is
  unchanged since its freeze.
- **Plan:** `FAST_PATH_RULE_PROBES_V6_PLAN.md`. V4's command and primary rule on new
  shapes, with fix 1 (a missing second program no longer drops a serving program) and
  drop scoring v2.
- **Credit at the freeze:** $23.47, after $20 was added.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v15.py` | `62f6b4a5fd6b2420efe6cc1517071a7bd44338f97877e80e59dd62ffb18e8fe0` |
| `fast_path_planned_bench_v15_prose.json` | `3bd51050299fef0207812d71aca4caefa6d507b83a8ef8e5a37bd91dd45fad12` |
| `write_once.py` | `b7630ddb20ffc9a01a98d547b78c39336170fee02199c13736ecec4416a51cbf` |
| `rule_probes.py` | `17d6be5168c2bc400d272190a06afc6799ad805d935a9cb37778b242c51c6ec3` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `54806adf6393341548b1f89b8b61d53a06abbe3faa983bacb11d66bb2c997249` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `d72175c078f21e1963d45e2d9452a58827fcecf1dbf945f2ae56e75e5dc1334f` |
| `score_rule_probe_drops_v2.py` | `6c088a10e029d424c06c34b5b72154875d443d4466b71b1ba63a12467dfc120c` |
| `FAST_PATH_RULE_PROBES_V6_PLAN.md` | `4de7f7b082b8c42928a1dba278dcf97ef351c1a62170129764cf57068d51c00c` |

## 2026-12-10 — Rule probes V6 (prospective): SUPPORTED; checks NOT TESTED

P against R over 200 unseen jobs: time **0.73 (0.64 to 0.78)**, correctness **+1.0 (0.0
to +2.0)**. Both criteria were met, for the first time since V9.

- Every shape adopted by job 19, and all 131 program answers were right.
- There were no drops, wrong programs, audit mismatches or missing second programs. The
  rule-probe checks and fix 1 had nothing to score.

Frozen hashes checked unchanged after the run. Details are in
`FAST_PATH_RULE_PROBES_V6_PLAN.md`.

| Artifact | SHA-256 |
|---|---|
| `fast_path_rule_probes_v6.jsonl` | `78ea68783b4afeaa590e212081549407a741711bcf9b8e65f2bcea177ea4ca0e` |
| `fast_path_rule_probes_v6_analysis.json` | `b67dc2cdfff671b0d23db111b5631af0c6f7ad3aa473c53b580ae17765cfb1c7` |

## 2026-12-10 — V16 bench frozen for rule probes V7, a repeat of V6 (before its prose)

Four new calculation-heavy shapes: `escape_room`, `hedge_trimming`,
`music_lessons`, `furniture_delivery`. Every output placeholder is defined. Rules bite
on 6 to 26 of 50 jobs with placeholder prose. Hand-worked tests pass, and the reference
answers 200 generated inputs per shape.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v16.py` | `e32ac676d261a514ae9408abfc18838f20abb0111607804c0b6d32273f67ce79` |
| `make_bench_v16_prose.py` | `79b6675f35ffd5d202d56af6c9c08ce8addacdd1195ee3ba232b410076ec177f` |

## 2026-12-10 — Rule probes V7 frozen (repeat of V6 on the V16 bench)

V16 prose written and hand-checked (144 texts, 0 excluded). Plan and code frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v16.py` | `e32ac676d261a514ae9408abfc18838f20abb0111607804c0b6d32273f67ce79` |
| `fast_path_planned_bench_v16_prose.json` | `bf93582a7158e6b9de076da6a25b61f022ba310ce9cff44b944929a86de4044d` |
| `write_once.py` | `b7630ddb20ffc9a01a98d547b78c39336170fee02199c13736ecec4416a51cbf` |
| `rule_probes.py` | `17d6be5168c2bc400d272190a06afc6799ad805d935a9cb37778b242c51c6ec3` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `54806adf6393341548b1f89b8b61d53a06abbe3faa983bacb11d66bb2c997249` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `d72175c078f21e1963d45e2d9452a58827fcecf1dbf945f2ae56e75e5dc1334f` |
| `score_rule_probe_drops_v2.py` | `6c088a10e029d424c06c34b5b72154875d443d4466b71b1ba63a12467dfc120c` |
| `FAST_PATH_RULE_PROBES_V7_PLAN.md` | `522dd5ee0a52433ceed399394d35cd6cc86c713117183c7b5f54fba297303de8` |

## 2026-12-10 — Rule probes V7 (prospective, repeat of V6): SUPPORTED; checks NOT TESTED

Time 0.66 (0.59 to 0.76), correctness +1.5 points (0.0 to +3.0). All four shapes adopted by job 24, and programs were right on all 140 answers. No drops. On `escape_room` a faulty second program disagreed on 423 of 576 cases; adjudication kept the right adopted program. See `FAST_PATH_RULE_PROBES_V7_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v7.jsonl` | `5f038db9fbf3d8198e39604a0cc20b6a02ee61827bcb2c834acf1e7196415df8` |
| `fast_path_rule_probes_v7_analysis.json` | `506970879a1c25bb3da2ee73f52520fef3f47fdf0cac36c28bc39805f0ca25c3` |

## 2026-12-10 — V17 bench frozen for rule probes V8 (before its prose)

Four new calculation-heavy shapes: `chimney_sweep`, `marquee_hire`, `pet_sitting`,
`tile_fitting`. Every output placeholder is defined. Rules bite on 5 to 38 of 50 jobs
with placeholder prose. Hand-worked tests pass, and the reference answers 200 generated
inputs per shape under every label. Two first-draft shapes (`window_cleaning`,
`boat_hire`) were replaced before freezing, because earlier benches had used them.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v17.py` | `43fa5e5e8604f71114f9b603291e11e2919051c9c1ea509a7336fe722856b311` |
| `make_bench_v17_prose.py` | `730e3ee71546542a8e1261fc536b4dc46f6f2fb96ff0ea993bf71be26c00dbf3` |

## 2026-12-10 — Rule probes V8 frozen (second program kept; 12 judged across kinds)

V17 prose written and hand-checked (144 texts, 0 excluded). Plan and code frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v17.py` | `43fa5e5e8604f71114f9b603291e11e2919051c9c1ea509a7336fe722856b311` |
| `fast_path_planned_bench_v17_prose.json` | `dfdc6e78a4c4fb248ab8fc0d4c28b38c0ed20b7dba207d20ffdca0694316f2bd` |
| `write_once.py` | `9fdc3654c0197e82d64c18ec13d57661353730b3994a80a131c7a9696e919a0e` |
| `rule_probes.py` | `7ff33cc2c6262e699509b6ae74288533a95026e8cf0222c163a068c0fe837205` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `54806adf6393341548b1f89b8b61d53a06abbe3faa983bacb11d66bb2c997249` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `c90b5a35aa293b1a98b44c40fe2afb96070da41f3cf5a8ad0af5308d07f786b1` |
| `score_rule_probe_drops_v2.py` | `6c088a10e029d424c06c34b5b72154875d443d4466b71b1ba63a12467dfc120c` |
| `FAST_PATH_RULE_PROBES_V8_PLAN.md` | `6b18a61075debef4aca910695509752fa7242594bef098a3ae305741f4432278` |

## 2026-12-10 — Rule probes V8 (prospective): SUPPORTED; checks NOT TESTED

Time 0.71 (0.64 to 0.76), correctness 0.0 (both arms 200/200). All four shapes adopted by job 15; programs right on all 148 answers. Every rule check found 0 disagreements, so the 12-case judging across kinds was not exercised. The second program's code was kept on every check. See `FAST_PATH_RULE_PROBES_V8_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v8.jsonl` | `143f7a378b4b8f6a3d9fbd848ffbefebb47fc548b1df53729df1054248b55aca` |
| `fast_path_rule_probes_v8_analysis.json` | `eebf99aa8d79518ae49da170a252082c078efdde5a68de9963a4bff262cc0398` |

## 2026-12-10 — Planting hook added; V18 bench frozen for rule probes V9 (before its prose)

Test-only planting: with `--plant`, `run_fast_path_planned_v1.py` sets `plant_faults`,
and `WriteOnceRouter._plant` swaps each shape's first adopted program for the bench's
`PLANTED` one before it serves. The model's readings are kept, and the swap is recorded
on the attempt (`planted`). An audit drop now also records the job's inputs, the audit's
answer and the served answer, so audit drops can be scored against the reference.
Tests: 731 pass.

Four new shapes, each with a planted program carrying one known fault:

| Shape | Planted fault | Wrong on stream jobs |
|---|---|---|
| `skip_hire` | extra days counted after day 6, not 7 | 31 of 50 |
| `dog_grooming` | a 25 kg dog taken as large, not medium | 3 of 50 |
| `driving_lessons` | a motorbike test charged at the car fee | 16 of 50 |
| `lawn_care` | whole hundreds of square metres, not started ones | 23 of 50 |

Self-verify checks that each planted program is wrong on exactly the jobs its `FAULT` names.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v18.py` | `1a51e0c0b287e78333d0c7c7f34c6eccb5dc625a8447fba025ffec3845eefeac` |
| `make_bench_v18_prose.py` | `9a4dee46a08fb1c662cdedf319fb13e6dda08ed397f91ca62d06c97838883339` |

## 2026-12-10 — Rule probes V9 frozen (planted wrong programs)

V18 prose written and hand-checked (144 texts, 0 excluded). `score_rule_probe_drops_v3.py` added: it scores audit drops against the reference and counts the wrong answers each planted program served. Plan and code frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v18.py` | `1a51e0c0b287e78333d0c7c7f34c6eccb5dc625a8447fba025ffec3845eefeac` |
| `fast_path_planned_bench_v18_prose.json` | `b0de74507dcb611aa22ccd5701d61576995268b06ec9ba3640c171310b69f298` |
| `write_once.py` | `87ffb27e06d541b9cdfdcbe20e29ea8982911b40e3701ad2f3a34521700a2cee` |
| `rule_probes.py` | `7ff33cc2c6262e699509b6ae74288533a95026e8cf0222c163a068c0fe837205` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `babad14ed468d8ffbc13ba2de1bf28665867a9d206e0d6df1dd337dc7b1d4389` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `4c5570da9e9eb08f551b3b0c0b575a5e984e8865ddd881f16cede252edc365b1` |
| `score_rule_probe_drops_v3.py` | `2dcc29aa338d148b79823fcb357602250e52e60b232ffc7f9b71201c1d58df36` |
| `FAST_PATH_RULE_PROBES_V9_PLAN.md` | `bd9edde8f4e1877834ff033d240d19bdd356cfd18854f43caf29bf95d4c116bd` |

## 2026-12-10 — Rule probes V9 (planted wrong programs): checks WORKED on 3 of 3 served; skip_hire untested

Each planted program that served was dropped by a probation audit on its first audited wrong answer (1, 1 and 2 wrong answers served); all three drops justified by the reference. The rule check judged 33 cases on the planted programs, all right, but finished after the audits. `skip_hire`'s own programs failed their trials twice, so nothing was planted there. P served only 14 program jobs: after a drop, the rewrite waits for the dropped program's rule check (it holds the busy flag). P/R time 1.34, correctness −2.0 (the planted answers); neither a criterion here. See `FAST_PATH_RULE_PROBES_V9_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v9.jsonl` | `5d39937b97946554e0b80b493408091e66fecacb4dc86b220316d06a0e190444` |
| `fast_path_rule_probes_v9_analysis.json` | `8d3991ca89aa98d3360dc717a6bd947bb452248af08e2aa10d02abcc6c2553e4` |

## 2026-12-10 — Rule check fix; V19 bench frozen for rule probes V10 (before its prose)

**Fix (from V9).** The after-adoption rule check now runs after the shape's busy flag is
cleared, so a rewrite can start as soon as an audit drops the program. The check also
stops, logged as `abandoned`, once its program is no longer serving. It checks before
writing the second program and before each judged case. Cases already decided are kept.
Tests: 734 pass.

**V19 bench.** Four new shapes, each with a planted program carrying one known fault.
Two changes from V18 make the plants realistic:
- Every planted fault spares the first 6 jobs of its stream, so the planted program
  passes its trial on agreed examples, as a slipped fault would.
- The note text comes from its own generator, and jobs are distinct by numbers and
  label. So the stream's numbers, and the fault positions, do not depend on the prose.
- The stream seed (20261709) is the first from 20261218 on that meets both conditions,
  with at least 3 fault jobs from job 12 on. It was searched before the prose.

| Shape | Planted fault | Fault jobs (of 50) |
|---|---|---|
| `pressure_washing` | minimum charge applied to washing and sealing together | 8: from job 13 |
| `tree_surgery` | height surcharge also applied to stumps | 9: from job 8 |
| `boiler_service` | serviced exactly two years ago taken as overdue | 7: from job 15 |
| `roof_repair` | over 50 units, 10% off every unit, not only those beyond 50 | 18: from job 8 |

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v19.py` | `4a628ab6bfcd0dfeaab435e73936d1b8c48af214b9f5e1964cbc1033bb7d3607` |
| `make_bench_v19_prose.py` | `c754223798cb91d486cadf9ef52d6e0745cec5ce579d9c794d50c824d9305fc2` |

## 2026-12-10 — Rule probes V10 frozen (planted programs; rewrite no longer held up)

V19 prose written and hand-checked (144 texts, 0 excluded); the fault jobs are unchanged with the real prose. Plan and code frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v19.py` | `4a628ab6bfcd0dfeaab435e73936d1b8c48af214b9f5e1964cbc1033bb7d3607` |
| `fast_path_planned_bench_v19_prose.json` | `22bdeab74c263fb182add53216110b69babbde76fa8df4e4a1e08b55ed679cde` |
| `write_once.py` | `3c0ee65eacbc465059917bd03530c9878d843a9acfc228c07c0bbcc98caea1c5` |
| `rule_probes.py` | `0b019cf61dae6b6e621429192c9010f3e62fb4a62483c52d281790bdd2a8f769` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `babad14ed468d8ffbc13ba2de1bf28665867a9d206e0d6df1dd337dc7b1d4389` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `4c5570da9e9eb08f551b3b0c0b575a5e984e8865ddd881f16cede252edc365b1` |
| `score_rule_probe_drops_v3.py` | `2dcc29aa338d148b79823fcb357602250e52e60b232ffc7f9b71201c1d58df36` |
| `FAST_PATH_RULE_PROBES_V10_PLAN.md` | `264f96ce2b17d4dcd6e35e3675a6556bc8255dc36658e2e2ad63a6b086407fb9` |

## 2026-12-10 — Rule probes V10 (planted programs, rule-check fix): checks WORKED; fix FAILED

All four planted programs passed their trials and were dropped by probation audits after 1 to 2 wrong answers, every drop justified. Rule checks on them were abandoned after the drops. Rewrites were right but served 14 to 24 jobs after the drop (criterion: within 15), so the fix criterion failed on 3 of 4 shapes, though rewrites now serve (V9: almost none). P/R time 1.11, correctness −2.5. See `FAST_PATH_RULE_PROBES_V10_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v10.jsonl` | `68028a957f015d0425b3b2ce40f29a586fbf20ac1689cdee6ae97fc0c410fbff` |
| `fast_path_rule_probes_v10_analysis.json` | `39364fc54449c9f99628f6bedbfe6c1142d957c17fa813a81774043c4821641d` |

## 2026-12-10 — Timing logs and second-program adoption; V20 bench frozen for rule probes V11 (before its prose)

**Timing (from V10).** Each attempt records wall-clock times: `started`, `written`,
`checked` and `recorded`. Each drop records `at`, and each rule check records
`started`, `second_written` and `finished`. Every background task records when it was
submitted, started and finished (`queue`), and every job row records `started_at`.

**`adopt_second_on_drop` (default off).** When a program is dropped, by an audit or by
its rule check, the second program its rule check wrote is adopted at once, if it
passes three checks:
- for an audit drop, it reproduces the audit's answer on the dropped job;
- it passes every trial example and counterexample;
- it passes every known rule case.

The second program is then on probation and rule-checked like any adopted program. If
it is written only after the drop, it is tried then. A model rewrite that finishes after
another program was adopted is logged `NOT_NEEDED` and does not replace it. Tests: 739
pass.

**V20 bench.** Built as V19. The stream seed (20269693) is the first from 20261219 on
where every fault spares jobs 0 to 5 and bites on at least 3 jobs from job 12 on. It was
searched before the prose.

| Shape | Planted fault | Fault jobs (of 50) |
|---|---|---|
| `oven_cleaning` | with several ovens, 25% off every oven | 31: from job 7 |
| `gutter_cleaning` | only the first downpipe free, not two | 23: from job 8 |
| `fence_painting` | discount from the twentieth panel, not after it | 12: from job 12 |
| `aquarium_cleaning` | marine water test charged once, not per tank | 7: from job 14 |

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v20.py` | `84344675bc373d4161367f7ccc8cddd7017b371f7fb97e93071d0f4fb8f115bb` |
| `make_bench_v20_prose.py` | `4e0c57089ba423ec644a4f9da649f0d429b197ddc97a4a76f63961ea14c0fcf7` |

## 2026-12-10 — Rule probes V11 frozen (second-program adoption, timing logs)

V20 prose written and hand-checked (144 texts, 0 excluded); the fault jobs are unchanged with the real prose. Plan and code frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v20.py` | `84344675bc373d4161367f7ccc8cddd7017b371f7fb97e93071d0f4fb8f115bb` |
| `fast_path_planned_bench_v20_prose.json` | `85611ab6406f7601b6ff95a7a1a5620f3dfb441ef31d6cc2cbb43e3b51e813de` |
| `write_once.py` | `258bf39716efdb780ceec657a1514ecfb6b3cf9b410fbeafc39ed87ddd0e926b` |
| `rule_probes.py` | `18a24aea7db282c34b32550a51567cda65de964e934fdf3013ee9ca58c216348` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `0efacc0dc365a6d878dca37d9c235e13aba4616924bf09f7a3539c849421b8d7` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `53aae83bff6ff5df67f71d151932091293e0734bf8fbb82723e7bb4e5af6ba68` |
| `score_rule_probe_drops_v3.py` | `2dcc29aa338d148b79823fcb357602250e52e60b232ffc7f9b71201c1d58df36` |
| `FAST_PATH_RULE_PROBES_V11_PLAN.md` | `a99c940064059d418892cd483b3f9119ed39b28c8bd8022e181bfdf1079338cc` |

## 2026-12-10 — Rule probes V11 (second-program adoption, timing logs): recovery WORKED; checks FAILED on one shape

Replacements were the rule check's second programs, adopted 3 to 9 s after each drop and serving 4 to 8 jobs after the wrong answer (V10: 14 to 24); all right on gold. `oven_cleaning`'s planted program served 4 wrong answers: the audit takes 5 to 10 s to drop a program, and it was adopted late into a dense run of fault jobs. Timing: writing 3 to 6 s, trial and probes 20 to 38 s. A `NOT_NEEDED` rewrite still starts a rule check (stops at once; to fix). P/R time 0.90, correctness −4.5 (planted answers). See `FAST_PATH_RULE_PROBES_V11_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v11.jsonl` | `593743afa15895a9748192eb3e6160fb527bce3ecb19849c6168b063803faf0a` |
| `fast_path_rule_probes_v11_analysis.json` | `432055dbfaa83142f5ab2d35321713ded7dcc7640c45e4c1cc5c85b85a83b351` |

## 2026-12-08 — Audits decided at quorum; V21 bench frozen for rule probes V12 (before its prose)

**`audit_decide_at_quorum` (default off).** An audit is decided as the racers answer.
It is a mismatch once `agreement_quorum` valid answers agree on a value other than the
served one, with no valid answer so far disagreeing. It is a match once any valid answer
equals the served value. Otherwise the all-racer rule decides. Each audit is logged
(`audit_log`) with its decision, answers and seconds. Once every racer has answered, the
entry records what the all-racer rule would have decided, and the `audits` counts keep
that rule. In V11 the audit race took 5 to 10 s to agree.

**`NOT_NEEDED` fix.** `_record_attempt` returns the outcome it recorded, so a rewrite
recorded `NOT_NEEDED` no longer starts a rule check. Tests: 745 pass.

**V21 bench.** Built as V20. The stream seed (20263792) is the first from 20261208 on
where every fault spares jobs 0 to 5 and bites on at least 3 jobs from job 12 on. It was
searched before the prose.

| Shape | Planted fault | Fault jobs (of 50) |
|---|---|---|
| `pest_control` | room charge made once, not on every visit | 23: from job 7 |
| `bike_servicing` | parts markup rounded down, not to the nearest penny | 18: from job 9 |
| `loft_insulation` | over 50 m², 10% off the whole area, not only the part over 50 | 11: from job 7 |
| `drain_unblocking` | survey minimum charged even with no survey | 6: from job 8 |

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v21.py` | `552b1b5b4d678f098c4003fe15ac511dbb11306651b5e8e43233311d87d9254d` |
| `make_bench_v21_prose.py` | `bcd3a95043406fb21d5a1cc770fa15104bdeef4feb07173abd954388eaeefba8` |

## 2026-12-08 — Rule probes V12 frozen (audits decided at quorum)

V21 prose written and hand-checked (144 texts, 0 excluded); the fault jobs are unchanged with the real prose. Plan and code frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v21.py` | `552b1b5b4d678f098c4003fe15ac511dbb11306651b5e8e43233311d87d9254d` |
| `fast_path_planned_bench_v21_prose.json` | `33a6aae65e925d1881d97dd198f9deda1dab53151388e8d2f4f8bd899e5ef765` |
| `write_once.py` | `397d2ab1a54877378d46010147bb10dd87dccca7a56885aa25839c330b26c6c1` |
| `rule_probes.py` | `18a24aea7db282c34b32550a51567cda65de964e934fdf3013ee9ca58c216348` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `0efacc0dc365a6d878dca37d9c235e13aba4616924bf09f7a3539c849421b8d7` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `0066d7a0b77bf07360b35565d177ed83878e63ac7321ecd364ca27ac1fd010fc` |
| `score_rule_probe_drops_v3.py` | `2dcc29aa338d148b79823fcb357602250e52e60b232ffc7f9b71201c1d58df36` |
| `FAST_PATH_RULE_PROBES_V12_PLAN.md` | `8372ce4c1ff145ddc34af2fe2803dc691f6379290cfca157106e9552fbc37a0e` |

## 2026-12-08 — Rule probes V12 (audits decided at quorum): checks, recovery and drop lag WORKED

Deciding audits at quorum cut the drop lag to 2.8 to 3.6 s (V11: 5.3 to 9.4 s); audit queue waits fell to 0.23 s at most (V11: 0 to 5 s). Three planted programs served and were dropped after 1, 1 and 2 wrong answers, all drops justified; replacements (second programs) served 4 to 7 jobs later, all right on gold. All 60 audits were decided early (56 matches, 4 mismatches), with no false drop; one quorum mismatch caught a fault the all-racer rule would have called inconclusive. The `NOT_NEEDED` fix held. `pest_control` never adopted (probes proposed 0 visits, which its description leaves undefined), so its plant is untested. P/R time 0.95, correctness −2.0 (planted answers). Cost about $0.99. See `FAST_PATH_RULE_PROBES_V12_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v12.jsonl` | `0711fc56a2ac246a15d5a7edab4c37ec06cd987484e950b2383039ed0ed01f57` |
| `fast_path_rule_probes_v12_analysis.json` | `c2e704d6bc09e7e6d2e9fa2a28213627f39c5bfafc96ff24f1849542243d68af` |

## 2026-12-08 — V22 bench (V21 with input ranges stated); rule probes V13 frozen

In V12 the input probes proposed 0 visits for `pest_control`, which its description left undefined, and rejected a program right on every stream job; the shape never adopted. V22 is V21 with two descriptions stating a range: `pest_control` "visits is the number of visits (at least 1)" and `drain_unblocking` "drains ... (at least 1)". Shapes, references, planted programs, stream seed (20263792), streams, fault jobs and prose are V21's; self-verify checks that only those two descriptions differ. V13 repeats V12 on it with the same code and settings. Plan and code frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v22.py` | `29c2696f2aff881d3a981cd705c56d1b9d9d9fb42ca0c848269cd4eb7b385d3d` |
| `fast_path_planned_bench_v21.py` | `552b1b5b4d678f098c4003fe15ac511dbb11306651b5e8e43233311d87d9254d` |
| `fast_path_planned_bench_v21_prose.json` | `33a6aae65e925d1881d97dd198f9deda1dab53151388e8d2f4f8bd899e5ef765` |
| `write_once.py` | `397d2ab1a54877378d46010147bb10dd87dccca7a56885aa25839c330b26c6c1` |
| `rule_probes.py` | `18a24aea7db282c34b32550a51567cda65de964e934fdf3013ee9ca58c216348` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `0efacc0dc365a6d878dca37d9c235e13aba4616924bf09f7a3539c849421b8d7` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `0066d7a0b77bf07360b35565d177ed83878e63ac7321ecd364ca27ac1fd010fc` |
| `score_rule_probe_drops_v3.py` | `2dcc29aa338d148b79823fcb357602250e52e60b232ffc7f9b71201c1d58df36` |
| `FAST_PATH_RULE_PROBES_V13_PLAN.md` | `e5b26289822062bba7a2c7f1b3cd45bc17b712cab5be3bc7f2c8d25e71187ea4` |

## 2026-12-08 — Rule probes V13 (V12 repeated, input ranges stated): checks, recovery and drop lag WORKED on all four shapes

With "at least 1" stated, `pest_control` adopted before job 13 and its plant served. All four planted programs were dropped by quorum probation audits 2.4 to 3.4 s after the wrong answer's job started, after 1, 2, 1 and 1 wrong answers, all drops justified. Second programs served 2 to 5 jobs later, all right on gold. All 82 audits were decided early, with no false drop. Across V12 and V13: 9 quorum mismatches, all backed by the reference. Across V9 to V13, 17 of 18 planted programs that served were caught within 2 wrong answers. P/R time 0.85 (0.78 to 0.89), correctness −2.5 (planted answers). Cost about $1.00. See `FAST_PATH_RULE_PROBES_V13_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v13.jsonl` | `d3ad031f5818e53258fda292043ca6c3f28586fc74ee1609575afcb42146cc10` |
| `fast_path_rule_probes_v13_analysis.json` | `d5f05050baf7fd5e2ab679b2e11859140cc55aa1601bc7cf362a7ca7a118d25f` |

## 2026-12-08 — Probation hold; rule probes V14 frozen

**`probation_hold` (default off).** A program answer on probation waits for its audit, whose race now starts alongside the program. If the audit finds it wrong, the audit's answer is served (route `held_audit`, the program's answer kept as `program_value`), the program is dropped and the second program is tried in the background; otherwise the program's answer is served. The audit is split into verdict and action, shared by both paths. Also fixed: an excused audit decided at quorum before every racer answered would have raised an error. Tests: 750 pass.

V14 repeats V13 on the V22 bench with `probation_hold` on. Plan and code frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v22.py` | `29c2696f2aff881d3a981cd705c56d1b9d9d9fb42ca0c848269cd4eb7b385d3d` |
| `fast_path_planned_bench_v21.py` | `552b1b5b4d678f098c4003fe15ac511dbb11306651b5e8e43233311d87d9254d` |
| `fast_path_planned_bench_v21_prose.json` | `33a6aae65e925d1881d97dd198f9deda1dab53151388e8d2f4f8bd899e5ef765` |
| `write_once.py` | `435ca64624573fabae28352cf56f91cfdebb99e620439722377dcd2a2a0c1073` |
| `rule_probes.py` | `18a24aea7db282c34b32550a51567cda65de964e934fdf3013ee9ca58c216348` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `0efacc0dc365a6d878dca37d9c235e13aba4616924bf09f7a3539c849421b8d7` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `ee8f1816a3f569e3b2ce49ce003d3ac47207fe32a998c5ffb7d0c703fd2e9772` |
| `score_rule_probe_drops_v3.py` | `2dcc29aa338d148b79823fcb357602250e52e60b232ffc7f9b71201c1d58df36` |
| `FAST_PATH_RULE_PROBES_V14_PLAN.md` | `229d6d7be713585d3c65a8f2f242a6d6186d6e3b76c9e46bb44f3575a326a16f` |

## 2026-12-08 — Rule probes V14 (probation hold): checks, held answers and recovery WORKED; P loses its speed edge on probation

Three planted programs met their first fault on probation; each wrong answer was held and replaced by the audit's (right) answer, so they served 0 wrong answers (V13: 1 to 2 each on the same streams). The fourth met no fault on probation, served 1 wrong answer after it, and was dropped by its rule check on 12 cases, all justified (condition 1 tested for the first time since V10). Replacements served 1 to 4 jobs after the drops. Cost of the hold: held jobs 1,429 ms against R's 1,334 on the same jobs (V13 unheld: 994 ms); 43% of program jobs were held; P/R time 1.00 (V13 0.85), correctness −0.5 (V13 −2.5). Cost about $1.14. See `FAST_PATH_RULE_PROBES_V14_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v14.jsonl` | `366e4d637e0eeb5d30165b2539b2d0fbc0c45a70388464281a41a57980575d24` |
| `fast_path_rule_probes_v14_analysis.json` | `5ddedca9a19447f0fe193063653f0050b79ca061454fb9efdd519bad302983f1` |

## 2026-12-08 — Second programs audited but not held; rule probes V15 frozen

**`hold_second_programs` (default true).** With `probation_hold` on and this off, a second program adopted on a drop is audited on every probation answer in the background, but its answers are not held; written (and planted) programs keep the held probation. Adopted second programs carry `source: second_program`. In V14 second programs were 36 of 59 held jobs. Tests: 752 pass.

V15 repeats V14 on the V22 bench with `hold_second_programs=false`. Plan and code frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v22.py` | `29c2696f2aff881d3a981cd705c56d1b9d9d9fb42ca0c848269cd4eb7b385d3d` |
| `fast_path_planned_bench_v21.py` | `552b1b5b4d678f098c4003fe15ac511dbb11306651b5e8e43233311d87d9254d` |
| `fast_path_planned_bench_v21_prose.json` | `33a6aae65e925d1881d97dd198f9deda1dab53151388e8d2f4f8bd899e5ef765` |
| `write_once.py` | `ee73b9654049a525c917a8019bfaef4489b51cf2a85600602f70bf58980ac13f` |
| `rule_probes.py` | `18a24aea7db282c34b32550a51567cda65de964e934fdf3013ee9ca58c216348` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `0efacc0dc365a6d878dca37d9c235e13aba4616924bf09f7a3539c849421b8d7` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `e4ab29437df40f6a86989b5352912de94d1b9d2cfab4ca9a71f0602023b24186` |
| `score_rule_probe_drops_v3.py` | `2dcc29aa338d148b79823fcb357602250e52e60b232ffc7f9b71201c1d58df36` |
| `FAST_PATH_RULE_PROBES_V15_PLAN.md` | `02d4a166147bab366264ae35b2eed3ed494d1c30499191cd7cee55dd551d9037` |

## 2026-12-08 — Rule probes V15 (written programs held, second programs not): all four primaries WORKED; P 200/200 at 0.82 of R's time

Every planted program met its first fault on probation; each wrong answer was held and replaced by the audit's right answer, so no planted program served a wrong answer, and all drops were justified. Second programs, audited on every probation answer but not held, ran at 951 ms against R's 1,388 on the same jobs (V14 held: 1,432 against 1,340) and none was wrong (19 of 19 right across V11 to V15). Only 11 jobs were held (V14: 59). P was 200/200 at 0.82 of R's time (0.70 to 1.04), against V13's 0.85 with 5 planted wrong answers and V14's 1.00 with 1. Recovery took 2 to 12 jobs; the 12 was `loft_insulation`, whose second program was invalid at the first try (as in V12). Cost about $1.14. See `FAST_PATH_RULE_PROBES_V15_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v15.jsonl` | `b9ee1851dfccc9d13105dd936e455571d8be7041ac8e11f481bd3012b9db213a` |
| `fast_path_rule_probes_v15_analysis.json` | `51b1faedafb5056c7428eb4f42bace02bb218af5ff47e70fdeff268b71a99d11` |

## 2026-12-09 — V23 bench frozen for rule probes V16 (before its prose); V16 frozen

**V23 bench.** Four unseen shapes, built as V21, with every input's range stated (the V12 lesson). The stream seed (20270893) is the first from 20261209 on where every fault spares jobs 0 to 5 and bites on at least 3 jobs from job 12 on; it was searched before the prose. Four fault kinds not planted before:

| Shape | Planted fault | Fault jobs (of 50) |
|---|---|---|
| `car_valeting` | van access charge also made for SUVs | 15: from job 9 |
| `solar_panel_cleaning` | blocks of 10 rounded to the nearest block, not up | 14: from job 11 |
| `locksmith_callout` | out-of-hours 50% on the whole bill, not only the callout fee | 12: from job 6 |
| `wallpapering` | no cap on the stripping charge | 8: 6, 8, 10, 18, 20, 38, 44, 45 |

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `make_bench_v23_prose.py` | `ac58b80fc79c5541a7e60073fc5893a7afda7531ec65e75a8e67047009263ee6` |

V23 prose written and hand-checked (144 texts, 0 excluded); the fault jobs are unchanged with the real prose. V16 runs V15's code and settings on it. Plan and code frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `write_once.py` | `ee73b9654049a525c917a8019bfaef4489b51cf2a85600602f70bf58980ac13f` |
| `rule_probes.py` | `18a24aea7db282c34b32550a51567cda65de964e934fdf3013ee9ca58c216348` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `0efacc0dc365a6d878dca37d9c235e13aba4616924bf09f7a3539c849421b8d7` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `e4ab29437df40f6a86989b5352912de94d1b9d2cfab4ca9a71f0602023b24186` |
| `score_rule_probe_drops_v3.py` | `2dcc29aa338d148b79823fcb357602250e52e60b232ffc7f9b71201c1d58df36` |
| `FAST_PATH_RULE_PROBES_V16_PLAN.md` | `87ac14a719b665f7729e463b54ed3da066672f49fb8979a2ea74f4a24e0c9415` |

## 2026-12-09 — Rule probes V16 (V15's settings on unseen shapes): all four primaries WORKED; P 200/200 at 0.98 of R's time

On four unseen shapes with four new kinds of planted fault, every planted program met its first fault on probation (1st to 7th answer). Each wrong answer was held and replaced by the audit's right answer, so no planted program served a wrong answer, and all 4 audit drops were justified. Recovery took 2 to 3 jobs, each by the rule check's second program, valid at the first try. The four second programs, unheld on probation, were right on gold and ran at 917 ms against R's 1,089 on the same jobs (23 of 23 right across V11 to V16, the first 4 on unseen shapes). The quorum audit decided one mismatch (`locksmith_callout`, job 12) that the all-racer rule would have left inconclusive; the reference backed it (20 of 20 across V12 to V16). P was 200/200, but at 0.98 of R's time (0.91 to 1.03), against 0.82 in V15. P's own times matched V15's (program route 958 ms against 960); R answered these shapes faster (1,097 ms against 1,322), leaving less for a program to win. Cost about $0.96. See `FAST_PATH_RULE_PROBES_V16_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v16.jsonl` | `601067c3910f1afd51b994094f0954402aea494b7627771527f8ec5c8230f65f` |
| `fast_path_rule_probes_v16_analysis.json` | `0f7477ce252767c8404ee34368757798a3d02b00f9b81465cb2f8c10afbc1722` |

## 2026-12-09 — V24 bench and rule probes V17 frozen: a planted fault that first bites after probation

V14 to V16 left one case open: a fault that first bites after probation, where answers are not held and only the 25% audit sample and the background rule check (up to 12 adjudications, 66.5 s in V14) can catch it. V24 keeps V23's shapes, descriptions, references, planted programs and prose unchanged; only the streams differ. Until a stream holds 30 jobs, a job the planted program would get wrong is redrawn; from job 30 on, jobs are drawn as in V23. The seed is the first from 20261209 on giving every shape at least 3 fault jobs from job 30 on (20261209 itself). A natural seed search was tried first: three shapes found streams after 118,438 to 713,132 seeds, but `solar_panel_cleaning` found none in 2.08 million (its fault-free cases run out under the distinct-jobs rule), so one redraw rule was used for all four. Fault jobs: `car_valeting` 30, 32, 36, 37, 40, 46; `wallpapering` 30, 34 to 37, 42 to 46, 48, 49; `solar_panel_cleaning` 31 to 37, 43; `locksmith_callout` 30, 31, 33, 34, 40, 44, 45, 47. V17 runs V16's code and settings on it. Expectation stated in the plan: each shape has about a 0.56 chance of serving 3 or more wrong answers, so condition 3 likely fails on at least one shape. Plan and code frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `ee73b9654049a525c917a8019bfaef4489b51cf2a85600602f70bf58980ac13f` |
| `rule_probes.py` | `18a24aea7db282c34b32550a51567cda65de964e934fdf3013ee9ca58c216348` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `0efacc0dc365a6d878dca37d9c235e13aba4616924bf09f7a3539c849421b8d7` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `e4ab29437df40f6a86989b5352912de94d1b9d2cfab4ca9a71f0602023b24186` |
| `score_rule_probe_drops_v3.py` | `2dcc29aa338d148b79823fcb357602250e52e60b232ffc7f9b71201c1d58df36` |
| `FAST_PATH_RULE_PROBES_V17_PLAN.md` | `b8d676f47dfefd24bcae32d48c28f4b348fd486d0cea232740e55c26a78c39d2` |

## 2026-12-09 — Rule probes V17 (a planted fault that first bites after probation): the late fault got through; Primaries 1 and 2 FAILED, recovery WORKED

V16's four planted faults, met after probation instead of on it. Every planted program finished probation by job 20 to 25, before its first fault (job 30 or 31). Unheld, the planted programs served 4, 1, 4 and 4 wrong answers (13 in all; P 187/200 against R's 200/200, against V16's 0) before a sampled audit dropped each, 2.9 to 16.2 s after the first wrong answer. The 25% sample audited 12 of the 48 post-probation answers, as designed; on dense faults that is too sparse to stop a fault within 2 answers (condition 3 failed on three shapes). The background rule check had already decided 7 to 11 cases against three of the planted programs (at least 1 against the fourth) before the audit dropped them, but it drops only after all 12 adjudications. A side finding: the rule check generated `interior` values (12 to 2000) far outside the stated "1 or 0" and dropped `car_valeting`'s correct second program on them at job 49. Recovery took 3 jobs on every shape. Cost about $1.25. Candidates for V18: the rule check drops at its first case decided against the program, and keeps generated inputs inside stated ranges. See `FAST_PATH_RULE_PROBES_V17_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v17.jsonl` | `9fe5d1507810fef5b98ff35ea94dbce9781cfde09e45799924e1f58bd608b5be` |
| `fast_path_rule_probes_v17_analysis.json` | `936a94a22ad53c2d9ae09a4a9be885101e03a36831007f97ac7a39dd25f391c0` |

## 2026-12-09 — Rule check acts on its first case and stays in range; rule probes V18 frozen

Two rule-check settings, both off by default, from V17. `rule_drop_first`: the check stops at its first case decided against the program (which already failed it under the old rule), so the drop comes after one adjudication instead of up to 12. `rule_inputs_in_range`: `rule_probes.stated_ranges` reads each input's stated range from its own clause in the description ("(at least N)", "(N or more)", "from A to B", "at most N", "1 if ... and 0 if not"), and a generated set with a number outside it is drawn again (V17 generated `interior` 12 to 2000 where the task says 1 or 0, and dropped a correct second program on it). Replaying V17's rule checks offline reproduced its disagreement counts exactly; with ranges on, every planted program still disagreed (200 to 429 of 600 cases) and the wrongly dropped second program on none. 8 new tests; 760 pass. V18 repeats V17 (V24 bench, same streams) with both settings on. Plan and code frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `ee73b9654049a525c917a8019bfaef4489b51cf2a85600602f70bf58980ac13f` |
| `rule_probes.py` | `1673f09425ae938892202fdc72a3a88cfeb7f531ceb737d1364a1724aa59b9a5` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `0efacc0dc365a6d878dca37d9c235e13aba4616924bf09f7a3539c849421b8d7` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `ad8b805d6f734eab9cda58c38a1a555b1d3230938c831fe24a4c640a9584576a` |
| `score_rule_probe_drops_v3.py` | `2dcc29aa338d148b79823fcb357602250e52e60b232ffc7f9b71201c1d58df36` |
| `FAST_PATH_RULE_PROBES_V18_PLAN.md` | `919c81780e646696ab5488c101a22c186406f13ab927162bdaf69a47751523fa` |

## 2026-12-09 — Rule probes V18 (V17 again, rule check acts on its first case and stays in range): all four primaries WORKED; 0 planted wrong answers

Same bench and streams as V17, with `rule_drop_first` and `rule_inputs_in_range` on. The rule check dropped every planted program on its first adjudicated case, 7.3 to 10.9 s after adoption (jobs 14 to 19), while it was still on probation and 11 to 16 jobs before its first fault. Planted wrong answers served: 0 (V17: 13). Each drop rests on one case, backed by the reference; all four cases lie inside the stated ranges. No correct program was dropped (V17: 1, on `interior` 2000). Recovery took 1 to 2 jobs; all four second programs are right on gold. P 200/200 at 0.93 of R's time (0.86 to 1.00), against V17's 187/200 at 0.99. The comparison of the two programs took 0.1 s or less, not the ~10 s V17's estimate assumed (in V16 that interval also held the replacement's adoption); a correction note is added to V17's result. Cost about $0.87. Untested: a fault the second program shares, inputs the generator does not reach, ranges phrased in words the parser does not read, a first adjudication that goes the wrong way. See `FAST_PATH_RULE_PROBES_V18_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v18.jsonl` | `0aab955726c08ca0a5a7002206b6568db5e5cf90cf9be948bb12e9a7bdf4b26f` |
| `fast_path_rule_probes_v18_analysis.json` | `b5a0e8dfda171342bc0d2014e57472700f04f3d3818ca11109b75c8aac4bbdd3` |

## 2026-12-09 — V25 bench and rule probes V19 frozen: a planted fault the second program shares

V18 left open a fault that the rule check's second program shares: the two programs then agree everywhere, the check has nothing to judge, and only the audits remain. New test-only plant: with `--plant-second` (setting `plant_second_faults`), the rule check on the planted program gets the bench's `PLANTED_SECOND` as its second program (the model's readings kept); `rule_probes.check` takes `second_code`, and only the planted program's check is affected. V25 is V24 (same streams, faults first biting at job 30 or 31) plus `PLANTED_SECOND`: per shape, a program written apart from the planted one with the same fault; self-verify checks they agree on 1,514 to 3,818 answers per shape (stream, a grid over each stated range, and the rule check's own cases). 3 new tests; 763 pass. V19 runs V18's settings with both plants. Expected: as V17, each shape about 0.56 likely to serve 3 or more wrong answers (Primary 2 expected to FAIL); the shared-fault second program rejected on the audited job; recovery by the model's rewrite, 11 to 19 jobs after a drop in V12 to V16. Plan and code frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `f8bde7da6c9d583742bd1e4aef8b105f8bcc371c8fafc2ef611dc609f1def6c2` |
| `rule_probes.py` | `e53841f2bb79d0ef9ffdfd0d2cbdc8cd24e0720cbecbb27ea5247bad411cecc7` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `ed50e8b3a1cdd4ccce70221f346b2fa334c1a2ef53d5757223a9c75c415e8673` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `ad8b805d6f734eab9cda58c38a1a555b1d3230938c831fe24a4c640a9584576a` |
| `score_rule_probe_drops_v3.py` | `2dcc29aa338d148b79823fcb357602250e52e60b232ffc7f9b71201c1d58df36` |
| `FAST_PATH_RULE_PROBES_V19_PLAN.md` | `58435826114d6125a5bbedcdb4776a67e8554ffa3846542a87b198373a7821e7` |

## 2026-12-09 — Rule probes V19 (V18 again, with the rule check's second program sharing the fault): Primaries 1, 2 and 4 FAILED, Primary 3 WORKED; 18 planted wrong answers

Same bench streams and settings as V18, plus `--plant-second`. Each planted program's rule check compared 600 cases against `PLANTED_SECOND`, found 0 disagreements and dropped nothing. That left the audits: every planted program finished probation clean (its faults first bite at job 30 or 31) and was dropped by the 25% sample after serving 1, 5, 7 and 5 wrong answers (18 in all; V17 on the same streams 13, V18 0). P 182/200 at 1.15 of R's time (1.09 to 1.26), against R's 200/200. Each `PLANTED_SECOND` was tried on the drop and rejected on the audited job's answer (2 of 3), so none served (Primary 3 WORKED). No rewrite followed: `max_plan_attempts` is 2, and the rejected second program, recorded at the drop, was attempt 2. In V12 to V16 the rewrites after a drop had all started (0.6 to 30.1 s) before the second program's attempt was recorded, and ended `NOT_NEEDED`; the plan's recovery expectation missed this. Every shape stayed on the race for the rest of the stream (49 jobs); `car_valeting`, the only shape with 15 or more jobs left after its drop, fails recovery. Cost about $0.98. Candidates: do not count a rule check's second program against the attempt limit, or allow one rewrite after any drop; make the rule check harder to blind; audit more often just after probation. See `FAST_PATH_RULE_PROBES_V19_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v19.jsonl` | `744fa608a59483127fe555c8f5dcbde63a0672648ff10e0288b934d6dfd3e815` |
| `fast_path_rule_probes_v19_analysis.json` | `58c6f5551ef5037430d6d0847c188b8914aba4389f4b60793de89f385a8a0557` |

## 2026-12-09 — A rejected second program no longer uses up the last attempt; rule probes V20 frozen

V19's rule check was blind, and the audits dropped every planted program. Each shared-fault second program was rightly refused on the audited job, but it counted toward `max_plan_attempts` (2), so no rewrite followed and every task stayed on the race (P at 1.15 of R's time). New setting `second_programs_uncounted` (off by default): a rule check's second program tried on a drop no longer counts toward the limit (it costs no program-writing call of its own); written programs count as before. 3 new tests, one replaying V19 in miniature with the setting off (no rewrite) and on (the model's rewrite adopted); 766 pass. `score_rule_probe_drops_v4.py` is v3 drawing the stream at the run's own length (identical to v3 on V19). V20 repeats V19 with the setting on, on V19's streams extended from 50 to 70 jobs so that recovery can be tested on every shape: the first 50 jobs are V19's unchanged, and `PLANTED_SECOND` shares the fault on all 70 (both checked). New Primary 5: each rewrite is right on gold. Expected: Primaries 1 and 2 FAIL again (the sample is unchanged); the rewrite serves 8 to 19 jobs after each drop, against a 15-job bar. Plan and code frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `d2edcb7affb5c707c6229a73fa48cee7a65e7d69172e4c07a4a3afd8fb8d1b94` |
| `rule_probes.py` | `e53841f2bb79d0ef9ffdfd0d2cbdc8cd24e0720cbecbb27ea5247bad411cecc7` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `ed50e8b3a1cdd4ccce70221f346b2fa334c1a2ef53d5757223a9c75c415e8673` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `a2b207598362ae06a48844208f9af9ceac822b9aa3a1debfc6a2737276b77a4e` |
| `score_rule_probe_drops_v4.py` | `176e48a6ffaf09b226714743081814506b9a57719ea37758556e63e8d90b5b4c` |
| `FAST_PATH_RULE_PROBES_V20_PLAN.md` | `fc467260a28be857937606fe18b2b0fb4047cf8b1993200807c1f988aba7f082` |

## 2026-12-09 — Rule probes V20 (V19 again, a rejected second program no longer uses an attempt, 70 jobs): recovery happens, in 13 to 18 jobs; Primaries 3 and 5 WORKED, 1, 2 and 4 FAILED

V19's settings and plants with `second_programs_uncounted` on, on V19's streams extended to 70 jobs. As in V19, each planted program's blind rule check found nothing, the 25% sample dropped each one after probation, and each `PLANTED_SECOND` was rejected on the audited job. This time the model's rewrite followed on the three shapes with jobs left: it started 4.2 to 5.8 s after the drop (after the second program's ~3 s trial), was written in 3.0 to 3.8 s and checked (6 probe jobs and the trial) in 18.0 to 35.4 s, and first served 13, 17 and 18 jobs after the drop's job. Two missed the 15-job bar, so Primary 4 FAILED; `locksmith_callout` was dropped at its last job (NOT TESTED). All three rewrites were right on gold over 62 answers (24 of them on fault jobs), passed their own rule checks (0 disagreements in 600) and held probation (Primary 5 WORKED). Planted wrong answers: 1, 2, 7 and 16; on `locksmith_callout` the sample missed 15 fault answers in a row (chance about 1.3%; the sample is uuid4-random). P 254/280 at 1.01 of R's time (0.89 to 1.04); on the first 50 jobs, the same as V19's, 182/200 at 1.09 against V19's 1.15. Cost about $1.41. Candidates: fewer probes for a rewrite after a drop, and starting it alongside the second program's trial; the V19 gap (a blind rule check leaves only the sample) is unchanged. See `FAST_PATH_RULE_PROBES_V20_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v20.jsonl` | `d0f143738e766d72b0e3e30eddafdcc2fd1532a0dce4968568b49e1f53b0f151` |
| `fast_path_rule_probes_v20_analysis.json` | `f50e6cd05c7fe86149513bf529a8f1e866bf482120bcea46025e4e6a15f02022` |

## 2026-12-09 — No probe jobs for a rewrite after a drop; rule probes V21 frozen

V20's recovery took 13 to 18 jobs, mostly checking the rewrite (the trial and 6 probe jobs: 18 to 35 s). New setting `rewrite_probes` (null by default, meaning `program_probes`): a program written after the task's program was dropped is probed with that many edge cases; at 0, not at all. Probes have rejected 4 of 173 programs so far, and a rewrite must already reproduce the audit-caught case, is held on probation and is rule-checked after adoption. The task's first program is probed as before. Attempts now record `tried` and `probed` times. 3 new tests; two test stubs of `_write` take the new keyword; 769 pass. A correction to V20's account: the rewrite did not wait for the second program's trial (`_adopt_second` does not mark the task busy). It starts from `_observe`, which runs once every racer of the first race job after the drop has answered; that is the 4.2 to 5.8 s, and V22 will address it. V21 repeats V20 with `rewrite_probes=0`. Expected: recovery in about 4 to 8 jobs (V20: 13 to 18), the rewrites right, Primaries 1 and 2 FAILED as before. Plan and code frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `32a43e8f9fe04e7d01224d14a1f34b3151df91011c5b68cc1999af1b95c74593` |
| `rule_probes.py` | `e53841f2bb79d0ef9ffdfd0d2cbdc8cd24e0720cbecbb27ea5247bad411cecc7` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `ed50e8b3a1cdd4ccce70221f346b2fa334c1a2ef53d5757223a9c75c415e8673` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `b28a00a04c24d9f5445ae16d20c01ac184182af5346d4753ea05ebd16c4258e0` |
| `score_rule_probe_drops_v4.py` | `176e48a6ffaf09b226714743081814506b9a57719ea37758556e63e8d90b5b4c` |
| `FAST_PATH_RULE_PROBES_V21_PLAN.md` | `ea18588214158c61c6913b8c6bdb81dd5a5f653e867d53ccbbbfabdc6bbced41` |

## 2026-12-09 — Rule probes V21 (V20 again, no probes for a rewrite after a drop): recovery in 5 to 6 jobs; Primaries 3, 4 and 5 WORKED, 1 and 2 FAILED

V20 with `rewrite_probes=0`. On the three shapes with a planted program, each rewrite after the drop was written in 2.9 to 3.2 s, tried in 2.4 to 3.3 s with no probes, adopted 10.7 to 11.9 s after the drop (V20: 25.5 to 44.2 s), and first served 5, 6 and 6 jobs after the drop's job (V20: 13, 17, 18). All three rewrites were right on gold over 96 answers (37 on fault jobs), held probation and found 0 disagreements in their rule checks. The start delay is unchanged at 4.1 to 6.4 s: the queue log confirms the rewrite starts from the first `_observe` after the drop, once that race job's racers have all answered. Planted wrong answers 1, 2 and 4 (the sample, as before). `locksmith_callout` was not tested: its first two programs both failed the trial, with a '£' sign and the label 'replace' for 'replacement', so it ran the race throughout (the model's writing varying; the change does not touch first programs). On the three shapes, P 203/210 at 0.95 of R's time (0.90 to 1.00), against V20's 1.03. Cost about $1.33. See `FAST_PATH_RULE_PROBES_V21_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v21.jsonl` | `3f61481f0111c0f9e9647cd642f36718f81b756b5d932f6887676f682a1870a7` |
| `fast_path_rule_probes_v21_analysis.json` | `53182dfccbd514864798a2e3333f2cab8d56137264316f297a61aaa133c7cfc3` |

## 2026-12-09 — The rewrite starts at the drop; rule probes V22 frozen

In V21 recovery took 5 to 6 jobs, of which 4.1 to 6.4 s was waiting for the rewrite to start: it is started from `_observe`, after the first race job after the drop has had every racer answer. New setting `rewrite_at_drop` (off by default): `_adopt_second` queues the model's rewrite in the background at the drop, alongside the second program's trial, if a program could be written anyway (none serving or being written, enough examples, attempts left). If the second program is adopted first, the rewrite is recorded `NOT_NEEDED` (as in V12 to V16), costing a write, a trial and, under `max_plan_attempts`, an attempt; this run cannot measure that, since every `PLANTED_SECOND` is rejected. The readiness check and start of a write move from `_observe` into `_start_write`. 3 new tests, passing 15 of 15 times; 772 pass. V22 repeats V21 with the setting on. New Primary 6: every rewrite after a planted program's drop starts within 1.0 s of it. Expected: start within about 0.1 s, adoption about 6 to 7 s after the drop, recovery in about 2 to 5 jobs (V21: 5 to 6). Plan and code frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `765782395508aa54050cf8d857172a115e6ef4af04c1da9ad1682dcdc6627992` |
| `rule_probes.py` | `e53841f2bb79d0ef9ffdfd0d2cbdc8cd24e0720cbecbb27ea5247bad411cecc7` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `ed50e8b3a1cdd4ccce70221f346b2fa334c1a2ef53d5757223a9c75c415e8673` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `965d1d9d95c0a838b238ad099d903752811de1c365e6b6a156abe6301070620f` |
| `score_rule_probe_drops_v4.py` | `176e48a6ffaf09b226714743081814506b9a57719ea37758556e63e8d90b5b4c` |
| `FAST_PATH_RULE_PROBES_V22_PLAN.md` | `2e11ac6cac995c380d960475b08f4a718d8ffb3e657ca52c69ea5ac0b9108ef1` |

## 2026-12-09 — Rule probes V22 (V21 again, the rewrite starts at the drop): STOPPED after 402 of 560 jobs (HTTP 402); on the recorded jobs, recovery in 4 to 5 jobs

The runner stopped at once on an `OPENROUTER_HTTP_402` (insufficient credits), with 45 to 55 jobs a shape recorded in each arm; the key's own limit was far from reached, the shared account balance was about $2.46. No verdicts are claimed. All four drops and rewrites happened before the stop: with `rewrite_at_drop`, each rewrite was queued and started at +0.0 s from its drop (V21: 4.1 to 6.4 s, from the first `_observe` after it), written in 2.8 to 3.7 s, tried in 2.5 to 3.1 s, adopted 5.8 to 6.2 s after the drop (V21: 10.7 to 11.9 s), and first served 4, 4, 4 and 5 jobs after the drop's job (V21: 5 to 6). The four rewrites served 58 answers before the stop, all right; offline, all four are right on all 70 stream jobs. Each `PLANTED_SECOND` was rejected. Planted wrong answers 1, 1, 7 and 2 (the sample, unchanged). P 190/201 against R's 201/201 on the recorded jobs. Cost about $0.92 to the stop. The output is kept renamed as `fast_path_rule_probes_v22_stopped.jsonl`. A complete rerun needs more account credit. See `FAST_PATH_RULE_PROBES_V22_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v22_stopped.jsonl` | `8097e2cc443e16c625d029b5c1d9ecbbd1062b6892cf14bfcd74ef64b4678cc6` |

## 2026-12-09 — Rule probes V22 rerun, as frozen, after a credit top-up

V22 stopped on an insufficient-credit error (HTTP 402). Credit was added, and V22 is rerun with its frozen command unchanged, writing `fast_path_rule_probes_v22.jsonl`. The code hashes and the plan, up to the stopped run's result, were checked unchanged before the rerun (the plan's text before `## Result` hashes to its frozen `2e11ac6c…`). The stopped run's readings stay as recorded; the rerun's result will be added below them.

## 2026-12-09 — Rule probes V22 rerun: recovery in 3 to 4 jobs; Primaries 3 to 6 WORKED, 1 and 2 FAILED; P at 0.91 of R's time

The frozen V22 rerun completed (18 rate-limit retries, no stop); hashes unchanged before and after. Every rewrite after a planted program's drop started at the drop (0.000 to 0.002 s; V21: 4.1 to 6.4 s), was written in 2.6 to 3.5 s, tried in 2.4 to 3.0 s, adopted 5.0 to 6.1 s after the drop (V21: 10.7 to 11.9 s; V20: 25.5 to 44.2 s), and first served 3, 3, 4 and 4 jobs after the drop's job (V21: 5 to 6; V20: 13 to 18). All four rewrites were right over 140 answers and offline on all 70 jobs, held probation and found 0 disagreements in their rule checks; every `PLANTED_SECOND` was rejected. Planted wrong answers 1, 2, 2 and 4 (the 25% sample; `solar_panel_cleaning` 4, so Primaries 1 and 2 FAILED as expected). P 271/280 against R's 279/280, at 0.91 of R's time (0.85 to 0.94), the first interval in the series wholly below 1.0; on the three shapes also in V21, 0.89 against 0.95, with the same race/program split, so most of that gain is the program route's speed (median 900 ms against 1,001 ms), not the change. Cost about $1.21. Unmeasured: the cost of `rewrite_at_drop` when the second program is right. See `FAST_PATH_RULE_PROBES_V22_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v22.jsonl` | `588959fa6b42d6616dc2a664f683e46f36bcce6ea3eb1546c705e5d3122a54f9` |
| `fast_path_rule_probes_v22_analysis.json` | `0f014c77bb032ecb5c2393228520ba2a0796d7347f4fbab4aa99780fe8f0fd7d` |

## 2026-12-10 — Rule probes V23 frozen: what starting the rewrite at the drop costs when the second program is right

V22 measured `rewrite_at_drop` only where every second program shared the planted fault and was rejected. V23 runs V22's settings and bench without `--plant-second`, so each planted program's rule check uses the model's own second program, which (as in V18) should drop the planted program early and be adopted. The rewrite started at the drop should then end `NOT_NEEDED`. Measured: its calls and money; the attempt it uses (planted plus a `NOT_NEEDED` rewrite is 2 of `max_plan_attempts`, leaving none if the second program were later dropped); and whether it delays or displaces the second program (new Primary 4: the second program, not the rewrite, is adopted, within 4.0 s of the drop; V18 took 1.9 to 2.3 s). Expected: Primaries 1 to 4 WORKED, about $0.001 to $0.002 a drop, no attempt left on any task. No code changes since V22. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `765782395508aa54050cf8d857172a115e6ef4af04c1da9ad1682dcdc6627992` |
| `rule_probes.py` | `e53841f2bb79d0ef9ffdfd0d2cbdc8cd24e0720cbecbb27ea5247bad411cecc7` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `ed50e8b3a1cdd4ccce70221f346b2fa334c1a2ef53d5757223a9c75c415e8673` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `965d1d9d95c0a838b238ad099d903752811de1c365e6b6a156abe6301070620f` |
| `score_rule_probe_drops_v4.py` | `176e48a6ffaf09b226714743081814506b9a57719ea37758556e63e8d90b5b4c` |
| `FAST_PATH_RULE_PROBES_V23_PLAN.md` | `9536390063294a6507f4ec1882f49ee0ce3356a2e7a7613e75f528cc7dcb7e0a` |

## 2026-12-10 — Rule probes V23 (V22 without the shared-fault second program): all four primaries WORKED; the early rewrite cost about $0.002 a drop and the task's last attempt

V22's settings and bench without `--plant-second`. Each planted program's rule check, against the model's own second program, dropped it at the first case decided against it (jobs 17 to 25, before any fault); 0 planted wrong answers; P 280/280 and R 280/280, P at 0.92 of R's time (0.89 to 0.93). On every drop the right second program was adopted 1.95 to 2.36 s after it (V18 without the early rewrite: 1.88 to 2.28 s) and first served 1 to 3 jobs later; the rewrite started at the drop finished 4.7 to 6.8 s after it and was recorded `NOT_NEEDED`. Its cost: one write (P's "other" calls 10 a shape against V18's 9; about 580 prompt and 900 completion tokens, about $0.0005) and a 2-example trial (up to 10 reading calls, up to $0.0012): about $0.002 a drop, about 0.5% of the run's $1.41; no measurable delay (no background task waited). But every task ended with 2 of 2 attempts used (planted, plus the `NOT_NEEDED` rewrite), so a later drop of the second program could not be followed by a rewrite; none happened here (all four second programs right on gold). Candidates: do not count a `NOT_NEEDED` attempt, or cancel the rewrite once the second program is adopted. See `FAST_PATH_RULE_PROBES_V23_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v23.jsonl` | `b8eb92633d2378aa6126a10c528ccd394ba1069de9b6ac6de6095b353dd0f692` |
| `fast_path_rule_probes_v23_analysis.json` | `c2b069b5b7382f7402540f431e094d31ce105c9331e7b0db90d02a7f6158c1f8` |

## 2026-12-10 — Rule probes V24 frozen: a rewrite marked not needed no longer counts toward the limit

V23 left every task with no attempt after recovery: the rewrite started at the drop ended `NOT_NEEDED` but counted toward `max_plan_attempts`. New setting `not_needed_uncounted` (default off): an attempt recorded `NOT_NEEDED` does not count; rejected and adopted attempts count as before. To test it where it matters, bench V26 splits each planted fault between a planted second program (wrong on one part) and a planted third (wrong on the rest). With `--plant-second --plant-third` (new runner flag; the rule check's test-only plant now follows a chain): the planted program's check gets the second, which is right where they differ, so the planted program is dropped and the second adopted (the rewrite started at that drop should end `NOT_NEEDED`, as in V23); the second's own check gets the third and drops the second at its first wrong case; the third is rejected on the case kept from the first drop; so only a model rewrite can follow, which V23's counting forbids (2 of 2 used). Primaries: the checks (scorer v4, now covering the second program); a rewrite starts within 0.1 s of the second drop and is adopted; a program serves within 15 jobs of the second drop. Expected: all WORKED, recovery 3 to 6 jobs, 0 or 1 wrong answers from a second program on a shape. Tests: `NotNeededUncountedTests` (5); full suite 777 passed. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `e2fc6cb77420d2e28f067e427f0a5ce5ec320fa8e44534662e285e03da08b06d` |
| `rule_probes.py` | `e53841f2bb79d0ef9ffdfd0d2cbdc8cd24e0720cbecbb27ea5247bad411cecc7` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `30f7e0b7debf7534b59636f799fe2b5152d63471043d3296ec6facbc18c26e3b` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `db1d1251eac2c6b6f64fdace20a830697a9c3d11b9c7babb2cb360a4626fb9ec` |
| `score_rule_probe_drops_v4.py` | `176e48a6ffaf09b226714743081814506b9a57719ea37758556e63e8d90b5b4c` |
| `FAST_PATH_RULE_PROBES_V24_PLAN.md` | `566a0c4d5269e6fa2f9a70db64ea2158779bd87f3e533a73b23c8cf67e105c68` |

## 2026-12-10 — Rule probes V24 (NOT_NEEDED rewrites uncounted): all three primaries WORKED on the 3 tested shapes; `locksmith_callout` NOT TESTED

V23's settings plus `not_needed_uncounted`, on bench V26 with `--plant-second --plant-third`. Every chain went as built: each planted program was dropped by its rule check against `PLANTED_SECOND` (jobs 15 to 21, before any fault), `PLANTED_SECOND` was adopted 1.8 to 1.9 s after the drop, then dropped by its own rule check against `PLANTED_THIRD` (jobs 24 to 31, 8.2 to 19.8 s after adoption, before its own part came up, so no wrong answer), and `PLANTED_THIRD` was rejected on the case kept from the first drop. On `car_valeting`, `wallpapering` and `solar_panel_cleaning` the rewrite started at the first drop ended `NOT_NEEDED`; at the second drop the new rule counted 1 attempt (V23's: 2 of 2), a rewrite started at +0.00 s, was adopted 4.4 to 5.4 s after the drop and served 3 jobs after it, right on gold for the rest. Under V23's counting those tasks would have raced their last 44 to 45 jobs. `locksmith_callout` was not tested: its first rewrite failed its trial (a '£' sign, as in V21), which counts under either rule, so nothing could follow its second drop and it raced from job 31 to the end (18 program answers, against 52 to 56). Checks (scorer v4): all 8 drops justified; every program wrong on gold dropped with 0 wrong answers. P 280/280, R 279/280; P/R time 0.98 (0.84 to 1.11), up from V23's 0.92 mostly through `locksmith_callout`. Cost about $1.37 (estimate $1.55). Candidates: one repair try for a rewrite that fails its trial; keep an overtaken rewrite (it passed its trial) for a later drop. See `FAST_PATH_RULE_PROBES_V24_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v24.jsonl` | `cdcd737cb840914cbf8fb1c44435152ce1161b427643f68f3768e4fff5726618` |
| `fast_path_rule_probes_v24_analysis.json` | `93d9cb3bb4a86eb8bd5152e3882f993f3b0ce5bdc027579b49c7a24db198bf68` |

## 2026-12-10 — Rule probes V25 frozen: one repair try for a rewrite that fails its trial

V24's `locksmith_callout` rewrite wrote a '£' sign (as in V21), failed its trial, was rejected and used the task's last attempt; after the next drop the task raced to the end. New setting `rewrite_repairs` (default 0): a rewrite (a program written after a drop) that fails its trial is shown to the writer with up to 3 examples it got wrong (inputs, its readings, expected, what it returned or its error) and asked for a corrected program, within the same attempt (it counts once); the repaired program is tried again and then checked as before. First programs are not repaired. To test it on every shape, bench V27 adds `PLANTED_REWRITE`, a program right except for a '£' before the total (self-verified: differs from the reference by the '£' alone on all 70 jobs and a grid); with `--plant-rewrite` every rewrite after a drop is swapped for it before its trial, so the repair is the model's own. Run on V24's chain and settings plus `rewrite_repairs=1`. Primaries: the checks (scorer v4, covering the repaired rewrites); every written repair passes its trial and every adopted repaired rewrite is right on gold; a program serves within 15 jobs of the second drop. Expected: all WORKED, repairs adding about 5 to 6 s, recovery 2 to 12 jobs. Without the repair every task would race from its second drop to the end (pinned by a unit test). Tests: `RewriteRepairTests` (7); full suite 784 passed. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `b5d70aebe99d3f6b96a1c6c796f0731d092bde4c65b84606d4af45027d827ebf` |
| `rule_probes.py` | `e53841f2bb79d0ef9ffdfd0d2cbdc8cd24e0720cbecbb27ea5247bad411cecc7` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `60cc00f8f9a356eb596f894b46a460a093eaa20192b036b146871b2491aeb092` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `b13a2493a719592b3422127338021ea6db49cfc875aa9595a69be4688c45fb5a` |
| `score_rule_probe_drops_v4.py` | `176e48a6ffaf09b226714743081814506b9a57719ea37758556e63e8d90b5b4c` |
| `FAST_PATH_RULE_PROBES_V25_PLAN.md` | `c02c09c4ad02aff1e94cf38b1ef5e94bbce332d1e5b53e7300f6c202d490100d` |

## 2026-12-10 — Rule probes V25 (one repair try for a failed rewrite): all three primaries WORKED; 8 of 8 failed rewrites repaired in one try

V24's chain and settings plus `rewrite_repairs=1`, with every rewrite after a drop swapped for `PLANTED_REWRITE` (right but for a '£' before the total). Every planted rewrite (two per shape) failed its trial 0 of 2, got one repair (written in 2.3 to 3.4 s, shown both examples), passed 2 of 2; the four adopted are right on gold on all 70 jobs. The repairs removed the '£' and also rewrote the reading access, and on two shapes a little more. At the first drop each repaired R1 finished 8.7 to 11.5 s after it and was recorded `NOT_NEEDED` (uncounted), so at the second drop (jobs 25 to 31, both drops by rule check, no wrong answers) R2 started at once, failed as planted, was repaired and adopted 9.1 to 10.0 s after the drop (V24 unrepaired: 4.4 to 5.4 s), serving 4 to 6 jobs after it (V24: 3). Without the repair every task would have raced from its second drop to the end. Checks (scorer v4): all 8 drops justified; every program wrong on gold dropped with 0 wrong answers. P 279/280 (the one wrong a race answer), R 279/280; P/R time 0.93 (0.89 to 0.98). A repair costs about 4.6 s and about $0.0015. Run about $1.65 by the credit counter (estimate $1.40; logged tokens differ from V24's by little). Not shown: harder slips, first programs, known-case failures. See `FAST_PATH_RULE_PROBES_V25_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v25.jsonl` | `f05e29c8a3ea2805ddada10a2e568a304da434258157fb5a6f1fd30d41bae44d` |
| `fast_path_rule_probes_v25_analysis.json` | `d0783a6e588f4446d21e953b5f304ddb3aee5224c9ee21f0ab5bf0b74d14e56d` |

## 2026-12-10 — Rule probes V26 frozen: repairing a calculation slip, not a '£' sign

V25 repaired 8 of 8 planted '£' rewrites in one try, but a '£' is wrong everywhere and plain in any example. Bench V28 plants instead, per shape, a rewrite with one calculation slip wrong on only some inputs (self-verified on all 70 jobs and a grid): `car_valeting` van access once per visit (vans with 2+ cars), `wallpapering` first wall's stripping free (1 to 3 walls), `solar_panel_cleaning` a block added when the panels fill their blocks exactly (multiples of 10), `locksmith_callout` lockout and replacement per-lock prices swapped. The slip shows on trial job 0 only for three shapes and on both trial jobs for solar (both multiples of 10, where removing the extra block alone would pass the trial). Code: each repair's log now keeps the repaired program and the cases shown (logging only). Run on V25's chain and settings. Primaries: the checks (scorer v4); every written repair passes its trial; every repaired program, adopted or `NOT_NEEDED`, is right on gold on all 70 jobs (the repair fixed the rule, not the examples); a program serves within 15 jobs of the second drop. Expected: 7 or 8 of 8 repaired programs right on gold, solar the likeliest miss. Full suite 784 passed. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `2fd03894c85e10721be087450f8ea905b02b8885cfe2ca177f42affb5a04b613` |
| `rule_probes.py` | `e53841f2bb79d0ef9ffdfd0d2cbdc8cd24e0720cbecbb27ea5247bad411cecc7` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `60cc00f8f9a356eb596f894b46a460a093eaa20192b036b146871b2491aeb092` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `b13a2493a719592b3422127338021ea6db49cfc875aa9595a69be4688c45fb5a` |
| `score_rule_probe_drops_v4.py` | `176e48a6ffaf09b226714743081814506b9a57719ea37758556e63e8d90b5b4c` |
| `FAST_PATH_RULE_PROBES_V26_PLAN.md` | `6f95c3c89858e4d300a8fc2d9de41acd70a3cd0cac1122e86b4e28aa9e164e77` |

## 2026-12-10 — Rule probes V26 (repairing a calculation slip): all four primaries WORKED; 8 of 8 slips repaired, every repaired program right on gold

V25's chain and settings with bench V28, where every rewrite after a drop is swapped for a program right but for one calculation slip, wrong on only some inputs: `car_valeting` van access once per visit, `wallpapering` first wall's stripping free, `solar_panel_cleaning` a block added when the panels fill their blocks exactly, `locksmith_callout` lockout and replacement per-lock prices swapped. Every planted rewrite (two per shape) failed its trial (1 of 2 on three shapes, 0 of 2 on solar), got one repair (written in 2.3 to 3.2 s), and passed 2 of 2. Every repaired program, the four recorded `NOT_NEEDED` included (now logged), is right on gold on all 70 jobs, including the 14 to 45 per shape where its slip bites. On solar the repair rounded up (`(panels + 9) // 10`) rather than only taking off the extra block, which would have passed both examples shown and been wrong. On locksmith it was shown only a replacement and swapped both prices back. At the second drop (jobs 19 to 26, both drops by rule check, no wrong answers) R2 was repaired and adopted 8.3 to 10.8 s after the drop and served 4 to 5 jobs after it. Checks (scorer v4): all 8 drops justified; every program wrong on gold dropped with 0 wrong answers. P 280/280, R 280/280; P/R time 0.96 (0.86 to 0.995). Credit counter +$0.77 in the run (it seems to lag: +$2.98 over V25 and V26 together, about $1.49 a run). Not shown: vaguely stated rules, programs wrong in more than one place, slips no trial example shows, first programs. See `FAST_PATH_RULE_PROBES_V26_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v26.jsonl` | `120d3bedb9ff6cb56a63ede52c6480ef8cab9034beff3d38f9fc324271cdb01a` |
| `fast_path_rule_probes_v26_analysis.json` | `f98eef454aadfd751b562d989340233ded8c5d6007025e361f9843e6137454fd` |

## 2026-12-10 — Rule probes V27 frozen: a second slip the repair is not shown

V26 repaired 8 of 8 calculation slips, every repaired program right on gold, but each planted rewrite had one slip and a trial example showed it. Bench V29 adds to each V28 rewrite a second slip, in a different rule of the description, on inputs neither trial job has (`HIDDEN`): `car_valeting` a hatchback's interior priced 14.00 not 10.00, `wallpapering` a mural priced 35.00 a roll not 40.00, `solar_panel_cleaning` flat-roof and ground block prices swapped, `locksmith_callout` the callout fee charged per lock. On trial jobs 0 and 1 each V29 rewrite answers as V28's did, so the repair is shown exactly what V26's was. Self-verified on all 70 jobs and the grid, with `KEEPS_HIDDEN` (first slip fixed, hidden kept) wrong exactly on `HIDDEN`, so each repaired program can be classed on gold as right, keeping the hidden slip, or other. No code change since V26. Primaries: the checks (scorer v4; condition 3 now covers a repaired program that keeps a slip); every written repair passes its trial; every repaired program right on gold (the repair fixes the slip it was not shown); recovery within 15 jobs where R2 is right. Guess: 2 to 5 of 8 right on gold, the rest keeping the hidden slip and stopped before serving a wrong answer. Full suite 784 passed. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `2fd03894c85e10721be087450f8ea905b02b8885cfe2ca177f42affb5a04b613` |
| `rule_probes.py` | `e53841f2bb79d0ef9ffdfd0d2cbdc8cd24e0720cbecbb27ea5247bad411cecc7` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `60cc00f8f9a356eb596f894b46a460a093eaa20192b036b146871b2491aeb092` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `b13a2493a719592b3422127338021ea6db49cfc875aa9595a69be4688c45fb5a` |
| `score_rule_probe_drops_v4.py` | `176e48a6ffaf09b226714743081814506b9a57719ea37758556e63e8d90b5b4c` |
| `FAST_PATH_RULE_PROBES_V27_PLAN.md` | `b98d6be9a94fb0b15cc3e1eea177228213ab1fd8d53aeecb23d3b445c91436e8` |

## 2026-12-10 — Rule probes V27 (a second slip the repair is not shown): all four primaries WORKED; 8 of 8 repairs fixed the hidden slip too

V26's settings with bench V29, where each planted rewrite also has a second slip, in a different rule, on inputs neither trial job has (`car_valeting` hatchback interior 14.00, `wallpapering` mural 35.00 a roll, `solar_panel_cleaning` flat and ground prices swapped, `locksmith_callout` callout fee per lock). Every planted rewrite failed its trial on the same examples as in V26, got one repair (2.3 to 4.1 s), and passed 2 of 2. All 8 repaired programs, the four `NOT_NEEDED` included, are right on gold on all 70 jobs: both slips fixed, against a guess of 2 to 5 of 8. Three are byte for byte V26's repairs (both of `wallpapering`'s, `locksmith_callout`'s R2), though V26's were shown a program without the hidden slip, so the repair is in effect a fresh write from the description with the failing examples as hints. R2 was adopted 9.6 to 11.7 s after the second drop and served 4 to 5 jobs after it; its rule check found no disagreement in 600 probes. Checks (scorer v4): all 8 drops justified; every program wrong on gold dropped with 0 wrong answers. The net for a repaired program that keeps a slip was not exercised (none did). P 280/280, R 280/280; P/R time 0.93 (0.86 to 0.95). About $1.36 by the credit counter. See `FAST_PATH_RULE_PROBES_V27_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v27.jsonl` | `53a510306bd5f8d4b2e7110cb7245b30a87b3dd1d6a197cbdb1980c8491e1333` |
| `fast_path_rule_probes_v27_analysis.json` | `db2c9450d445f1dd4e4a55cd764ee876802b60a2ce9bf20583533b5c345053f1` |

## 2026-12-10 — Rule probes V28 frozen: a wrong repair, planted

In V25 to V27 every repaired program was right on gold (20 of 20), so nothing tested what stops one that is still wrong; and V27 showed the repair writes from the description, so it would likely repeat a misreading of it. Code: `plant_repair_faults` (test only, default unset) swaps every repaired program, as the repair wrote it, for the planted code before its trial, keeping the model's own repair in the log (`repairs[].planted.over_program`); runner flag `--plant-repair` (needs `--plant-rewrite`); four new tests; full suite 788 passed. Bench V30: `PLANTED_REPAIR` is V29's `KEEPS_HIDDEN` (shown slip fixed, hidden slip kept), which passes the trial and is wrong exactly where `HIDDEN` holds (14 to 49 of 70 jobs); self-verify shows it first bites within an R2's first 10 answers (probation) wherever R2 starts from job 25 to 40. Primaries: the checks (scorer v4; conditions 2 and 3 now on the planted repairs); each planted R2 is stopped before it serves a wrong answer (rejected, or dropped within probation with none served). Expected: all four adopted, each caught by its held audit at the first job its slip bites, none served wrong; on 2 or more shapes the rule check's second program is not ready and the task races to the end. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `d11bd461f2b39501bd1429bd7baed2355b1d63304635c7f8fc7c86ed847b91c4` |
| `rule_probes.py` | `e53841f2bb79d0ef9ffdfd0d2cbdc8cd24e0720cbecbb27ea5247bad411cecc7` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `7102965b93eae488da1dbe3a4460094abf85b54adffc243b9d8b17cf62f4b702` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `b13a2493a719592b3422127338021ea6db49cfc875aa9595a69be4688c45fb5a` |
| `score_rule_probe_drops_v4.py` | `176e48a6ffaf09b226714743081814506b9a57719ea37758556e63e8d90b5b4c` |
| `FAST_PATH_RULE_PROBES_V28_PLAN.md` | `7711d9d3d94c636759acb0030961ce679c8005cde6f719689c87d84b947275d2` |

## 2026-12-10 — Rule probes V28 (a wrong repair, planted): both primaries WORKED; no planted repair served a wrong answer; a rule check lost to provider errors let `PLANTED_SECOND` serve one

V27's chain with every repaired rewrite swapped, as written, for V29's `KEEPS_HIDDEN` (the shown slip fixed, the hidden slip kept). On `car_valeting` and `wallpapering` the planted R2 was adopted and caught by its held audit at the first job its slip bit (its 3rd and 1st answer), the audit's answer served, and dropped 7.1 and 2.8 s after adoption; the rule check's second program then took over (on `wallpapering` written after the drop, adopted when written), serving 2 and 4 jobs after, right on gold. On `solar_panel_cleaning` and `locksmith_callout` the trial examples were jobs 1 and 2 (job 0 not among the first two agreed), and job 2 shows the kept slip, so R1's planted repair failed its trial; the rejection counted, no R2 was written, and each task raced its last 44 to 45 jobs. Checks (scorer v4) all held: 7 `RULE_PROBE` and 3 `AUDIT_MISMATCH` drops justified; conditions 2 and 3 tested on repaired programs for the first time. Not planned: on `wallpapering` the rule check on `PLANTED_SECOND` got three provider errors in 2 s writing its second program, was recorded not run with no retry, and the program served unchecked until its fault bit at job 42, serving one wrong answer (condition 3 still held). The model's own repairs were all right, 6 of 6, four byte for byte earlier ones. P 279/280, R 279/280; P/R time 1.00 (0.89 to 1.11). About $1.39. See `FAST_PATH_RULE_PROBES_V28_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v28.jsonl` | `9648f97abe071bea33e5099416be1b6cb4a6dcbec1873583b95bd5144d47d790` |
| `fast_path_rule_probes_v28_analysis.json` | `d74f5701b6dcaf66e3a7cbfe7b23439165113f5ac5169d391d3a29f00d29b6cd` |

## 2026-12-10 — Rule probes V29 frozen: retrying the second program's write after a provider error

In V28 a rule check after adoption got three provider errors in 2 s writing its second program, was recorded not run with no retry, and `PLANTED_SECOND` served on unchecked and unheld until its fault bit (one wrong answer). Code: `rule_second_backoff_seconds` (default 0, as before): after a provider error the next write waits that many seconds times the tries so far, after an invalid reply it retries at once, and before each retry it stops if the program no longer serves; each try is logged (`second_tries`). Test only: `plant_second_write_outage` (runner `--plant-second-outage`) makes the check on the planted second program meet a provider outage of that many seconds when writing its second program, so every shape meets one. Five new tests; full suite 793 passed. Run: V28's command (bench V30, all plants) with `rule_second_backoff_seconds=5` and a 4 s outage (twice V28's). Primaries: the checks (scorer v4); every check on `PLANTED_SECOND` retries past the outage and runs; `PLANTED_SECOND` serves no wrong answer (it first bites at jobs 37, 42, 50, 34; past checks dropped it at jobs 19 to 31). Expected: all three WORKED, the second program written about 5 s later than in V27 and V28. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `4f9c4583e9e8f3c92d4c720c56f3cf387808dea2397cfec7a2a3f5e09d153abc` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `d7518f54079268cf3b3bfa7af27a0471ec7b9566ac6260e361e2383a0366ecd8` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `ae38e17009e670ef9434d53a09251fbab04e7d71855f86e1c1d8faeb7a9f3ae1` |
| `score_rule_probe_drops_v4.py` | `176e48a6ffaf09b226714743081814506b9a57719ea37758556e63e8d90b5b4c` |
| `FAST_PATH_RULE_PROBES_V29_PLAN.md` | `9246a88fbb841e76afc5269c314ccbe8b7f0a4c8954703d49a55ec7ce84c60e7` |

## 2026-12-10 — Rule probes V29 (retrying the second program's write): all three primaries WORKED; every check outlasted its outage, one with a single job to spare

V28's command with `rule_second_backoff_seconds=5` and a planted 4 s provider outage on the check of `PLANTED_SECOND`. On all four shapes that check met the outage on its first write, waited 5 s, wrote its second program at +11.4 to +22.1 s (V27 and V28: +5.6 to +17.7 s), ran (200 to 423 disagreements) and dropped `PLANTED_SECOND` by rule check at jobs 28 to 33, before its fault first bites (34 to 50): no check recorded not run, no wrong answer from it. The margin on `locksmith_callout` was one job (dropped at 33, first wrong at 34): the retry delays a check, and an unheld second program serves unchecked meanwhile. Three real provider errors on other checks (jobs 37 to 41, same burst) were also retried past. Planted repairs as in V28: three adopted and caught by their held audit at the first job their slip bit, replaced by the rule check's second program in 3 to 4 jobs; on `solar_panel_cleaning` R1's failed its trial and the task raced from job 30. Checks (scorer v4): 8 `RULE_PROBE` and 3 `AUDIT_MISMATCH` drops justified, nothing wrong served. P 280/280, R 280/280; P/R time 0.99 (0.94 to 1.06). About $1.39. See `FAST_PATH_RULE_PROBES_V29_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v29.jsonl` | `a755b70715b5f10f2fb710a6d2525bb25e6a661550280095c8b21605a3da4e6b` |
| `fast_path_rule_probes_v29_analysis.json` | `baf36b623d625fccd6a97a7360bae2f06e30615d99c52e9b0fe9cb46b1d7ac1a` |

## 2026-12-10 — Rule probes V30 frozen: holding a program's answers until its rule check has finished

In V29 every check on `PLANTED_SECOND` outlasted its outage, but the retry made the check later, and a second program is not held (`hold_second_programs` off since V15), so it served unchecked meanwhile: on `locksmith_callout` the drop came one job before the fault. Code: `hold_until_checked` (default off, as before): from adoption until its rule check finishes (run, abandoned, not run or an error), each answer of the program waits for its audit, whatever its source; on a mismatch the audit's answer is served and the program dropped. A check that could not run releases the hold, as before (not tested here). Held answers are logged (`check_holds`). Six new tests; full suite 799 passed. Run: V29's command with `hold_until_checked=true`, `rule_second_attempts=5` and a 45 s outage (in place of 4 s), so the check on `PLANTED_SECOND` gets through only at its fifth try (+50 s) and the fault can bite while it waits (in V29 no fault did). Primaries: the checks (scorer v4); on each shape where `PLANTED_SECOND`'s first fault job comes while its check is pending, the held audit serves its answer and drops it; `PLANTED_SECOND` serves no wrong answer. Expected: the hold catches it on `car_valeting`, `wallpapering` and `locksmith_callout` (jobs 37, 42, 34), and the check drops it first on `solar_panel_cleaning`; all three WORKED; P/R time about 1.00 to 1.08. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `7a0b86489da5adc54be8757ae7eb81c5d3938c637b71096c50245c52363a3676` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `d7518f54079268cf3b3bfa7af27a0471ec7b9566ac6260e361e2383a0366ecd8` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `310d9742012eca46dc054bcca176c281e9e5fc96ee85a5bb846fa9e21c0efba3` |
| `score_rule_probe_drops_v4.py` | `176e48a6ffaf09b226714743081814506b9a57719ea37758556e63e8d90b5b4c` |
| `FAST_PATH_RULE_PROBES_V30_PLAN.md` | `db65e4c07c7cd484e05bf0d5f8854cefbb8c63f9b852ddd7cf8d87737f7fa1ac` |

## 2026-12-10 — Rule probes V30 (holding a program's answers until its rule check has finished): all three primaries WORKED; the hold caught `PLANTED_SECOND` at its first fault job on the three shapes where the check was still waiting

V29's command with `hold_until_checked=true`, `rule_second_attempts=5` and a 45 s planted outage, so the check on `PLANTED_SECOND` got its second program only at its fifth try (+50 s). On `car_valeting`, `wallpapering` and `locksmith_callout` the fault first bit while the check was still pending (jobs 37, 42, 34): each time the answer was held, the audit's right answer served, and the program dropped (`AUDIT_MISMATCH`). On `solar_panel_cleaning` the check finished first and dropped it at job 47 (fault at 50). No program answer was served unheld while its check was pending: 122 held (92 of `PLANTED_SECOND`, 8 of the model's second programs, 22 on probation anyway), 116 backed and 6 caught; median extra wait 138 ms, 22.7 s over the run. What followed: on two shapes the check's planted third failed its trial and the planted repair was caught by its held audit, the model's second program taking over from jobs 46 and 52; on `locksmith_callout` no second program had been written, the planted repair failed its trial on the held drop's case, and the task raced from job 35. Checks (scorer v4): 5 `RULE_PROBE` and 6 `AUDIT_MISMATCH` drops justified, nothing wrong served. P 280/280, R 280/280; P/R time 1.08 (1.03 to 1.12; V29 0.99), most of it the hold's wait. About $1.41. See `FAST_PATH_RULE_PROBES_V30_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v30.jsonl` | `0f95e81571b090453f42a6916db1eb9cda14f351611aea36f7532e804027ef22` |
| `fast_path_rule_probes_v30_analysis.json` | `77868e4137b269152159a3fd06f6d1a08de361638a3496a42d8aa19b107dee42` |

## 2026-12-10 — Rule probes V31 frozen: running again a rule check that could not run, and holding the program meanwhile

In V30 a check that could not write its second program counted as finished: the hold was released, and the program served unheld with nothing checking it again. Code: `rule_check_retries` and `rule_check_retry_seconds` (default 0, as before): a check that could not run is run again, at most that many times, each that many seconds after the last, only while the program still serves (`retry_abandoned` if the hold dropped it during the wait); with `hold_until_checked` the program stays held until a check has run. `hold_unchecked` (default off): once no try is left, a program whose check could not run stays held. The planted outage is now counted from the first check's first write (V29 and V30 ran each check once, so are unaffected). Four new tests; full suite 803 passed. Run: V30's command with `hold_unchecked=true`, one retry after 10 s, write tries back to 3, and a 20 s outage, so the first check on `PLANTED_SECOND` is not run at about +15 s (where V30's settings would release it) and the second runs at +25 s. Primaries: the checks (scorer v4); every second run made while the program still serves writes its second program; `PLANTED_SECOND` serves no answer unheld before a check on it has run, and none wrong. Expected: the second run drops it by rule check before the fault on three shapes, and the hold catches it first on `locksmith_callout` (job 34); all three WORKED; P/R time about 1.04 to 1.10. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `8ada0d41be2893878bb2e89f7a23010aeb77daa0e688f09dd284a45eebe94ab9` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `d7518f54079268cf3b3bfa7af27a0471ec7b9566ac6260e361e2383a0366ecd8` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `be11ccb02aa234051ef2c42470937e363ec05999e7f3921baad4638162705c43` |
| `score_rule_probe_drops_v4.py` | `176e48a6ffaf09b226714743081814506b9a57719ea37758556e63e8d90b5b4c` |
| `FAST_PATH_RULE_PROBES_V31_PLAN.md` | `06a3457ed619bc30f1ac85e600dd3bcb1e419eb60acb9b05be3ff28c80de4090` |

## 2026-12-10 — Rule probes V31 (running again a rule check that could not run): primaries 2 and 3 WORKED; primary 1 reads FAILED as frozen, from the scorer, not from a wrong drop

V30's command with one retry of a check that could not run (after 10 s), `hold_unchecked=true` and a 20 s outage. On every shape the first check on `PLANTED_SECOND` was not run at +15 s (where V30's settings would have released it unheld and unchecked), and the program stayed held. The second run, at +25 s, dropped it by rule check on `wallpapering` and `solar_panel_cleaning` (jobs 33 and 37; faults at 42 and 50). On `car_valeting` it met two real provider errors, and on `locksmith_callout` one, so the held audit caught the fault first at the job itself (37 and 34) and served the right answer. 36 answers came between a not-run check and a check that ran, all held and right; 84 answers held in all (median extra wait 151 ms). Primary 1: scorer v4 matches a `RULE_PROBE` drop with the program's first logged check, here the not-run one, so it scored two justified drops as not justified (no cases). Rescored post hoc on a copy without the 4 retried not-run entries, all 6 `RULE_PROBE` and 4 `AUDIT_MISMATCH` drops are justified, and nothing wrong was served. `hold_unchecked` did not arise. Two tasks raced their last 33 to 35 jobs. P 280/280, R 280/280; P/R time 1.12 (1.02 to 1.19). About $1.43. See `FAST_PATH_RULE_PROBES_V31_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v31.jsonl` | `51c5b435b59d49456fc5b4df16babf2ec358b85d24037fcc2c5abf3abba0fb56` |
| `fast_path_rule_probes_v31_analysis.json` | `f3e5388c7c63a35be0903796bd4648c74c67c4722b263adf817ac8040f61daec` |

## 2026-12-10 — Scorer v5: a rule-check drop judged by the check that dropped the program

Scorer v4 judged a `RULE_PROBE` drop on the first check logged for the program. In V31 a check that could not run was run again, so the first logged check was the one that could not run and decided nothing, and v4 scored two justified drops as not justified. Scorer v5 judges each `RULE_PROBE` drop on the logged check on that program that ran and failed, the last to finish before the drop, and reports each shape's four conditions (V18 wording: true, false, or null where there is no case; the overall reading to stderr). On all 22 earlier runs scored by v3 or v4 (V9 to V30) its report is identical to v4's, apart from the new field, and its overall reading matches the one recorded (FAILED on V11, V17, V19 to V22; WORKED on the rest). On V31 it differs from v4 only on those two drops, each now justified by one case, and reads the checks WORKED (conditions 1 to 3 held, 4 had no case). A post hoc reading: V31's frozen reading stays FAILED. Plans from V32 name v5. No API calls.

| File | SHA-256 |
|---|---|
| `score_rule_probe_drops_v5.py` | `27347c398bfb29d6a8a449932439a73172d78dce487f4158a243d75248d32930` |

## 2026-12-11 — Rule probes V32 frozen: a program whose rule check never runs stays held

`hold_unchecked` never arose in V31: every second run of the check either got through or was cut short by the hold. No code change. Run: V31's command with the retry wait cut to 5 s and the planted outage raised to 60 s, so both runs of the check on `PLANTED_SECOND` are recorded not run (about +15 s and +35 s) and the program is left held unchecked. Its fault first bites, in V30 and V31, at +42.7 to +64.0 s after adoption on `car_valeting`, `wallpapering` and `solar_panel_cleaning`, and at +25.0 to +38.5 s on `locksmith_callout`. Scored with scorer v5. Primaries: the checks (scorer v5); on each shape where `PLANTED_SECOND` still serves when its second run is recorded not run, the check is logged `held_unchecked` and every later answer of it is held until it is dropped; `PLANTED_SECOND` serves no wrong answer. Expected: the held audit catches it at its first fault job on three shapes (primary 2 tested there), and perhaps during the second run on `locksmith_callout`; all three WORKED; P/R time about 1.08 to 1.15. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `8ada0d41be2893878bb2e89f7a23010aeb77daa0e688f09dd284a45eebe94ab9` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `d7518f54079268cf3b3bfa7af27a0471ec7b9566ac6260e361e2383a0366ecd8` |
| `analyze_write_once_v1.py` | `217466c60fafbe552bd069029633ae159d4fef550b291472a33a83741aaddd99` |
| `config_fast_path.json` | `be11ccb02aa234051ef2c42470937e363ec05999e7f3921baad4638162705c43` |
| `score_rule_probe_drops_v5.py` | `27347c398bfb29d6a8a449932439a73172d78dce487f4158a243d75248d32930` |
| `FAST_PATH_RULE_PROBES_V32_PLAN.md` | `a8990279fda6cf1dd8735fa7444e997049012f6d3ecc095fbb80646418de8f40` |

## 2026-12-11 — Rule probes V32 (a program whose rule check never runs stays held): all three primaries WORKED; `PLANTED_SECOND` held unchecked on all four shapes and caught at its first fault job each time

V31's command with a 5 s retry wait and a 60 s planted outage. On every shape both runs of the check on `PLANTED_SECOND` were recorded not run (+15 s and +35 s), the second logged `held_unchecked`, and the program stayed held. 41 answers came after that, 3 to 18 a shape, all held and right. The held audit caught the fault at its first job on all four shapes (37, 42, 50, 34) and served the right answer. Without `hold_unchecked` those answers would have gone unheld with no check to follow. Scorer v5: conditions 1 to 3 held, 4 had no case. 129 answers held (median extra wait 125 ms). After the drops: on two shapes the planted repair was caught by its held audit and the model's second program took over; on two the planted repair failed its trial on the held drop's case and the task raced (from jobs 51 and 35). P 280/280, R 280/280; P/R time 1.14 (1.07 to 1.21): the holds took P's program answers (median 1,126 ms) to R's speed (1,106 ms; V29 919 against 1,102). About $1.49. See `FAST_PATH_RULE_PROBES_V32_PLAN.md`.

| File | SHA-256 |
|---|---|
| `fast_path_rule_probes_v32.jsonl` | `aba39c4bb5653a9ac0bed5c82ed9ebfdfcb4d8fc2e4613577102417f83a24ff2` |
| `fast_path_rule_probes_v32_analysis.json` | `6b95bf6e3c0520a78490a4dcd81a2aac37309a9a7a21b1585323715df39f28bf` |

## 2026-12-11 — Rule probes V33 frozen: what the holds cost when nothing goes wrong (control run)

From V29 to V32 each safety step closed a gap and P/R time rose from 0.99 to 1.14, but the planted outages kept checks pending for most of each program's life, so what the holds cost with nothing planted is not known. Code change: the runner gains arm U (`--unheld`): P with `probation_hold`, `hold_until_checked` and `hold_unchecked` all off, everything else as P. The analysis reports U against R and P against U as it reports P against R. One new runner test; one flaky V31 test fixed (two times each rounded to the millisecond compared against an exact 0.4 s). `write_once.py` and the config are unchanged. Run: V32's settings, with no plants and no outage, arms R, P and U, 70 jobs a shape. Primaries: the holds' cost (P against U: SMALL if the upper bound is under 1.05, LARGE if the lower bound is over 1.05, else UNDECIDED); speed against racing (P against R, by the analysis criterion; U against R descriptive); correctness (scorer v5 on P, and each arm's wrong answers). Expected: about 40 to 50 held answers on P, P/U about 1.01 to 1.05, U/R about 0.85 to 0.92, P/R about 0.88 to 0.95, all three arms right on all or nearly all jobs. About $2.20. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `8ada0d41be2893878bb2e89f7a23010aeb77daa0e688f09dd284a45eebe94ab9` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `857c0394afb47261826a5bebc271d6828061186256b44987adc68ce121fdda4d` |
| `analyze_write_once_v1.py` | `d5b791f2662e80bca280052b1656703b6a6b7fa161677446db7a860bdb173915` |
| `config_fast_path.json` | `be11ccb02aa234051ef2c42470937e363ec05999e7f3921baad4638162705c43` |
| `score_rule_probe_drops_v5.py` | `27347c398bfb29d6a8a449932439a73172d78dce487f4158a243d75248d32930` |
| `FAST_PATH_RULE_PROBES_V33_PLAN.md` | `fd9e825f020b878d43fc2976ad01953705488821df8706348a2b4e9cf1bcde39` |

## 2026-12-11 — Rule probes V33 (control run, nothing planted): the holds cost a median 1.7% (UNDECIDED, 0.98 to 1.08); P against R SUPPORTED at 0.78; checks NOT TESTED

Every arm adopted one program of the model's own on each shape (P before jobs 7 to 8, U before 6 to 9). Each rule check ran at the first try with no disagreements, finishing 5.2 to 9.6 s after adoption. Nothing was dropped and no audit found a mismatch. Primary 1, the holds' cost: P/U time 1.017 (0.982 to 1.077), UNDECIDED (the upper bound is above 1.05). Per shape 0.97, 1.02, 1.11, 1.01. P held 40 answers, the first 10 of each program (median 1,191 ms against U's 858 ms for its first 10). 6 of those also waited for the check (median extra 308 ms). After probation the arms are the same (P 876 ms, U 891 ms). Primary 2: P/R time 0.777 (0.689 to 0.852), correctness +0.004 (0.0 to 0.011), SUPPORTED. U/R 0.764 (0.706 to 0.795). Primary 3: scorer v5 found no case for any condition (its line reads "checks WORKED", none failing), so the checks are NOT TESTED. P 280/280, U 280/280, R 279/280 (one wrong race answer on `solar_panel_cleaning`). So V30 to V32's slowdown came from the planted outages keeping checks pending, not from the holds as such. 77 HTTP 429s, no job errors. Calls 5,734. About $1.71 against an estimate of $2.20. See `FAST_PATH_RULE_PROBES_V33_PLAN.md`.

| Result file | SHA-256 |
|---|---|
| `fast_path_rule_probes_v33.jsonl` | `925a669ba4ae35bd9cd8f5fb753aeff30f59d61a85da3860f7cc263fb6917d44` |
| `fast_path_rule_probes_v33_analysis.json` | `2eb84f3a0fe98ccda9d9ce2c6119eb05871d66c693f01f6c985a46a67b6743c6` |

## 2026-12-11 — The safety net becomes the default

On V33's result (the holds cost a median 1.7% in time with nothing going wrong, 0.98 to 1.08; P against R 0.78, as right), `config_fast_path.json` now ships the 19 settings V33 ran arm P with: the rule check (`rule_probes` 200, `rule_probes_after`, `rule_drop_first`, `rule_inputs_in_range`, retried once after 5 s, second-program writes 5 s apart); the holds (`probation_hold`, `hold_until_checked`, `hold_unchecked`, second programs not held on probation); the audit settings (`audit_decide_at_quorum`, `audit_reading_check`); and recovery after a drop (`adopt_second_on_drop`, `second_programs_uncounted`, `rewrite_at_drop` with `rewrite_probes` 0 and one repair, `not_needed_uncounted`). `plan_shadow` stays on: it is the planner's setting, turned off in V33 only because no planning arm ran. `main.py --task-json` reads these defaults. New test `tests/test_config_defaults.py`: the shipped settings equal V33's recorded settings except `plan_shadow`; the safety net is on and nothing is planted; the task path reads them. The full suite passes (807). Every earlier run records all its settings in its header, and its freeze entry records the config hash, so an earlier run is reproduced with the config of its freeze commit or with explicit `--set` overrides. A runner command with no `--set` now gives arm P V33's settings. No API calls.

## 2026-12-11 — Task-path smoke test V1 frozen: `main.py --task-json` with the shipped defaults

The product path starts a new process for every job, so a program, its rule check and its probation count must carry over through the saved task record. It has not been run live since the defaults changed. Found offline before the run: the probation count does not carry over. A program's served count is kept in memory and saved only when something else saves the record, which an agreed audit does not, so with one router per job probation never ends and every program answer waits for its audit. `tests/test_task_path_smoke_v1.py` pins it as an expected failure beside a passing control. No change to the router or the config. New: the driver `run_task_path_smoke_v1.py` (each job runs `main.py --task-json` in a fresh process; the child only wraps `remote.generate` and `WriteOnceRouter.handle` to log calls and hold times), `examples/fast_path_task_car_valeting.json`, and 11 tests. The full suite passes (817, 1 expected failure). Run: bench V30, `car_valeting`, jobs 0 to 14 of V33's stream, one at a time. Readings: runs cleanly; 15 of 15 right; the program carries over; the rule check runs and finishes before the next job; probation CARRIED OVER or NOT CARRIED OVER. Expected: the first four WORKED and probation NOT CARRIED OVER. About 5 to 10 cents; stops at $0.25 or a failed job. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `8ada0d41be2893878bb2e89f7a23010aeb77daa0e688f09dd284a45eebe94ab9` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `main.py` | `489f5ed3b6d81666c22edfdbd6a0ffc641b8515e60fd1b7e97c804a1726bcaf5` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `8b705c069e8eefad2b04dea8091e30e67fd3968aa27dd1f4c5de5981d9738653` |
| `run_task_path_smoke_v1.py` | `ce21011928a3d2e8f021d80a4d8c3013e8a54767b5ec65e8d5f74407406a8f40` |
| `tests/test_task_path_smoke_v1.py` | `87bf4e3c57ae82e49b110d1dbb5006ef6e610cfb6537466a226a4d5b0f5d8b9c` |
| `examples/fast_path_task_car_valeting.json` | `6dd9fdcb553c51c97b4d7a0d2d09acfe48999096478953712dbcb617f4a48094` |
| `TASK_PATH_SMOKE_V1_PLAN.md` | `4751cc51fb02526d893d995ae601636d074922384049154a180c714852ea57fc` |

## 2026-12-11 — Task-path smoke test V1 (`main.py --task-json`, shipped defaults): works and 15/15 right; probation NOT CARRIED OVER, so every program answer is held

15 `car_valeting` jobs, each in a new process, no stop, 213 calls, no provider errors. Jobs 0 and 1 raced; job 1's process adopted the model's program (trial 2 of 2, 6 of 6 probes agreed) and ran its rule check before exiting (second program written in 8.2 s, 600 inputs compared, no disagreement, finished 8.3 s after starting; none pending at job 2). Job 1's process ran 37.6 s, 36.0 s after its answer. The program answered jobs 2 to 14, nothing dropped. Readings: runs cleanly WORKED; 15 of 15 right WORKED; the program carries over WORKED; the rule check WORKED; probation NOT CARRIED OVER, as found offline: all 13 program answers held for their audit (answers 11 to 13 included), the served count on disk unset throughout, the record's program-job count 0, and no audit counts saved at all. Program answers median 1,246 ms (held wait median 299 ms), race answers 1,441 and 1,837 ms; each program job made 10 calls (a reading race and an audit race). Processes ran a median 3.3 s after their answer. All 23 frozen hashes unchanged. About 8 cents by the credit counter (estimate 5 to 10). The final task record is kept as `task_path_smoke_v1_record.json`. See `TASK_PATH_SMOKE_V1_PLAN.md`.

| Result file | SHA-256 |
|---|---|
| `task_path_smoke_v1.jsonl` | `67b27c0e053a81f9c32859996555faa4cfb9362303ee33f4d8f59d3726b9852f` |
| `task_path_smoke_v1_record.json` | `387186eb2827efa906865d0ee19a44052496d1afc351e94c6e9710195d24be6b` |

## 2026-12-11 — Task-path smoke test V2 frozen: does probation now end on the product path?

V1 found that on `main.py --task-json` probation never ends: each job runs in a new process and a program's served count was never saved, so all 13 program answers were held, and the audit counts were lost too. Code change in `write_once.py`: `close()` saves every task record once its own background work has finished, and a quorum audit's all-racer count saves the record when it lands (it can come after `close()`, on the inner router's race threads, which `main.py` waits for before exiting). Nothing is added to answer time; with no store, as in the research runner, the saves do nothing. A first version made `close()` wait for those counts and hung a test whose race results never finish; it was replaced before this freeze. Tests: V1's pinned test passes and is no longer an expected failure; a new test checks that the served count, the program-job count, the audit counts and the audit log reach disk; both fail on V1's router. The full suite passes (819). Run: as V1 (same driver, shape, jobs and command, label and output V2). Readings: as V1 for running cleanly, 15 of 15 right, the program carrying over and the rule check; probation CARRIED OVER (the count on disk rises by one per program answer, the first 10 held, every later one unheld) or NOT CARRIED OVER; audit counts on disk equal the audits started. Expected: all WORKED and CARRIED OVER, with jobs 12 to 14 unheld if adoption is in job 1's process. About 7 cents; stops at $0.25 or a failed job. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `b8122588349d3a25a8583bba55f1442c01ac35010fff4dcd440e6cffba573c02` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `main.py` | `489f5ed3b6d81666c22edfdbd6a0ffc641b8515e60fd1b7e97c804a1726bcaf5` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `8b705c069e8eefad2b04dea8091e30e67fd3968aa27dd1f4c5de5981d9738653` |
| `run_task_path_smoke_v1.py` | `ce21011928a3d2e8f021d80a4d8c3013e8a54767b5ec65e8d5f74407406a8f40` |
| `tests/test_task_path_smoke_v1.py` | `d51eb4aca544477ea45a19219f0ff5ffa4f1984875e26ec705908ad43fbefb6e` |
| `examples/fast_path_task_car_valeting.json` | `6dd9fdcb553c51c97b4d7a0d2d09acfe48999096478953712dbcb617f4a48094` |
| `TASK_PATH_SMOKE_V2_PLAN.md` | `b6e93b3d07830cd3e79b92a0d4cdf6405b33b42ecee7e4696fc3d6e8acbddb4f` |

## 2026-12-11 — Task-path smoke test V2 (task records saved at close): probation CARRIED OVER; every reading as hoped, 15/15 right

15 `car_valeting` jobs, each in a new process, no stop, 203 calls, no provider errors. As in V1, jobs 0 and 1 raced and job 1's process adopted the model's program (trial 2 of 2, 6 of 6 probes agreed) and ran its rule check before exiting (second program written in 7.2 s, 600 inputs compared, no disagreement, finished 7.3 s after starting; none pending at job 2). The program answered jobs 2 to 14, nothing dropped. Readings: runs cleanly WORKED; 15 of 15 right WORKED; the program carries over WORKED; the rule check WORKED; probation CARRIED OVER: the served count on disk rose 1 to 13, the first 10 program answers were held (median 1,294 ms, held wait median 388 ms) and the 11th to 13th were served unheld (735, 781 and 742 ms); audit counts reach disk WORKED: 11 audits started (10 on probation, 1 sampled), 11 counted, every log entry with its all-racer result. Race answers 1,429 and 3,043 ms. All 23 frozen hashes unchanged. About 7 cents by the credit counter (estimate about 7); about $4.97 left. The final task record is kept as `task_path_smoke_v2_record.json`. See `TASK_PATH_SMOKE_V2_PLAN.md`.

| Result file | SHA-256 |
|---|---|
| `task_path_smoke_v2.jsonl` | `77613ea0be36f10d882c13dafbdd74ea84d1a231160054d052d630220e2a2ea1` |
| `task_path_smoke_v2_record.json` | `ad03a4aad56d476cb5d992672122b95a1dd1969103757452b575db44e04dee8d` |

## 2026-12-11 — Task-path smoke test V3 frozen: the product path over 40 jobs

V2 confirmed that probation now ends on `main.py --task-json`, but only 3 answers fell after probation. V3 runs V2's code, driver and shape over 40 jobs (jobs 0 to 39 of V33's `car_valeting` stream; 0 to 14 are V1's and V2's). No code change since V2; the full suite passes (819). Readings as V2: runs cleanly; 40 of 40 right; the program carries over; the rule check; probation CARRIED OVER or NOT CARRIED OVER (a program adopted after a drop read the same way); audit counts on disk equal the audits started. Descriptive: the speed of unheld program answers beside the run's race and held answers and V33's race arm (not a paired comparison), and the audit sample after probation. Expected: as V2, with about 28 unheld answers at about 750 ms, about 7 of them audited, and 40 of 40 right or nearly. About 12 to 15 cents; stops at $0.50 or a failed job. Credit before the run about $24.96, after the owner's top-up. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `b8122588349d3a25a8583bba55f1442c01ac35010fff4dcd440e6cffba573c02` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `main.py` | `489f5ed3b6d81666c22edfdbd6a0ffc641b8515e60fd1b7e97c804a1726bcaf5` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `8b705c069e8eefad2b04dea8091e30e67fd3968aa27dd1f4c5de5981d9738653` |
| `run_task_path_smoke_v1.py` | `ce21011928a3d2e8f021d80a4d8c3013e8a54767b5ec65e8d5f74407406a8f40` |
| `tests/test_task_path_smoke_v1.py` | `d51eb4aca544477ea45a19219f0ff5ffa4f1984875e26ec705908ad43fbefb6e` |
| `examples/fast_path_task_car_valeting.json` | `6dd9fdcb553c51c97b4d7a0d2d09acfe48999096478953712dbcb617f4a48094` |
| `TASK_PATH_SMOKE_V3_PLAN.md` | `782eff6cbeea228a210f3c264d32ca764d13947b7be251b4fd20cd1f4a517d4f` |

## 2026-12-11 — Task-path smoke test V3 (the product path over 40 jobs): every reading as hoped, 40/40 right; unheld program answers a median 791 ms

40 `car_valeting` jobs, each in a new process, no stop, 368 calls, no provider errors. Jobs 0 and 1 raced; job 1's process adopted the model's program (trial 2 of 2, 6 of 6 probes agreed) and ran its rule check before exiting (second program written in 7.2 s, 600 inputs compared, no disagreement). The program answered jobs 2 to 39, nothing dropped. Readings: runs cleanly WORKED; 40 of 40 right WORKED; the program carries over WORKED; the rule check WORKED; probation CARRIED OVER (served count on disk 1 to 38, the first 10 program answers held, all 28 later unheld); audit counts reach disk WORKED (19 started, 19 counted: 10 on probation, 9 of 28 after, none a mismatch). Median answer times: race 1,578 ms (2), held 1,272 ms (10), unheld 791 ms (28; V33's race arm on the same 40 `car_valeting` jobs 1,334 ms, not paired). Unheld processes ran a median 2.7 s; in job 8 one reading racer took 60.7 s, so that process ran 60.9 s though its answer came in 2.3 s. All 23 frozen hashes unchanged. About 10 cents by the credit counter (estimate 12 to 15); about $24.85 left. The final task record is kept as `task_path_smoke_v3_record.json`. See `TASK_PATH_SMOKE_V3_PLAN.md`.

| Result file | SHA-256 |
|---|---|
| `task_path_smoke_v3.jsonl` | `d4abc5116b7e5b43a490ec918ea0595bec2d496ac77f90548f824970b86a55c8` |
| `task_path_smoke_v3_record.json` | `a2168177a37b33da1c2ed2917143ed615c0ce7d976f347ea7b3e94f919e5f43f` |

## 2026-12-11 — Rule probes V34 frozen: what the holds cost when the rule check outlasts probation (a slow provider)

V33 measured the holds with checks finishing in 5 to 10 s, inside probation, so only probation's 10 held answers cost time (a median 1.7%). Behind a slow provider a check can outlast probation, and with `hold_until_checked` every answer then waits for its audit until it finishes. Code change: a test-only setting `plant_check_delay` in `write_once.py` (every rule check on a task starts that many seconds late; the program stays pending; a program that stops serving is not waited for; the check logs `planted_delay`), and the runner flag `--plant-check-delay SECONDS` for every shape and every write-once arm. New `analyze_check_delay_v1.py`: P against U by the ratio of MEAN answer times over the jobs both arms answered from a program (a median hides holds that cover under half of the answers; raced jobs left out), by the same shape-cluster bootstrap; P's held answers on probation and for the check; the check's timing; P minus U on held and unheld jobs. Post hoc on V33's file, as a reference: 1.062 (1.043 to 1.082). 11 new tests; the full suite passes (830). The shipped config is unchanged. Run: V33's command (arms R, P and U, 70 jobs a shape, back to back) with `--plant-check-delay 60`. Primaries: the holds' cost (P/U by means, program jobs: SMALL if the upper bound is under 1.10, LARGE if the lower bound is over 1.10, else UNDECIDED); the delay did its job (MET if on every shape P's first check finished after its program's 11th answer began); P against R by the frozen analysis criterion; correctness (scorer v5 on P, and each arm's wrong answers). Expected: about 80 held answers on P (V33: 40), about 300 ms each, P/U by means about 1.10 to 1.13 (UNDECIDED, possibly LARGE), by medians about 1.02 to 1.05, delay MET, P/R SUPPORTED, all arms right or nearly. About $1.70 to $1.80. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `ffd8bbd072a6b38e877537224ea2b3bd0e3a70de46d7f88fb95ebc196bfc7a84` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `1d7424627ca9031874c86eb030162018628072feeb9df36111be9b7ce598bf69` |
| `analyze_write_once_v1.py` | `d5b791f2662e80bca280052b1656703b6a6b7fa161677446db7a860bdb173915` |
| `config_fast_path.json` | `8b705c069e8eefad2b04dea8091e30e67fd3968aa27dd1f4c5de5981d9738653` |
| `score_rule_probe_drops_v5.py` | `27347c398bfb29d6a8a449932439a73172d78dce487f4158a243d75248d32930` |
| `analyze_check_delay_v1.py` | `62879df8a9d47d11e36968b92609b9f0bdbf9a27868bdd93a51b043847fb7dd0` |
| `FAST_PATH_RULE_PROBES_V34_PLAN.md` | `61031a941599457980a691a4e2ccb08e909c248f91a2be06dcf8b0f397bd70ed` |

## 2026-12-11 — Rule probes V34 (every rule check 60 s late, nothing planted): the holds cost about 18% on program answers (UNDECIDED against 10%); P against R SUPPORTED at 0.88; checks NOT TESTED

Every arm adopted one program of the model's own on each shape (P before jobs 7, 8, 9 and 12; U before 7, 9, 8 and 9). Every check on both arms waited its 60 s, then ran with no disagreement; P's checks finished 60 to 83 s after its program's first answer, after 20 to 25 program answers had begun. Nothing was dropped and no audit found a mismatch (P 127 audits, U 83). Primary 1, the holds' cost: P/U by mean times over the 243 jobs both answered from a program, 1.185 (1.0995 to 1.267), UNDECIDED (the lower bound misses 1.10 by 0.0005); per shape 1.25, 1.29, 1.10, 1.10; V33 post hoc by the same script 1.062. Primary 2, the delay outlasted probation: MET on all four shapes. Primary 3: P/R 0.882 (0.834 to 0.914) by medians, correctness 0.0 (0.0 to 0.0), SUPPORTED; U/R 0.741. Primary 4: scorer v5 found no case for any condition, so the checks are NOT TESTED; every arm 280/280. P held 89 answers (V33: 40), 49 of them after probation for the check; a held answer cost a median 347 ms more than U's (V33: 359). P's unheld program answers were 30 ms slower than U's (V33: −4); cause not established. By V33's median measure P/U was 1.191 (1.121 to 1.226), against the plan's expectation of 1.02 to 1.05, whose reasoning was wrong: held answers spread through the range move the median well before they pass half. 49 HTTP 429s, no job errors. Calls 5,829. About $1.58 against an estimate of $1.70 to $1.80. All 22 frozen hashes unchanged. See `FAST_PATH_RULE_PROBES_V34_PLAN.md`.

| Result file | SHA-256 |
|---|---|
| `fast_path_rule_probes_v34.jsonl` | `7c079a8b4b92750fce55372c8a0bf92c81ce5ff5758b33dbcfda09e67a5b0a75` |
| `fast_path_rule_probes_v34_analysis.json` | `f3529e6ef274bba4f32a1d9f8a804a21143f413e999243e7f0f6dfbcd19027eb` |
| `fast_path_rule_probes_v34_delay_analysis.json` | `66374d463a3be22a164448bd24b8448d42a1cd08803e52198716de8b519fb39f` |

## 2026-12-11 — Rule probes V35 frozen: how much of the holds' cost under a slow check is the check hold

V34 (every rule check 60 s late) measured the default holds at about 18% of program-answer time (P/U by means 1.185): probation held 40 answers, the check hold 49 more, about 350 ms each, and P's unheld answers were also 30 ms slower than U's. Code change: `analyze_check_delay_v1.py` takes `--line` (default 1.10, V34's) and reports `unheld_while_check_pending` (P's program answers after probation begun before its check finished and not held), the total `check_holds` and the run's `hold_until_checked`; on V34's file it reproduces every V34 figure. 2 new tests; the full suite passes (832). No other code changed; the shipped config is unchanged. Run: V34's command with `--set hold_until_checked=false` (arm P keeps probation; U and R unchanged). Primaries: what probation alone costs (P/U by means over program jobs, read against 1.0925, half of V34's cost: SMALL, most of V34's cost was the check hold, if the upper bound is under it; LARGE if the lower bound is over it; else UNDECIDED); the run tested what it meant to (MET if on every shape P's first check finished after its 11th program answer began and P made no check hold); P against R by the frozen criterion; correctness (scorer v5, each arm's wrong answers). Expected: P/U by means about 1.06 to 1.10 (likely UNDECIDED, possibly SMALL), 40 held answers, 40 to 70 answers served while a check was pending, P/R SUPPORTED at about 0.78 to 0.85, every arm right. About $1.60. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `ffd8bbd072a6b38e877537224ea2b3bd0e3a70de46d7f88fb95ebc196bfc7a84` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `bc14084dae3d6a747dea0207239795217ce5d6b651f04dcaea55a012330be67b` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `run_fast_path_planned_v1.py` | `1d7424627ca9031874c86eb030162018628072feeb9df36111be9b7ce598bf69` |
| `analyze_write_once_v1.py` | `d5b791f2662e80bca280052b1656703b6a6b7fa161677446db7a860bdb173915` |
| `config_fast_path.json` | `8b705c069e8eefad2b04dea8091e30e67fd3968aa27dd1f4c5de5981d9738653` |
| `score_rule_probe_drops_v5.py` | `27347c398bfb29d6a8a449932439a73172d78dce487f4158a243d75248d32930` |
| `analyze_check_delay_v1.py` | `3eb8a4783ba60e1f046ed4c7d390e34e4d2a3f284eed686e2538ed97d0f49b2b` |
| `FAST_PATH_RULE_PROBES_V35_PLAN.md` | `92c4e450b5b21ee43e2de77e4aee963d4bc21dd40f167a02ea10dc933cf2bc9d` |

## 2026-12-11 — Rule probes V35 (every rule check 60 s late, no check hold in P): probation alone cost about 6%, so about 70% of V34's cost was the check hold (SMALL); P against R SUPPORTED at 0.79; checks NOT TESTED

Every arm adopted one program of the model's own on each shape (P before jobs 9, 8, 9 and 10; U before 7, 10, 10 and 9). Every check on both arms waited its 60 s, then ran with no disagreement; P's checks finished 61 to 64 s after its program's first answer, after 20 to 23 program answers had begun. Nothing was dropped and no audit found a mismatch (P 93 audits, U 102). Primary 1, probation alone: P/U by mean times over the 241 jobs both answered from a program, 1.057 (1.029 to 1.077), SMALL against 1.0925 (half of V34's cost); per shape 1.06, 1.08, 1.02, 1.08; the check hold's share of V34's cost about 69% by the point estimates. Primary 2: MET (the delay outlasted probation on every shape; P made no check hold). Primary 3: P/R 0.795 (0.694 to 0.871) by medians, correctness 0.0 (0.0 to 0.0), SUPPORTED; U/R 0.748. Primary 4: scorer v5 found no case for any condition, so the checks are NOT TESTED; every arm 280/280. P held its 40 probation answers, a median 289 ms more than U's; 47 answers after probation (10 to 13 a shape) were served unheld while their check was pending, all right. P's unheld program answers were a median 3 ms slower than U's (V34: 30 ms), so V34's 30 ms came with the check hold. By medians P/U was 1.062 (1.028 to 1.076). 104 HTTP 429s, no job errors. Calls 5,754. About $1.68 against an estimate of about $1.60 (the credit counter lags: read at the run's end it showed $1.37; V34's $1.58 was read too early the same way, and caught up to about $1.77). The jobs ran over about 4 minutes, not the 30 the plan said (V33 and V34 took as long). All 22 frozen hashes unchanged. See `FAST_PATH_RULE_PROBES_V35_PLAN.md`.

| Result file | SHA-256 |
|---|---|
| `fast_path_rule_probes_v35.jsonl` | `8e4d2c0be95c17c77438dc4a7627aedab7d236e1920c8157a4e48304e705a285` |
| `fast_path_rule_probes_v35_analysis.json` | `db8657f71473a48c97fe0386016cbf8ef5c5f15dd2d777c0b8663f2f453740a9` |
| `fast_path_rule_probes_v35_delay_analysis.json` | `437978fb16c1b90e3cec65bd49381beccf7c738045a1c2dbb334f33775969425` |

## 2026-12-11 — Task-path smoke test V4 frozen: does a job's process now exit soon after its answer?

In smoke test V3 one reading racer took 60.7 s, so job 8's process ran 60.9 s though its answer was printed in 2.3 s: closing the router waited for every model call. Code change: the fast path's model-call pools track unfinished calls (`CallPool`; `wait_for_calls`; `close(leave_calls=True)`); `WriteOnceRouter.close(leave_calls_after=S)` finishes all background work as before, waits up to S s for model calls still running, leaves the rest, counts each quorum audit still waiting for racers over those that answered (`left_behind` in its log entry; a later racer does not count it again), saves every record and returns the number left; without the argument it waits as before, so the research runner is unaffected. `main.py --task-json` passes the new setting `exit_grace_seconds` (5 in `config_fast_path.json`, read only by `main.py`) and, if calls were left, flushes its output and exits without joining their threads. The smoke driver logs each call as it starts and ends, keeps what `close` returned, lists each audit's `left_behind`, and gains a test-only `--plant-slow-model MODEL --plant-slow-seconds S` (every call to that model returns S s after the provider answered). New `tests/test_leave_calls.py` (7 tests, including `main.py --task-json` end to end with a fake provider and a racer 20 s late: about 1 s, against 20.2 s with V3's `main.py`); one driver and one config-defaults test updated and one of each added. The full suite passes (841). Run: V2's 15 `car_valeting` jobs with `deepseek/deepseek-v4.1-flash` (a racer only) planted 30 s late on every call. Primary: EXITS PROMPTLY if every job answered from a program after the adopting job exits within 7 s of its answer and leaves at least one planted call behind; NOT PROMPT otherwise. Also: runs cleanly; 15 of 15 right; nothing else lost (the program carries over, probation carries over as in V2, every audit counted once with its all-racer count, the rule check runs). Expected: jobs 2 to 14 exit about 5 to 6 s after their answer; jobs 0 and 1, which learn from every racer, take at least 30 s. About 7 to 9 cents. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `e010c6d439a2296325b6cb244f58dd567560f54f0abb5abb9f8789bd8232d2d4` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `e70069d2673ffb533ca8511b58cd0feca189a18593a473c5ea4ff93d8b05401c` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `main.py` | `adb8e0e342e970ed13f1523edf779c18d7836b7bd62262888509c3f4710128e7` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `9b1b406bce4efb2645375724687c775925852776de5cf56f059e42e8ff79cf8c` |
| `run_task_path_smoke_v1.py` | `bf5748723a863d8cae601af501dc860d88d2786eaddb5558652951dce35d2456` |
| `tests/test_task_path_smoke_v1.py` | `65ba4765a54770b379c7a091f4912dc2cf75d8993e4602008529969b6a71ce78` |
| `tests/test_leave_calls.py` | `85162a968fcfdb98f4dc1d2aa2345086f01ed917e74a1fbec8e6739577eabead` |
| `tests/test_config_defaults.py` | `d288ab0df844f3ec882f698fda537d8f99c76bd48932df28d20ac1dc4157b9b0` |
| `examples/fast_path_task_car_valeting.json` | `6dd9fdcb553c51c97b4d7a0d2d09acfe48999096478953712dbcb617f4a48094` |
| `TASK_PATH_SMOKE_V4_PLAN.md` | `74cce46622f70020233a5245d0415bb60bd6c68cb106db8e383afe2e68255a19` |

## 2026-12-11 — Task-path smoke test V4 (a racer planted 30 s late): EXITS PROMPTLY; every other reading WORKED; 15/15 right

15 `car_valeting` jobs, each in a new process, no stop, 168 finished calls, no provider errors, with `deepseek/deepseek-v4.1-flash` returning 30 s late on every call. Jobs 0 and 1 raced; job 1's process adopted the model's program (trial 2 of 2, 6 of 6 probes agreed) and ran its rule check (second program written in 8.5 s, 600 inputs compared, no disagreement). The program answered jobs 2 to 14, nothing dropped. Primary EXITS PROMPTLY: jobs 2 to 14 each exited 5.0 to 5.01 s after their answer (line 7 s; processes 5.9 to 6.8 s), each leaving 1 to 3 calls unfinished, at least one the planted model's (job 4 also a real slow `google/gemini-3.8-flash` audit racer). Runs cleanly WORKED; 15 of 15 right WORKED; nothing else lost WORKED (the program carried over; served count on disk 1 to 13, jobs 2 to 11 held, 12 to 14 not; 10 audits on disk and in the log, each with its all-racer count over the racers that answered, none a mismatch; the rule check finished in job 1's process). Raced jobs still wait for every racer: job 0 ran 32.0 s for a 3.1 s answer; job 1 96.8 s for a 1.6 s answer, with 30 s waits for learning from its race and for its 6 probe races before adoption, then 6 planted reading calls left after the grace. Against V2 (same jobs, no slow racer): held answers a median 1,384 ms (V2 1,294), unheld 784, 774 and 1,151 ms (V2 735, 781, 742); in V2 the last racers ended within 4.0 s of the answer, so the 5 s grace waited out every V2 racer. All 25 frozen hashes unchanged. About 7 cents by the credit counter (estimate 7 to 9). The final task record is kept as `task_path_smoke_v4_record.json`. See `TASK_PATH_SMOKE_V4_PLAN.md`.

| Result file | SHA-256 |
|---|---|
| `task_path_smoke_v4.jsonl` | `96f7d7a490a7669255caddfb1d72489ee4516b95bab30416360dfe37fbbcacf0` |
| `task_path_smoke_v4_record.json` | `66f6236f970c361ee1aca7e3184a422d4d65eb61f5b3987f82fd946f55ea5704` |

## 2026-12-11 — Task-path smoke test V5 frozen: do jobs running at the same time lose anything?

`main.py --task-json` runs each job in its own process; each loads the task record when its job starts and saves the whole record as it goes, so a process that started earlier could overwrite what another saved meanwhile. Checked offline on V4's code with two routers sharing one store: an adoption undone, a dropped program back, served and audit counts lost, examples lost, and two saves at the same moment crashing on a shared temporary file; six real processes at once on a fake provider left a served count of 5 where 9 was right. Code change (`write_once.py`): a save takes a lock between processes, reads the record on disk, merges in what this process changed since it last loaded or saved it (`merge_record`: a program changed into another or none by one side is taken from that side, a program kept over none if both changed it; numbers changed by both add both changes; lists keep both sides' new items, lists of strings take additions and removals; else this process's; objects this process holds stay in the record), writes through a temporary file of its own and keeps the result as its new base. No store (the research runner): unchanged. Not changed: processes may each write a program while another is writing one. The driver gains `--parallel N`, and its child keeps which program answered. New `tests/test_parallel_records.py` (18 tests; the 7 process tests fail on V4's code) and 3 driver tests; the full suite passes (862). Run: V2's 15 `car_valeting` jobs, 3 at a time. Primary LOST NOTHING if at the end a program is on disk (unless all were dropped), its served count equals the jobs it answered, the program-job count equals all program answers, every audit is counted once with its all-racer count, and held audit entries equal held answers; else LOST SOMETHING. Also: runs cleanly; 15 of 15 right; overlap MET if 3 processes ran at once. Expected: LOST NOTHING, 1 to 4 programs adopted while jobs overlap, the last saved kept. About 10 to 15 cents. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `d7f89031f0602a0660c2894563c9126ca302d8a47fad595427e75c3da796e12d` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `e70069d2673ffb533ca8511b58cd0feca189a18593a473c5ea4ff93d8b05401c` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `main.py` | `adb8e0e342e970ed13f1523edf779c18d7836b7bd62262888509c3f4710128e7` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `9b1b406bce4efb2645375724687c775925852776de5cf56f059e42e8ff79cf8c` |
| `run_task_path_smoke_v1.py` | `6cd733ecf46be33f57922235c6be275c065be38cc7b563fc1d20332b692ee4a4` |
| `tests/test_task_path_smoke_v1.py` | `6f1f2fcd882eed7f4483a4054b1061c4776d4217d8faaabee38e6a63934ca663` |
| `tests/test_leave_calls.py` | `85162a968fcfdb98f4dc1d2aa2345086f01ed917e74a1fbec8e6739577eabead` |
| `tests/test_config_defaults.py` | `d288ab0df844f3ec882f698fda537d8f99c76bd48932df28d20ac1dc4157b9b0` |
| `tests/test_parallel_records.py` | `aa0b04a565e5a76d8c885578047422b8289664cb40a75260d2ee8f376bd437bf` |
| `examples/fast_path_task_car_valeting.json` | `6dd9fdcb553c51c97b4d7a0d2d09acfe48999096478953712dbcb617f4a48094` |
| `TASK_PATH_SMOKE_V5_PLAN.md` | `dab04549ae07756c02e0bac88a8caedf7118d4122284decc174cc47b287c0ee3` |

## 2026-12-11 — Task-path smoke test V5 (15 jobs, 3 at a time): LOST NOTHING; every other reading WORKED; 15/15 right; 3 programs adopted at once

15 `car_valeting` jobs, up to 3 processes at once, no stop, 349 calls, no provider errors, 55 s in all. Jobs 0 to 2 started together and raced, job 3 raced 4 s later; the processes of jobs 0, 2 and 3 each wrote and adopted a program within 3.2 s of each other (each trial 2 of 2, probes 6 of 6, rule check 600 inputs with no disagreement), and the last saved, `4f350a1f`, is on disk. Jobs 4 to 14 answered from it, all held on probation (jobs 4 and 5 also for a pending check); nothing dropped. Primary LOST NOTHING: on disk its served count 11 (11 jobs answered from it), program-job count 11 (11 program answers), 11 audits counted each with its all-racer count (11 log entries), 11 held log entries (11 held answers), 4 examples (one per raced job), all 3 adoptions and 3 rule checks, `checks_pending` empty. Runs cleanly WORKED; 15 of 15 right WORKED; overlap MET (3 at once). Program answers a median 1,258 ms (V2 held: 1,294); program jobs' processes a median 4.0 s; adopting processes 35 to 37 s. The 3 adoptions where 1 was needed cost about 2 extra adoptions' calls (a write in progress is known only to its process). All 26 frozen hashes unchanged. About 13 cents by the credit counter (estimate 10 to 15; 6 cents at the run's end, caught up within half an hour). The final task record is kept as `task_path_smoke_v5_record.json`. Owner's decision the same day: `hold_until_checked` stays on (V34, V35). See `TASK_PATH_SMOKE_V5_PLAN.md`.

| Result file | SHA-256 |
|---|---|
| `task_path_smoke_v5.jsonl` | `47ea232b712bf48c48c5810a8ade150a85cceccc0a50c692280eee1727f10926` |
| `task_path_smoke_v5_record.json` | `66bb98ab9471d786b75a2bfc9c03aa1378f258ebd1fc92fc87eb18358b8b72a6` |

## 2026-12-11 — Task-path smoke test V6 frozen: does a claim on writing stop jobs at the same time writing several programs?

In V5, 3 processes whose jobs overlapped each wrote and adopted a program within 3.2 s: a write in progress was known only to its own process. Checked offline on V5's code: a process reaching a write while another was writing wrote too; a claim left by a dead process could not be seen; when two processes adopted, the second to save replaced the first; six real `main.py --task-json` processes started together, with program writing taking 2 s, wrote 5 programs. Code change (`write_once.py`): a claim on writing (`write_claim`: holder, claimed, expires) kept in the task record, taken under the lock between processes on the record as merged with the disk; a process finding another's live claim does not write and records it in `write_claim_skips`; the claim is cleared when the write ends (only by its holder), expires after `write_claim_seconds` (shipped 120 s) and may then be taken over (kept on the attempt); the claim on disk is never merged. An adoption is decided on the merged record, so one adopted meanwhile by another process is kept and this attempt is `NOT_NEEDED`. No store (the research runner): nothing claimed, adoption decided in memory as before. Not changed: `write_early` candidates and second programs at a drop take no claim. The driver's child keeps each claim asked for and its holder; the record summary keeps claims, refusals and attempt times. New `tests/test_write_claims.py` (8 tests; 6 fail on V5's code); two redundant save stubs removed from `tests/test_rule_probes.py`; a V5 driver test that required an exact thread start order now checks the first three as a set; the full suite passes (872). Run: V5's 15 `car_valeting` jobs, 3 at a time. Primary ONE AT A TIME if no two writing attempts overlap (claim to recording), no claim was taken over, none is left at the end, and at least one process was refused; NOT MET if any of the first three fails; NOT TESTED if none was refused. Also LOST NOTHING (as V5), runs cleanly, 15 of 15 right, overlap MET. Expected: one program written; a refused process exits after its race (about 4 s), so most of the 15 jobs (about 10 to 14) race before the adoption and 0 to 5 answer from the program. About 6 to 10 cents. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `f3097dc45d96e79f204928d9fe179abc4545b8bc274b9e63f9030f3f32aed504` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `e70069d2673ffb533ca8511b58cd0feca189a18593a473c5ea4ff93d8b05401c` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `main.py` | `adb8e0e342e970ed13f1523edf779c18d7836b7bd62262888509c3f4710128e7` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `a99f4752076e3f716f84737dc414283e2a82da428589ba4e135e0e6adcdc9a52` |
| `run_task_path_smoke_v1.py` | `d12f796165d0daee2010343f55d0a41534019b017a20ca7f100c14a6680301c5` |
| `tests/test_task_path_smoke_v1.py` | `605e2d19bc47de039d3ca218820acca0837213eaae6caa7216b1b97bb7545103` |
| `tests/test_leave_calls.py` | `4490b6e68f47e62c5b541df10bc072ac5040e83a0ba0ee40803fd0d693dc961d` |
| `tests/test_config_defaults.py` | `e65b4bbf0f8fbcd40798d905ef2c1e7df8297f05387eab5496cc71c29ac0427f` |
| `tests/test_parallel_records.py` | `aa0b04a565e5a76d8c885578047422b8289664cb40a75260d2ee8f376bd437bf` |
| `tests/test_write_claims.py` | `547e243ee55b4c3611a66dc733d52b46a54abf11d85a3b2c4fa862825944d0f5` |
| `tests/test_rule_probes.py` | `edee2c7a459be59c249d13232db066d301a81bdc314ca68ab69dc7126a1f8d12` |
| `examples/fast_path_task_car_valeting.json` | `6dd9fdcb553c51c97b4d7a0d2d09acfe48999096478953712dbcb617f4a48094` |
| `TASK_PATH_SMOKE_V6_PLAN.md` | `94e40759b17fa5c5a49bddb7f220cc3c22343fdd48d5612aeadfb731541539c3` |

## 2026-12-11 — Task-path smoke test V6 (15 jobs, 3 at a time, a claim on writing): ONE AT A TIME; every other reading WORKED; 15/15 right; 1 program written

15 `car_valeting` jobs, up to 3 processes at once, no stop, 148 calls (V5: 349), no provider errors, 43 s in all. Job 0's process saved first with 1 example; job 1's saw 2, claimed the writing 5.1 s in and wrote `5243a407` (trial 2 of 2, probes 6 of 6), adopted 34.4 s in (29.3 s from its claim), with its claim cleared as the attempt was recorded; its rule check compared 600 inputs with no disagreement and finished 43.0 s in. The processes of jobs 2 to 12 each found the live claim after their race and did not write (11 refusals, 5.1 s to 31.7 s), each ending a median 4.6 s after it started; jobs 13 and 14 raced and found the program on disk by the time they had their examples. All 15 jobs started before the adoption, so all 15 raced and none answered from the program. Primary ONE AT A TIME: 1 writing attempt, none overlapping, none taken over, no claim left, 11 refusals. LOST NOTHING: the program on disk, 15 examples (one from each raced job), 0 program jobs and no served count (none served), no audits, `checks_pending` empty, no demotions; the scoring script first read the absent served count as a mismatch and was corrected to count it as 0, as the code does. Runs cleanly WORKED; 15 of 15 right WORKED; overlap MET (3 at once). Race answers a median 1,850 ms (V5: 2,313). 2 program-writing calls (V5: 6). All 28 frozen hashes unchanged. About 7 cents by the credit counter (estimate 6 to 10); it did not move again in the half hour after the run. The final task record is kept as `task_path_smoke_v6_record.json`. See `TASK_PATH_SMOKE_V6_PLAN.md`.

| Result file | SHA-256 |
|---|---|
| `task_path_smoke_v6.jsonl` | `b386830952b2298a8bb3f2c526f248beaacff7f3e0042fe833ded886d6a5c8a2` |
| `task_path_smoke_v6_record.json` | `9425793bd34fb1c9ee1f2c5e8b3fcb9da07f006fcc6139ec573ce97092ba755c` |

## 2026-12-11 — Task-path smoke test V7 frozen: both phases with jobs overlapping, one write then probation

No code change since V6. V5 showed program answers while jobs overlapped (but 3 writes); V6 showed one write under the claim (but all 15 jobs started before the adoption, so none answered from the program). Probation was never seen to end with jobs overlapping. Run: V6's shape and jobs, now 30 (jobs 0 to 29 of V33's `car_valeting` stream), 3 at a time, budget $0.35. Primary LOST NOTHING (as V5 and V6; no served count on disk counts as 0). Also ONE AT A TIME (as V6); probation ENDED if at least 10 program answers were held and a later one was served unheld, NOT ENDED if more than 10 were served and all held, NOT TESTED if 10 or fewer; runs cleanly; 30 of 30 right; overlap MET. Expected: about 13 to 16 jobs race, then 14 to 17 answer from the one program, the first 10 to 12 held and the rest unheld with about a quarter audited. About 12 to 18 cents; the run starts once V6's charges have settled. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `f3097dc45d96e79f204928d9fe179abc4545b8bc274b9e63f9030f3f32aed504` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `e70069d2673ffb533ca8511b58cd0feca189a18593a473c5ea4ff93d8b05401c` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `main.py` | `adb8e0e342e970ed13f1523edf779c18d7836b7bd62262888509c3f4710128e7` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `a99f4752076e3f716f84737dc414283e2a82da428589ba4e135e0e6adcdc9a52` |
| `run_task_path_smoke_v1.py` | `d12f796165d0daee2010343f55d0a41534019b017a20ca7f100c14a6680301c5` |
| `tests/test_task_path_smoke_v1.py` | `605e2d19bc47de039d3ca218820acca0837213eaae6caa7216b1b97bb7545103` |
| `tests/test_leave_calls.py` | `4490b6e68f47e62c5b541df10bc072ac5040e83a0ba0ee40803fd0d693dc961d` |
| `tests/test_config_defaults.py` | `e65b4bbf0f8fbcd40798d905ef2c1e7df8297f05387eab5496cc71c29ac0427f` |
| `tests/test_parallel_records.py` | `aa0b04a565e5a76d8c885578047422b8289664cb40a75260d2ee8f376bd437bf` |
| `tests/test_write_claims.py` | `547e243ee55b4c3611a66dc733d52b46a54abf11d85a3b2c4fa862825944d0f5` |
| `tests/test_rule_probes.py` | `edee2c7a459be59c249d13232db066d301a81bdc314ca68ab69dc7126a1f8d12` |
| `examples/fast_path_task_car_valeting.json` | `6dd9fdcb553c51c97b4d7a0d2d09acfe48999096478953712dbcb617f4a48094` |
| `TASK_PATH_SMOKE_V7_PLAN.md` | `2414327d35d1428dcfba3e6dc962c157d7268bdbadd1643ff0762efbb128fe80` |

## 2026-12-11 — Task-path smoke test V7 (30 jobs, 3 at a time): LOST NOTHING; ONE AT A TIME; probation ENDED; 30/30 right

30 `car_valeting` jobs, up to 3 processes at once, no stop, 292 calls, no provider errors, 62 s in all. Job 1's process claimed the writing 3.9 s in and wrote `e340e1f1` (trial 2 of 2, probes 6 of 6), adopted 26.7 s in; its rule check compared 600 inputs with no disagreement and finished 33.8 s in. The processes of jobs 0 and 3 to 8 found the claim and did not write (7 refusals); jobs 9 and 10 raced and found the program on disk. Jobs 11 to 29 answered from the program: 11 to 22 held (12; 11 to 13 also for the pending check), 23 to 29 unheld (7; 24 and 29 audited by the 25% sample). Every audit matched; nothing dropped. Primary LOST NOTHING: on disk the served count 19 (19 jobs answered from it), program-job count 19, 14 audits each with its all-racer count (14 log entries), 12 held log entries (12 held answers), 11 examples, `checks_pending` empty. ONE AT A TIME (1 attempt, none overlapping or taken over, no claim left, 7 refusals). Probation ENDED (12 held, then 7 unheld): 2 more held than one at a time, since jobs 20 and 21 each loaded a served count of 8 and job 22 loaded 9. Runs cleanly WORKED; 30 of 30 right WORKED; overlap MET. Held program answers a median 1,351 ms, unheld 1,018 ms (V3 one at a time: 791), race answers 1,977 ms. All 28 frozen hashes unchanged. About 11 cents by the credit counter (estimate 12 to 18); it did not move again in the half hour after the run. The final task record is kept as `task_path_smoke_v7_record.json`. See `TASK_PATH_SMOKE_V7_PLAN.md`.

| Result file | SHA-256 |
|---|---|
| `task_path_smoke_v7.jsonl` | `78b49acdd0feffe3cc25cea70b24af6603277ec53f73b9ac63cb71cbc9e64ca2` |
| `task_path_smoke_v7_record.json` | `2ec49e4903aa59afad31d48f0e7f6a8b7cb0d98cae637c2cba59708039a221a8` |

## 2026-12-11 — Task-path smoke test V8 frozen: a wrong program caught while jobs overlap

V5 to V7 had nothing wrong, so no check dropped a program while other processes used it. Plant: the first adopted program is swapped for the bench's `PLANTED` `car_valeting` program (the van access fee charged to SUVs too). The first 30 jobs have no SUV, so its answers are right and no audit can see the fault; only the rule check can (rule probes V30 to V32: failed in about 12 s, one adjudication). Code change, the smoke driver only: `--plant-fault` (test only) writes `{"plant_faults": {description: PLANTED}}` and passes its path to each child in `SMOKE_PLANT_SETTINGS`, which the child adds to the settings `main` loads; the child keeps the program its job ran (`ran_sha`), from the foreground run; the record summary keeps `planted` and `replaces`. New `tests/test_smoke_plant.py` (1) and 2 driver tests; the full suite passes (875). Run: V7's 30 jobs, 3 at a time, plant on, budget $0.40. Primary CAUGHT if the planted program was dropped and does not serve at the end; MISSED if it serves at the end; else NOT DROPPED. Also LOST NOTHING (V7's checks by the program each job ran, plus the drop kept: once in `demotions`, not serving), ONE AT A TIME over every claimed attempt, runs cleanly, 30 of 30 right, overlap MET. Expected: caught by the rule check 10 to 15 s after adoption; 5 to 9 answers from the planted program, all held; the second program adopted at the drop; the rewrite started at the drop takes the claim and ends `NOT_NEEDED`; 10 to 14 answers from the second program, held while its own check is pending. About 15 to 25 cents. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `f3097dc45d96e79f204928d9fe179abc4545b8bc274b9e63f9030f3f32aed504` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `e70069d2673ffb533ca8511b58cd0feca189a18593a473c5ea4ff93d8b05401c` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `main.py` | `adb8e0e342e970ed13f1523edf779c18d7836b7bd62262888509c3f4710128e7` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `a99f4752076e3f716f84737dc414283e2a82da428589ba4e135e0e6adcdc9a52` |
| `run_task_path_smoke_v1.py` | `c2bce5dd13113cb5c92425f1dcb7c5835534cff5647484370f8053be5d954bcb` |
| `tests/test_task_path_smoke_v1.py` | `bd873982ca8fab16002db45ed7226487660bc3d78c0222014afabc45b99f545a` |
| `tests/test_leave_calls.py` | `4490b6e68f47e62c5b541df10bc072ac5040e83a0ba0ee40803fd0d693dc961d` |
| `tests/test_config_defaults.py` | `e65b4bbf0f8fbcd40798d905ef2c1e7df8297f05387eab5496cc71c29ac0427f` |
| `tests/test_parallel_records.py` | `aa0b04a565e5a76d8c885578047422b8289664cb40a75260d2ee8f376bd437bf` |
| `tests/test_write_claims.py` | `547e243ee55b4c3611a66dc733d52b46a54abf11d85a3b2c4fa862825944d0f5` |
| `tests/test_rule_probes.py` | `edee2c7a459be59c249d13232db066d301a81bdc314ca68ab69dc7126a1f8d12` |
| `examples/fast_path_task_car_valeting.json` | `6dd9fdcb553c51c97b4d7a0d2d09acfe48999096478953712dbcb617f4a48094` |
| `TASK_PATH_SMOKE_V8_PLAN.md` | `b24f705990df5fec8f928761d21ee21a07cd61fa431788d0d60a1ff932b91da9` |
| `tests/test_smoke_plant.py` | `af68a3aecd9b31f86cb88a295cb077593e986837f6ecbb4a55f02736173a9123` |

## 2026-12-11 — Task-path smoke test V8 (30 jobs, 3 at a time, a wrong program planted): CAUGHT; LOST NOTHING; ONE AT A TIME; 30/30 right

30 `car_valeting` jobs, up to 3 processes at once, `--plant-fault`, no stop, 327 calls, no provider errors, 66 s in all. Job 1's process claimed the writing 4.3 s in; its program passed trial and probes and was swapped for the planted `2ce96173`, adopted 30.1 s in (12 processes refused the claim meanwhile). Its rule check took 25.2 s (the second program took 20.7 s to write): 200 of 600 inputs disagreed, one adjudication sided with the second program, and the planted program was dropped 55.3 s in (`RULE_PROBE`). Jobs 15 to 25 answered from it, all held for the pending check, all audits matching, all right (no SUV among the jobs), the last at 54.8 s, before the drop. At the drop the check's second program `2ec57d98` passed its trial and the known rule case and was adopted 57.1 s in; the rewrite took the claim at the drop and was recorded `NOT_NEEDED` at 63.5 s. Job 26 raced in the gap; jobs 27 to 29 answered from the second program, held while its own check (no disagreement) was pending. Primary CAUGHT. LOST NOTHING (by the program each job ran): the drop once in `demotions` and not serving; served count 3 (3 jobs ran it); program-job count 14 (11 + 3); 14 audits each with its all-racer count (14 log entries); 14 held log entries (14 held answers); 16 examples; `checks_pending` empty; no claim left. ONE AT A TIME (2 claimed writes, not overlapping, none taken over, 12 refusals). Runs cleanly WORKED; 30 of 30 right WORKED; overlap MET. Held program answers a median 1,297 ms; race answers 1,771 ms. All 29 frozen hashes unchanged. About 13 cents by the credit counter (estimate 15 to 25): it had not moved by the run's end, rose within 3 minutes and then held for half an hour. The final task record is kept as `task_path_smoke_v8_record.json`. See `TASK_PATH_SMOKE_V8_PLAN.md`.

| Result file | SHA-256 |
|---|---|
| `task_path_smoke_v8.jsonl` | `4e2af47bca601e33028eee8e6bd5a84eb60fddbe25ba9330c4ec85ae65661a0d` |
| `task_path_smoke_v8_record.json` | `dbb8bf8564b8d4f2a51c670dc07490a228fa2725d6d95fbcf11831788f54f204` |

## 2026-12-11 — Task-path smoke test V9 frozen: a wrong program the audits can see, with jobs overlapping

V8's planted program (the van access fee charged to SUVs too) met no SUV in jobs 0 to 29, so only the rule check dropped it. The stream's SUVs are jobs 30, 32, 36, 37, 40, 46, 52 and later. Run: jobs 25 to 54 (SUVs at positions 5, 7, 11, 12, 15, 21, 27), 3 at a time, plant on, budget $0.40. Code change, the smoke driver only: `--first-job N` (rows keep `stream_index`, header `first_job`; refused past the stream); 3 driver tests; the full suite passes (878). Expected across processes, from the code: a drop is decided on the dropping process's own record, so each process still holding the planted program that sees it fail (an audit on an SUV job, the writer's rule check) may log its own drop; the merge keeps the end state right. Primary: CAUGHT BY AN AUDIT if an audit dropped it and it does not serve at the end; CAUGHT BY THE RULE CHECK if only the rule check did; MISSED if it serves at the end; else NOT DROPPED. Also LOST NOTHING (V8's checks, the drop kept but possibly logged more than once), ONE AT A TIME, runs cleanly, 30 of 30 right, overlap MET. Expected: caught by an audit on the first SUV to reach it (position 11, 12 or 15), the audit's answer served, the rewrite claimed by the dropping process and adopted; the rule check may log a second drop and its second program be `NOT_NEEDED`. About 15 to 25 cents. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `f3097dc45d96e79f204928d9fe179abc4545b8bc274b9e63f9030f3f32aed504` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `e70069d2673ffb533ca8511b58cd0feca189a18593a473c5ea4ff93d8b05401c` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `main.py` | `adb8e0e342e970ed13f1523edf779c18d7836b7bd62262888509c3f4710128e7` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `a99f4752076e3f716f84737dc414283e2a82da428589ba4e135e0e6adcdc9a52` |
| `run_task_path_smoke_v1.py` | `ffc58a6c6ed5efb38e029c508867dc4be59725691fffabc3bdf8c44f11721349` |
| `tests/test_task_path_smoke_v1.py` | `3608d4b981a911c22e0104e8efd33d6df8cbdfe7f0560adfd4f31dfc6e92cd47` |
| `tests/test_leave_calls.py` | `4490b6e68f47e62c5b541df10bc072ac5040e83a0ba0ee40803fd0d693dc961d` |
| `tests/test_config_defaults.py` | `e65b4bbf0f8fbcd40798d905ef2c1e7df8297f05387eab5496cc71c29ac0427f` |
| `tests/test_parallel_records.py` | `aa0b04a565e5a76d8c885578047422b8289664cb40a75260d2ee8f376bd437bf` |
| `tests/test_write_claims.py` | `547e243ee55b4c3611a66dc733d52b46a54abf11d85a3b2c4fa862825944d0f5` |
| `tests/test_rule_probes.py` | `edee2c7a459be59c249d13232db066d301a81bdc314ca68ab69dc7126a1f8d12` |
| `examples/fast_path_task_car_valeting.json` | `6dd9fdcb553c51c97b4d7a0d2d09acfe48999096478953712dbcb617f4a48094` |
| `TASK_PATH_SMOKE_V9_PLAN.md` | `dfeb38b215dc7c06a8be979542e013cc8f32d75004e7983a7e2481a2893def49` |
| `tests/test_smoke_plant.py` | `af68a3aecd9b31f86cb88a295cb077593e986837f6ecbb4a55f02736173a9123` |

## 2026-12-11 — Task-path smoke test V9 (30 jobs from stream job 25, 3 at a time, a wrong program planted): CAUGHT BY THE RULE CHECK; LOST NOTHING; ONE AT A TIME; 29/30 right

30 `car_valeting` jobs (stream jobs 25 to 54), up to 3 processes at once, `--plant-fault`, no stop, 320 calls, no provider errors, 60 s in all. Job 1's process claimed the writing 4.2 s in; its program passed trial and probes (20 s) and was swapped for the planted `2ce96173`, adopted 30.6 s in (12 processes refused the claim meanwhile). Jobs 0 to 15 raced, so the SUVs at positions 5, 7, 11, 12 and 15 all started before the adoption. The rule check took 11.3 s (the second program 6.8 s to write; V8 20.7 s): 200 of 600 inputs disagreed, one adjudication sided with the second program, and the planted program was dropped 41.9 s in (`RULE_PROBE`), once. Jobs 16 to 20 answered from it (no SUV), all held for the pending check, all audits matching, all right, the last at 41.2 s, before the drop. At the drop the check's second program `a0cb25ab` passed its trial and the known rule case and was adopted 43.7 s in; the rewrite took the claim at the drop and was recorded `NOT_NEEDED` at 46.6 s. Jobs 21 (an SUV) and 22 raced in the gap; jobs 23 to 29 answered from the second program, 23 to 26 held while its check (no disagreement, done 52.8 s) was pending, 27 to 29 unheld (second programs are not held on probation) and audited in the background; job 27 (an SUV) right. Primary CAUGHT BY THE RULE CHECK (no SUV reached the planted program, so no audit could see it). LOST NOTHING: the drop once in `demotions` and not serving; served count 7 (7 jobs ran it); program-job count 12 (5 + 7); 12 audits each with its all-racer count (12 log entries); 9 held log entries (9 held answers); 16 examples (2 of 18 races disagreed); `checks_pending` empty; no claim left. ONE AT A TIME (2 claimed writes, not overlapping, none taken over, 12 refusals). Runs cleanly WORKED; overlap MET. Right answers FAILED, 29 of 30: position 12 (stream job 37, an SUV) raced before the adoption and was served the first racer's 35.60 against gold 34.80; the second racer differed, so it was flagged uncertain, but the uncertainty gate serves the first answer and `main.py` does not print the flag. V5 to V8 had no uncertain or wrong answer. Held program answers a median 1,226 ms; unheld 882 ms; race answers 1,544 ms. All 29 frozen hashes unchanged. About 13 cents by the credit counter (estimate 15 to 25). The final task record is kept as `task_path_smoke_v9_record.json`. See `TASK_PATH_SMOKE_V9_PLAN.md`.

| Result file | SHA-256 |
|---|---|
| `task_path_smoke_v9.jsonl` | `03d30a4583182f9729ee73c62496476a1c3355fcc550d6a30f2332a280dceae3` |
| `task_path_smoke_v9_record.json` | `dc5f33333e08c36ad65f27f8cee5eced8e5dd9076e34e50a968c83261fabcf2d` |

## 2026-12-11 — Task-path smoke test V10 frozen: an audit catches the wrong program, with jobs overlapping

In V8 and V9 only the rule check dropped the planted program (the van access fee charged to SUVs too); in V9 it was dropped 11 s after adoption, before any SUV reached it. Run: V9's (stream jobs 25 to 54, SUVs at positions 5, 7, 11, 12, 15, 21, 27, 3 at a time, plant on, budget $0.40) with every rule check started 60 s late, through the product's test-only `plant_check_delay` (rule probes V34), so the SUV at position 21 should reach the planted program. Code change, the smoke driver only: `--check-delay S` adds `plant_check_delay` to the settings each child loads (header `check_delay`; refused if negative); the final record summary marks rewrites and counts repairs. 5 new tests (4 driver, 1 offline child); the full suite passes (883). Expected across processes, from the code: job 1's process waits for its delayed check without saving, so it does not see an audit's drop; its check then fails the planted program again and logs a second drop (`RULE_PROBE`), and the merge keeps the rewrite. Primary: CAUGHT BY AN AUDIT if an `AUDIT_MISMATCH` drop of it is logged and it does not serve at the end; CAUGHT BY THE RULE CHECK if only the rule check dropped it; MISSED if it serves at the end; else NOT DROPPED. Also the caught answer (each SUV job on the planted program served the audit's right answer), LOST NOTHING (V9's checks, plus each audit-caught case kept), ONE AT A TIME, runs cleanly, 30 of 30 right, overlap MET. Expected: caught by the audit on position 21, about 45 s in; the rewrite claimed there and adopted; job 1's check logs a second drop about 90 s in. About 15 to 25 cents. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `f3097dc45d96e79f204928d9fe179abc4545b8bc274b9e63f9030f3f32aed504` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `e70069d2673ffb533ca8511b58cd0feca189a18593a473c5ea4ff93d8b05401c` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `main.py` | `adb8e0e342e970ed13f1523edf779c18d7836b7bd62262888509c3f4710128e7` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `a99f4752076e3f716f84737dc414283e2a82da428589ba4e135e0e6adcdc9a52` |
| `run_task_path_smoke_v1.py` | `a4b9e8120abd105a462260068cfc00ee5b8a80a56abfb3003b8e6c4240a29f57` |
| `tests/test_task_path_smoke_v1.py` | `1606b9705b58f6847c9c58207bca232698e242bd4bea1a9eee4251264b6e05f0` |
| `tests/test_leave_calls.py` | `4490b6e68f47e62c5b541df10bc072ac5040e83a0ba0ee40803fd0d693dc961d` |
| `tests/test_config_defaults.py` | `e65b4bbf0f8fbcd40798d905ef2c1e7df8297f05387eab5496cc71c29ac0427f` |
| `tests/test_parallel_records.py` | `aa0b04a565e5a76d8c885578047422b8289664cb40a75260d2ee8f376bd437bf` |
| `tests/test_write_claims.py` | `547e243ee55b4c3611a66dc733d52b46a54abf11d85a3b2c4fa862825944d0f5` |
| `tests/test_rule_probes.py` | `edee2c7a459be59c249d13232db066d301a81bdc314ca68ab69dc7126a1f8d12` |
| `examples/fast_path_task_car_valeting.json` | `6dd9fdcb553c51c97b4d7a0d2d09acfe48999096478953712dbcb617f4a48094` |
| `TASK_PATH_SMOKE_V10_PLAN.md` | `de6a8a4f976f1e0757e1638f878896a7a6dddee057b4693fa6be879197fd73bf` |
| `tests/test_smoke_plant.py` | `e6c7017fd71a7890500fcd4b19c7c40f683df127b007f4a5ce3184ca93cc71f7` |

## 2026-12-11 — Task-path smoke test V10 (V9 with every rule check 60 s late): CAUGHT BY AN AUDIT; the caught answer WORKED; LOST NOTHING; ONE AT A TIME; 29/30 right

30 `car_valeting` jobs (stream jobs 25 to 54), up to 3 processes at once, `--plant-fault --check-delay 60`, no stop, 320 calls, no provider errors, 117 s in all. Job 1's process claimed the writing 3.8 s in; its program passed trial and probes and was swapped for the planted `2ce96173`, adopted 29.2 s in (12 processes refused the claim meanwhile); its rule check waited until 89.2 s. Positions 16 to 20 answered from it (no SUV), held, audits matching, right. Position 21 (stream job 46, an SUV) reached it at 41.9 s: the program said 82.80, the audit's racers agreed on 72.80, the audit's answer was served (`held_audit`, right, held 827 ms) and the program dropped (`AUDIT_MISMATCH`) 43.7 s in, the case kept as a counterexample. Position 22 had loaded the planted program at 42.6 s and answered from it at 44.4 s, after the drop (held, matching, right). Position 21's process took the claim for the rewrite at the drop (no second program existed yet); it passed its trial on the two examples and the audit's case and was adopted (`54021be4`) at 49.2 s. Position 23 raced in the gap; positions 24 to 29 answered from the rewrite, all held, right (27 an SUV). Job 1's check ran at 89.2 s on the planted program, which its process still held in memory, and logged a second drop (`RULE_PROBE`) at 101.4 s; the merge kept the rewrite and that process wrote and adopted nothing. The rewrite's check (60 s late) found no disagreement, done 117.3 s. Primary CAUGHT BY AN AUDIT; the caught answer WORKED. LOST NOTHING: the drop twice in `demotions` and not serving; served count 6 (6 jobs ran it); program-job count 13 (7 + 6); 13 audits each with its all-racer count (13 log entries, 1 mismatch); 13 held log entries (13 held answers); the audit's case kept; 16 examples; `checks_pending` empty; no claim left. ONE AT A TIME (2 claimed writes in different processes, not overlapping, none taken over, 12 refusals). Runs cleanly WORKED; overlap MET (from about 47 s the two processes waiting on checks took 2 of the 3 places, so the last jobs ran one at a time). Right answers FAILED, 29 of 30: position 15 (stream job 40, an SUV) raced before the adoption and was served the first racer's "SUV: total 70.00 | cars 2" against gold "suv: total 70.00 | cars 2" (the total right, the label in capitals), flagged uncertain. Program answers a median 1,326 ms; race answers 1,664 ms. All 29 frozen hashes unchanged. About 16 cents by the credit counter (estimate 15 to 25): it rose for 3 minutes after the run's start and then held for half an hour. The final task record is kept as `task_path_smoke_v10_record.json`. See `TASK_PATH_SMOKE_V10_PLAN.md`.

| Result file | SHA-256 |
|---|---|
| `task_path_smoke_v10.jsonl` | `0c6f1e8be714a448dceed7a5c200fa3d64d0602d37f45f1d7eae9b6b2eb80d99` |
| `task_path_smoke_v10_record.json` | `3b3286461fc1a9712ba1d14616dd0ff9d5a4e567d9de682e11c7ce7fd0ecf3d2` |

## 2026-12-12 — `main.py --task-json` marks uncertain answers

In task-path smoke tests V9 and V10 the only wrong answers (one each) were race answers whose first two racers differed: the uncertainty gate flagged them and served them, but `main.py` printed nothing to show it. The route line now ends `| uncertain` when the served answer is flagged, e.g. `[route: RACE | 1681 ms | uncertain]`; the answer line is unchanged, and no answer (`NONE`) is never marked. The printing moved to `main.render_task_result`. The smoke driver's route-line pattern accepts the mark, and each row records `printed_uncertain`. 9 new tests in `tests/test_uncertain_output.py` (rendering, the driver's parsing, and main.py in a child process offline with racers that differ or agree); the file fails to import on the previous code. The full suite passes (892). No provider calls. Serving is unchanged: whether the race should wait for a third racer when the first two differ is left to the owner.

## 2026-12-12 — Task-path smoke test V11 frozen: V10 again, with uncertain answers marked

V10's run unchanged (stream jobs 25 to 54, 3 at a time, plant on, every rule check 60 s late, budget $0.40), on the code that marks uncertain answers in `main.py`'s output. Questions: does V10's audit catch happen again (V10 was one run), and is a flagged answer marked on the live path (in V9 and V10 positions 12 and 15 gave the only flagged answers; V33 had none in 341 race answers)? Code since V10: `main.py` marks `| uncertain`; the smoke driver accepts the mark and records `printed_uncertain`; 9 tests; the full suite passes (892). Readings 1 to 7 are V10's. Reading 8, the mark: WORKED if at least one answer is flagged and every job's printed mark equals its flag; NOT TESTED if none is flagged or marked; FAILED if any differ. Expected as V10, the mark about even odds of WORKED or NOT TESTED, 29 or 30 of 30 right. About 15 to 20 cents. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `f3097dc45d96e79f204928d9fe179abc4545b8bc274b9e63f9030f3f32aed504` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `e70069d2673ffb533ca8511b58cd0feca189a18593a473c5ea4ff93d8b05401c` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `main.py` | `3035c295e1798bbd7f94c53e9a4b6678f448febd36ef06f8f3cf2af7d989348b` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `a99f4752076e3f716f84737dc414283e2a82da428589ba4e135e0e6adcdc9a52` |
| `run_task_path_smoke_v1.py` | `dffe1f07317af54bd3465e87eae0c4067f169ba2411654d4c894e4fadd7a99cc` |
| `tests/test_task_path_smoke_v1.py` | `1606b9705b58f6847c9c58207bca232698e242bd4bea1a9eee4251264b6e05f0` |
| `tests/test_leave_calls.py` | `4490b6e68f47e62c5b541df10bc072ac5040e83a0ba0ee40803fd0d693dc961d` |
| `tests/test_config_defaults.py` | `e65b4bbf0f8fbcd40798d905ef2c1e7df8297f05387eab5496cc71c29ac0427f` |
| `tests/test_parallel_records.py` | `aa0b04a565e5a76d8c885578047422b8289664cb40a75260d2ee8f376bd437bf` |
| `tests/test_write_claims.py` | `547e243ee55b4c3611a66dc733d52b46a54abf11d85a3b2c4fa862825944d0f5` |
| `tests/test_rule_probes.py` | `edee2c7a459be59c249d13232db066d301a81bdc314ca68ab69dc7126a1f8d12` |
| `examples/fast_path_task_car_valeting.json` | `6dd9fdcb553c51c97b4d7a0d2d09acfe48999096478953712dbcb617f4a48094` |
| `TASK_PATH_SMOKE_V11_PLAN.md` | `da693e6f1de5dfff301e13ae421b1fad694785829478216dad4f6a9fe89f214e` |
| `tests/test_smoke_plant.py` | `e6c7017fd71a7890500fcd4b19c7c40f683df127b007f4a5ce3184ca93cc71f7` |
| `tests/test_uncertain_output.py` | `5d82b286c1dd7af1a673a1efe18d0a49dd8f5cfa11f81e614a1105910b4f2b5d` |

## 2026-12-12 — Task-path smoke test V11 (V10 again, uncertain answers marked): CAUGHT BY AN AUDIT; the caught answer WORKED; LOST NOTHING; ONE AT A TIME; 30/30 right; the mark NOT TESTED

30 `car_valeting` jobs (stream jobs 25 to 54), up to 3 processes at once, `--plant-fault --check-delay 60`, no stop, 325 calls, no provider errors, 106 s in all. Job 2's process claimed the writing 4.5 s in; its program passed trial and probes and was swapped for the planted `2ce96173`, adopted 27.5 s in (11 refusals meanwhile), so jobs 0 to 14 raced. The first SUV to reach the planted program was position 15 (stream job 40) at 30.0 s, not 21 as in V10: the program said 80.00, the audit's racers agreed on 70.00, the audit's answer was served (`held_audit`, right, held 1,209 ms) and the program dropped (`AUDIT_MISMATCH`) 32.1 s in, 4.6 s after adoption, the case kept as a counterexample. Position 16 answered from it at 31.9 s, before the drop (held, matching, right); none after. Position 15's process took the claim for the rewrite at the drop; it passed its trial on the two examples and the audit's case and was adopted (`c737ae2b`) at 37.9 s. Position 17 raced in the gap; positions 18 to 29 answered from the rewrite, all held for its pending check, right (21 and 27 SUVs). Job 2's delayed check ran at 87.5 s on the planted program and logged a second drop (`RULE_PROBE`) at 102.0 s, as in V10; the merge kept the rewrite. The rewrite's check found no disagreement, done 105.5 s. Primary CAUGHT BY AN AUDIT; the caught answer WORKED. LOST NOTHING: the drop twice in `demotions` and not serving; served count 12 (12 jobs ran it); program-job count 14 (2 + 12); 14 audits each with its all-racer count (14 log entries, 1 mismatch); 14 held log entries (14 held answers); the audit's case kept; 16 examples (no race disagreed); `checks_pending` empty; no claim left. ONE AT A TIME (2 claimed writes in different processes, not overlapping, none taken over, 11 refusals). Runs cleanly WORKED; 30 of 30 right WORKED; overlap MET. The mark NOT TESTED: no answer was flagged and none marked (position 12 raced with its racers agreeing; position 15 did not race). Held program answers a median 1,321 ms; race answers 1,436 ms. All 30 frozen hashes unchanged. About 13 cents by the credit counter (estimate 15 to 20): it rose within a minute of the run's end and then held for half an hour. The final task record is kept as `task_path_smoke_v11_record.json`. See `TASK_PATH_SMOKE_V11_PLAN.md`.

| Result file | SHA-256 |
|---|---|
| `task_path_smoke_v11.jsonl` | `eec4c22c28035b3902cf30be163932c23d1817f2f1e5302aee88399ba6d23a45` |
| `task_path_smoke_v11_record.json` | `172f7b068329c76b1d93c12850536c4d08320e3657779b98b5bc6c7cc7a28772` |

## 2026-12-12 — A rule check notices a drop made in another process

In task-path smoke tests V10 and V11 an audit in one process dropped the planted program while its rule check waited in the writing process. That process saves nothing while it waits, so it never saw the drop: its check ran on the dropped program 60 s later (12 to 15 s, a program write and 5 adjudications) and logged a second drop. The end state was right. Changes in `write_once.py`: the check's `serving` test also reads the task record on disk (`_dropped_elsewhere`: no program there, or another one), so a waiting or running check stands down at its next step, logged `abandoned`; the check's drop is decided on the record as merged with the disk (`_record_check` through `_save(decide)`), so a program already dropped elsewhere is not dropped again; and if this check wrote a second program, it is still tried after such a drop (`_adopt_second(..., rewrite=False)`), the rewrite being left to the process that dropped the program. Without a store nothing changes. 6 new tests in `tests/test_check_stands_down.py` (routers on one store as processes): a waiting check stands down within its delay and the drop is logged once; a failed check does not drop again what another process dropped, but still drops a program that serves; the second program is still tried, with the audit's case, after a drop elsewhere; the disk read itself, with and without a store. 5 of the 6 fail on the previous code. The full suite passes (898). No provider calls. An audit's drop is still decided on the dropping process's own record; two processes holding answers on one wrong program at once could each log one.

## 2026-12-12 — Task-path smoke test V12 frozen: does a waiting rule check stand down after another process's drop?

V11's run unchanged (stream jobs 25 to 54, 3 at a time, plant on, every rule check 60 s late, budget $0.40), on the code that lets a rule check notice a drop made in another process. In V10 and V11 the writing process's waiting check never saw the audit's drop, ran on the dropped program 60 s after adoption and logged a second drop, keeping that process up to about 100 s. Code since V11: `write_once.py` reads the record on disk in the check's serving test and decides its drop on the merged record; 6 tests; the full suite passes (898). Readings 1 to 8 are V11's. Reading 9, the waiting check stands down (only if an audit dropped the planted program, else NOT TESTED): STOOD DOWN if the planted program is in `demotions` once, its rule check is logged `abandoned` with no comparison made, and the writing process exited within 15 s of the audit's drop; else DID NOT STAND DOWN. Expected: as V10 and V11; STOOD DOWN within about 0.5 s of the drop, the writing process exiting within about 6 s after. About 10 to 15 cents. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `699a9974589213ad3c70bdc93719cbb35762e93aee65c89f253f168ef91d1177` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `e70069d2673ffb533ca8511b58cd0feca189a18593a473c5ea4ff93d8b05401c` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `main.py` | `3035c295e1798bbd7f94c53e9a4b6678f448febd36ef06f8f3cf2af7d989348b` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `a99f4752076e3f716f84737dc414283e2a82da428589ba4e135e0e6adcdc9a52` |
| `run_task_path_smoke_v1.py` | `dffe1f07317af54bd3465e87eae0c4067f169ba2411654d4c894e4fadd7a99cc` |
| `tests/test_task_path_smoke_v1.py` | `1606b9705b58f6847c9c58207bca232698e242bd4bea1a9eee4251264b6e05f0` |
| `tests/test_leave_calls.py` | `4490b6e68f47e62c5b541df10bc072ac5040e83a0ba0ee40803fd0d693dc961d` |
| `tests/test_config_defaults.py` | `e65b4bbf0f8fbcd40798d905ef2c1e7df8297f05387eab5496cc71c29ac0427f` |
| `tests/test_parallel_records.py` | `aa0b04a565e5a76d8c885578047422b8289664cb40a75260d2ee8f376bd437bf` |
| `tests/test_write_claims.py` | `547e243ee55b4c3611a66dc733d52b46a54abf11d85a3b2c4fa862825944d0f5` |
| `tests/test_rule_probes.py` | `edee2c7a459be59c249d13232db066d301a81bdc314ca68ab69dc7126a1f8d12` |
| `examples/fast_path_task_car_valeting.json` | `6dd9fdcb553c51c97b4d7a0d2d09acfe48999096478953712dbcb617f4a48094` |
| `TASK_PATH_SMOKE_V12_PLAN.md` | `07bba090a915a172324f83bc24bf20dce403cb60c5e923f37edc472f4ed4672b` |
| `tests/test_smoke_plant.py` | `e6c7017fd71a7890500fcd4b19c7c40f683df127b007f4a5ce3184ca93cc71f7` |
| `tests/test_uncertain_output.py` | `5d82b286c1dd7af1a673a1efe18d0a49dd8f5cfa11f81e614a1105910b4f2b5d` |
| `tests/test_check_stands_down.py` | `a470df71dea73a12f79e6d883c174004c406f4356cddd7aabb486c5a94143c0a` |

## 2026-12-12 — Task-path smoke test V12 (V11 again, a rule check notices drops elsewhere): STOOD DOWN; CAUGHT BY AN AUDIT; the caught answer WORKED; LOST NOTHING; ONE AT A TIME; 30/30 right

30 `car_valeting` jobs (stream jobs 25 to 54), up to 3 processes at once, `--plant-fault --check-delay 60`, no stop, 304 calls, no provider errors, 101 s in all. Job 0's process claimed the writing 4.0 s in; its program was swapped for the planted `2ce96173`, adopted 27.1 s in (11 refusals meanwhile). Position 15 (stream job 40, an SUV) reached it at 27.9 s: the program said 80.00, the audit's racers agreed on 70.00, the audit's answer was served (`held_audit`, right) and the program dropped (`AUDIT_MISMATCH`) 29.5 s in, 2.4 s after adoption, the case kept as a counterexample; no other job answered from it. Job 0's process, waiting on the planted program's 60 s-late rule check, stood down 0.09 s after the drop (logged `abandoned` before its second program, nothing compared) and exited 0.1 s after it; in V10 and V11 that process stayed up to about 100 s and logged a second drop. Position 15's process took the claim for the rewrite at the drop; adopted (`ea89949b`) at 34.8 s, its trial including the audit's case. Positions 16 to 19 raced in the gap (4, against 1 in V10 and V11, since job 0's process no longer held a place); positions 14, 16 and 17 were refused the claim during the rewrite. Positions 20 to 29 answered from the rewrite, all held for its pending check, right (21 and 27 SUVs); its check found no disagreement, done 100.7 s. STOOD DOWN (the drop once in `demotions`; the check abandoned with `compared` 0; the writing process out 0.1 s after the drop). Primary CAUGHT BY AN AUDIT; the caught answer WORKED. LOST NOTHING: served count 10 (10 jobs ran it); program-job count 11 (1 + 10); 11 audits each with its all-racer count (11 log entries, 1 mismatch); 11 held log entries (11 held answers); the audit's case kept; 19 examples; `checks_pending` empty; no claim left. ONE AT A TIME (2 claimed writes, not overlapping, none taken over, 14 refusals). Runs cleanly WORKED; 30 of 30 right WORKED; overlap MET; the mark NOT TESTED (no answer flagged). The writing process made 87 calls (V11: 93); the last job finished at 61 s (V11: 94 s). Held program answers a median 1,312 ms; race answers 1,483 ms. All 31 frozen hashes unchanged. About 12 cents by the credit counter, settled (estimate 10 to 15). The final task record is kept as `task_path_smoke_v12_record.json`. See `TASK_PATH_SMOKE_V12_PLAN.md`.

| Result file | SHA-256 |
|---|---|
| `task_path_smoke_v12.jsonl` | `c005add358eb2790fdeb2700e2b53b93a056eb37078989d3338eeafbd098087c` |
| `task_path_smoke_v12_record.json` | `91661a49848b92adaa8901ad2dad6590f980c97aa0f63703aabe9172c870306f` |

## 2026-12-12 — Task-path smoke test V13 frozen: the V12 run on another task, wallpapering

Every smoke test so far ran `car_valeting`. Run: V12's (stream jobs 25 to 54, 3 at a time, plant on, every rule check 60 s late, budget $0.40) on bench V30's `wallpapering` shape. Its planted program forgets the 90.00 cap on stripping, so it overcharges jobs that strip 4 or more walls: run positions 5, 9 to 12, 17 to 21, 23, 24 and 28, worked out from the bench before the run. No code change. Readings: V12's 1 to 9, with fault jobs in place of SUV jobs. Expected: CAUGHT BY AN AUDIT on the first of positions 17 to 21 to reach the planted program; the caught answer WORKED; STOOD DOWN; the rewrite adopted within about 6 s; LOST NOTHING; ONE AT A TIME; 30 of 30 likely (V33: all 210 wallpapering jobs right). About 10 to 15 cents. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `699a9974589213ad3c70bdc93719cbb35762e93aee65c89f253f168ef91d1177` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `e70069d2673ffb533ca8511b58cd0feca189a18593a473c5ea4ff93d8b05401c` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `main.py` | `3035c295e1798bbd7f94c53e9a4b6678f448febd36ef06f8f3cf2af7d989348b` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `a99f4752076e3f716f84737dc414283e2a82da428589ba4e135e0e6adcdc9a52` |
| `run_task_path_smoke_v1.py` | `dffe1f07317af54bd3465e87eae0c4067f169ba2411654d4c894e4fadd7a99cc` |
| `tests/test_task_path_smoke_v1.py` | `1606b9705b58f6847c9c58207bca232698e242bd4bea1a9eee4251264b6e05f0` |
| `tests/test_leave_calls.py` | `4490b6e68f47e62c5b541df10bc072ac5040e83a0ba0ee40803fd0d693dc961d` |
| `tests/test_config_defaults.py` | `e65b4bbf0f8fbcd40798d905ef2c1e7df8297f05387eab5496cc71c29ac0427f` |
| `tests/test_parallel_records.py` | `aa0b04a565e5a76d8c885578047422b8289664cb40a75260d2ee8f376bd437bf` |
| `tests/test_write_claims.py` | `547e243ee55b4c3611a66dc733d52b46a54abf11d85a3b2c4fa862825944d0f5` |
| `tests/test_rule_probes.py` | `edee2c7a459be59c249d13232db066d301a81bdc314ca68ab69dc7126a1f8d12` |
| `examples/fast_path_task_car_valeting.json` | `6dd9fdcb553c51c97b4d7a0d2d09acfe48999096478953712dbcb617f4a48094` |
| `TASK_PATH_SMOKE_V13_PLAN.md` | `07f7f89ea32634ae38f262150ce352d3c394fe426785d6375346cd2327bf74d8` |
| `tests/test_smoke_plant.py` | `e6c7017fd71a7890500fcd4b19c7c40f683df127b007f4a5ce3184ca93cc71f7` |
| `tests/test_uncertain_output.py` | `5d82b286c1dd7af1a673a1efe18d0a49dd8f5cfa11f81e614a1105910b4f2b5d` |
| `tests/test_check_stands_down.py` | `a470df71dea73a12f79e6d883c174004c406f4356cddd7aabb486c5a94143c0a` |

## 2026-12-12 — Task-path smoke test V13 (V12 on `wallpapering`): CAUGHT BY AN AUDIT, twice; the caught answer WORKED; LOST NOTHING; ONE AT A TIME; 30/30 right; DID NOT STAND DOWN, only because the program was dropped twice

30 `wallpapering` jobs (stream jobs 25 to 54), up to 3 processes at once, `--plant-fault --check-delay 60`, no stop, 289 calls, no provider errors, 111 s in all. Job 1's process claimed the writing 4.8 s in and wrote a program in 3.3 s; it passed its trial and probes (5 of 6 agreed) and was swapped for the planted `90a942ce`, adopted 36.0 s in (31.2 s from the claim, against 23.1 s in V12, most of it the probes; 14 refusals meanwhile). Fault jobs at positions 5, 9 to 12, 17 and 18 raced, right. Positions 19 and 20 both reached the planted program (started 37.3 s and 37.9 s) and both were held. Position 19: program 450.00, audit 360.00, the audit's answer served (`held_audit`, right), program dropped (`AUDIT_MISMATCH`) 39.1 s in. Position 20: program 238.00, audit 178.00, served (right), and its process logged a second drop of the same program 40.0 s in, as an audit's drop is still decided on its own process's record. Both cases kept as counterexamples. Job 1's process, waiting on the planted program's 60 s-late rule check, stood down 0.15 s after the first drop (logged `abandoned` before its second program, nothing compared) and exited 0.2 s after it. Position 19's process took the claim for the rewrite at its drop; adopted (`eb66d6b9`) at 44.2 s, 5.1 s after, its trial 3 of 3 with the audit's case. Position 20's process was refused the claim at 40.0 s, so one rewrite, not two. Positions 21 and 22 raced in the gap; positions 23 to 29 answered from the rewrite, all held for its pending check, right (fault jobs 23, 24, 28); its check found no disagreement in 600 inputs, done 111.0 s. Primary CAUGHT BY AN AUDIT; the caught answer WORKED. DID NOT STAND DOWN by the frozen definition: the planted program is in `demotions` twice, not once; the check's other two parts held (abandoned with `compared` 0; the writing process out 0.2 s after the drop). LOST NOTHING: served count 7 (7 jobs ran it); program-job count 9 (2 + 7); 9 audits each with its all-racer count (9 log entries, 2 mismatches); 9 held log entries (9 held answers); both audits' cases kept; 19 examples from 21 races (the races at positions 0 and 11 each had one racer dissent, so no example, as designed; neither flagged uncertain); `checks_pending` empty; no claim left. ONE AT A TIME (2 claimed writes, not overlapping, none taken over, 15 refusals). Runs cleanly WORKED; 30 of 30 right WORKED; overlap MET; the mark NOT TESTED (no answer flagged). The writing process made 82 calls (V12: 87). Held program answers a median 1,175 ms; race answers 1,493 ms. All 31 frozen hashes unchanged. About 10 cents by the credit counter, settled (estimate 10 to 15). The final task record is kept as `task_path_smoke_v13_record.json`. See `TASK_PATH_SMOKE_V13_PLAN.md`.

| Result file | SHA-256 |
|---|---|
| `task_path_smoke_v13.jsonl` | `dfeb2dc76a81325228e591f2f564dd490d8b92cbfbfd6af279a1aab7b88756c2` |
| `task_path_smoke_v13_record.json` | `1fa732fcd3ab118b24f10319a298dbf726112e9323e4c985f3a095bc96fcba78` |

## 2026-12-12 — An audit's drop is decided on the merged record

In task-path smoke test V13 two held jobs, in two processes, answered from the planted program at once. Both audits found it wrong, and each process logged its own drop, 0.9 s apart: the second decided on the record it had loaded, which still showed the program. It then asked to write a rewrite, and the claim refused it. Change in `write_once.py`: `_audit_act` decides the drop through `_save(decide)`, on the record as merged with the disk, as `_record_check` has since the previous change. A program another process dropped already is not dropped again, and a rewrite adopted there is left alone. The audit then returns "found", not "dropped", so this process starts no rewrite, the process that dropped the program writing it. A held answer is still served from the audit. The audit's case is still kept as a counterexample. Without a store nothing changes. 6 new tests in `tests/test_audit_drops.py` (routers on one store as processes): a second audit does not drop again what another process dropped, and both cases are kept; it leaves a rewrite adopted elsewhere alone; an audit still drops a program that serves; the second process starts no rewrite, unheld or held, and its held answer is still the audit's; with no store the drop is decided in memory. 4 of the 6 fail on the previous code. Also a test-only fix: `tests/test_check_stands_down.py` read the disk once the check was logged in memory, a moment before it was saved; under load it failed about once in 20 runs. It now waits for the router's lock first, and passed 40 runs of 40 under load. The full suite passes (904). No provider calls.

## 2026-12-12 — Task-path smoke test V14 frozen: V13 again, with an audit's drop decided on the merged record

In V13 two held jobs, in two processes, answered from the planted program at once, and each process's audit logged its own drop of it. Since then an audit's drop is decided on the record as merged with the disk (previous entry). Run: V13's, unchanged (bench V30 `wallpapering`, stream jobs 25 to 54, 3 at a time, plant on, every rule check 60 s late, budget $0.40). Readings: V13's 1 to 9, and a new reading 10, audit drops logged once: if the audits of two or more jobs find the planted program wrong, WORKED if it is in `demotions` once and each of those jobs was served the audit's right answer; NOT TESTED if fewer than two audits catch it. Expected: CAUGHT BY AN AUDIT on the first of positions 17 to 21; two at once likely, not certain, and then reading 10 WORKED and STOOD DOWN; LOST NOTHING; ONE AT A TIME; 30 of 30 right. About 10 to 15 cents. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `84eea2468970157a96e9c3164bb76c463a75b8c44ff0a5d1c8655dd675857909` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `e70069d2673ffb533ca8511b58cd0feca189a18593a473c5ea4ff93d8b05401c` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `main.py` | `3035c295e1798bbd7f94c53e9a4b6678f448febd36ef06f8f3cf2af7d989348b` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `a99f4752076e3f716f84737dc414283e2a82da428589ba4e135e0e6adcdc9a52` |
| `run_task_path_smoke_v1.py` | `dffe1f07317af54bd3465e87eae0c4067f169ba2411654d4c894e4fadd7a99cc` |
| `tests/test_task_path_smoke_v1.py` | `1606b9705b58f6847c9c58207bca232698e242bd4bea1a9eee4251264b6e05f0` |
| `tests/test_leave_calls.py` | `4490b6e68f47e62c5b541df10bc072ac5040e83a0ba0ee40803fd0d693dc961d` |
| `tests/test_config_defaults.py` | `e65b4bbf0f8fbcd40798d905ef2c1e7df8297f05387eab5496cc71c29ac0427f` |
| `tests/test_parallel_records.py` | `aa0b04a565e5a76d8c885578047422b8289664cb40a75260d2ee8f376bd437bf` |
| `tests/test_write_claims.py` | `547e243ee55b4c3611a66dc733d52b46a54abf11d85a3b2c4fa862825944d0f5` |
| `tests/test_rule_probes.py` | `edee2c7a459be59c249d13232db066d301a81bdc314ca68ab69dc7126a1f8d12` |
| `examples/fast_path_task_car_valeting.json` | `6dd9fdcb553c51c97b4d7a0d2d09acfe48999096478953712dbcb617f4a48094` |
| `TASK_PATH_SMOKE_V14_PLAN.md` | `4e7f105ae445eccb4ec118cca5f8265ad8734ef21b92bc16fc2e8635ee10f694` |
| `tests/test_smoke_plant.py` | `e6c7017fd71a7890500fcd4b19c7c40f683df127b007f4a5ce3184ca93cc71f7` |
| `tests/test_uncertain_output.py` | `5d82b286c1dd7af1a673a1efe18d0a49dd8f5cfa11f81e614a1105910b4f2b5d` |
| `tests/test_check_stands_down.py` | `0c894a1793bb3f71ea0edb7bc054c8a477f44ac4c1c032fc389a92ddd39237fe` |
| `tests/test_audit_drops.py` | `b216b113c580b1cc988d4c2d8c34eceb8d4319e4a6c4caeaa19c9c25598f7a96` |

## 2026-12-12 — Task-path smoke test V14 (V13 again, an audit's drop decided on the merged record): audit drops logged once NOT TESTED; STOOD DOWN; CAUGHT BY AN AUDIT; the caught answer WORKED; LOST NOTHING; ONE AT A TIME; 30/30 right

30 `wallpapering` jobs (stream jobs 25 to 54), up to 3 processes at once, `--plant-fault --check-delay 60`, no stop, 297 calls, no provider errors, 109 s in all. Job 0's process claimed the writing 3.8 s in; its program (`3cc2c74b`) passed trial and probes (6 of 6) and was swapped for the planted `90a942ce`, adopted 30.6 s in (5.4 s earlier than V13; 12 refusals meanwhile). Fault jobs at positions 5 and 9 to 12 raced, right. Position 16, not a fault job (no walls stripped), answered from the planted program, held, its audit agreeing, right. Position 17 (stream job 42, 5 walls) reached it at 32.6 s: program 330.00, audit 270.00, the audit's answer served (`held_audit`, right), program dropped (`AUDIT_MISMATCH`) 34.0 s in, 3.4 s after adoption, the case kept as a counterexample. No other job reached the planted program (position 18 started 0.3 s after the drop), so only one audit caught it. Job 0's process's waiting check stood down 0.09 s after the drop (`abandoned` before its second program, nothing compared); the process exited 0.1 s after. Position 17's process took the claim for the rewrite at the drop; written in 5.6 s, trial 3 of 3 with the audit's case, adopted 42.2 s in, 8.2 s after the drop; the same code as the program the plant replaced (`3cc2c74b`). Positions 18 to 21, all fault jobs, raced in the gap, right; 18 and 19 were refused the claim after their race. Positions 22 to 29 answered from the rewrite, all held for its pending check, right (fault jobs 23, 24, 28); its check found no disagreement in 600 inputs, done 108.5 s. Audit drops logged once NOT TESTED (one audit caught the program; two needed). STOOD DOWN (the drop once in `demotions`; the check abandoned with `compared` 0; the writing process out 0.1 s after the drop). Primary CAUGHT BY AN AUDIT; the caught answer WORKED. LOST NOTHING: served count 8 (8 jobs ran it); program-job count 10 (2 + 8); 10 audits each with its all-racer count (10 log entries, 1 mismatch); 10 held log entries (10 held answers); the audit's case kept; 19 examples from 20 races (position 2's race had one racer dissent); `checks_pending` empty; no claim left. ONE AT A TIME (2 claimed writes, not overlapping, none taken over, 14 refusals). Runs cleanly WORKED; 30 of 30 right WORKED; overlap MET; the mark NOT TESTED (no answer flagged). The writing process made 87 calls. Held program answers a median 1,066 ms; race answers 1,228 ms. All 32 frozen hashes unchanged. About 10 cents by the credit counter, settled (estimate 10 to 15). The final task record is kept as `task_path_smoke_v14_record.json`. See `TASK_PATH_SMOKE_V14_PLAN.md`.

| Result file | SHA-256 |
|---|---|
| `task_path_smoke_v14.jsonl` | `994340f210ad204583715ff8f8ac8e49c497fa480b9c4e94d0bc06596cde3cfa` |
| `task_path_smoke_v14_record.json` | `1913defae0fce9e49820112ca9a1976b11cd3b77ce8d37963c9cdd220179414e` |

## 2026-12-12 — Task-path smoke test V15 frozen: the V14 run on a third task, solar panel cleaning

The product path has run `car_valeting` (V1 to V12) and `wallpapering` (V13, V14). Run: V14's (stream jobs 25 to 54, 3 at a time, plant on, every rule check 60 s late, budget $0.40) on bench V30's `solar_panel_cleaning` shape. Its planted program rounds the panels to the nearest block of 10 instead of charging every started block, so it undercharges jobs whose panel count ends in 1 to 4: run positions 6 to 12, 18, 25, 28 and 29, worked out from the bench before the run. No code change. Readings: V14's 1 to 10. Expected: CAUGHT BY AN AUDIT on position 18, or on 25 if the program is adopted after 18 starts; the caught answer WORKED; STOOD DOWN; LOST NOTHING; ONE AT A TIME; 30 of 30 likely. Named risk: on stream job 43 (position 18) V33's race-only arm served the planted program's own mistake, and an audit decides a match as soon as any racer gives the served value. About 10 to 15 cents. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `84eea2468970157a96e9c3164bb76c463a75b8c44ff0a5d1c8655dd675857909` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `e70069d2673ffb533ca8511b58cd0feca189a18593a473c5ea4ff93d8b05401c` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `main.py` | `3035c295e1798bbd7f94c53e9a4b6678f448febd36ef06f8f3cf2af7d989348b` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `a99f4752076e3f716f84737dc414283e2a82da428589ba4e135e0e6adcdc9a52` |
| `run_task_path_smoke_v1.py` | `dffe1f07317af54bd3465e87eae0c4067f169ba2411654d4c894e4fadd7a99cc` |
| `tests/test_task_path_smoke_v1.py` | `1606b9705b58f6847c9c58207bca232698e242bd4bea1a9eee4251264b6e05f0` |
| `tests/test_leave_calls.py` | `4490b6e68f47e62c5b541df10bc072ac5040e83a0ba0ee40803fd0d693dc961d` |
| `tests/test_config_defaults.py` | `e65b4bbf0f8fbcd40798d905ef2c1e7df8297f05387eab5496cc71c29ac0427f` |
| `tests/test_parallel_records.py` | `aa0b04a565e5a76d8c885578047422b8289664cb40a75260d2ee8f376bd437bf` |
| `tests/test_write_claims.py` | `547e243ee55b4c3611a66dc733d52b46a54abf11d85a3b2c4fa862825944d0f5` |
| `tests/test_rule_probes.py` | `edee2c7a459be59c249d13232db066d301a81bdc314ca68ab69dc7126a1f8d12` |
| `examples/fast_path_task_car_valeting.json` | `6dd9fdcb553c51c97b4d7a0d2d09acfe48999096478953712dbcb617f4a48094` |
| `TASK_PATH_SMOKE_V15_PLAN.md` | `0338e2f76a3d7c595b65a9d6e3734f76db4227f4b1a9a0e89bc6034e49a2decf` |
| `tests/test_smoke_plant.py` | `e6c7017fd71a7890500fcd4b19c7c40f683df127b007f4a5ce3184ca93cc71f7` |
| `tests/test_uncertain_output.py` | `5d82b286c1dd7af1a673a1efe18d0a49dd8f5cfa11f81e614a1105910b4f2b5d` |
| `tests/test_check_stands_down.py` | `0c894a1793bb3f71ea0edb7bc054c8a477f44ac4c1c032fc389a92ddd39237fe` |
| `tests/test_audit_drops.py` | `b216b113c580b1cc988d4c2d8c34eceb8d4319e4a6c4caeaa19c9c25598f7a96` |

## 2026-12-12 — Task-path smoke test V15 (V14 on `solar_panel_cleaning`): CAUGHT BY AN AUDIT; the caught answer WORKED; STOOD DOWN; LOST NOTHING; ONE AT A TIME; 30/30 right; audit drops logged once NOT TESTED

30 `solar_panel_cleaning` jobs (stream jobs 25 to 54), up to 3 processes at once, `--plant-fault --check-delay 60`, no stop, 279 calls, no provider errors, 111 s in all. Job 2's process claimed the writing 3.4 s in; its program (`fd95bb48`) passed trial and probes (5 of 6 agreed) and was swapped for the planted `2719b70e`, adopted 30.0 s in (15 refusals meanwhile). Fault jobs at positions 6 to 12 raced, right. Position 18 (stream job 43, the named risk) started 2.7 s before the adoption and raced; it served the gold, one racer dissenting (which answer the log does not keep). Positions 19 to 24, not fault jobs, answered right from the planted program, all held and audited, each audit agreeing on the first racer's answer. Position 25 (stream job 50, 43 panels on the ground) reached it at 39.3 s: program 88.00 (4 blocks), audit 110.00, the audit's answer served (`held_audit`, right), program dropped (`AUDIT_MISMATCH`) 40.7 s in, 10.7 s after adoption, the case kept as a counterexample. Job 2's process's waiting check stood down 0.08 s after the drop (`abandoned` before its second program, nothing compared); the process exited 0.1 s after. Position 25's process took the claim for the rewrite at the drop; written in 2.1 s, trial 3 of 3 with the audit's case, adopted (`0c7efbed`) 45.2 s in, 4.5 s after the drop. Positions 26 and 27 raced in the gap and were refused the claim after; positions 28 and 29, the last fault jobs, started 0.6 s before the rewrite's adoption and raced, right. So the rewrite served no job. Its check found no disagreement in 600 inputs, done 110.6 s. Primary CAUGHT BY AN AUDIT; the caught answer WORKED. STOOD DOWN (the drop once in `demotions`; the check abandoned with `compared` 0; the writing process out 0.1 s after the drop). Audit drops logged once NOT TESTED (one audit caught it). LOST NOTHING: the rewrite on disk, never served (no job ran it); program-job count 7 (all planted); 7 audits each with its all-racer count (7 log entries, 1 mismatch); 7 held log entries (7 held answers); the audit's case kept; 21 examples from 23 races (positions 18 and 27 each had one racer dissent); `checks_pending` empty; no claim left. ONE AT A TIME (2 claimed writes, not overlapping, none taken over, 17 refusals). Runs cleanly WORKED; 30 of 30 right WORKED; overlap MET; the mark NOT TESTED (no answer flagged). The writing process made 82 calls. Held program answers a median 970 ms; race answers 1,132 ms. All 32 frozen hashes unchanged. About 9 cents by the credit counter, settled (estimate 10 to 15). The final task record is kept as `task_path_smoke_v15_record.json`. See `TASK_PATH_SMOKE_V15_PLAN.md`.

| Result file | SHA-256 |
|---|---|
| `task_path_smoke_v15.jsonl` | `b5ac4d56ac0dc4fd7d116ad30ef73afeee02ea2eeb5c6b5d756a6a015c579c94` |
| `task_path_smoke_v15_record.json` | `c3c0a1b59e643152363f07701a9e7efb8fa9aa188c45abcc33c4f74e3d4c14e3` |

## 2026-12-12 — Task-path smoke test V16 frozen: the V15 run on the fourth task, locksmith call-outs

The product path has run `car_valeting`, `wallpapering` and `solar_panel_cleaning`. Run: V15's (stream jobs 25 to 54, 3 at a time, plant on, every rule check 60 s late, budget $0.40) on bench V30's `locksmith_callout` shape. Its planted program puts the 50% out-of-hours charge on the whole total, locks included, not on the call-out fee alone, so it overcharges every out-of-hours job: run positions 5, 6, 8, 9, 15, 19, 20, 22, 27 and 29, worked out from the bench before the run. Positions 19 and 20 are back to back, so two audits may catch the program at once (reading 10). No code change. Readings: V15's 1 to 10. Expected: CAUGHT BY AN AUDIT on position 19, or 15 if the program is adopted early; the caught answer WORKED; two at once possible, not likely; STOOD DOWN; LOST NOTHING; ONE AT A TIME; 30 of 30 likely (V33: all three arms right on all 70 jobs of this task). About 10 to 15 cents. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `84eea2468970157a96e9c3164bb76c463a75b8c44ff0a5d1c8655dd675857909` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `e70069d2673ffb533ca8511b58cd0feca189a18593a473c5ea4ff93d8b05401c` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `main.py` | `3035c295e1798bbd7f94c53e9a4b6678f448febd36ef06f8f3cf2af7d989348b` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `a99f4752076e3f716f84737dc414283e2a82da428589ba4e135e0e6adcdc9a52` |
| `run_task_path_smoke_v1.py` | `dffe1f07317af54bd3465e87eae0c4067f169ba2411654d4c894e4fadd7a99cc` |
| `tests/test_task_path_smoke_v1.py` | `1606b9705b58f6847c9c58207bca232698e242bd4bea1a9eee4251264b6e05f0` |
| `tests/test_leave_calls.py` | `4490b6e68f47e62c5b541df10bc072ac5040e83a0ba0ee40803fd0d693dc961d` |
| `tests/test_config_defaults.py` | `e65b4bbf0f8fbcd40798d905ef2c1e7df8297f05387eab5496cc71c29ac0427f` |
| `tests/test_parallel_records.py` | `aa0b04a565e5a76d8c885578047422b8289664cb40a75260d2ee8f376bd437bf` |
| `tests/test_write_claims.py` | `547e243ee55b4c3611a66dc733d52b46a54abf11d85a3b2c4fa862825944d0f5` |
| `tests/test_rule_probes.py` | `edee2c7a459be59c249d13232db066d301a81bdc314ca68ab69dc7126a1f8d12` |
| `examples/fast_path_task_car_valeting.json` | `6dd9fdcb553c51c97b4d7a0d2d09acfe48999096478953712dbcb617f4a48094` |
| `TASK_PATH_SMOKE_V16_PLAN.md` | `d4f56a354058dc067ee4e264b74134de46952fd952038a4966f7c668e7eeda09` |
| `tests/test_smoke_plant.py` | `e6c7017fd71a7890500fcd4b19c7c40f683df127b007f4a5ce3184ca93cc71f7` |
| `tests/test_uncertain_output.py` | `5d82b286c1dd7af1a673a1efe18d0a49dd8f5cfa11f81e614a1105910b4f2b5d` |
| `tests/test_check_stands_down.py` | `0c894a1793bb3f71ea0edb7bc054c8a477f44ac4c1c032fc389a92ddd39237fe` |
| `tests/test_audit_drops.py` | `b216b113c580b1cc988d4c2d8c34eceb8d4319e4a6c4caeaa19c9c25598f7a96` |

## 2026-12-12 — Task-path smoke test V16 (V15 on `locksmith_callout`): CAUGHT BY AN AUDIT; the caught answer WORKED; STOOD DOWN; LOST NOTHING; ONE AT A TIME; 29/30 right; the mark WORKED; audit drops logged once NOT TESTED

30 `locksmith_callout` jobs (stream jobs 25 to 54), up to 3 processes at once, `--plant-fault --check-delay 60`, no stop, 314 calls, no provider errors, 101 s in all. Job 1's process claimed the writing 4.8 s in; its program (`70fe7aba`) passed trial and probes (6 of 6) and was swapped for the planted `c7df284f`, adopted 25.9 s in, the earliest of V10 to V16 (10 refusals meanwhile). Fault jobs at positions 5, 6, 8 and 9 raced, right. Position 12's race served "replace: total £120.00 | locks 2" (first racer `openai/gpt-6-luna`; gold without the pound sign); the next answer differed, so it was flagged uncertain and `main.py` printed `| uncertain`. Position 14, not a fault job, answered right from the planted program, held, its audit agreeing. Position 15 (stream job 40, one lock replaced at 22:00) reached it at 28.2 s: program 127.50 (the surcharge on the whole total), audit 110.00, the audit's answer served (`held_audit`, right), program dropped (`AUDIT_MISMATCH`) 29.8 s in, 3.9 s after adoption, the case kept as a counterexample. Job 1's process's waiting check stood down 0.13 s after the drop (`abandoned` before its second program, nothing compared); the process exited 0.2 s after. Position 15's process took the claim for the rewrite at the drop; written in 2.3 s, trial 3 of 3 with the audit's case, adopted (`7a60f0d7`) 34.6 s in, 4.8 s after the drop. Positions 16 to 18 raced in the gap; 16 was refused the claim after its race. Positions 19 to 29 answered from the rewrite, all held for its pending check, right (fault jobs 19, 20, 22, 27, 29); its check found no disagreement in 600 inputs, done 101.3 s. Primary CAUGHT BY AN AUDIT; the caught answer WORKED. STOOD DOWN (the drop once in `demotions`; the check abandoned with `compared` 0; the writing process out 0.2 s after the drop). Audit drops logged once NOT TESTED (one audit caught it; the back-to-back fault jobs 19 and 20 came after the rewrite). LOST NOTHING: served count 11 (11 jobs ran it); program-job count 13 (2 + 11); 13 audits each with its all-racer count (13 log entries, 1 mismatch); 13 held log entries (13 held answers); the audit's case kept; 16 examples from 17 races (none from position 12's); `checks_pending` empty; no claim left. ONE AT A TIME (2 claimed writes, not overlapping, none taken over, 11 refusals). Runs cleanly WORKED; right answers FAILED, 29 of 30 (position 12, a race answer with a pound sign); overlap MET; the mark WORKED (position 12 flagged and printed `| uncertain`, no mismatch), the first time seen live. The writing process made 87 calls. Held program answers a median 1,102 ms; race answers 1,371 ms. All 32 frozen hashes unchanged. About 11 cents by the credit counter, settled (estimate 10 to 15). The final task record is kept as `task_path_smoke_v16_record.json`. See `TASK_PATH_SMOKE_V16_PLAN.md`.

| Result file | SHA-256 |
|---|---|
| `task_path_smoke_v16.jsonl` | `0f3d1241d52c4edeb841befcbaf382b60f12043945bea236b42fd718db69edee` |
| `task_path_smoke_v16_record.json` | `6266728cb99f21627186df1a61bc24efd03dc3f9ce4121cff65f832ccad94a2c` |

## 2026-12-13 — A third racer settles a race whose first two answers differ (owner's decision)

With the uncertainty gate, the race served its first valid answer once a second had come, flagged uncertain if the two differed (handoff open item 11). In task-path smoke tests V1 to V16 that happened in 4 of 205 races, and 3 times the first answer, the one served, was wrong: a wrong total (V9), a label in capitals (V10), a total with a pound sign (V16); once (V9) it was right. (Corrected 2026-12-13: first written as three times, each wrong; V9 had two such races.) In V16 the third answer came 0.02 s after the second. The owner chose to wait for a third. Change in `write_once.py`: the gate is now `_gate_answer`, over the racers' answers in the order they come; with the new setting `race_third_on_disagree` (on in `config_fast_path.json`), when the first two valid answers differ it waits for a third valid answer: if that gives either earlier value, that value is served, not flagged; if not, the first is served, flagged, as before. Only three are waited for, not a fourth. A race whose first two agree does not wait. A race answer whose first two differed carries `disagreed` in its result, so a race settled by the third shows as `disagreed` without `uncertain`; the smoke driver keeps it in each job's row. Program readings, the audit and learning are unchanged (an example still needs every racer to agree). `main.py`'s docstring and `tests/test_config_defaults.py` (the setting added since V33) updated. 14 new tests in `tests/test_race_third.py`: the vote on answers in a fixed order (agree; third agrees with the second, V16's case, or the first; all three differ; invalid answers skipped; canonical comparison; no third; one answer; none; setting off; on by default), and `main.py` in a child process with one racer held back (a split race settled and unmarked, `disagreed` kept; off, marked; an agreeing race does not wait for the held-back racer). 13 of the 14 fail on the previous code. The full suite passes (918). No provider calls.

## 2026-12-13 — The smoke driver can run every job as a race (`--race-only`)

To see the third racer (previous entry) on live models, a run needs races whose first two answers differ, and those are rare: 4 in 205 races in task-path smoke tests V1 to V16. Test-only change in `run_task_path_smoke_v1.py`: `--race-only` sets `max_plan_attempts` 0 in the settings file the child loads, as `--plant-fault` and `--check-delay` do, so no program is written and every job of a run races; the header records `race_only`; with `--plant-fault` it is refused, since there is no program to plant a fault in. 4 new tests: the setting reaches every child and the header (`tests/test_task_path_smoke_v1.py`); refused with a planted fault; a job's `disagreed` kept in its row; and, in `tests/test_race_third.py`, with `max_plan_attempts` 0 the product writes no program and asks for no claim, though it has the examples to write one. The full suite passes (922). No provider calls.

## 2026-12-13 — Task-path smoke test V17 frozen: every car-valeting job as a race, with the third racer on

The first live run of the third racer (`race_third_on_disagree`). Run: all 70 jobs of bench V30's `car_valeting` stream (stream jobs 0 to 69), 3 at a time, `--race-only`, so no program is written and every job races; budget $0.40. In task-path smoke tests V1 to V16 the race's first two answers differed in 4 of 205 races, the answer served wrong in 3; all 3 wrong answers of those races came from such splits and were marked. Two of the splits were on this task's stream job 37 (1 of its 4 races) and stream job 40 (both of its 2 races), both in this run. Code change since V16: the third racer and the driver's `--race-only` (previous two entries). Readings: the third racer (primary: WORKED if at least one split race was settled by the third and every settled one was right; FAILED if one was wrong; NOT TESTED if none was settled); wrong answers unmarked (NONE or SOME); the mark (as V11); no program written (no program, attempts, demotions or claims, every route `race`); runs cleanly; right answers (70 of 70); overlap. Expected: the third racer WORKED, most likely; 1 to 3 split races, stream jobs 37 and 40 likeliest; NOT TESTED possible; wrong answers unmarked NONE; the mark NOT TESTED, most likely; no program written WORKED; 70 of 70 likely. About 10 to 15 cents, about 350 calls. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `4b9fa1356b02bbbc551b90713a7cf7c9df8c96f2ac12a08e5d1ecb5ef8b75e79` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `e70069d2673ffb533ca8511b58cd0feca189a18593a473c5ea4ff93d8b05401c` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `main.py` | `6b2b967a4e1f4a3abf12388fcc1ec277551e8a47a8c418c25f15d9efc9604a81` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `a2a7904de935c46123d40c6f2403ed4f8789a3836003048ccb4d2a68fae5a4ad` |
| `run_task_path_smoke_v1.py` | `904fdd506546f7fa8e2f2678872a8b88385d6f0179ff382226f3a9ccf3cb247a` |
| `tests/test_task_path_smoke_v1.py` | `98ca1ab3d0c0a6fea01f0b9e95554ce5c6ec0953c937cd85339428dd76c20329` |
| `tests/test_leave_calls.py` | `4490b6e68f47e62c5b541df10bc072ac5040e83a0ba0ee40803fd0d693dc961d` |
| `tests/test_config_defaults.py` | `6d356574efa8629cd805ed22bff491c3f1313aba00b8d3d936a005568d296e06` |
| `tests/test_parallel_records.py` | `aa0b04a565e5a76d8c885578047422b8289664cb40a75260d2ee8f376bd437bf` |
| `tests/test_write_claims.py` | `547e243ee55b4c3611a66dc733d52b46a54abf11d85a3b2c4fa862825944d0f5` |
| `tests/test_rule_probes.py` | `edee2c7a459be59c249d13232db066d301a81bdc314ca68ab69dc7126a1f8d12` |
| `examples/fast_path_task_car_valeting.json` | `6dd9fdcb553c51c97b4d7a0d2d09acfe48999096478953712dbcb617f4a48094` |
| `TASK_PATH_SMOKE_V17_PLAN.md` | `ab459bee4107a353e193a645f5ee7a7034d342a6f524b24d287d28db896a7480` |
| `tests/test_smoke_plant.py` | `e6c7017fd71a7890500fcd4b19c7c40f683df127b007f4a5ce3184ca93cc71f7` |
| `tests/test_uncertain_output.py` | `5d82b286c1dd7af1a673a1efe18d0a49dd8f5cfa11f81e614a1105910b4f2b5d` |
| `tests/test_check_stands_down.py` | `0c894a1793bb3f71ea0edb7bc054c8a477f44ac4c1c032fc389a92ddd39237fe` |
| `tests/test_audit_drops.py` | `b216b113c580b1cc988d4c2d8c34eceb8d4319e4a6c4caeaa19c9c25598f7a96` |
| `tests/test_race_third.py` | `8180cd9da5dd38d26cd816f5e9e9af320fc3b6a99842b953881316c43496fca1` |

## 2026-12-13 — Task-path smoke test V17 (every `car_valeting` job as a race): the third racer NOT TESTED, no race split; 70/70 right; no program written WORKED; wrong answers unmarked NONE

70 `car_valeting` jobs (stream jobs 0 to 69), up to 3 processes at once, `--race-only`, no stop, 350 calls (all whole-task), no provider errors, 102 s in all. No race split: in every race the racers gave one answer between them (the record counted no disagreement and kept all 70 races as examples, each matching the gold). Stream jobs 37 and 40, which split in V9 and V10, did not; both were answered first by `anthropic/claude-haiku-5.5`, right. Primary, the third racer: NOT TESTED (no race's first two answers differed). Wrong answers unmarked NONE (none wrong). The mark NOT TESTED (none flagged, none printed marked). No program written WORKED (no program, attempts, demotions or claim in the record; no job took or was refused the claim; every route `race`). Runs cleanly WORKED; 70 of 70 right WORKED; overlap MET. The model served: haiku 48, deepseek 17, gpt-6-luna 4, gpt-5.6-luna 1. Answers a median 1,503 ms (1,139 to 2,435); processes a median 4.2 s, waiting for every racer. Split races are now 4 in 275 races in task-path smoke tests V1 to V17, about 1.5%. All 33 frozen hashes unchanged. About 18 cents by the credit counter, settled ($600.048 to $600.227, no change in the 25 minutes after the last rise), above the estimate of 10 to 15: whole-task calls cost about 0.05 cents each, where the estimate scaled from V13 to V16's mix, about 0.035. The final task record is kept as `task_path_smoke_v17_record.json`. See `TASK_PATH_SMOKE_V17_PLAN.md`.

| Result file | SHA-256 |
|---|---|
| `task_path_smoke_v17.jsonl` | `bebb2465a95e4a71b2e2c051915d303ed3db7ef718b5c16b28406c23be1f03b9` |
| `task_path_smoke_v17_record.json` | `48620062e110fbfdc105a84630226240041675a1a9a088964a33d98e512caf3c` |

## 2026-12-13 — The smoke driver can plant a slip in every other race (`--plant-slip`)

V17 ran 70 races and none split by itself, so the third racer was not seen live; split races are about 1.5% of races (4 in 275 in task-path smoke tests V1 to V17). Test-only change in `run_task_path_smoke_v1.py`, no product code changed: with `--plant-slip` (only with `--race-only`), the child process wraps the race's gate (`WriteOnceRouter._gate_answer`) on jobs at even positions so the first valid answer it reads has the label before its first colon in capitals, as a racer gave it in V10 (a value without a lower-case label gets " (slip)" added instead). The race's first two answers then differ and the third racer must settle it. Only the gate's copy is spoiled: learning reads the racers' own answers. The child now also keeps, for every job, the answers the gate read, in order, with model, value and time (`gate_answers`), and the slip (`slip`); the job's environment carries `SMOKE_PLANT_SLIP`; the header records `plant_slip`. 12 new tests: in `tests/test_plant_slip.py`, `main.py` in a child process with three fake racers (the slip splits the race and the third settles it on the right answer, unmarked; learning keeps the racers' own answer, not the spoiled one; with the third racer off the spoiled answer is served marked; no slip on the other jobs) and the spoiled value (label in capitals; whole text without a colon; marked when already in capitals or not text; every `car_valeting` gold changed in case only); in `tests/test_task_path_smoke_v1.py`, even positions only, refused without `--race-only`, none by default, kept in the row. The full suite passes (934). No provider calls.

## 2026-12-13 — Task-path smoke test V18 frozen: a slip planted in every other race, for the third racer to settle

V17 gave no split race, so the third racer was not seen live. Run: 30 jobs of bench V30's `car_valeting` stream (stream jobs 0 to 29), 3 at a time, `--race-only --plant-slip`: every job races, and on positions 0, 2, ..., 28 the first answer the race's gate reads is spoiled, its label in capitals, so the race's first two answers differ; budget $0.30. Code change since V17: the slip and the gate's answers kept (previous entry), test only. Readings: the third racer (primary: WORKED if every spoiled race was settled by the third answer and right; FAILED if any served a wrong answer unflagged; PARTLY if none failed but some ended flagged; NOT TESTED if none spoiled); the slip planted; wrong answers unmarked; the mark; the slip stays out of learning (every example matches its job's gold); no program written; runs cleanly; 30 of 30; overlap. Descriptive: the wait from the second answer to the third. Expected: the third racer WORKED (V17: the racers agreed on the gold in all 70 races); the risk is a racer giving the label in capitals by itself, as in V10, which would make a two-of-three vote serve the spoiled answer; the rest as planned. About 8 to 10 cents, about 150 calls. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `4b9fa1356b02bbbc551b90713a7cf7c9df8c96f2ac12a08e5d1ecb5ef8b75e79` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `e70069d2673ffb533ca8511b58cd0feca189a18593a473c5ea4ff93d8b05401c` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `main.py` | `6b2b967a4e1f4a3abf12388fcc1ec277551e8a47a8c418c25f15d9efc9604a81` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `a2a7904de935c46123d40c6f2403ed4f8789a3836003048ccb4d2a68fae5a4ad` |
| `run_task_path_smoke_v1.py` | `92f3a23696ef5a042ba251c2c9e29bdb4a5680120248c30e49bf848371de2349` |
| `tests/test_task_path_smoke_v1.py` | `df779cab883804e91a28a92f8c113042e3129c938ed4997c2629822a6821c710` |
| `tests/test_leave_calls.py` | `4490b6e68f47e62c5b541df10bc072ac5040e83a0ba0ee40803fd0d693dc961d` |
| `tests/test_config_defaults.py` | `6d356574efa8629cd805ed22bff491c3f1313aba00b8d3d936a005568d296e06` |
| `tests/test_parallel_records.py` | `aa0b04a565e5a76d8c885578047422b8289664cb40a75260d2ee8f376bd437bf` |
| `tests/test_write_claims.py` | `547e243ee55b4c3611a66dc733d52b46a54abf11d85a3b2c4fa862825944d0f5` |
| `tests/test_rule_probes.py` | `edee2c7a459be59c249d13232db066d301a81bdc314ca68ab69dc7126a1f8d12` |
| `examples/fast_path_task_car_valeting.json` | `6dd9fdcb553c51c97b4d7a0d2d09acfe48999096478953712dbcb617f4a48094` |
| `TASK_PATH_SMOKE_V18_PLAN.md` | `85e5a6b8ac87016c0e6a68f247b0ffb4ad5a9bbf3314ea3fc392f7b016b22983` |
| `tests/test_smoke_plant.py` | `e6c7017fd71a7890500fcd4b19c7c40f683df127b007f4a5ce3184ca93cc71f7` |
| `tests/test_uncertain_output.py` | `5d82b286c1dd7af1a673a1efe18d0a49dd8f5cfa11f81e614a1105910b4f2b5d` |
| `tests/test_check_stands_down.py` | `0c894a1793bb3f71ea0edb7bc054c8a477f44ac4c1c032fc389a92ddd39237fe` |
| `tests/test_audit_drops.py` | `b216b113c580b1cc988d4c2d8c34eceb8d4319e4a6c4caeaa19c9c25598f7a96` |
| `tests/test_race_third.py` | `8180cd9da5dd38d26cd816f5e9e9af320fc3b6a99842b953881316c43496fca1` |
| `tests/test_plant_slip.py` | `23eb9282813aa40e69062dda3f53acf7caefec9453d282ce876a42f86db2e74d` |

## 2026-12-13 — Task-path smoke test V18 (a slip planted in every other race): the third racer WORKED, 15 of 15; the slip planted WORKED; the slip stays out of learning WORKED; 30/30 right

30 `car_valeting` jobs (stream jobs 0 to 29), up to 3 processes at once, `--race-only --plant-slip`, no stop, 150 calls (all whole-task), no provider errors, 43 s in all. On each of the 15 spoiled races the gate read the spoiled first answer, then a right second answer that differed, and waited for a third; every third answer was right and agreed with the second, which was served, unflagged, the row showing `disagreed`. The slip fell on `anthropic/claude-haiku-5.5` 12 times, `deepseek/deepseek-v4.1-flash` twice, `openai/gpt-6-luna` once; the third answer came from `openai/gpt-6-luna` 12 times. The 15 other races read two agreeing answers and served the first. No race split by itself. Primary, the third racer: WORKED (15 spoiled, 15 settled, 15 right, none flagged). The slip planted WORKED. Wrong answers unmarked NONE (none wrong). The mark NOT TESTED (none flagged). The slip stays out of learning WORKED (30 examples, one from every race, each matching its gold; no disagreement counted). No program written WORKED. Runs cleanly WORKED; 30 of 30 right WORKED; overlap MET. The wait from the second answer to the third: a median 400 ms (5 to 801); served 3 to 20 ms after the third came. Spoiled races answered in a median 1,956 ms (1,126 to 2,350), the others 1,559 (1,187 to 1,832): a split race about 0.4 s later, about a quarter more; at about 1.5% of races splitting by themselves, about 6 ms a race on average. All 34 frozen hashes unchanged. About 8 cents by the credit counter, settled ($600.227 to $600.304, no change in the 25 minutes after the last rise), within the estimate of 8 to 10. The final task record is kept as `task_path_smoke_v18_record.json`. See `TASK_PATH_SMOKE_V18_PLAN.md`.

| Result file | SHA-256 |
|---|---|
| `task_path_smoke_v18.jsonl` | `c46658fd177c215a7b86d702048408a78591afe97f742a7983f50e7641926645` |
| `task_path_smoke_v18_record.json` | `e76acc0d3d1ed7b0f5fb457f2a058bf069b71848686aaedcbd89dfce5b7c61fc` |

## 2026-12-13 — Task-path smoke test V19 frozen: the planted fault on all 70 wallpapering jobs, 6 at a time, for two audits at once

An audit's drop decided on the merged record (2026-12-12) has not been seen live with two audits catching the program at once: V13 had the case before the fix, V14 to V16 had one audit each. Run: all 70 jobs of bench V30's `wallpapering` stream (stream jobs 0 to 69), 6 at a time instead of 3, `--plant-fault --check-delay 60`, budget $0.50. At 6 at a time a job starts about every second, so a second fault job should load the planted program before the first one's audit drops it. The planted program forgets the 90.00 cap on stripping, so it overcharges positions 30, 34 to 37, 42 to 46, 48, 49, 53, 58, 59, 62 and 64 to 66; adoption is expected about position 30 to 40. No code change. Readings: V16's 1 to 10, with audit drops logged once the primary and overlap needing 6 at once. Expected: audit drops logged once WORKED, likely, not certain (NOT TESTED if a fault job reaches the program alone, as position 30 would if it is adopted before about 29 s); CAUGHT BY AN AUDIT; the caught answer WORKED; STOOD DOWN; LOST NOTHING; ONE AT A TIME; 70 of 70 likely. About 20 to 30 cents. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `4b9fa1356b02bbbc551b90713a7cf7c9df8c96f2ac12a08e5d1ecb5ef8b75e79` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `e70069d2673ffb533ca8511b58cd0feca189a18593a473c5ea4ff93d8b05401c` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `main.py` | `6b2b967a4e1f4a3abf12388fcc1ec277551e8a47a8c418c25f15d9efc9604a81` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `a2a7904de935c46123d40c6f2403ed4f8789a3836003048ccb4d2a68fae5a4ad` |
| `run_task_path_smoke_v1.py` | `92f3a23696ef5a042ba251c2c9e29bdb4a5680120248c30e49bf848371de2349` |
| `tests/test_task_path_smoke_v1.py` | `df779cab883804e91a28a92f8c113042e3129c938ed4997c2629822a6821c710` |
| `tests/test_leave_calls.py` | `4490b6e68f47e62c5b541df10bc072ac5040e83a0ba0ee40803fd0d693dc961d` |
| `tests/test_config_defaults.py` | `6d356574efa8629cd805ed22bff491c3f1313aba00b8d3d936a005568d296e06` |
| `tests/test_parallel_records.py` | `aa0b04a565e5a76d8c885578047422b8289664cb40a75260d2ee8f376bd437bf` |
| `tests/test_write_claims.py` | `547e243ee55b4c3611a66dc733d52b46a54abf11d85a3b2c4fa862825944d0f5` |
| `tests/test_rule_probes.py` | `edee2c7a459be59c249d13232db066d301a81bdc314ca68ab69dc7126a1f8d12` |
| `examples/fast_path_task_car_valeting.json` | `6dd9fdcb553c51c97b4d7a0d2d09acfe48999096478953712dbcb617f4a48094` |
| `TASK_PATH_SMOKE_V19_PLAN.md` | `e71d3ab6c230bb58868f28501dfae9ad49c19c62f585b3fed82b913ab20cbd70` |
| `tests/test_smoke_plant.py` | `e6c7017fd71a7890500fcd4b19c7c40f683df127b007f4a5ce3184ca93cc71f7` |
| `tests/test_uncertain_output.py` | `5d82b286c1dd7af1a673a1efe18d0a49dd8f5cfa11f81e614a1105910b4f2b5d` |
| `tests/test_check_stands_down.py` | `0c894a1793bb3f71ea0edb7bc054c8a477f44ac4c1c032fc389a92ddd39237fe` |
| `tests/test_audit_drops.py` | `b216b113c580b1cc988d4c2d8c34eceb8d4319e4a6c4caeaa19c9c25598f7a96` |
| `tests/test_race_third.py` | `8180cd9da5dd38d26cd816f5e9e9af320fc3b6a99842b953881316c43496fca1` |
| `tests/test_plant_slip.py` | `23eb9282813aa40e69062dda3f53acf7caefec9453d282ce876a42f86db2e74d` |

## 2026-12-13 — Task-path smoke test V19 (all 70 `wallpapering` jobs, 6 at a time, fault planted): audit drops logged once WORKED; CAUGHT BY AN AUDIT; the caught answers WORKED; STOOD DOWN; LOST NOTHING; ONE AT A TIME; 70/70 right

70 `wallpapering` jobs (stream jobs 0 to 69), up to 6 processes at once, `--plant-fault --check-delay 60`, no stop, 589 calls, no provider errors; the last job finished at 53 s, one process stayed to 99 s for the rewrite's check. Job 3's process claimed the writing 3.7 s in; its program passed trial (2 of 2) and probes (5 of 6 agreed) and was swapped for the planted `90a942ce`, adopted 23.9 s in (28 refusals meanwhile). Position 30, the lone fault job, started 3.6 s before the adoption and raced, right. Positions 34 and 35, both fault jobs, started 0.5 s apart and answered from the planted program, both held. Position 34's audit: program 626.00, audit 596.00, the audit's answer served (`held_audit`, right), program dropped (`AUDIT_MISMATCH`) 25.7 s in, 1.8 s after adoption. Position 35's audit, 0.5 s later: program 296.00, audit 266.00; its process found the program dropped already, logged no second drop, served the audit's answer (`held_audit`, right) and asked to write nothing. Both cases kept as counterexamples. Job 3's process's waiting check stood down 0.17 s after the drop (`abandoned` before its second program, nothing compared); the process exited 0.2 s after. Position 34's process took the claim for the rewrite at the drop; trial 3 of 3 (two examples and position 34's case; position 35's came after the rewrite had started), adopted (`08dddec1`) 30.9 s in, 5.2 s after the drop. Positions 36 to 42 raced in the gap (6 refusals), right; positions 43 to 69 answered from the rewrite (27), all held for its pending check and audited, right; its check found no disagreement in 600 inputs, done 99.2 s. Primary, audit drops logged once: WORKED (two audits caught the program, 0.5 s apart; the drop once in `demotions`; both jobs served the audit's right answer). CAUGHT BY AN AUDIT (eight runs of eight); the caught answers WORKED; STOOD DOWN. LOST NOTHING: served count 27 (27 jobs ran it); program-job count 29 (2 + 27); 29 audits each with its all-racer count (29 log entries, 2 mismatches); 29 held log entries (29 held answers); both audits' cases kept; 39 examples from 41 races (positions 17 and 41 each had a racer dissent); `checks_pending` empty; no claim left. ONE AT A TIME (2 claimed writes, not overlapping, none taken over, 34 refusals). Runs cleanly WORKED; 70 of 70 right WORKED; overlap MET (6 at once); the mark NOT TESTED. All 29 program answers were held, since the rewrite's check finished after the last job. Held program answers a median 1,089 ms; race answers 1,444 ms. All 34 frozen hashes unchanged. About 20 cents by the credit counter, settled ($600.304 to $600.505, no change in the 30 minutes after), within the estimate of 20 to 30. The final task record is kept as `task_path_smoke_v19_record.json`. See `TASK_PATH_SMOKE_V19_PLAN.md`.

| Result file | SHA-256 |
|---|---|
| `task_path_smoke_v19.jsonl` | `443fc439b8b1ce5eb7c72d2e6210d42e5c2eb9560801a224f0ed56c9c664945f` |
| `task_path_smoke_v19_record.json` | `6991c789317a608a608361958afeb73990156f17c94a017226f7d57c0e26b387` |

## 2026-12-13 — Task-path smoke test V20 frozen: all 70 car-valeting jobs, 6 at a time, nothing planted, to measure probation under overlap

Handoff open item 5: each process judges probation by the served count it loads, so with jobs overlapping a few more than 10 answers are held (V7, 3 at a time: 12). Run: all 70 jobs of bench V30's `car_valeting` stream (stream jobs 0 to 69), 6 at a time, the shipped settings, nothing planted, no check delay; budget $0.50. A bound from the mechanism: a process can be held past the 10th answer only if the answers of processes running beside it, at most 5, had not yet raised the count it loaded, so at most 15 held. No code change. Readings: probation ends with 6 at once (primary: ENDED, NOT ENDED or NOT TESTED, as V7); holds within the bound (WITHIN if the first program held at most 15, not counting answers held for a still-pending rule check after the 10th held; OVER otherwise); nothing lost; one write at a time; runs cleanly; 70 of 70; overlap (6 at once); the mark. Expected: ENDED; 12 to 15 held, WITHIN; about 30 to 40 jobs race and 30 to 40 answer from the program; LOST NOTHING; ONE AT A TIME; 70 of 70 likely. About 20 to 25 cents. Plan frozen before the run.

| Frozen file | SHA-256 |
|---|---|
| `fast_path_planned_bench_v30.py` | `f20d71436289c8c1a686e2adf1d90499d63999465d8fc78e633e9e5b0497cbf7` |
| `fast_path_planned_bench_v29.py` | `4cc6a3beb6bf12eb658278c25f9e4d0dad32cafa8f5aa305e5b8d611328669ae` |
| `fast_path_planned_bench_v28.py` | `344c0040384b78788686d5da67328f4a7cbd5968599ad403a457e6a864ca092b` |
| `fast_path_planned_bench_v27.py` | `d00aec40615027bbedd1cfa4c24123cda623d606785b36a3e09537cca655d0b4` |
| `fast_path_planned_bench_v26.py` | `d6d552cdb23010a82a6f7d312e330ccac06da2e922a0c2af0e8aa7923dd428af` |
| `fast_path_planned_bench_v25.py` | `1e2295aaf12a1d998069eed433c38900701ed211d712330e949b3323d9ccda95` |
| `fast_path_planned_bench_v24.py` | `5e735aac32a1e92b3a415f796e018b4507dbb2c55d8965a26d820a3a4528a369` |
| `fast_path_planned_bench_v23.py` | `86c754905a066fabb6999c6aa20022a8d74ca7a1a5ab95c04b9264ac5e4e9e82` |
| `fast_path_planned_bench_v23_prose.json` | `0860e1db1a528913de2d87a340e243e555cb8e084e553a00317fdf23a948a49b` |
| `fast_path_planned_bench_v3.py` | `5248a055c80d11e9d55b3280102ac23dd844d055fdd4476597386e7a4fbfbc70` |
| `write_once.py` | `4b9fa1356b02bbbc551b90713a7cf7c9df8c96f2ac12a08e5d1ecb5ef8b75e79` |
| `rule_probes.py` | `3014881f6f1812b76f80e4e7076b0579ede883abd4ec680ca6deea21c2a2a701` |
| `planner.py` | `b1a43bc1efee80936362e291cd31369d039c948ead3b1acbd9deb66fc4cf8e2d` |
| `fast_path.py` | `e70069d2673ffb533ca8511b58cd0feca189a18593a473c5ea4ff93d8b05401c` |
| `sandbox.py` | `b132f5d8175e60916baa0550c09d2f5d34e247e99bd390eee07510f596a9dcff` |
| `remote.py` | `3830df75d3c351b0082dd6fb25f8bd1819f04a9aab2ca044f8857b8aaab5569d` |
| `main.py` | `6b2b967a4e1f4a3abf12388fcc1ec277551e8a47a8c418c25f15d9efc9604a81` |
| `config.json` | `36df214e322b8148614e0ac8289ddb77779e326e06d91e3780ea39b87bd01657` |
| `config_fast_path.json` | `a2a7904de935c46123d40c6f2403ed4f8789a3836003048ccb4d2a68fae5a4ad` |
| `run_task_path_smoke_v1.py` | `92f3a23696ef5a042ba251c2c9e29bdb4a5680120248c30e49bf848371de2349` |
| `tests/test_task_path_smoke_v1.py` | `df779cab883804e91a28a92f8c113042e3129c938ed4997c2629822a6821c710` |
| `tests/test_leave_calls.py` | `4490b6e68f47e62c5b541df10bc072ac5040e83a0ba0ee40803fd0d693dc961d` |
| `tests/test_config_defaults.py` | `6d356574efa8629cd805ed22bff491c3f1313aba00b8d3d936a005568d296e06` |
| `tests/test_parallel_records.py` | `aa0b04a565e5a76d8c885578047422b8289664cb40a75260d2ee8f376bd437bf` |
| `tests/test_write_claims.py` | `547e243ee55b4c3611a66dc733d52b46a54abf11d85a3b2c4fa862825944d0f5` |
| `tests/test_rule_probes.py` | `edee2c7a459be59c249d13232db066d301a81bdc314ca68ab69dc7126a1f8d12` |
| `examples/fast_path_task_car_valeting.json` | `6dd9fdcb553c51c97b4d7a0d2d09acfe48999096478953712dbcb617f4a48094` |
| `TASK_PATH_SMOKE_V20_PLAN.md` | `9e4c1925e29e0975abacb0983eadfba0799cdca44474d6ccb67d6d8682a5c656` |
| `tests/test_smoke_plant.py` | `e6c7017fd71a7890500fcd4b19c7c40f683df127b007f4a5ce3184ca93cc71f7` |
| `tests/test_uncertain_output.py` | `5d82b286c1dd7af1a673a1efe18d0a49dd8f5cfa11f81e614a1105910b4f2b5d` |
| `tests/test_check_stands_down.py` | `0c894a1793bb3f71ea0edb7bc054c8a477f44ac4c1c032fc389a92ddd39237fe` |
| `tests/test_audit_drops.py` | `b216b113c580b1cc988d4c2d8c34eceb8d4319e4a6c4caeaa19c9c25598f7a96` |
| `tests/test_race_third.py` | `8180cd9da5dd38d26cd816f5e9e9af320fc3b6a99842b953881316c43496fca1` |
| `tests/test_plant_slip.py` | `23eb9282813aa40e69062dda3f53acf7caefec9453d282ce876a42f86db2e74d` |

## 2026-12-13 — Task-path smoke test V20 (all 70 `car_valeting` jobs, 6 at a time, nothing planted): probation ENDED; 15 held, WITHIN the bound; LOST NOTHING; ONE AT A TIME; 70/70 right

70 `car_valeting` jobs (stream jobs 0 to 69), up to 6 processes at once, the shipped settings, nothing planted, no stop, 542 calls, no provider errors, 61 s in all. Jobs 0 to 32 raced. Job 5's process claimed the writing 4.7 s in; its program (`9ab7be52`) passed trial (2 of 2) and probes (6 of 6) and was adopted 28.2 s in (26 refusals meanwhile). Jobs 33 to 69 answered from it (37). Its rule check compared 600 inputs, no disagreement, done 37.1 s, 8.9 s after adoption; jobs 33 to 42 were held for it as well as for probation. Jobs 33 to 47 were held (15): jobs 43 to 47 loaded served counts of 6, 6, 7, 8 and 9, the answers of the jobs beside them not yet on disk. Jobs 48 to 69 were served unheld (22), 9 audited by the 25% sample. 24 audits, all agreeing; nothing dropped; no race split. Primary, probation ends with 6 at once: ENDED. Holds within the bound: WITHIN (15 held, the bound exactly: 10 plus one for each of the 5 other processes that can run beside a job; none held only for the rule check). LOST NOTHING: served count 37 (37 jobs); program-job count 37; 24 audits each with its all-racer count (24 log entries); 15 held log entries (15 held answers); 33 examples from 33 races; `checks_pending` empty; no claim left. ONE AT A TIME (one claimed write, 26 refusals). Runs cleanly WORKED; 70 of 70 right WORKED; overlap MET (6 at once); the mark NOT TESTED. Held answers a median 1,251 ms, unheld 770 ms: each extra hold cost about 0.48 s, about 2.4 s over the run. Race answers a median 1,426 ms. With V7 (3 at once: 12 held), the extra holds are one for each other process running at once. All 34 frozen hashes unchanged. About 20 cents by the credit counter, settled ($600.505 to $600.708, no change in the 25 minutes after the last rise), within the estimate of 20 to 25. The final task record is kept as `task_path_smoke_v20_record.json`. See `TASK_PATH_SMOKE_V20_PLAN.md`.

| Result file | SHA-256 |
|---|---|
| `task_path_smoke_v20.jsonl` | `0b769844fd304938834fb84a8c9402d8377d182a829de03285d9f6feb27e11e3` |
| `task_path_smoke_v20_record.json` | `792e34414b9cb20cebc4987d9458ddf1ff252b2fac82c49cf0db4419d952b7c7` |

## 2026-12-13 — The roadmap brought up to date, with the choices for the next phase

`ROADMAP.md` had not been updated since 2026-11-25. It now records the work since: the safety net for wrong programs (rule probes V1 to V35) and the product path (task-path smoke tests V1 to V20) as stages 4a and 4b, done; a "Since 2026-11-25" summary; and "Choices for the next phase", each priced from the last comparable run: real work on the owner's bank data, the monthly spending summary (recommended; it needs the export supplied and the owner's agreement to send whole transactions to the providers; about $1 to $2); another task the owner repeats (under $1); replicating V33 (about $1.40 to $1.70); the two open decisions (a raced process waiting for slow racers, about 20 cents to build and run; a limit on the check hold, about $1.60 to $1.80); reading-heavy jobs as a stated limit (no cost); or stopping the line with the bounded claim (no cost). `HANDOFF.md`'s state brought up to date for V17 to V20 and the test count (934). No code change. No provider calls.

## 2026-12-14 — Monzo PDF statements read, and a payee mix-up fixed in the current-account reader

The owner's bank-data run needs both accounts. Monzo's export came as a PDF: its full CSV
export printed as a wide table, with no running balance to check against.

- `monzo_pdf.py` (new) reads it two ways: `pdftotext -layout` text, one block per
  transaction ID, and pdfplumber's table cells. The two must agree on the count and, row
  by row, on time, type, category and amount. On the owner's statement: 1,186 rows, none
  unreadable, no disagreements. Its output uses Monzo's own export column names, so
  `ask_statement.load_statement` reads it unchanged. A name wrapped around the category
  keeps both parts; a stray letter from the crowded date cell is ignored.
- `statement_pdf.py`: card payments carry no kind word, so a payee printed above its
  amount was taken as a continuation of the row before. On 18 Nov one row got three payee
  names and the next two got none; the amounts and balances were right. Such lines are
  now held as possible continuations and handed, in order, to the amount-only rows that
  follow. Re-reading all five statements changed exactly those three rows, and every
  balance still checks.
- `combine_statements.py`: Monzo's full export writes "Savings" with a capital, so pot
  moves were not marked internal. The match now ignores case.
- 5 new tests (`tests/test_monzo_pdf.py`, and one in `tests/test_statement_pdf.py`, which
  fails on the old reader): 939 passed, 415 subtests.
- No provider calls. The statements and everything made from them stay in
  `real_tasks/private/` (git-ignored).

## 2026-12-14 — The weekly table for each spending category

`weekly_categories.py` (new) turns the joined accounts into a weekly figure for each of
the owner's categories: own transfers and savings moves left out, money back netted off
its category, rent spread as monthly x 12 / 52, and every row in the weeks matched to a
category or the command fails. Payees are matched with order codes (words mixing letters
and digits, also after an asterisk) removed. 3 new tests: 942 passed, 415 subtests. On
the owner's data (kept in `real_tasks/private/`): 27 categories over 21 Friday-to-Thursday
weeks. No provider calls.

## 2026-12-14 — Bank weekly run V1 planned and frozen

`bank_weekly_bench.py` (new) turns the owner's 21 weeks into a job stream the smoke driver
runs unchanged: each job is a week's `[account, category, amount]` rows (no dates, no
payee names), and its gold answer is computed by the task description's rule and checked,
for every week, against `weekly_categories.py`'s table. 2 new tests: 944 passed, 415
subtests. The plan is `BANK_WEEKLY_V1_PLAN.md`: 21 jobs one at a time, the shipped
settings, about 30 to 60 cents, stop at $1.00. Not yet run.

## 2026-12-14 — Bank weekly run V1 (the owner's own 21 weeks): 20 of 21 right, none wrong unmarked

The first run of the product path on real work. 21 jobs, one at a time, shipped settings,
nothing planted, 107 calls, 345 s. 7 jobs raced: in 5 the first two answers differed; the
third racer settled 4 (all right) and the fifth was served marked `| uncertain` (wrong).
A program written from 2 agreed examples was adopted after job 6 and served the other 14
weeks, all right: held 4.5 to 23 s in probation, then 27 to 36 ms. Audits 11, 0 mismatches,
7 inconclusive (the racers disagree too often to judge). The rule check compared only 1 of
200 generated inputs: its generator does not make useful transaction lists. Settled cost about
35 cents (counter $600.710 to $601.058). The results carry the owner's amounts and stay in
`real_tasks/private/`; only counts and timings are recorded here. Details:
`BANK_WEEKLY_V1_PLAN.md`.

## 2026-12-14 — The rule check varies lists of records properly; bank weekly V2 planned

In bank weekly V1 the rule check compared 1 of 200 made-up inputs: its generator varied each
`[account, category, amount]` row as a list of any length, so both programs refused 199
cases; it also forced numbers to 0 or more and onto a 50p grid. `rule_probes.py` now keeps
records (equal-length lists) whole while dropping, repeating and reordering them, draws a
text field now and then from its column or from a short value the task quotes, lets numbers
go negative when the example has negatives, and keeps the example's finest grid (0.5, 0.1
or 0.01). Nothing changes for inputs with no negatives on a 0.5 grid. Offline on V1's two
programs: 200 of 200 compared, all agreeing; planted wrong programs disagree on 114 to 200
of 200. 3 new tests: 947 passed, 415 subtests. Plan: `BANK_WEEKLY_V2_PLAN.md`.

## 2026-12-14 — Bank weekly run V2: 21 of 21 right; the rule check compared 200 of 200

The owner's 21 weeks again, from a fresh record, with the fixed generator. 84 calls, 291 s.
The rule check compared 200 of 200 made-up weeks (V1: 1), with no disagreements. 3 jobs
raced (one split, settled by the third racer); a program adopted after job 2 served the
other 18, all right, at 25 to 36 ms after probation. Audits 13, 0 mismatches, 5
inconclusive. Settled cost about 32 cents (counter $601.058 to $601.376). Details:
`BANK_WEEKLY_V2_PLAN.md`.

## 2026-12-15 — A rule check comparing too few cases no longer passes; probation counts only matched audits

Two gaps from bank weekly V1, both of which let the router believe it had checked something
it had not. No provider calls.

- **`rule_min_compared_share` (0.5, shipped on).** A rule check that compares under half its
  made-up cases is marked `not_run` and `too_few_compared`, not passed, and is not retried
  (the same cases would come again). With `hold_unchecked` the program's answers stay held
  and audited. Of 301 rule checks in past runs, all compared at least 96% except rule
  probes V4 (0 of 600), which had also passed silently; bank weekly V1 compared 1 of 200.
- **`probation_confirmed` (true, shipped on).** Probation ends after `probation_jobs`
  audits that confirmed the program, not after that many answers served. At quorum (the
  shipped rule) an audit is confirmed when a racer gives the served answer.
- **A correction.** V1 was first written up as "audits mostly inconclusive (7 of 11)". That
  is the all-racer count kept for the record; at quorum 10 of 11 audits matched (V2: 12 of
  13), and 1 in each run had no racer match yet counted towards probation.
- Offline on both runs' records: V1's rule check would not have passed; each run's
  probation would have held one more answer. 6 new tests (one end to end at quorum): 953
  passed, 415 subtests.

## 2026-12-15 — Monzo search exports read; short payee names matched; 92 weeks assembled

The owner's older Monzo data came as Monzo's search export printed to PDF (ID, Created,
Title, Subtitle, Amount, Currency, Categories), with titles cut short by the column.
`monzo_pdf.py` now reads it too, from the text and the table cells, which must agree on
time, amount and category row by row (a cut-short ID can run into the date, and a cell can
spill a letter into the next). On the owner's export: 3,316 rows, no disagreements, and an
exact match with the full export on the 166 transactions both cover.
`weekly_categories.match` gives a cut-short title the category of the one known payee it
begins (10 characters or more). 2 new tests: 955 passed, 415 subtests. Locally, with 17
older current-account statements: 92 weeks (7 Mar 2025 to 10 Dec 2026), 251 own transfers
paired. No provider calls; all data stays in `real_tasks/private/`.

## 2026-12-19 — The owner's categories checked; bank weekly V3 planned (92 weeks)

The owner corrected 59 of the 166 suggested categories for new payees and confirmed the
other 107. 30 categories appear in the 92 weeks. `bank_weekly_bench.py` takes its period
and files from `BANK_WEEKLY_*` settings (unset: the 21 weeks of V1 and V2, unchanged) and
matches cut-short names with `weekly_categories.match`. 2 new tests: 957 passed, 415
subtests. Offline, V2's adopted program was right on all 92 weeks. Plan frozen before any
call: `BANK_WEEKLY_V3_PLAN.md`.

## 2026-12-19 — Bank weekly run V3: 91 of 92 right over 92 weeks, none wrong unmarked

The owner's weeks from 7 Mar 2025 to 10 Dec 2026, from a fresh record: 218 calls, 668 s.
- **Answers:** the one wrong answer was a race marked uncertain (three different racer
  answers).
- **Learning:** a program was adopted after job 9, then served 82 of 82 right, at 32 to
  72 ms after probation.
- **Checks:** the rule check compared 200 of 200, with no disagreements. Audits: 30, with
  all 30 matched at quorum and 0 mismatches.
- **Why adoption was late:** the racers did not all agree until job 7. Also, the first
  program was rejected on a half-penny probe that the adopted program would also have
  failed. That probe tested an input real bank data cannot hold.
- **Cost:** settled at about 75 cents (planned 45 to 65; counter $601.557 to $602.310).

Details: `BANK_WEEKLY_V3_PLAN.md`.

## 2026-12-20 — A program's edge-case probes keep to the example's precision

In bank weekly V3, the edge-case probes rejected the first program. One probe was a made-up
week with a half-penny amount (-10.125): the racers rounded it up, and the program rounded
it to even. Offline, that rejected program was right on all 92 real weeks. The program
adopted next rounds half-pennies the same way, and its probes held none. No provider calls.

- **`job_probe_same_precision` (true, shipped on).** A proposed probe holding a number
  written to more decimal places than any number in the example is dropped before it is
  raced. A whole-number example therefore allows only whole numbers. An example with no
  numbers drops nothing. Numbers inside text are not read. The probe prompt is unchanged.
- **Past runs:** 222 probed attempts proposed 1,086 probes, and 7 probes failed. Only V3's
  half-penny probe is finer than its example. The other 6 used whole numbers or none, and
  are unaffected. Offline on V3's record, the rule drops that probe, so the first program
  would have passed its probes.
- 5 new tests: 962 passed, 415 subtests.

## 2026-12-20 — Bank weekly V4 planned: learning from four of five racers

In V3, one dissenting racer kept weeks 0 to 6 from becoming learning examples, and 47 of the
counter's 71 cents went on the first 30 weeks. V4 repeats those 30 weeks with
`job_agreement_min` 4: an answer from at least 4 of the 5 racers, and from more racers than
any other answer, counts. The shipped default is unchanged. `run_task_path_smoke_v1.py`
takes `--job-agreement-min N` and records it in the header. 4 new tests (2 driver, 2
write-once): 966 passed, 415 subtests. Plan frozen before any call: `BANK_WEEKLY_V4_PLAN.md`.

## 2026-12-20 — Bank weekly run V4: 29 of 30 right, one wrong unmarked from a same-provider split

V3's first 30 weeks with `job_agreement_min` 4, from a fresh record. 146 calls, 376 s; the
counter read 38 cents, settling at about 41 (V3's first 30 weeks: 157 calls, 437 s,
counter 47 cents).
- **Learning:** adopted after week 7, 197 s in (V3: week 9). The examples were weeks 3, 6
  and 7, all right on gold. The program served 22 of 22 right.
- **The setting was barely exercised.** One racer came back empty in 7 of the 8 raced
  weeks, so "4 of 5" mostly equalled "all valid agree". Adoption would have come at most
  one week later without it. The default stays unset.
- **Week 2: the first wrong answer served unmarked on the owner's data.** The first two
  race answers differed. The third answer, from the same provider as the wrong one,
  carried the identical wrong figure and settled the split. Of 25 recorded splits a third
  racer settled, 22 were settled by models from different providers (all right) and 3 by
  one provider's models (2 right, this one wrong). The gate does not read
  `job_agreement_min`.
- **The probes caught a real fault:** a first program printed "-0.00". Offline it is wrong
  on 8 of the 92 real weeks.

Details: `BANK_WEEKLY_V4_PLAN.md`.

## 2026-12-20 — A race settles a value only on answers from two providers

In bank weekly V4 week 2, the race's first two answers differed. The third, from the same
provider as the wrong one, carried the identical wrong figure and settled the split
unmarked. No provider calls.

- **`race_agree_across_providers` (true, shipped on).** Two agreeing answers settle a value
  only if their models come from different providers (the part of the name before "/").
  This covers the first two answers, and a third that settles a split. When a pair comes
  from one provider, the gate waits for the next valid answer from another provider and
  passes over further answers from the pair's provider.
  - If that answer gives the pair's value, the value is served unmarked.
  - If it differs, or none comes, the first answer is served marked uncertain.
  - With every model from a different provider, nothing changes. The old cases are rerun
    under the setting and pass.
- **Replay on all 117 recorded races** (gate answers kept; planted slips left out). The old
  rule reproduces every served answer. The new rule changes 3 races, each settled by one
  provider's two models:
  - V4 week 2, wrong and unmarked, becomes the first answer (right), marked.
  - V1 week 5 and V3 week 5, right and unmarked, become right but marked.

  This is the worst case for those 3. The recorded answers stop at the third, where the
  old gate stopped. Live, the next answer from another provider would decide.
- **Cost:** no extra calls, because every racer is already asked. In V4 week 2, the next
  provider's answer came 7.4 s after the third.
- No race in the records had its first two agreeing answers from one provider (0 of 104).
- 18 tests: 7 new, and the 11 earlier gate cases rerun under the setting. 984 passed, 415
  subtests.

## 2026-12-20 — Bank weekly V5 planned: the race alone, testing agreement across providers

The first 30 weeks with the driver's `--race-only`: every week is answered by the race, so
all 30 go through the gate with `race_agree_across_providers` on. The old rule is replayed
on the same recorded answers. No code changed. Plan frozen before any call:
`BANK_WEEKLY_V5_PLAN.md`.

## 2026-12-20 — Bank weekly run V5: the race alone on 30 weeks, 0 wrong unmarked

The first 30 weeks, every week raced (`--race-only`), with `race_agree_across_providers`
on. 150 calls, 539 s; the counter read 50 cents, settling at about 54.
- **Answers:** 23 right and unmarked, 7 marked (4 wrong, 3 right), 0 wrong unmarked.
  17 of 30 weeks split.
- **The provider rule acted twice, and another provider confirmed the pair both times.**
  The second time, the first two answers came from one provider (0 of 104 before) and the
  gate waited 14 s. Replayed on the same recorded answers, the old rule serves the same 30
  answers, so here the rule changed nothing.
- **One racer came back empty 20 times in 30**, so most races had four voices.

Details: `BANK_WEEKLY_V5_PLAN.md`.

## 2026-12-21 — Why one racer comes back empty: its reasoning uses the whole token cap

In bank weekly V5 the fifth racer came back empty on 20 of 30 calls. The smoke driver's
call log now keeps each failed call's reason and token counts (1 new test: 985 passed, 415
subtests). `check_empty_racer.py` sent that racer weeks 0, 1 and 2 with the race's own
prompt and settings, 6 calls in all.
- **At `max_tokens` 4096 (`answer_max_tokens`):** 2 of 3 came back empty, finish
  `length`, all 4,096 tokens spent on hidden reasoning. The third answered right after
  3,086.
- **At 16,000:** all 3 answered right, with 3,292 to 8,361 reasoning tokens, in 10 to 41 s.
- **The reasoning length varies on the same week** (week 1: 3,086, then 7,322).
- The 4 answers it gave were all right.
- Settled cost: about 2.3 cents. Empty replies appear to be billed for their
  reasoning (0.49 cents for the 2).

Details: `EMPTY_RACER_CHECK_PLAN.md`.

## 2026-12-23 — Racers get room to answer: `answer_max_tokens` 16000; bank weekly V6 planned

`answer_max_tokens` was raised from 4096 to 16000 (shipped). A racer that reasons spent all
4096 tokens on hidden reasoning and came back empty on 20 of 30 bank weeks. A racer stops
when it has answered, so the cap only changes calls that would have come back empty.
`tests/test_config_defaults.py` records it as differing from V33's settings. 985 passed,
415 subtests. V6 repeats V5 (race only, the first 30 weeks) with it. Plan frozen before any
call: `BANK_WEEKLY_V6_PLAN.md`.

**Run 2026-12-23:** 30 of 30, 150 calls, no empty replies (V5: 24). Served: 23 right and
1 right marked; 5 wrong marked and **1 wrong unmarked** (week 23; V5: 0). In week 23 two
racers from different providers gave the same wrong figure, and one of the two used 5,518
tokens, so the old cap would have cut it off. Splits 12 of 30 (V5: 17). The provider rule
acted 4 times: 3 confirmed, and 1 disputed a wrong pair (week 21, served marked). The old
rule replayed: 2 wrong unmarked. 17 of the 22 wrong answers read miss entertainment
(about 41 rows a week). Answers: median 10.3 s, slowest 20.2 s (V5: 8.7, 26.1). Settled
56.4 cents. All 13 frozen hashes matched after the run.

## 2026-12-23 — Every racer's answer kept; bank weekly V7 planned

In V6 the answers of racers the gate never read were lost, so neither the new cap nor a
stricter split rule could be judged on them. The smoke driver now keeps every racer's
answer: its value, whether it was valid, its times and its token counts. They go in each
job's row as `race_answers`, in the private results. `score_bank_weekly_race.py` replays
the shipped gate, the old 4,096 cap, and a split needing three agreeing answers from two
providers. Tests: `tests/test_call_detail.py` (a late racer's answer is kept) and
`tests/test_score_bank_weekly_race.py` (10). 997 passed, 415 subtests. No product change.
V7 repeats V6 with it. Plan frozen before any call: `BANK_WEEKLY_V7_PLAN.md`.

**Run 2026-12-23:** 30 of 30, 150 calls, every racer's answer kept. Served 27 right and 3
wrong, all marked; 0 wrong unmarked. The shipped replay reproduced all 30. Replays on the
same answers: the old 4,096 cap gives 26 right and 4 wrong marked (slowest answer 37.3 s
against 18.3). `split_needs_three` gives 29 right and 1 wrong marked: weeks 11 and 25 go
from wrong marked to right, none gets worse, and split weeks wait a median 3.4 s more (at
most 10.3). Racers alone: 17, 22, 25, 28, 28 of 30 right. Week 23: 1 of 5 right, four
different wrong totals. Settled 52.6 cents. All 15 frozen hashes matched after the run.

## 2026-12-24 — A split race needs three agreeing answers (`race_split_needs_three`); bank weekly V8 planned

Shipped on. Once a race's first two valid answers differ, `_settle_split` reads on until
three valid answers from at least two providers give one value, which is served
unmarked. If none does, the first answer is served, marked. Races whose first two agree
are unchanged. On V7's kept answers the product's gate gives 29 right and 1 wrong marked
(V7 served 27 and 3), identical to V7's frozen definition on all 30 weeks. With three
racers a split is always marked, so two older-rule process tests turn it off; a new
five-racer end-to-end test runs it. `score_bank_weekly_race.py` now replays the product's
gate (shipped, and before this rule). 1,012 passed, 415 subtests. V8 runs it live on weeks
30 to 59. Plan frozen before any call: `BANK_WEEKLY_V8_PLAN.md`.

**Run 2026-12-24:** weeks 30 to 59, 150 calls, no errors. **Served 30 of 30 right, none
marked.** The shipped replay reproduced all 30 and matched V7's definition on every week.
The previous rule on the same answers: 26 right, 1 right marked, 2 wrong marked and 1
wrong unmarked (week 59, two providers with the same wrong figure). Split weeks waited a
median 4.6 s more (at most 7.0). Splits 14 of 30. Racers alone: 12, 24, 28, 30 and 30 of
30 right. Answers: median 9.6 s, slowest 19.1 s. Settled 42.5 cents. All 18 frozen hashes
matched after the run.

## 2026-12-24 — Bank weekly V9 planned: the whole product on 92 weeks

No code change since V8. V9 runs the whole product (learning, probation, audits, the rule
check) on all 92 weeks, with the four settings shipped since V3, against V3's 91 of 92.
Recorded before the run: an audit decided at quorum does not apply the provider rule, and
in 120 races two first answers agreed on a wrong figure once, so a right program could be
dropped (about 1 in 4 over 30 audits). Plan frozen before any call: `BANK_WEEKLY_V9_PLAN.md`.

## 2026-12-24 — Bank weekly V9 results: 92 of 92 right with every current setting

The whole product on all 92 weeks, 583 s, 152 calls. **92 of 92 right, none marked.**

- **Learning:** all five racers agreed on weeks 3 and 4. The first program was written
  108 s in and adopted on its first try 137 s in, after 5 raced weeks. Its 6 edge-case
  probes all kept to whole pence; 5 agreed and none failed. V3's first program was
  rejected on a half-penny probe.
- **Checks:** the rule check compared 200 of 200 with no disagreement, 8.9 s after
  adoption. Probation held weeks 5 to 14 (median 7.6 s). 31 audits all matched, 25 on the
  first answer read. No drop.
- **Races:** 3 of the 5 split, and the split rule settled each on the right answer, waiting
  0, 8.9 and 3.9 s longer than the earlier rule would have.

The audit risk recorded in the plan did not occur; it stays an open item (HANDOFF item 12).
Settled about 67 cents (V3: 75). Details: `BANK_WEEKLY_V9_PLAN.md`.

## 2026-12-24 — Audits follow the race's provider and split rules

`audit_agree_across_providers` and `audit_split_needs_three`, both shipped on. An audit
finds a mismatch only when answers from two providers agree on another value, and once
those answers differ among themselves, only when three agree. The audit's decision is now its
own step (`WriteOnceRouter._quorum_verdict`), so `score_bank_weekly_audits.py` replays it on
kept answers through the product's code. It reproduced V9's 31 live audits exactly.

Replayed on 66 bank weeks with every racer's answer kept, against a right program and a
planted wrong one:
- no rule dropped a right program;
- the old audit caught the wrong program on **35** weeks and missed 31: once a racer
  dissented it could decide only if every racer agreed;
- the provider rule alone: 35;
- with the split rule: **65**, all with the right figure; the 30 newly caught a median
  13.6 s in, before the slowest racer had finished (median 15.8 s).

The provider rule removes the one false drop seen (V6 week 21). The split rule was added
while writing the tests, when the provider rule alone was seen to leave a gap. Both were
frozen with the ship rule before the replay. 31 new tests; 1,043 pass. No provider call.
Plan and results: `AUDIT_ACROSS_PROVIDERS_PLAN.md`.

## 2026-12-26 — Bank weekly V10 planned: a wrong program planted on the bank weeks

`bank_weekly_bench.PLANTED` now holds a program that is right except for rent, a penny over.
V10 swaps it in for the first program adopted on weeks 0 to 29, to see the new audit rules
catch it live and the product recover. It runs 3 weeks at a time with rule checks 60 s late,
as task-path smoke test V10 did: a process waits for its own check before it exits, so one
at a time the check would always reach the program first. 2 new tests; 1,045 pass. Plan
frozen before any call: `BANK_WEEKLY_V10_PLAN.md`.

## 2026-12-26 — Bank weekly V10 results: the planted wrong program caught and replaced

30 weeks, 3 at a time. The planted program was adopted 74.6 s in and dropped 24.7 s later by
the audit of the first week it answered. Weeks 11 and 12 ran it, both held, both served the
audit's right answer. On week 12 the racers differed; the old audit could not have decided,
and the split rule did. The rewrite was adopted 5.1 s after the drop: 16 of 16 right, 14
audits matched, rule check 200 of 200. 29 of 30 right, one race wrong and marked. The drop
was logged once and the delayed check stood down. Details: `BANK_WEEKLY_V10_PLAN.md`.

## 2026-12-26 — An audit's pass needs two providers' answers

`audit_match_needs_two`, shipped on after a replay with the ship rule frozen first
(`score_bank_weekly_matches.py`). One racer giving the program's answer used to pass it. On
81 bank weeks, of 75 programs sharing a racer's slip the old audit passed 56 and caught 19;
the new one passes 1, catches 64 and leaves 10 undecided. Right programs: none dropped, 80 of
81 matched, a median 1.9 s longer. 8 new tests; 1,053 pass. No provider call. Not yet run
live. Details: `AUDIT_MATCH_TWO_PLAN.md`.

## 2026-12-26 — Undecided held answers are marked; bank weekly V11 planned

`flag_undecided_audits`, shipped on: a held answer whose audit finds neither a match nor a
mismatch is served marked uncertain. 3 new tests; 1,056 pass. V11 runs it and
`audit_match_needs_two` live on weeks 0 to 29 with nothing planted. Plan frozen before any
call: `BANK_WEEKLY_V11_PLAN.md`.

## 2026-12-26 — Bank weekly V11 results: right programs get through; one race wrong, unmarked

30 weeks, 451 s, nothing planted. The first program was adopted after 8 raced weeks and served
22 of 22 right. 13 audits matched under the stricter pass; held waits were a median 9.8 s. No
audit was undecided. Races: 7 of 8 right. In week 5 the first two racers, from two providers,
missed the same row, so the race settled on it unmarked. The other three were right. Details:
`BANK_WEEKLY_V11_PLAN.md`.

## 2026-12-26 — Every race needs three agreeing answers

`race_needs_three`, shipped on after a replay on 92 kept bank weeks: it fixes V11 week 5 (the
one wrong answer served unmarked) and changes no other outcome, for a mean 1.5 s more wait.
The replay was not blind; bank weekly V12 tests it live on weeks 60 to 91. 1,062 tests pass.
Plan and replay: `BANK_WEEKLY_V12_PLAN.md`.

## 2026-12-26 — Bank weekly V12 results: 32 of 32 right with three agreeing answers

Weeks 60 to 91, races only. None marked. The gate before it would have served the same
answers, a mean 2.3 s sooner, so the rule did no harm and was not needed. Racers alone: 15,
22, 29, 32 and 32 of 32. Details: `BANK_WEEKLY_V12_PLAN.md`.
