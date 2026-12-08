import json
from pathlib import Path
import re
import tempfile
import unittest

from fast_path import FastPathRouter
from remote import RemoteResult
import rule_probes
import write_once
from tests.test_planner import job_inputs

# The racers share a mistake: they halve every total, not only on a sale day. Every
# check that trusts their agreement then backs a program with the same mistake.
DESCRIPTION = ("Price an order. n is the number of items and the note says what kind of day it is. "
               "Each item costs 3. On a 'sale' day the total is halved, rounded down; on a 'normal' day it is not. "
               "Return the total.")
READING = [{"id": "day", "input": "note", "labels": ["sale", "normal"],
            "spec": "Is the note about a 'sale' day or a 'normal' day?"}]
RIGHT = {"readings": READING,
         "code": "def solve(inputs, readings):\n    t = inputs['n'] * 3\n"
                 "    return t // 2 if readings['day'] == 'sale' else t\n"}
SHARED_MISTAKE = {"readings": READING, "code": "def solve(inputs, readings):\n    return inputs['n'] * 3 // 2\n"}
SETTINGS = {
    "race_models": ["a", "b", "c"], "synthesis_model": "w", "answer_max_tokens": 64,
    "synthesis_max_tokens": 64, "agreement_quorum": 2, "min_gate_examples": 2,
    "max_synthesis_attempts": 1, "sandbox_timeout_seconds": 2.0, "audit_sample_rate": 0.0,
    "audit_salt": "t", "planner_model": "planner", "planner_max_tokens": 512,
    "plan_examples": 2, "max_plan_attempts": 2, "plan_audit_rate": 0.0,
    "probe_model": "p", "probe_max_tokens": 64, "second_program_model": "second",
}
PAIRS = [{"rule": 3, "cases": [{"n": 3, "note": "sale"}, {"n": 3, "note": "normal"}]},
         {"rule": 2, "cases": [{"n": 1, "note": "normal"}, {"n": "x", "note": "normal"}, {"n": 2, "note": "hot"}]}]


def right_total(n, label):
    return n * 3 // 2 if label == "sale" else n * 3


class Fake:
    def __init__(self, programs, adjudicators_right=True):
        self.programs = list(programs)
        self.adjudicators_right = adjudicators_right
        self.calls = []

    def __call__(self, prompt, config, api_key):
        self.calls.append(prompt[:24])
        if prompt.startswith("Write a program"):
            if config["model"] == "second":
                return RemoteResult(True, text=json.dumps(RIGHT), model="second")
            if not self.programs:
                return RemoteResult(False, error="OPENROUTER_TIMEOUT", model=config["model"])
            return RemoteResult(True, text=json.dumps(self.programs.pop(0)), model=config["model"])
        if prompt.startswith("You are writing test inputs"):
            self.pair_prompt = prompt
            return RemoteResult(True, text=json.dumps(PAIRS), model=config["model"])
        if prompt.startswith("Two programs gave"):
            n = json.loads(re.search(r"^- n \(JSON\): (.*)$", prompt, re.M).group(1))
            label = json.loads(re.search(r"take the label decided from it to be (\".*\")", prompt).group(1))
            a = json.loads(re.search(r"^Result A: (.*)$", prompt, re.M).group(1))
            right = right_total(n, label)
            pick = ("A" if a == right else "B") if self.adjudicators_right else ("B" if a == right else "A")
            return RemoteResult(True, text=f'ANSWER: "{pick}"', model=config["model"], total_ms=1.0)
        if prompt.startswith("Carry out the task"):
            i = job_inputs(prompt)
            return RemoteResult(True, text=f"ANSWER: {i['n'] * 3 // 2}", model=config["model"], total_ms=1.0)
        label = "sale" if "sale" in prompt.split("Text:")[-1] else "normal"
        return RemoteResult(True, text=f'ANSWER: "{label}"', model=config["model"], total_ms=1.0)


def request(n, note="big sale today"):
    return {"schema_version": "fast_path_task_v1", "description": DESCRIPTION,
            "inputs": {"n": n, "note": note}}


