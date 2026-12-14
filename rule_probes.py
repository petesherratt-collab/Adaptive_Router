"""Rule probes: catch a program fault that the race models share.

Every other check on a program (trial examples, probes, audits) takes its expected
answer from the whole-task race agreeing. When the racers share a misreading, those
checks confirm it (steady audit V1, ``taxi_fare``). Rule probes take the expected
answer from elsewhere:

1. **A second program** is written from the description by a model of another family
   (``second_program_model``), without seeing the first.
2. **Generated inputs.** ``rule_probes`` input sets are made mechanically from the
   example: numbers are replaced by values near the numbers the task names and the
   example holds, lists are shortened, lengthened and reshuffled, other strings are
   swapped among those seen. Every set is run under every label of each prose input, so
   no reading call is made and every label is tested. Both programs run on all of them;
   this costs no model call. With ``rule_inputs_in_range``, a set holding a number
   outside the range the description states for that input is drawn again
   (``stated_ranges``; rule probes V18).
3. **Contrastive adjudication** only where the programs disagree (both answering, with
   different results): every racer sees the task, the inputs, the label and both
   answers, and picks the one the task requires. A strict majority of the roster
   decides, on at most ``rule_adjudications`` disagreements, the most distinct first.
   The program fails if the majority picks the second program's answer. A case with no
   majority, or "neither", does not count either way: a generated input may be one the
   task does not really cover. With ``rule_drop_first``, judging stops at the first
   case decided against the program, which fails it either way (rule probes V18).

The first version had a model propose boundary pairs. Retrospectively they never hit
either known fault, so they were replaced by generated inputs.

If no valid second program is written in ``rule_second_attempts`` tries (3), the
program fails the check: it is not adopted unchecked (step 1 found one such case).

Cases the program got wrong are returned as ``rule_cases``; any later program for the
same task is first run on them (no calls), so a rewrite cannot repeat the fault.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
import time

import sandbox

NUMBER = re.compile(r"(?<![\w.])\d+(?:\.\d+)?")


def prose_labels(program):
    """``{input name: labels}`` for the program's single-text readings, or None if a
    reading works on a list (those cannot be given a label directly)."""
    out = {}
    for reading in program["readings"]:
        if reading.get("each"):
            return None
        out[reading["input"]] = list(reading["labels"])
    return out


def _anchors(description):
    """Numbers the task names, as they might appear in inputs (pence, units, ...)."""
    out = set()
    for text in NUMBER.findall(description):
        value = float(text)
        out |= {value, round(value * 100)} if "." in text else {value}
    return sorted(out)


def _collect(value, numbers, strings):
    if isinstance(value, bool):
        return
    if isinstance(value, (int, float)):
        numbers.add(value)
    elif isinstance(value, str):
        strings.add(value)
    elif isinstance(value, list):
        for item in value:
            _collect(item, numbers, strings)
    elif isinstance(value, dict):
        for item in value.values():
            _collect(item, numbers, strings)


def _number(rng, old, pool, grid=0.5):
    """A value near one the task names or the example holds, never above the largest
    of them (inputs beyond the task's range only make both programs guess), and never
    below 0 unless the example holds negative numbers, then never below the smallest.
    Whole numbers stay whole; other numbers keep to ``grid``: 0.5, or a finer grid the
    example's own numbers use (bank weekly V1: pence)."""
    step = 1 if isinstance(old, int) else grid
    low = min(0, min(pool))
    if rng.random() < 0.8:
        value = rng.choice(pool + [old]) + rng.choice([-step, 0, 0, step])
    else:
        value = rng.uniform(low, max(pool))
    value = min(max(low, value), max(pool))
    if isinstance(old, int):
        return int(round(value))
    return round(round(value / grid) * grid, 2) if grid != 0.5 else round(value * 2) / 2


def _grid(numbers):
    """The coarsest of 0.5, 0.1 and 0.01 that holds every number of the example."""
    floats = [v for v in numbers if isinstance(v, float)]
    for grid in (0.5, 0.1, 0.01):
        if all(abs(v / grid - round(v / grid)) < 1e-6 for v in floats):
            return grid
    return 0.01


QUOTED = re.compile(r"'([A-Za-z][A-Za-z ]{0,30})'")  # a short value the task names in quotes


def _records(value):
    """Whether a list holds records: lists of one length, two or more fields each."""
    return (all(isinstance(v, list) for v in value) and len({len(v) for v in value}) == 1
            and len(value[0]) >= 2)


def _mutate(rng, value, pool, strings, grid=0.5, quoted=()):
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return _number(rng, value, pool, grid) if rng.random() < 0.6 else value
    if isinstance(value, str):
        named = strings.get(value) if isinstance(strings, dict) else None
        if named:
            # a value the task lists with others ("car, suv or van"): any of them
            return rng.choice(named) if rng.random() < 0.6 else value
        seen = strings.get("", []) if isinstance(strings, dict) else strings
        return rng.choice(seen) if seen and rng.random() < 0.3 else value
    if isinstance(value, dict):
        return {k: _mutate(rng, v, pool, strings, grid, quoted) for k, v in value.items()}
    if isinstance(value, list):
        if not value:
            return value
        size = rng.choice([0, 1, len(value), len(value) + 1, len(value) + 3, rng.randint(0, 2 * len(value) + 2)])
        if _records(value):
            # rows such as [account, category, amount] are dropped, repeated and reordered,
            # and each keeps its shape, a text field drawn now and then from that column's
            # values or a value the task quotes (bank weekly V1: rows of random length failed
            # both programs on 199 of 200 cases, so the rule check compared 1; and without
            # 'rent' a program counting rent payments went unseen)
            columns = [sorted({row[i] for row in value if isinstance(row[i], str)}
                              | (set(quoted) if any(isinstance(row[i], str) for row in value) else set()))
                       for i in range(len(value[0]))]
            return [[rng.choice(columns[i]) if isinstance(field, str) and columns[i] and rng.random() < 0.3
                     else _mutate(rng, field, pool, strings, grid, quoted) if not isinstance(field, str) else field
                     for i, field in enumerate(rng.choice(value))] for _ in range(size)]
        return [_mutate(rng, rng.choice(value), pool, strings, grid, quoted) for _ in range(size)]
    return value


_LISTED = re.compile(r"\(([A-Za-z0-9_-]+(?:, [A-Za-z0-9_-]+)*,? (?:or|and) [A-Za-z0-9_-]+)\)")


def _named_values(description):
    """Groups of single-word values the task lists in brackets, as in "a JSON array of
    vehicle types (car, suv or van)". Rule probes V2: with only the example's strings,
    a list of two cars generated only more cars, so no rule about vans was reached."""
    groups = []
    for match in _LISTED.finditer(description):
        groups.append(re.split(r",? (?:or|and) |, ", match.group(1)))
    return groups


def _string_choices(description, strings):
    """``{value: [values listed with it]}``, and under ``""`` the strings seen."""
    choices = {"": sorted(strings)}
    for group in _named_values(description):
        for value in group:
            if value in strings:
                choices[value] = sorted(set(choices.get(value, [])) | set(group))
    return choices


def _related_orders(inputs):
    """Pairs of top-level number inputs whose names share a word (start_reading and
    end_reading, check_in_day and check_out_day), with the order the example shows
    between them: ``[(a, b)]`` meaning a <= b. A case that breaks one is one the task
    probably does not define (rule probes V1: a negative water use). The cost: a task
    where the order may flip (a meter that rolls over) loses those cases."""
    names = [n for n, v in inputs.items() if isinstance(v, (int, float)) and not isinstance(v, bool)]
    words = {n: set(n.split("_")) for n in names}
    pairs = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if words[a] & words[b]:
                pairs.append((a, b) if inputs[a] <= inputs[b] else (b, a))
    return pairs


_WORD_EDGE = r"(?<![A-Za-z0-9_]){}(?![A-Za-z0-9_])"
_CLAUSE_END = re.compile(r";|\.(?!\d)")


def stated_ranges(description, names):
    """``{name: {"low", "high", "values"}}`` for the inputs among ``names`` whose own
    clause in the description states a range: "(at least 1)", "(0 or more)", "from 0
    to 23", "at most 10", or "1 if ... and 0 if not" (values 0 and 1). An input's
    clause runs from its first mention to the next mention of another input or the end
    of the sentence. Rule probes V17: without this, generated inputs went far outside
    the stated range ("interior is 1 if ... and 0 if not" was given 16 and 2000), and a
    program right on every defined input was dropped over them."""
    found = {}
    for name in names:
        first = re.search(_WORD_EDGE.format(re.escape(name)), description)
        if first is None:
            continue
        rest = description[first.end():]
        end = len(rest)
        for other in names:
            if other != name:
                hit = re.search(_WORD_EDGE.format(re.escape(other)), rest)
                if hit is not None:
                    end = min(end, hit.start())
        stop = _CLAUSE_END.search(rest)
        if stop is not None:
            end = min(end, stop.start())
        clause = rest[:end]
        bounds = {"low": None, "high": None, "values": None}
        if re.search(r"\b1 if\b", clause) and re.search(r"\b0 (?:if|otherwise)\b", clause):
            bounds["values"] = [0, 1]
        span = re.search(r"\bfrom (\d+(?:\.\d+)?) to (\d+(?:\.\d+)?)", clause)
        if span:
            bounds["low"], bounds["high"] = float(span.group(1)), float(span.group(2))
        low = re.search(r"\bat least (\d+(?:\.\d+)?)|\b(\d+(?:\.\d+)?) or more\b", clause)
        if low:
            bounds["low"] = float(low.group(1) or low.group(2))
        high = re.search(r"\bat most (\d+(?:\.\d+)?)|\b(\d+(?:\.\d+)?) or (?:less|fewer)\b", clause)
        if high:
            bounds["high"] = float(high.group(1) or high.group(2))
        if any(v is not None for v in bounds.values()):
            found[name] = bounds
    return found


def _in_range(case, ranges):
    for name, bounds in ranges.items():
        value = case.get(name)
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            continue
        if bounds["values"] is not None and value not in bounds["values"]:
            return False
        if bounds["low"] is not None and value < bounds["low"]:
            return False
        if bounds["high"] is not None and value > bounds["high"]:
            return False
    return True


def generated_inputs(description, inputs, labels, count, seed, ranges=None):
    """``count`` distinct input sets near the example, prose inputs left as given, and
    the example's order kept between related number inputs. With ``ranges`` (from
    ``stated_ranges``), a set with a top-level number outside its stated range is
    drawn again."""
    orders = _related_orders({n: v for n, v in inputs.items() if n not in labels})
    numbers, strings = set(), set()
    plain = {n: v for n, v in inputs.items() if n not in labels}
    _collect(plain, numbers, strings)
    pool = sorted(set(_anchors(description)) | numbers) or [0, 1]
    choices = _string_choices(description, strings)
    grid = _grid(numbers)
    quoted = sorted(set(QUOTED.findall(description)))
    rng = random.Random(seed)
    out, seen = [], set()
    for _ in range(count * 20):
        case = {n: (v if n in labels else _mutate(rng, v, pool, choices, grid, quoted)) for n, v in inputs.items()}
        if any(case[a] > case[b] for a, b in orders):
            continue
        if ranges and not _in_range(case, ranges):
            continue
        key = sandbox.canonical(case)
        if key not in seen:
            seen.add(key)
            out.append(case)
            if len(out) == count:
                break
    return out


def _label_sets(labels):
    sets = [{}]
    for name, values in labels.items():
        sets = [{**s, name: v} for s in sets for v in values]
    return sets


def _readings(program, labels):
    readings = {}
    for reading in program["readings"]:
        label = labels.get(reading["input"])
        if reading.get("each") or label not in reading["labels"]:
            return None
        readings[reading["id"]] = label
    return readings


def run_many(program, cases, timeout):
    """Run the program on ``[(inputs, labels)]``; ``[(ok, value)]`` in order."""
    calls, slots = [], []
    for inputs, labels in cases:
        readings = _readings(program, labels)
        slots.append(readings is not None)
        if readings is not None:
            calls.append([inputs, readings])
    run = sandbox.run_function(program["code"], calls, timeout * max(1, len(calls) // 50)) if calls else None
    results = iter(run.results if run is not None and run.ok else [{"ok": False}] * len(calls))
    out = []
    for slot in slots:
        result = next(results) if slot else {"ok": False}
        out.append((bool(result.get("ok")), result.get("value")))
    return out


def run_labelled(program, inputs, labels, timeout):
    return run_many(program, [(inputs, labels)], timeout)[0]


def build_adjudication_prompt(description, inputs, labels, first, second):
    shown = {n: v for n, v in inputs.items() if n not in labels}
    lines = ["Two programs gave different results for the task below. Decide which result the task requires.",
             "", f"Task: {description}", "", "Inputs:"]
    lines += [f"- {name} (JSON): {json.dumps(value)}" for name, value in shown.items()]
    for name, label in labels.items():
        lines.append(f"- {name}: the message is not shown; take the label decided from it to be {json.dumps(label)}")
    lines += [
        "", f"Result A: {json.dumps(first)}", f"Result B: {json.dumps(second)}", "",
        "Work the task through from its rules, then reply with exactly one line: ANSWER: \"A\" if A is "
        "right, ANSWER: \"B\" if B is right, or ANSWER: \"neither\" if both are wrong. Write nothing after it.",
    ]
    return "\n".join(lines)


def _swapped(case):
    """A fixed but case-dependent order, so neither program is always shown first."""
    digest = hashlib.sha256(sandbox.canonical([case["inputs"], case["labels"]]).encode()).digest()
    return digest[0] % 2 == 1


def adjudicate(router, description, case):
    """``("program" | "second" | "undecided", votes)`` by a strict majority of the roster."""
    swapped = _swapped(case)
    first, second = (case["second"], case["program"]) if swapped else (case["program"], case["second"])
    futures = router.start_prompt_race(
        build_adjudication_prompt(description, case["inputs"], case["labels"], first, second))
    votes = {}
    for future in futures:
        answer = future.result()
        if answer["valid"] and answer["value"] in ("A", "B", "neither"):
            votes[answer["value"]] = votes.get(answer["value"], 0) + 1
    winner = next((v for v, n in votes.items() if n >= len(futures) // 2 + 1), None)
    if winner in ("A", "B"):
        return ("program" if (winner == "A") != swapped else "second"), votes
    return "undecided", votes


def _kind(case):
    """What sort of disagreement ``case`` is: its label set, and which whitespace-separated
    fields of the two answers differ (or that they differ in length)."""
    mine, theirs = str(case["program"]).split(), str(case["second"]).split()
    fields = (tuple(i for i, (a, b) in enumerate(zip(mine, theirs)) if a != b)
              if len(mine) == len(theirs) else "LENGTH")
    return sandbox.canonical([case["labels"], fields])


def _pick(disagreements, limit):
    """Up to ``limit`` disagreements, spread across their kinds: one of each kind in turn,
    in order of first appearance, so a rare kind is not hidden behind a common one. Within
    a kind, distinct (program, second) answer pairs come first."""
    groups = {}
    for case in disagreements:
        groups.setdefault(_kind(case), []).append(case)
    queues = []
    for cases in groups.values():
        first, seen = [], set()
        for case in cases:
            key = sandbox.canonical([case["program"], case["second"]])
            if key not in seen:
                seen.add(key)
                first.append(case)
        queues.append(first + [c for c in cases if c not in first])
    chosen = []
    while len(chosen) < limit and any(queues):
        for queue in queues:
            if queue and len(chosen) < limit:
                chosen.append(queue.pop(0))
    return chosen


def check(writer, description, inputs, program, known_cases=(), known_only=False, serving=None,
          on_second=None, second_code=None, write_outage=None):
    """Run rule probes on ``program``. Returns a summary with ``failed`` (the count of
    cases that reject it) and ``rule_cases`` (cases decided against it). ``serving``,
    if given, is asked before the second program is written and before each judged
    case; once it is false the check stops (``abandoned``). ``on_second``, if given, is
    called with the second program as soon as it is written. ``second_code`` (test only,
    ``plant_second_faults``) replaces the second program's code once it is written, its
    readings kept, so a second program that shares a planted fault can be tested."""
    settings = writer.settings
    timeout = settings["sandbox_timeout_seconds"]
    summary = {"known": 0, "generated": 0, "compared": 0, "disagreements": 0, "adjudicated": 0,
               "program_won": 0, "second_won": 0, "undecided": 0, "failed": 0, "error": None,
               "failures": [], "rule_cases": []}
    for case, (ok, got) in zip(known_cases, run_many(program, [(c["inputs"], c["labels"]) for c in known_cases],
                                                     timeout)):
        summary["known"] += 1
        if not (ok and sandbox.canonical(got) == sandbox.canonical(case["expected"])):
            summary["failed"] += 1
            summary["failures"].append({**case, "got": got, "why": "KNOWN_CASE"})
    if summary["failed"] or known_only:
        return summary
    labels = prose_labels(program)
    if labels is None:
        summary["error"] = "LIST_READINGS"
        return summary
    if serving is not None and not serving():
        summary["abandoned"] = "before_second_program"
        return summary
    second, outcomes, tries = None, [], []
    # ``rule_second_backoff_seconds``: after a provider error the next write waits that
    # long times the tries so far (rule probes V28: three writes 2 s apart all hit
    # provider errors, and the adopted program it checked served on unchecked)
    backoff = settings.get("rule_second_backoff_seconds", 0) or 0
    # test only (``write_outage``): writes fail as a provider error would, without a
    # call, for that many seconds from the first write
    outage_until = time.time() + write_outage if write_outage else None
    for k in range(settings.get("rule_second_attempts", 3)):
        if k and backoff and outcomes[-1] == "REMOTE_ERROR":
            time.sleep(backoff * k)
            if serving is not None and not serving():
                summary.update({"abandoned": "before_second_program", "second_failures": outcomes,
                                "second_tries": tries})
                return summary
        if outage_until is not None and time.time() < outage_until:
            attempt = {"outcome": "REMOTE_ERROR", "planted_outage": True}
        else:
            attempt = writer._compose(description, inputs, model=settings["second_program_model"])
        second = attempt.get("program")
        tries.append({"at": time.time(), "outcome": attempt.get("outcome"),
                      "planted_outage": attempt.get("planted_outage", False)})
        if second is not None:
            break
        outcomes.append(attempt.get("outcome"))
    summary["second_failures"] = outcomes
    summary["second_tries"] = tries
    if second is not None and second_code is not None:
        second = {**second, "code": second_code,
                  "sha256": hashlib.sha256(second_code.encode("utf-8")).hexdigest()}
        summary["second_planted"] = True
    if second is None:
        # nothing to compare with: the program is not adopted unchecked
        summary["error"] = "NO_SECOND_PROGRAM"
        summary["failed"] += 1
        summary["failures"].append({"why": "NO_SECOND_PROGRAM", "outcomes": outcomes})
        return summary
    summary["second_sha256"] = second["sha256"]
    summary["second_code"] = second["code"]
    if on_second is not None:
        on_second(second)
    seed = int(hashlib.sha256(program["sha256"].encode()).hexdigest()[:8], 16)
    ranges = None
    if settings.get("rule_inputs_in_range", False):
        ranges = stated_ranges(description, [n for n in inputs if n not in labels])
        summary["ranges"] = ranges
    generated = generated_inputs(description, inputs, labels, settings["rule_probes"], seed, ranges)
    cases = [(g, l) for g in generated for l in _label_sets(labels)]
    summary["generated"] = len(cases)
    mine, theirs = run_many(program, cases, timeout), run_many(second, cases, timeout)
    summary["compared_at"] = round(time.time(), 3)
    disagreements = []
    for (case_inputs, case_labels), (ok_p, got_p), (ok_s, got_s) in zip(cases, mine, theirs):
        if not (ok_p and ok_s):
            continue
        summary["compared"] += 1
        if sandbox.canonical(got_p) != sandbox.canonical(got_s):
            disagreements.append({"inputs": case_inputs, "labels": case_labels, "program": got_p, "second": got_s})
    summary["disagreements"] = len(disagreements)
    summary["disagreement_kinds"] = len({_kind(c) for c in disagreements})
    for case in _pick(disagreements, settings.get("rule_adjudications", 3)):
        if serving is not None and not serving():
            # the program was dropped meanwhile (after adoption): judging more is wasted
            summary["abandoned"] = "during_adjudication"
            break
        verdict, votes = adjudicate(writer.router, description, case)
        summary["adjudicated"] += 1
        summary.setdefault("verdicts", []).append({"verdict": verdict, "at": round(time.time(), 3)})
        summary[{"program": "program_won", "second": "second_won", "undecided": "undecided"}[verdict]] += 1
        if verdict == "second":
            summary["failed"] += 1
            summary["failures"].append({**case, "votes": votes})
            summary["rule_cases"].append({"inputs": case["inputs"], "labels": case["labels"],
                                          "expected": case["second"]})
            if settings.get("rule_drop_first", False):
                # one decided case already fails the program; judging the rest only
                # delays the drop (rule probes V17: 7 to 11 cases were decided against
                # planted programs while they served wrong answers)
                summary["stopped"] = "first_against"
                break
    return summary
