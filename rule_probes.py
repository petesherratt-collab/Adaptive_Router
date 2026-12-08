"""Rule probes: catch a program fault that the race models share.

Every other check on a program (trial examples, probes, audits) takes its expected
answer from the whole-task race agreeing. When the racers share a misreading, those
checks confirm it (steady audit V1, ``taxi_fare``). Rule probes take the expected
answer from elsewhere:

1. **Rules** are the task description's own sentences, so they are quoted verbatim and
   cover the whole task by construction.
2. **A second program** is written from the description by a model of another family
   (``second_program_model``), without seeing the first.
3. **Boundary pairs.** The probe model proposes, for each rule, a pair of input sets,
   one where the rule applies and one just outside it, with a label chosen for each
   prose input. Both programs run on every set with those labels given directly, so no
   reading call is made and every label can be tested.
4. **Contrastive adjudication** only where the programs disagree: every racer sees the
   task, the inputs, the label and both answers, and picks the one the task requires.
   A strict majority of the roster decides. The program fails if the majority picks
   the other answer, and also if no majority forms (``undecided``), because a case the
   racers cannot settle is not evidence the program is right.

Cases the program got wrong are returned as ``rule_cases``; any later program for the
same task is first run on them (no calls), so a rewrite cannot repeat the fault.
"""

from __future__ import annotations

import hashlib
import json
import re

import fast_path
import sandbox

SENTENCE = re.compile(r"(?<=[.;])\s+(?=[A-Z])")


def rules_of(description):
    """The description's sentences, numbered from 1."""
    return [s.strip() for s in SENTENCE.split(description.strip()) if s.strip()]


def prose_labels(program):
    """``{input name: labels}`` for the program's single-text readings, or None if a
    reading works on a list (those cannot be given a label directly)."""
    out = {}
    for reading in program["readings"]:
        if reading.get("each"):
            return None
        out[reading["input"]] = list(reading["labels"])
    return out


def build_pair_prompt(description, inputs, labels, limit):
    rules = rules_of(description)
    plain = {n: v for n, v in inputs.items() if n not in labels}
    lines = [
        "You are writing test inputs for a program that carries out the task below.",
        "",
        f"Task: {description}",
        "",
        "The task's rules, numbered:",
    ]
    lines += [f"{i}. {rule}" for i, rule in enumerate(rules, 1)]
    lines += ["", "One example of the inputs:"]
    lines += [f"- {name} (JSON): {json.dumps(value)}" for name, value in plain.items()]
    for name, values in labels.items():
        lines.append(f"- {name}: a message; instead of a message, give one of the labels "
                     + ", ".join(json.dumps(v) for v in values))
    lines += [
        "",
        "For each rule that changes the result, give a PAIR of input sets that differ in as few values as "
        "possible: one where the rule applies, and one just outside it (on the other side of a threshold it "
        "names, or under another label it treats differently). Aim each pair at the part of the rule a "
        f"careless program would get wrong. Give at most {limit} input sets in all, and keep each one small.",
        "",
        "Reply with JSON only, no code fence: an array of objects, each with the key \"rule\" (its number) "
        "and the key \"cases\" (an array of two objects, each with exactly the keys "
        + ", ".join(json.dumps(n) for n in inputs) + ").",
    ]
    return "\n".join(lines)


def parse_pairs(text, inputs, labels, limit):
    """Valid, distinct probe cases ``[{"rule", "inputs", "labels"}]``."""
    try:
        value = fast_path.strict_json(fast_path._unfence(text))
    except (ValueError, TypeError, RecursionError):
        return []
    if not isinstance(value, list):
        return []
    kinds = {n: type(v) for n, v in inputs.items() if n not in labels}
    out, seen = [], set()
    for pair in value:
        if not isinstance(pair, dict) or not isinstance(pair.get("cases"), list):
            continue
        for case in pair["cases"]:
            if not isinstance(case, dict) or set(case) != set(inputs):
                continue
            if any(not _same_kind(case[n], k) for n, k in kinds.items()):
                continue
            if any(case[n] not in values for n, values in labels.items()):
                continue
            probe = {"rule": pair.get("rule"),
                     "inputs": {n: (inputs[n] if n in labels else case[n]) for n in inputs},
                     "labels": {n: case[n] for n in labels}}
            key = sandbox.canonical([probe["inputs"], probe["labels"]])
            if key not in seen:
                seen.add(key)
                out.append(probe)
    return out[:limit]


def _same_kind(value, kind):
    if kind is float:
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return type(value) is kind


def run_labelled(program, inputs, labels, timeout):
    """Run the program's code with each reading given its input's label. Returns
    ``(ok, value)``; not ok if the program does not know a label."""
    readings = {}
    for reading in program["readings"]:
        label = labels.get(reading["input"])
        if reading.get("each") or label not in reading["labels"]:
            return False, None
        readings[reading["id"]] = label
    run = sandbox.run_function(program["code"], [[inputs, readings]], timeout)
    if not (run.ok and run.results[0]["ok"]):
        return False, None
    return True, run.results[0]["value"]