class RuleProbeTests(unittest.TestCase):
    def build(self, fake, **overrides):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        fast = FastPathRouter({"remote": {"model": "x"}, "fast_path": {**SETTINGS, **overrides}},
                              Path(tmp.name) / "s", Path(tmp.name) / "r.jsonl",
                              remote_fn=fake, api_key="k")
        router = write_once.WriteOnceRouter(fast)
        self.addCleanup(fast.close)
        self.addCleanup(router.close)
        return router

    def run_jobs(self, fake, **overrides):
        router = self.build(fake, **overrides)
        for n in range(1, 6):
            router.handle(request(n))  # sale days only: the shared mistake never shows
            router.drain()
        return router.summary(next(iter(router._records))), router

    def test_without_rule_probes_the_shared_mistake_is_adopted(self):
        summary, _ = self.run_jobs(Fake([SHARED_MISTAKE]))
        self.assertEqual(summary["attempts"][0]["outcome"], "ADOPTED")
        self.assertEqual(summary["program"]["code"], SHARED_MISTAKE["code"])

    def test_rule_probes_reject_the_shared_mistake_and_adopt_the_right_rewrite(self):
        fake = Fake([SHARED_MISTAKE, RIGHT])
        summary, router = self.run_jobs(fake, rule_probes=8)
        first, second = summary["attempts"]
        self.assertEqual(first["outcome"], "REJECTED")
        self.assertEqual(first["trial"], {"examples": 2, "passed": 2})  # the examples could not see it
        probes = first["rule_probes"]
        self.assertEqual((probes["proposed"], probes["contested"], probes["second_won"]), (3, 2, 2))
        self.assertEqual(probes["rule_cases"], [
            {"inputs": {"n": 3, "note": "big sale today"}, "labels": {"note": "normal"}, "expected": 9},
            {"inputs": {"n": 1, "note": "big sale today"}, "labels": {"note": "normal"}, "expected": 3}])
        self.assertEqual(second["outcome"], "ADOPTED")
        self.assertEqual(second["rule_probes"]["known"], 2)
        record = router._records[next(iter(router._records))]
        self.assertEqual(len(record["rule_cases"]), 2)
        # every rule is shown, numbered, with labels in place of the message
        self.assertIn("3. On a 'sale' day the total is halved", fake.pair_prompt)
        self.assertIn('give one of the labels "sale", "normal"', fake.pair_prompt)

    def test_a_known_case_rejects_a_repeat_without_any_call(self):
        fake = Fake([SHARED_MISTAKE, SHARED_MISTAKE])
        summary, _ = self.run_jobs(fake, rule_probes=8)
        second = summary["attempts"][1]
        self.assertEqual(second["outcome"], "REJECTED")
        self.assertEqual(second["rule_probes"]["failures"][0]["why"], "KNOWN_CASE")
        self.assertIsNone(second["rule_probes"].get("second_sha256"))

    def test_adjudicators_who_back_the_program_let_it_through(self):
        summary, _ = self.run_jobs(Fake([SHARED_MISTAKE], adjudicators_right=False), rule_probes=8)
        first = summary["attempts"][0]
        self.assertEqual(first["outcome"], "ADOPTED")
        self.assertEqual(first["rule_probes"]["program_won"], 2)

    def test_rules_are_the_descriptions_sentences(self):
        self.assertEqual(rule_probes.rules_of("Costs 0.30 each. Halve it; then stop. Done."),
                         ["Costs 0.30 each.", "Halve it; then stop.", "Done."])

    def test_parse_pairs_keeps_only_valid_labelled_cases(self):
        got = rule_probes.parse_pairs(json.dumps(PAIRS), {"n": 1, "note": "msg"}, {"note": ["sale", "normal"]}, 8)
        self.assertEqual([(c["inputs"]["n"], c["labels"]["note"]) for c in got],
                         [(3, "sale"), (3, "normal"), (1, "normal")])
        self.assertTrue(all(c["inputs"]["note"] == "msg" for c in got))


if __name__ == "__main__":
    unittest.main()
