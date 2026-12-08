# Rule probes V1: design

**Status:** DESIGN, not built. Nothing here is frozen.

## The problem

A program is adopted after three checks:

- it reproduces 2 agreed examples;
- it agrees on up to 6 edge-case probes;
- it is audited by a race: every answer during probation, then a 25% sample.

Every one of these takes its expected answer from the same place: the whole-task race
reaching agreement. That has now failed in two different ways:

| Run | Program | Fault | Why the checks missed it |
|---|---|---|---|
| V8 (long stream V2) | `bike_hire` | capped the total ride by ride | the race was right, but no check sampled a capped casual day |
| V9 (steady audit V1) | `taxi_fare` | rounded day fares to 10p as well | the checks sampled it, but the racers make the same mistake, so they agreed with the program |

Steady audits answer the first failure. Nothing answers the second: if two racers share
a misreading of the task, every check that trusts their agreement confirms it.

## Idea

Get the expected answers from somewhere whose mistakes are unlikely to match the
program's. This needs three parts, each simple to check.

### 1. Rules quoted from the task

One call lists the task's rules. Each rule carries a **verbatim quote** from the
description, for example:

> "At night the metered fare is one and a half times that, and on a holiday twice that,
> in each case rounded to the nearest 0.10"

Two mechanical checks follow:

- each quote must appear in the description exactly;
- every number in the description must appear in some quote, so no rule is skipped.

These rules only aim the probes and the adjudication. They never decide an answer.

### 2. A second, independent program

A model from a **different family** from the writer (the writer is `gpt-6-luna`; the
second could be `claude-haiku-5.5` or `gemini-3.8-flash`) writes its own program from
the description. It is told to implement the quoted rules one by one, with each line
citing its rule. It never sees the first program.

### 3. Boundary probes, and adjudication only where the programs disagree

- For each rule, the probe model proposes a **pair** of inputs: one where the rule
  applies and one just outside it. Examples: a day fare and a night fare with the same
  trip; 1000 m and 1001 m; a shift of 12 hours and of 12.5; a casual day just under and
  just over the cap.
- Both programs run on every probe. This costs no model calls, and probes where they
  agree cost nothing more.
- Where they **disagree**, the case goes to **contrastive adjudication**. Every racer
  is shown the quoted rule, the input and both answers, and asked which answer the task
  requires. Choosing between two concrete answers against one quoted rule is a much
  narrower question than doing the whole calculation, and it is the question the shared
  mistake gets wrong least often.
- **Adoption:** the program must match the adjudicated answer on every contested probe
  (a majority of the 5 racers). If the racers split, nothing is decided, so the program
  is not adopted and the shape stays on the race. That is slower, but right.
- **A caught case is kept as a counterexample**, as with audits. Any rewrite must then
  reproduce the adjudicated answer.

This is a step away from the rule "no model judges the program". The racers judge one
narrow disagreement at a time, with the rule in front of them; they do not grade code.

## What it costs

Per shape, once:

- one rule-listing call;
- one second-program write;
- one probe call;
- 5-racer adjudications on contested probes only.

That is roughly 3 to 10 calls more than today, which is small against 50 jobs. Nothing
is added to answer time, because all of this happens before adoption.

## How it could fail, stated now

- **Both programs share the fault.** This is less likely across model families, but
  possible, because the racers include both families. That is the residual risk; the
  retrospective check below measures it.
- **Adjudicators pick the wrong answer.** If they do, the probe will show the wrong
  choice won, and the program is not wrongly dropped (it matched). We learn about it
  only from gold.
- **The probes miss the rule's boundary.** The quote check guarantees every number is
  covered, but not every combination, for example "rounding applies on a day fare".
  The pairs are designed to vary exactly one condition at a time, to cover that.
- **More programs rejected → later adoption → less speed.** Measured as the first
  program job, against V9.

## How to test it

**Step 1, retrospective and cheap (descriptive, about $0.30):**

- Run the new check on the two known wrong programs (`bike_hire` from V8, `taxi_fare`
  from V9) and the six right ones from the same runs.
- Repeat each 3 times, because the calls are stochastic.
- It should reject both wrong programs every time and pass the right ones.
- This is not prospective: I know the faults. It only tells us whether the mechanism
  can work before money goes into a frozen run.

**Step 2, prospective (frozen, about $1):**

- Four new shapes (V10), built and frozen as V9 was.
- The same command and primary rule.
- A secondary reading, fixed in advance: no adopted program serves a wrong answer.

## Decisions for later, not now

- **Which model writes the second program.** It must be a different family from
  `gpt-6-luna`. `claude-haiku-5.5` was the racer whose answer R served on both
  `taxi_fare` errors, so the default is `gemini-3.8-flash`. Step 1 can compare both.
- **Whether steady audits stay at 25%.** They still cover the V8 failure, and they add
  calls but not answer time.