def build_adjudication_prompt(description, inputs, labels, rule, first, second):
    shown = {n: v for n, v in inputs.items() if n not in labels}
    lines = ["Two programs gave different results for the task below. Decide which result the task requires.",
             "", f"Task: {description}", "", "Inputs:"]
    lines += [f"- {name} (JSON): {json.dumps(value)}" for name, value in shown.items()]
    for name, label in labels.items():
        lines.append(f"- {name}: the message is not shown; take the label decided from it to be {json.dumps(label)}")
    if rule:
        lines += ["", f"The rule these inputs test: \"{rule}\""]
    lines += [
        "", f"Result A: {json.dumps(first)}", f"Result B: {json.dumps(second)}", "",
        "Work the task through from its rules, then reply with exactly one line: ANSWER: \"A\" if A is "
        "right, ANSWER: \"B\" if B is right, or ANSWER: \"neither\" if both are wrong. Write nothing after it.",
    ]
    return "\n".join(lines)


def _order(case, a, b):
    """A fixed but case-dependent order, so neither program is always shown first."""
    digest = hashlib.sha256(sandbox.canonical([case["inputs"], case["labels"]]).encode()).digest()
    return (a, b, False) if digest[0] % 2 == 0 else (b, a, True)


def adjudicate(router, description, case, program_value, second_value):
    """``"program"``, ``"second"`` or ``"undecided"``, by a strict majority of the roster."""
    rules = rules_of(description)
    rule = rules[case["rule"] - 1] if isinstance(case["rule"], int) and 1 <= case["rule"] <= len(rules) else None
    first, second, swapped = _order(case, program_value, second_value)
    futures = router.start_prompt_race(
        build_adjudication_prompt(description, case["inputs"], case["labels"], rule, first, second))
    votes = {}
    for future in futures:
        answer = future.result()
        if answer["valid"] and answer["value"] in ("A", "B", "neither"):
            votes[answer["value"]] = votes.get(answer["value"], 0) + 1
    need = len(futures) // 2 + 1
    winner = next((v for v, n in votes.items() if n >= need), None)
    if winner in ("A", "B"):
        picked_first = winner == "A"
        return ("program" if picked_first != swapped else "second"), votes
    return "undecided", votes


def check(writer, description, inputs, program, known_cases=()):
    """Run rule probes on ``program``. Returns a summary with ``failed`` (the count of
    cases that reject it) and ``rule_cases`` (cases with their decided answer)."""
    settings = writer.settings
    timeout = settings["sandbox_timeout_seconds"]
    summary = {"known": 0, "proposed": 0, "contested": 0, "program_won": 0, "second_won": 0,
               "undecided": 0, "unrunnable": 0, "failed": 0, "error": None, "failures": [], "rule_cases": []}
    for case in known_cases:
        summary["known"] += 1
        ok, got = run_labelled(program, case["inputs"], case["labels"], timeout)
        if not (ok and sandbox.canonical(got) == sandbox.canonical(case["expected"])):
            summary["failed"] += 1
            summary["failures"].append({**case, "got": got, "why": "KNOWN_CASE"})
    if summary["failed"]:
        return summary
    labels = prose_labels(program)
    if labels is None:
        summary["error"] = "LIST_READINGS"
        return summary
    second_attempt = writer._compose(description, inputs, model=settings["second_program_model"])
    second = second_attempt.get("program")
    if second is None:
        summary["error"] = f"SECOND_PROGRAM_{second_attempt.get('outcome')}"
        return summary
    summary["second_sha256"] = second["sha256"]
    config = {**writer.router.remote_config, "model": settings["probe_model"],
              "max_tokens": settings["probe_max_tokens"]}
    try:
        result = writer.router.remote_fn(build_pair_prompt(description, inputs, labels, settings["rule_probes"]),
                                         config, writer.router.api_key)
    except Exception as exc:
        summary["error"] = type(exc).__name__
        return summary
    if not result.success:
        summary["error"] = result.error
        return summary
    cases = parse_pairs(result.text, inputs, labels, settings["rule_probes"])
    summary["proposed"] = len(cases)
    for case in cases:
        ok_p, got_p = run_labelled(program, case["inputs"], case["labels"], timeout)
        ok_s, got_s = run_labelled(second, case["inputs"], case["labels"], timeout)
        if not ok_s:
            summary["unrunnable"] += 1
            continue
        if ok_p and sandbox.canonical(got_p) == sandbox.canonical(got_s):
            continue
        summary["contested"] += 1
        if not ok_p:
            # the program fails where the second program answers: decided against it
            verdict, votes = "second", {}
        else:
            verdict, votes = adjudicate(writer.router, description, case, got_p, got_s)
        summary[{"program": "program_won", "second": "second_won", "undecided": "undecided"}[verdict]] += 1
        if verdict == "program":
            continue
        summary["failed"] += 1
        summary["failures"].append({**case, "program": got_p, "second": got_s, "verdict": verdict, "votes": votes})
        if verdict == "second":
            summary["rule_cases"].append({"inputs": case["inputs"], "labels": case["labels"], "expected": got_s})
    return summary
