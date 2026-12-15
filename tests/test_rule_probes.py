import hashlib
import json
from pathlib import Path
import re
import tempfile
import threading
import time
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
        summary, router = self.run_jobs(fake, rule_probes=20, rule_adjudications=2)
        first, second = summary["attempts"]
        self.assertEqual(first["outcome"], "REJECTED")
        self.assertEqual(first["trial"], {"examples": 2, "passed": 2})  # the examples could not see it
        probes = first["rule_probes"]
        self.assertEqual(probes["generated"], 8)  # every distinct n in range (0 to 3) x 2 labels, no call
        self.assertGreater(probes["disagreements"], 0)
        self.assertEqual((probes["adjudicated"], probes["second_won"], probes["failed"]), (2, 2, 2))
        self.assertTrue(all(c["labels"] == {"note": "normal"} for c in probes["rule_cases"]))
        self.assertTrue(all(c["expected"] == c["inputs"]["n"] * 3 for c in probes["rule_cases"]))
        self.assertEqual(second["outcome"], "ADOPTED")
        self.assertEqual(second["rule_probes"]["known"], 2)
        self.assertEqual(second["rule_probes"]["disagreements"], 0)
        record = router._records[next(iter(router._records))]
        self.assertEqual(len(record["rule_cases"]), 2)

    def test_a_known_case_rejects_a_repeat_without_any_call(self):
        fake = Fake([SHARED_MISTAKE, SHARED_MISTAKE])
        summary, _ = self.run_jobs(fake, rule_probes=20)
        second = summary["attempts"][1]
        self.assertEqual(second["outcome"], "REJECTED")
        self.assertEqual(second["rule_probes"]["failures"][0]["why"], "KNOWN_CASE")
        self.assertIsNone(second["rule_probes"].get("second_sha256"))

    def test_adjudicators_who_back_the_program_let_it_through(self):
        summary, _ = self.run_jobs(Fake([SHARED_MISTAKE], adjudicators_right=False), rule_probes=20,
                                   rule_adjudications=2)
        first = summary["attempts"][0]
        self.assertEqual(first["outcome"], "ADOPTED")
        self.assertEqual(first["rule_probes"]["program_won"], 2)

    def test_no_valid_second_program_means_not_adopted(self):
        class NoSecond(Fake):
            def __call__(self, prompt, config, api_key):
                if prompt.startswith("Write a program") and config["model"] == "second":
                    self.calls.append("second")
                    return RemoteResult(True, text="not json", model="second")
                return super().__call__(prompt, config, api_key)
        fake = NoSecond([RIGHT, RIGHT])
        summary, _ = self.run_jobs(fake, rule_probes=20, rule_second_attempts=2)
        first = summary["attempts"][0]
        self.assertEqual(first["outcome"], "REJECTED")
        self.assertEqual(first["rule_probes"]["error"], "NO_SECOND_PROGRAM")
        self.assertEqual(first["rule_probes"]["second_failures"], ["INVALID_PROGRAM", "INVALID_PROGRAM"])
        self.assertFalse(summary["adopted"])

    def test_after_adoption_the_program_serves_then_is_dropped_and_the_rewrite_adopted(self):
        fake = Fake([SHARED_MISTAKE, RIGHT])
        summary, router = self.run_jobs(fake, rule_probes=20, rule_adjudications=2, rule_probes_after=True)
        first, second = summary["attempts"]
        self.assertEqual(first["outcome"], "ADOPTED")  # adopted on trial and known cases alone
        self.assertEqual(first["rule_probes"]["known"], 0)
        self.assertIsNone(first["rule_probes"].get("second_sha256"))  # no call before adoption
        check = summary["rule_checks"][0]
        self.assertEqual((check["sha256"], check["second_won"], check["failed"]),
                         (first["sha256"], 2, 2))
        self.assertEqual({k: v for k, v in summary["demotions"][0].items() if k != "at"},
                         {"sha256": first["sha256"], "reason": "RULE_PROBE"})
        self.assertEqual(second["outcome"], "ADOPTED")
        self.assertEqual(second["rule_probes"]["known"], 2)  # the rewrite met the kept cases first
        self.assertEqual(summary["program"]["code"], RIGHT["code"])
        self.assertEqual(summary["rule_checks"][1]["failed"], 0)
        self.assertEqual(check["second_code"], RIGHT["code"])  # kept, so a disagreement can be read back

    def test_a_planted_program_replaces_the_first_adoption_only_and_is_caught(self):
        fake = Fake([RIGHT, RIGHT])
        summary, _ = self.run_jobs(fake, rule_probes=20, rule_adjudications=2, rule_probes_after=True,
                                   plant_faults={DESCRIPTION: SHARED_MISTAKE["code"]})
        first, second = summary["attempts"]
        self.assertEqual(first["outcome"], "ADOPTED")
        self.assertEqual(first["adopted_program"]["code"], SHARED_MISTAKE["code"])
        self.assertEqual(first["adopted_program"]["readings"], READING)  # the model's readings kept
        self.assertEqual(first["planted"]["trial_passed"], 2)  # sale-day examples cannot show it
        self.assertEqual({k: v for k, v in summary["demotions"][0].items() if k != "at"},
                         {"sha256": first["sha256"], "reason": "RULE_PROBE"})
        self.assertNotIn("planted", second)  # the rewrite is the model's own
        self.assertEqual(summary["program"]["code"], RIGHT["code"])

    def test_no_plant_without_a_matching_description(self):
        summary, _ = self.run_jobs(Fake([RIGHT]), plant_faults={"another task": SHARED_MISTAKE["code"]})
        self.assertNotIn("planted", summary["attempts"][0])
        self.assertEqual(summary["program"]["code"], RIGHT["code"])

    def test_the_after_adoption_check_does_not_hold_the_busy_flag(self):
        seen = []

        class Watching(Fake):
            def __call__(self, prompt, config, api_key):
                if prompt.startswith("Write a program") and config["model"] == "second":
                    seen.append(dict(self.router._busy))  # while the check runs
                return super().__call__(prompt, config, api_key)
        fake = Watching([RIGHT])
        router = self.build(fake, rule_probes=20, rule_adjudications=2, rule_probes_after=True)
        fake.router = router
        for n in range(1, 6):
            router.handle(request(n))
            router.drain()
        self.assertEqual(seen, [{}])  # a rewrite could start if an audit dropped the program

    def test_a_check_stops_once_its_program_is_not_serving(self):
        fake = Fake([])
        router = self.build(fake, rule_probes=20, rule_adjudications=2)
        summary = rule_probes.check(router, DESCRIPTION, {"n": 2, "note": "x"}, SHARED_MISTAKE,
                                    serving=lambda: False)
        self.assertEqual(summary["abandoned"], "before_second_program")
        self.assertFalse(any(c.startswith("Write a program") for c in fake.calls))  # no second program
        self.assertEqual((summary["adjudicated"], summary["failed"]), (0, 0))

    def test_a_check_stops_judging_when_its_program_is_dropped_midway(self):
        answers = iter([True, True])  # serving before the second program and the first case only
        fake = Fake([])
        router = self.build(fake, rule_probes=20, rule_adjudications=4)
        summary = rule_probes.check(router, DESCRIPTION, {"n": 2, "note": "x"}, {**SHARED_MISTAKE, "sha256": "s"},
                                    serving=lambda: next(answers, False))
        self.assertEqual(summary["abandoned"], "during_adjudication")
        self.assertEqual(summary["adjudicated"], 1)
        self.assertEqual(len(summary["rule_cases"]), 1)  # the case already decided is kept

    def test_on_a_rule_probe_drop_the_second_program_is_adopted_at_once(self):
        fake = Fake([SHARED_MISTAKE])  # no rewrite is available from the writer
        summary, _ = self.run_jobs(fake, rule_probes=20, rule_adjudications=2, rule_probes_after=True,
                                   adopt_second_on_drop=True)
        first, second = summary["attempts"][:2]
        self.assertEqual(first["outcome"], "ADOPTED")
        self.assertEqual(summary["demotions"][0]["reason"], "RULE_PROBE")
        self.assertEqual((second["outcome"], second["source"], second["replaces"]),
                         ("ADOPTED", "second_program", first["sha256"]))
        self.assertEqual(summary["program"]["code"], RIGHT["code"])  # the second program serves
        self.assertEqual(second["rule_probes"]["known"], 2)  # it met the decided cases first
        self.assertIn("recorded", second["times"])

    def test_on_an_audit_drop_the_second_program_is_adopted_if_it_gives_the_audit_answer(self):
        class RightRace(Fake):
            def __call__(self, prompt, config, api_key):
                if prompt.startswith("Carry out the task"):
                    i = job_inputs(prompt)
                    label = "sale" if "sale" in i["note"] else "normal"
                    return RemoteResult(True, text=f"ANSWER: {right_total(i['n'], label)}",
                                        model=config["model"], total_ms=1.0)
                if "ordinary day" in prompt and not prompt.startswith(("Write", "Two programs")):
                    return RemoteResult(True, text='ANSWER: "normal"', model=config["model"], total_ms=1.0)
                return super().__call__(prompt, config, api_key)
        # the judges back the program, so only an audit can drop it
        fake = RightRace([SHARED_MISTAKE], adjudicators_right=False)
        router = self.build(fake, rule_probes=20, rule_adjudications=2, rule_probes_after=True,
                            adopt_second_on_drop=True, probation_jobs=10)
        for n in range(1, 6):
            router.handle(request(n))
            router.drain()
        router.handle(request(4, note="an ordinary day"))  # the shared mistake shows here
        router.drain()
        summary = router.summary(next(iter(router._records)))
        self.assertEqual(summary["demotions"][0]["reason"], "AUDIT_MISMATCH")
        second = [a for a in summary["attempts"] if a.get("source") == "second_program"][0]
        self.assertEqual(second["outcome"], "ADOPTED")
        self.assertEqual(second["trial"]["examples"], 3)  # the examples plus the audited job
        self.assertEqual(summary["program"]["code"], RIGHT["code"])

    def test_without_the_setting_no_second_program_is_adopted(self):
        summary, _ = self.run_jobs(Fake([SHARED_MISTAKE]), rule_probes=20, rule_adjudications=2,
                                   rule_probes_after=True)
        self.assertFalse(any(a.get("source") == "second_program" for a in summary["attempts"]))

    def test_a_second_program_that_fails_the_known_cases_is_not_adopted(self):
        class WrongSecond(Fake):
            def __call__(self, prompt, config, api_key):
                if prompt.startswith("Write a program") and config["model"] == "second":
                    wrong = {"readings": READING, "code": "def solve(inputs, readings):\n    return 0\n"}
                    return RemoteResult(True, text=json.dumps(wrong), model="second")
                return super().__call__(prompt, config, api_key)
        summary, _ = self.run_jobs(WrongSecond([SHARED_MISTAKE]), rule_probes=20, rule_adjudications=2,
                                   rule_probes_after=True, adopt_second_on_drop=True)
        seconds = [a for a in summary["attempts"] if a.get("source") == "second_program"]
        self.assertTrue(all(a["outcome"] == "REJECTED" for a in seconds))
        self.assertNotEqual((summary["program"] or {}).get("code"), "def solve(inputs, readings):\n    return 0\n")

    def test_an_attempt_adopted_after_another_program_serves_is_not_needed(self):
        router = self.build(Fake([RIGHT]))
        router._records["t"] = {"program": {"sha256": "x"}, "attempts": [], "rule_cases": []}  # no store: nothing saved
        router._record_attempt("t", {"outcome": "ADOPTED", "program": {"sha256": "y"}})
        self.assertEqual(router._records["t"]["attempts"][0]["outcome"], "NOT_NEEDED")
        self.assertEqual(router._records["t"]["program"]["sha256"], "x")

    def test_after_adoption_no_second_program_leaves_the_program_serving(self):
        class NoSecond(Fake):
            def __call__(self, prompt, config, api_key):
                if prompt.startswith("Write a program") and config["model"] == "second":
                    self.calls.append("second")
                    return RemoteResult(True, text="not json", model="second")
                return super().__call__(prompt, config, api_key)
        summary, _ = self.run_jobs(NoSecond([RIGHT]), rule_probes=20, rule_second_attempts=2,
                                   rule_probes_after=True)
        self.assertTrue(summary["adopted"])
        self.assertEqual(summary["demotions"], [])
        check = summary["rule_checks"][0]
        self.assertEqual((check["error"], check["failed"], check["not_run"]), ("NO_SECOND_PROGRAM", 0, True))

    def test_generated_inputs_keep_the_order_of_related_numbers(self):
        inputs = {"start_reading": 100, "end_reading": 140, "days": 3, "note": "x"}
        got = rule_probes.generated_inputs("Up to 30 units; 1.95 each.", inputs, {"note": ["a"]}, 60, 2)
        self.assertTrue(all(c["start_reading"] <= c["end_reading"] for c in got))
        self.assertTrue(any(c["days"] > c["start_reading"] for c in got))  # unrelated names are free

    def test_generated_inputs_stay_in_range_and_keep_types(self):
        inputs = {"rides": [{"id": "A", "minutes": 30}, {"id": "B", "minutes": 7}], "hours": 7.5, "note": "x"}
        got = rule_probes.generated_inputs("Up to 240 minutes; 1.85 a block.", inputs, {"note": ["a"]}, 50, 1)
        self.assertEqual(len(got), 50)
        for case in got:
            self.assertEqual(case["note"], "x")
            self.assertTrue(0 <= case["hours"] <= 240 and case["hours"] * 2 == int(case["hours"] * 2))
            for ride in case["rides"]:
                self.assertIsInstance(ride["minutes"], int)
                self.assertIn(ride["id"], ("A", "B"))
        self.assertEqual(got, rule_probes.generated_inputs("Up to 240 minutes; 1.85 a block.", inputs,
                                                           {"note": ["a"]}, 50, 1))

    def test_records_keep_their_shape_and_signs_and_pence(self):
        # bank weekly V1: rows of random length failed both programs on 199 of 200 cases
        inputs = {"transactions": [["monzo", "food", -3.49], ["current", "wages", 567.14],
                                   ["monzo", "travel", -2.5]]}
        description = "Ignore the category 'rent' and give rent 206.54."
        got = rule_probes.generated_inputs(description, inputs, {}, 150, 3)
        self.assertEqual(len(got), 150)
        rows = [row for case in got for row in case["transactions"]]
        self.assertTrue(all(len(row) == 3 and isinstance(row[2], float) for row in rows))
        self.assertTrue(all(row[0] in ("monzo", "current", "rent") for row in rows))
        self.assertTrue(any(row[1] == "rent" for row in rows))  # the quoted value is tried
        self.assertTrue(any(row[2] < 0 for row in rows))  # the example holds negatives: so may cases
        self.assertTrue(all(row[2] >= -3.49 for row in rows))  # never below the smallest number
        self.assertTrue(any(abs(row[2] * 2 - round(row[2] * 2)) > 1e-9 for row in rows))  # pence kept
        self.assertTrue(all(abs(row[2] * 100 - round(row[2] * 100)) < 1e-6 for row in rows))
        self.assertTrue({len(case["transactions"]) for case in got} > {3})  # rows dropped and repeated

    def test_the_grid_is_the_coarsest_holding_the_example(self):
        self.assertEqual(rule_probes._grid({1, 2.5, 7.0}), 0.5)
        self.assertEqual(rule_probes._grid({1.2, 2.5}), 0.1)
        self.assertEqual(rule_probes._grid({3.49}), 0.01)

    def test_a_list_of_unequal_lists_is_not_records(self):
        self.assertTrue(rule_probes._records([["a", 1], ["b", 2]]))
        self.assertFalse(rule_probes._records([["a", 1], ["b"]]))
        self.assertFalse(rule_probes._records([[1], [2]]))
        self.assertFalse(rule_probes._records([1, 2]))


if __name__ == "__main__":
    unittest.main()


# the planted mistake, written another way: a second program that shares the fault
SHARED_ALIKE = "def solve(inputs, readings):\n    t = inputs['n'] * 3\n    return t // 2\n"


class PlantSecondTests(unittest.TestCase):
    """Rule probes V19 (test only): the rule check on the planted program gets a second
    program that shares the planted fault, so the check has nothing to judge."""

    build = RuleProbeTests.build
    run_jobs = RuleProbeTests.run_jobs

    def test_a_second_program_sharing_the_fault_finds_nothing_and_drops_nothing(self):
        summary, _ = self.run_jobs(Fake([RIGHT, RIGHT]), rule_probes=20, rule_adjudications=2,
                                   rule_probes_after=True,
                                   plant_faults={DESCRIPTION: SHARED_MISTAKE["code"]},
                                   plant_second_faults={DESCRIPTION: SHARED_ALIKE})
        check = summary["rule_checks"][0]
        self.assertTrue(check["second_planted"])
        self.assertEqual(check["second_code"], SHARED_ALIKE)
        self.assertEqual((check["disagreements"], check["adjudicated"], check["failed"]), (0, 0, 0))
        self.assertEqual(summary["demotions"], [])
        self.assertEqual(summary["program"]["code"], SHARED_MISTAKE["code"])  # still serving

    def test_only_the_planted_programs_check_gets_the_planted_second(self):
        # the model writes the mistake itself; nothing is planted, so the real second judges it
        summary, _ = self.run_jobs(Fake([SHARED_MISTAKE]), rule_probes=20, rule_adjudications=2,
                                   rule_probes_after=True, plant_second_faults={DESCRIPTION: SHARED_ALIKE})
        self.assertNotIn("second_planted", summary["rule_checks"][0])
        self.assertEqual(summary["demotions"][0]["reason"], "RULE_PROBE")

    def test_on_an_audit_drop_a_second_sharing_the_fault_is_not_adopted(self):
        class RightRace(Fake):
            def __call__(self, prompt, config, api_key):
                if prompt.startswith("Carry out the task"):
                    i = job_inputs(prompt)
                    label = "sale" if "sale" in i["note"] else "normal"
                    return RemoteResult(True, text=f"ANSWER: {right_total(i['n'], label)}",
                                        model=config["model"], total_ms=1.0)
                if "ordinary day" in prompt and not prompt.startswith(("Write", "Two programs")):
                    return RemoteResult(True, text='ANSWER: "normal"', model=config["model"], total_ms=1.0)
                return super().__call__(prompt, config, api_key)
        router = self.build(RightRace([RIGHT]), rule_probes=20, rule_adjudications=2, rule_probes_after=True,
                            adopt_second_on_drop=True, probation_jobs=10,
                            plant_faults={DESCRIPTION: SHARED_MISTAKE["code"]},
                            plant_second_faults={DESCRIPTION: SHARED_ALIKE})
        for n in range(1, 6):
            router.handle(request(n))
            router.drain()
        router.handle(request(4, note="an ordinary day"))  # the shared fault shows here
        router.drain()
        summary = router.summary(next(iter(router._records)))
        self.assertEqual(summary["demotions"][0]["reason"], "AUDIT_MISMATCH")
        second = [a for a in summary["attempts"] if a.get("source") == "second_program"][0]
        self.assertEqual(second["outcome"], "REJECTED")  # it repeats the audited mistake
        self.assertEqual(second["trial"]["passed"], second["trial"]["examples"] - 1)
        self.assertNotEqual((summary["program"] or {}).get("code"), SHARED_ALIKE)


class SecondWriteRetryTests(unittest.TestCase):
    """Rule probes V29: with ``rule_second_backoff_seconds``, a rule check whose write of
    its second program meets a provider error waits before the next try, so a short
    outage no longer leaves an adopted program unchecked."""

    build = RuleProbeTests.build
    run_jobs = RuleProbeTests.run_jobs

    def check(self, fake=None, outage=None, serving=None, **overrides):
        router = self.build(fake or Fake([]), rule_probes=20, rule_adjudications=2, **overrides)
        started = time.time()
        summary = rule_probes.check(router, DESCRIPTION, {"n": 1, "note": "big sale today"},
                                    {**RIGHT, "sha256": "r"}, serving=serving, write_outage=outage)
        return summary, time.time() - started

    def test_without_backoff_a_short_outage_leaves_no_second_program(self):
        summary, _ = self.check(outage=0.3)
        self.assertEqual(summary["error"], "NO_SECOND_PROGRAM")
        self.assertEqual(summary["second_failures"], ["REMOTE_ERROR"] * 3)
        self.assertTrue(all(t["planted_outage"] for t in summary["second_tries"]))

    def test_with_backoff_the_write_is_retried_after_the_outage(self):
        summary, _ = self.check(outage=0.15, rule_second_backoff_seconds=0.1)
        self.assertIsNone(summary["error"])
        self.assertEqual(summary["second_failures"], ["REMOTE_ERROR", "REMOTE_ERROR"])
        tries = summary["second_tries"]
        self.assertEqual([t["planted_outage"] for t in tries], [True, True, False])
        self.assertGreaterEqual(tries[1]["at"] - tries[0]["at"], 0.1)  # 1 x backoff
        self.assertGreaterEqual(tries[2]["at"] - tries[1]["at"], 0.2)  # 2 x backoff
        self.assertEqual(summary["failed"], 0)  # the check ran, and found nothing against it

    def test_an_invalid_reply_is_retried_at_once(self):
        class Invalid(Fake):
            bad = 2

            def __call__(self, prompt, config, api_key):
                if prompt.startswith("Write a program") and config["model"] == "second" and self.bad:
                    self.bad -= 1
                    return RemoteResult(True, text="not json", model="second")
                return super().__call__(prompt, config, api_key)
        summary, took = self.check(Invalid([]), rule_second_backoff_seconds=5)
        self.assertIsNone(summary["error"])
        self.assertEqual(summary["second_failures"], ["INVALID_PROGRAM", "INVALID_PROGRAM"])
        self.assertLess(took, 2)  # no wait: the provider answered

    def test_a_program_dropped_during_the_wait_is_not_checked(self):
        calls = []

        def serving():
            calls.append(1)
            return len(calls) == 1  # serving when the check starts, dropped by the retry
        summary, _ = self.check(outage=5, serving=serving, rule_second_backoff_seconds=0.05)
        self.assertEqual(summary["abandoned"], "before_second_program")
        self.assertEqual(len(summary["second_tries"]), 1)

    def test_in_a_run_the_check_on_an_adopted_program_outlasts_the_outage(self):
        def run(**overrides):
            # the model's own program stands in for the planted second program, so the
            # planted outage meets its check
            summary, _ = self.run_jobs(Fake([RIGHT]), rule_probes=20, rule_adjudications=2, rule_probes_after=True,
                                       plant_second_faults={DESCRIPTION: RIGHT["code"]},
                                       plant_second_write_outage={DESCRIPTION: 0.15}, **overrides)
            return summary["rule_checks"][0]
        before = run()
        self.assertEqual((before["error"], before.get("not_run")), ("NO_SECOND_PROGRAM", True))
        after = run(rule_second_backoff_seconds=0.1)
        self.assertIsNone(after["error"])
        self.assertNotIn("not_run", after)
        self.assertEqual(after["generated"] > 0, True)


class HoldUntilCheckedTests(unittest.TestCase):
    """Rule probes V30: with ``hold_until_checked``, a program's answers wait for their
    audit until the rule check made after its adoption has finished, whatever its source."""

    build = RuleProbeTests.build
    run_jobs = RuleProbeTests.run_jobs

    class RightRace(Fake):
        """The racers are right, the adjudicators back the program, and the check's own
        second-program write waits until ``release`` is set."""

        def __init__(self, programs):
            super().__init__(programs, adjudicators_right=False)
            self.release = threading.Event()
            self.release.set()
            self.pending_seen = []
            self.router = None

        def __call__(self, prompt, config, api_key):
            if prompt.startswith("Write a program") and config["model"] == "second":
                if self.router is not None:
                    record = next(iter(self.router._records.values()))
                    self.pending_seen.append(list(record.get("checks_pending", [])))
                self.release.wait(10)
            if prompt.startswith("Carry out the task"):
                i = job_inputs(prompt)
                label = "sale" if "sale" in i["note"] else "normal"
                return RemoteResult(True, text=f"ANSWER: {right_total(i['n'], label)}",
                                    model=config["model"], total_ms=1.0)
            if "ordinary day" in prompt and not prompt.startswith(("Write", "Two programs")):
                return RemoteResult(True, text='ANSWER: "normal"', model=config["model"], total_ms=1.0)
            return super().__call__(prompt, config, api_key)

    SETTINGS = {"rule_probes": 20, "rule_adjudications": 2, "rule_probes_after": True,
                "audit_decide_at_quorum": True}

    def adopted_with_check_pending(self, program, **overrides):
        """A run in which ``program`` is adopted and its rule check is still writing its
        second program when the next job comes."""
        fake = self.RightRace([program])
        fake.release.clear()
        router = self.build(fake, **{**self.SETTINGS, **overrides})
        fake.router = router
        router.handle(request(1))
        router.drain()
        router.handle(request(2))  # the second agreed example: the program is written and adopted
        deadline = time.time() + 5
        while not fake.pending_seen and time.time() < deadline:
            time.sleep(0.01)
        self.assertTrue(fake.pending_seen)  # the check is waiting on its write
        return fake, router

    def finish(self, fake, router):
        fake.release.set()
        router.drain()
        return router.summary(next(iter(router._records)))

    def test_a_check_is_pending_from_adoption_until_it_finishes(self):
        fake = self.RightRace([RIGHT])
        router = self.build(fake, **self.SETTINGS)
        fake.router = router
        for n in range(1, 4):
            router.handle(request(n))
            router.drain()
        summary = router.summary(next(iter(router._records)))
        sha = summary["attempts"][0]["sha256"]
        self.assertEqual(fake.pending_seen[0], [sha])  # pending while the check wrote its second program
        self.assertEqual(router._records[next(iter(router._records))]["checks_pending"], [])
        self.assertEqual(summary["rule_checks"][0]["sha256"], sha)

    def test_a_check_that_could_not_run_is_no_longer_pending(self):
        class NoSecond(self.RightRace):
            def __call__(self, prompt, config, api_key):
                if prompt.startswith("Write a program") and config["model"] == "second":
                    return RemoteResult(True, text="not json", model="second")
                return super().__call__(prompt, config, api_key)
        router = self.build(NoSecond([RIGHT]), **self.SETTINGS, rule_second_attempts=2, hold_until_checked=True)
        for n in range(1, 4):
            router.handle(request(n))
            router.drain()
        record = router._records[next(iter(router._records))]
        self.assertTrue(record["rule_checks"][0]["not_run"])
        self.assertEqual(record["checks_pending"], [])  # it serves unheld, as before
        later = router.handle(request(5))
        self.assertEqual(later["route"], write_once.PROGRAM_ROUTE)
        self.assertNotIn("held_ms", later)

    def test_a_second_program_is_held_while_its_check_is_pending_only_when_set(self):
        second = {"sha256": "s", "source": "second_program", "served": 20}
        for setting, expected in ((True, True), (False, False)):
            router = self.build(Fake([]), probation_hold=True, probation_jobs=10, hold_second_programs=False,
                                hold_until_checked=setting)
            router.handle(request(1))
            router.drain()
            template = next(iter(router._records))
            router._records[template]["checks_pending"] = ["s"]
            self.assertFalse(router._holds(second))  # not held on probation
            self.assertEqual(router._holds_for_check(template, second), expected)
            router._records[template]["checks_pending"] = []
            self.assertFalse(router._holds_for_check(template, second))

    def test_in_a_run_a_wrong_answer_while_the_check_is_pending_is_held_and_replaced(self):
        fake, router = self.adopted_with_check_pending(SHARED_MISTAKE, hold_until_checked=True)
        result = router.handle(request(4, note="an ordinary day"))  # the shared mistake shows here
        self.assertEqual((result["value"], result["route"]), (12, write_once.HELD_ROUTE))  # 4 x 3, not halved
        self.assertTrue(result["check_pending"])
        summary = self.finish(fake, router)
        self.assertEqual(summary["demotions"][0]["reason"], "AUDIT_MISMATCH")
        self.assertEqual([h["outcome"] for h in summary["check_holds"]], ["dropped"])
        self.assertEqual(router._records[next(iter(router._records))]["checks_pending"], [])

    def test_without_the_setting_the_same_answer_is_served_wrong(self):
        fake, router = self.adopted_with_check_pending(SHARED_MISTAKE)
        result = router.handle(request(4, note="an ordinary day"))
        self.assertEqual((result["value"], result["route"]), (6, write_once.PROGRAM_ROUTE))  # halved: wrong
        self.assertNotIn("check_pending", result)
        summary = self.finish(fake, router)
        self.assertEqual(summary["check_holds"], [])

    def test_a_right_answer_is_held_until_the_check_finishes_then_served_unheld(self):
        fake, router = self.adopted_with_check_pending(RIGHT, hold_until_checked=True)
        held = router.handle(request(3))
        self.assertEqual((held["value"], held["route"]), (4, write_once.PROGRAM_ROUTE))  # 9 halved
        self.assertIn("held_ms", held)
        self.assertTrue(held["check_pending"])
        summary = self.finish(fake, router)
        self.assertEqual([h["outcome"] for h in summary["check_holds"]], ["none"])
        later = router.handle(request(5))
        self.assertEqual(later["route"], write_once.PROGRAM_ROUTE)
        self.assertNotIn("held_ms", later)  # checked: no longer held


class PlantedCheckDelayTests(unittest.TestCase):
    """Rule probes V34 (test only): ``plant_check_delay`` starts every rule check on a task
    that many seconds late, as a slow provider would, so the check can outlast probation."""

    build = RuleProbeTests.build
    SETTINGS = {**HoldUntilCheckedTests.SETTINGS, "hold_until_checked": True}

    def adopt(self, delay, description=DESCRIPTION):
        fake = HoldUntilCheckedTests.RightRace([RIGHT])
        router = self.build(fake, **self.SETTINGS, plant_check_delay={description: delay})
        for n in (1, 2):  # the second agreed example: the program is written and adopted
            router.handle(request(n))
            if n == 1:
                router.drain()
        template = next(iter(router._records))
        deadline = time.time() + 5
        while router._records[template]["program"] is None and time.time() < deadline:
            time.sleep(0.01)
        self.assertIsNotNone(router._records[template]["program"])
        return router, template

    def test_the_check_starts_late_and_answers_are_held_meanwhile(self):
        router, template = self.adopt(0.6)
        held = router.handle(request(3))
        self.assertTrue(held["check_pending"])  # the delayed check has not finished
        router.drain()
        check = router._records[template]["rule_checks"][0]
        delayed = check["planted_delay"]
        self.assertEqual(delayed["seconds"], 0.6)
        self.assertGreaterEqual(delayed["ended"] - delayed["started"], 0.6 - 0.002)  # times rounded to the ms
        self.assertGreaterEqual(check["times"]["started"], delayed["ended"] - 0.002)
        self.assertEqual(router._records[template]["checks_pending"], [])
        self.assertEqual(check["failed"], 0)
        later = router.handle(request(5))
        self.assertNotIn("check_pending", later)  # checked: no longer held for the check

    def test_only_the_named_task_is_delayed(self):
        router, template = self.adopt(5, description="another task")
        router.drain()
        check = router._records[template]["rule_checks"][0]
        self.assertNotIn("planted_delay", check)
        self.assertLess(check["times"]["finished"] - check["times"]["started"], 5)

    def test_a_program_that_stops_serving_is_not_waited_for(self):
        router, template = self.adopt(30)
        time.sleep(0.1)
        with router._lock:
            router._records[template]["program"] = None  # dropped, as by an audit
        started = time.monotonic()
        router.drain()
        self.assertLess(time.monotonic() - started, 5)
        self.assertEqual(router._records[template]["checks_pending"], [])


class CheckRetryTests(unittest.TestCase):
    """Rule probes V31: ``rule_check_retries`` runs a check that could not run again after
    a wait, while its program serves; with ``hold_until_checked`` the program stays held
    meanwhile, and ``hold_unchecked`` keeps it held once no try is left."""

    build = RuleProbeTests.build
    RightRace = HoldUntilCheckedTests.RightRace

    class NoSecond(HoldUntilCheckedTests.RightRace):
        def __call__(self, prompt, config, api_key):
            if prompt.startswith("Write a program") and config["model"] == "second":
                return RemoteResult(True, text="not json", model="second")
            return super().__call__(prompt, config, api_key)

    SETTINGS = {"rule_probes": 20, "rule_adjudications": 2, "rule_probes_after": True,
                "audit_decide_at_quorum": True, "hold_until_checked": True}

    def record(self, router):
        return router._records[next(iter(router._records))]

    def test_a_check_that_could_not_run_is_run_again_after_the_wait(self):
        fake = self.RightRace([RIGHT])
        router = self.build(fake, **self.SETTINGS, plant_second_faults={DESCRIPTION: RIGHT["code"]},
                            plant_second_write_outage={DESCRIPTION: 0.25}, rule_second_attempts=2,
                            rule_check_retries=2, rule_check_retry_seconds=0.4)
        fake.router = router
        for n in range(1, 4):
            router.handle(request(n))
            router.drain()
        record = self.record(router)
        first, second = record["rule_checks"]  # it ran the second time, so no third
        self.assertTrue(first["not_run"])
        self.assertEqual(first["retry_in"], 0.4)
        self.assertTrue(all(t["planted_outage"] for t in first["second_tries"]))
        self.assertNotIn("not_run", second)
        self.assertEqual(second["round"], 1)
        # the outage is counted from the first check's first write, so it is over
        self.assertFalse(second["second_tries"][0]["planted_outage"])
        # the wait, less the rounding of both times to the millisecond
        self.assertGreaterEqual(second["times"]["started"] - first["times"]["finished"], 0.4 - 0.002)
        self.assertEqual(fake.pending_seen, [[first["sha256"]]])  # still held when it ran again
        self.assertEqual(record["checks_pending"], [])

    def test_a_wrong_answer_while_the_check_waits_is_held_and_the_check_is_not_run_again(self):
        fake = self.RightRace([SHARED_MISTAKE])
        router = self.build(fake, **self.SETTINGS, plant_second_faults={DESCRIPTION: SHARED_MISTAKE["code"]},
                            plant_second_write_outage={DESCRIPTION: 5}, rule_second_attempts=1,
                            rule_check_retries=1, rule_check_retry_seconds=0.5)
        router.handle(request(1))
        router.drain()
        router.handle(request(2))  # the program is adopted, and its check cannot run
        deadline = time.time() + 5
        while not self.record(router).get("rule_checks") and time.time() < deadline:
            time.sleep(0.01)
        result = router.handle(request(4, note="an ordinary day"))  # during the wait
        self.assertEqual((result["value"], result["route"]), (12, write_once.HELD_ROUTE))
        self.assertTrue(result["check_pending"])
        router.drain()
        record = self.record(router)
        self.assertEqual(record["demotions"][0]["reason"], "AUDIT_MISMATCH")
        self.assertEqual(len(record["rule_checks"]), 1)
        self.assertTrue(record["rule_checks"][0]["retry_abandoned"])
        self.assertEqual(record["checks_pending"], [])

    def test_hold_unchecked_keeps_the_program_held_once_no_try_is_left(self):
        for setting in (True, False):
            router = self.build(self.NoSecond([RIGHT]), **self.SETTINGS, rule_second_attempts=1,
                                rule_check_retries=1, rule_check_retry_seconds=0.05, hold_unchecked=setting)
            for n in range(1, 4):
                router.handle(request(n))
                router.drain()
            record = self.record(router)
            checks = record["rule_checks"]
            self.assertEqual([c.get("not_run") for c in checks], [True, True])
            self.assertEqual(checks[1].get("held_unchecked", False), setting)
            later = router.handle(request(5))
            self.assertEqual(later["route"], write_once.PROGRAM_ROUTE)
            if setting:
                self.assertEqual(record["checks_pending"], [checks[0]["sha256"]])
                self.assertTrue(later["check_pending"])  # held: its audit decides
            else:
                self.assertEqual(record["checks_pending"], [])
                self.assertNotIn("held_ms", later)

    def test_without_retries_a_check_that_could_not_run_is_logged_once(self):
        router = self.build(self.NoSecond([RIGHT]), **self.SETTINGS, rule_second_attempts=1)
        for n in range(1, 4):
            router.handle(request(n))
            router.drain()
        checks = self.record(router)["rule_checks"]
        self.assertEqual(len(checks), 1)
        self.assertNotIn("retry_in", checks[0])


class UncountedSecondTests(unittest.TestCase):
    """Rule probes V20: with ``second_programs_uncounted`` on, a rule check's second
    program tried on a drop does not use up one of ``max_plan_attempts``, so a rejected
    one leaves room for the model's rewrite."""

    build = RuleProbeTests.build

    def router(self, **overrides):
        router = RuleProbeTests.build(self, Fake([]), **overrides)
        return router

    def test_attempts_left_ignores_second_programs_only_when_set(self):
        record = {"attempts": [{"outcome": "ADOPTED"},
                               {"outcome": "REJECTED", "source": "second_program"}]}
        self.assertFalse(self.router()._attempts_left(record))
        self.assertTrue(self.router(second_programs_uncounted=True)._attempts_left(record))

    def test_written_programs_and_remote_errors_count_as_before(self):
        router = self.router(second_programs_uncounted=True)
        self.assertFalse(router._attempts_left({"attempts": [{"outcome": "ADOPTED"}, {"outcome": "REJECTED"}]}))
        self.assertTrue(router._attempts_left({"attempts": [{"outcome": "ADOPTED"},
                                                            {"outcome": "REMOTE_ERROR"}]}))
        self.assertFalse(router._attempts_left({"attempts": [{"outcome": "ADOPTED"}, {"outcome": "NOT_NEEDED"},
                                                             {"outcome": "ADOPTED", "source": "second_program"}]}))

    def _drop_then_jobs(self, _calls=None, **overrides):
        class RightRace(Fake):
            def __call__(self, prompt, config, api_key):
                if _calls is not None:
                    _calls.append(prompt)
                if prompt.startswith("Carry out the task"):
                    i = job_inputs(prompt)
                    label = "sale" if "sale" in i["note"] else "normal"
                    return RemoteResult(True, text=f"ANSWER: {right_total(i['n'], label)}",
                                        model=config["model"], total_ms=1.0)
                if "ordinary day" in prompt and not prompt.startswith(("Write", "Two programs")):
                    return RemoteResult(True, text='ANSWER: "normal"', model=config["model"], total_ms=1.0)
                return super().__call__(prompt, config, api_key)
        router = RuleProbeTests.build(self, RightRace([RIGHT, RIGHT]), rule_probes=20, rule_adjudications=2,
                            rule_probes_after=True, adopt_second_on_drop=True, probation_jobs=10,
                            plant_faults={DESCRIPTION: SHARED_MISTAKE["code"]},
                            plant_second_faults={DESCRIPTION: SHARED_ALIKE}, **overrides)
        for n in range(1, 6):
            router.handle(request(n))
            router.drain()
        router.handle(request(4, note="an ordinary day"))  # the shared fault shows here
        router.drain()
        for n in range(6, 9):  # race jobs after the drop: a rewrite may start on these
            router.handle(request(n))
            router.drain()
        return router.summary(next(iter(router._records)))

    def test_after_a_rejected_second_program_the_model_rewrites_only_when_set(self):
        before = self._drop_then_jobs()
        self.assertEqual([(a["outcome"], a.get("source")) for a in before["attempts"]],
                         [("ADOPTED", None), ("REJECTED", "second_program")])
        self.assertIsNone(before["program"])  # V19: no rewrite, the task stays on the race
        after = self._drop_then_jobs(second_programs_uncounted=True)
        self.assertEqual([(a["outcome"], a.get("source")) for a in after["attempts"]],
                         [("ADOPTED", None), ("REJECTED", "second_program"), ("ADOPTED", None)])
        self.assertEqual(after["program"]["code"], RIGHT["code"])


class RewriteProbeTests(unittest.TestCase):
    """Rule probes V21: ``rewrite_probes`` sets how many edge-case jobs probe a program
    written after the task's program was dropped. The first program is probed as before."""

    def run_drop(self, **overrides):
        fake_calls = []
        router = UncountedSecondTests._drop_then_jobs(self, program_probes=3, second_programs_uncounted=True,
                                                      _calls=fake_calls, **overrides)
        return router, fake_calls

    def test_a_rewrite_after_a_drop_skips_probes_with_rewrite_probes_0(self):
        summary, calls = self.run_drop(rewrite_probes=0)
        planted, second, rewrite = summary["attempts"]
        self.assertEqual(rewrite["outcome"], "ADOPTED")
        self.assertTrue(rewrite["rewrite"])
        self.assertIsNone(rewrite.get("probes"))  # not probed
        self.assertIn("tried", rewrite["times"])
        self.assertNotIn("probed", rewrite["times"])
        self.assertIsNotNone(planted.get("probes"))  # the first program is probed as before
        self.assertNotIn("rewrite", planted)
        self.assertEqual(sum(c.startswith("List edge-case") for c in calls), 1)

    def test_without_rewrite_probes_a_rewrite_is_probed_like_any_program(self):
        summary, calls = self.run_drop()
        rewrite = summary["attempts"][2]
        self.assertTrue(rewrite["rewrite"])
        self.assertIsNotNone(rewrite.get("probes"))
        self.assertIn("probed", rewrite["times"])
        self.assertEqual(sum(c.startswith("List edge-case") for c in calls), 2)

    def test_a_rewrite_can_get_fewer_probes_than_the_first_program(self):
        summary, calls = self.run_drop(rewrite_probes=1)
        prompts = [c for c in calls if c.startswith("List edge-case")]
        self.assertEqual(len(prompts), 2)
        self.assertTrue(summary["attempts"][2]["rewrite"])


class RewriteAtDropTests(unittest.TestCase):
    """Rule probes V22: with ``rewrite_at_drop``, the model's rewrite is queued at the
    drop, not from the first race job after it."""

    def drop_only(self, **overrides):
        # the drop job and nothing after it: no race job, so no _observe after the drop
        class RightRace(Fake):
            def __call__(self, prompt, config, api_key):
                if prompt.startswith("Carry out the task"):
                    i = job_inputs(prompt)
                    label = "sale" if "sale" in i["note"] else "normal"
                    return RemoteResult(True, text=f"ANSWER: {right_total(i['n'], label)}",
                                        model=config["model"], total_ms=1.0)
                if "ordinary day" in prompt and not prompt.startswith(("Write", "Two programs")):
                    return RemoteResult(True, text='ANSWER: "normal"', model=config["model"], total_ms=1.0)
                return super().__call__(prompt, config, api_key)
        router = RuleProbeTests.build(self, RightRace([RIGHT, RIGHT]), rule_probes=20, rule_adjudications=2,
                                      rule_probes_after=True, adopt_second_on_drop=True, probation_jobs=10,
                                      second_programs_uncounted=True, rewrite_probes=0,
                                      plant_faults={DESCRIPTION: SHARED_MISTAKE["code"]}, **overrides)
        for n in range(1, 6):
            router.handle(request(n))
            router.drain()
        router.handle(request(4, note="an ordinary day"))  # the planted fault shows here
        router.drain()
        return router.summary(next(iter(router._records)))

    def outcomes(self, summary):
        return [(a["outcome"], a.get("source") or "model") for a in summary["attempts"]]

    def test_without_the_setting_no_rewrite_starts_until_a_race_job(self):
        summary = self.drop_only(plant_second_faults={DESCRIPTION: SHARED_ALIKE})
        self.assertEqual(summary["demotions"][0]["reason"], "AUDIT_MISMATCH")
        self.assertEqual(self.outcomes(summary), [("ADOPTED", "model"), ("REJECTED", "second_program")])
        self.assertIsNone(summary["program"])

    def test_with_the_setting_the_rewrite_follows_the_drop_at_once(self):
        summary = self.drop_only(rewrite_at_drop=True, plant_second_faults={DESCRIPTION: SHARED_ALIKE})
        self.assertEqual(sorted(self.outcomes(summary)),
                         sorted([("ADOPTED", "model"), ("REJECTED", "second_program"), ("ADOPTED", "model")]))
        rewrite = summary["attempts"][-1] if summary["attempts"][-1].get("rewrite") else summary["attempts"][1]
        self.assertTrue(rewrite["rewrite"])
        self.assertEqual(summary["program"]["code"], RIGHT["code"])

    def test_a_right_second_program_and_the_rewrite_race_one_is_adopted(self):
        # no planted second: the rule check's own second program is right, and the
        # rule check drops the planted program; second program and rewrite both follow
        summary = self.drop_only(rewrite_at_drop=True)
        after = [o for o in self.outcomes(summary)[1:]]
        self.assertEqual(sorted(o for o, _ in after), ["ADOPTED", "NOT_NEEDED"])
        self.assertEqual(summary["program"]["code"], RIGHT["code"])


# Rule probes V24 (test only): the planted mistake split in two. The second program is
# wrong where n is odd on a normal day, the third where n is even; on its own part, each
# gives the planted program's answer.
SECOND_PART = ("def solve(inputs, readings):\n    t = inputs['n'] * 3\n"
               "    return t // 2 if readings['day'] == 'sale' or inputs['n'] % 2 == 1 else t\n")
THIRD_PART = ("def solve(inputs, readings):\n    t = inputs['n'] * 3\n"
              "    return t // 2 if readings['day'] == 'sale' or inputs['n'] % 2 == 0 else t\n")
CHAIN = {"plant_faults": {DESCRIPTION: SHARED_MISTAKE["code"]}, "plant_second_faults": {DESCRIPTION: SECOND_PART},
         "plant_third_faults": {DESCRIPTION: THIRD_PART}}


class NotNeededUncountedTests(unittest.TestCase):
    """Rule probes V24: with ``not_needed_uncounted`` on, an attempt recorded
    ``NOT_NEEDED`` does not use up one of ``max_plan_attempts``, so after the rewrite
    started at a drop is overtaken by the second program, a later drop of that second
    program can still be followed by a rewrite."""

    def router(self, fake=None, **overrides):
        return RuleProbeTests.build(self, fake or Fake([]), **overrides)

    def test_attempts_left_ignores_not_needed_only_when_set(self):
        record = {"attempts": [{"outcome": "ADOPTED"}, {"outcome": "NOT_NEEDED"}]}
        self.assertFalse(self.router()._attempts_left(record))
        self.assertTrue(self.router(not_needed_uncounted=True)._attempts_left(record))

    def test_rejected_attempts_still_count(self):
        router = self.router(not_needed_uncounted=True)
        self.assertFalse(router._attempts_left({"attempts": [{"outcome": "ADOPTED"}, {"outcome": "NOT_NEEDED"},
                                                             {"outcome": "REJECTED"}]}))
        both = self.router(not_needed_uncounted=True, second_programs_uncounted=True)
        self.assertTrue(both._attempts_left({"attempts": [
            {"outcome": "ADOPTED"}, {"outcome": "ADOPTED", "source": "second_program"},
            {"outcome": "NOT_NEEDED"}, {"outcome": "REJECTED", "source": "second_program"}]}))

    def test_the_planted_second_program_is_checked_against_the_planted_third(self):
        router = self.router(Fake([RIGHT, RIGHT]), rule_probes=20, rule_adjudications=3, rule_probes_after=True,
                             rule_drop_first=True, adopt_second_on_drop=True, second_programs_uncounted=True,
                             **CHAIN)
        for n in range(1, 6):
            router.handle(request(n))
            router.drain()
        summary = router.summary(next(iter(router._records)))
        first, second = summary["rule_checks"][:2]
        self.assertEqual(first["second_code"], SECOND_PART)  # check on the planted program
        self.assertEqual(second["second_code"], THIRD_PART)  # check on the planted second, once adopted
        self.assertTrue(second["second_planted"])
        self.assertEqual([d["reason"] for d in summary["demotions"]], ["RULE_PROBE", "RULE_PROBE"])
        seconds = [a for a in summary["attempts"] if a.get("source") == "second_program"]
        self.assertEqual([a["outcome"] for a in seconds], ["ADOPTED", "REJECTED"])
        # the third repeats the planted mistake on the case decided at the first drop
        self.assertEqual(seconds[1]["rule_probes"]["failures"][0]["why"], "KNOWN_CASE")
        self.assertEqual(summary["program"]["code"], RIGHT["code"])  # the model's rewrite, from a race job

    def gated_chain(self, **overrides):
        """The rewrite started at the first drop is written only once the planted second
        program is adopted, and the check on that second program starts only once the
        rewrite is recorded: so the rewrite ends ``NOT_NEEDED`` before the second drop."""
        class Gated(Fake):
            def __init__(self):
                super().__init__([RIGHT, RIGHT, RIGHT])
                self.router, self.writes, self.gate = None, {"planner": 0, "second": 0}, threading.Lock()

            def attempts(self):
                with self.router._lock:
                    return [a for r in self.router._records.values() for a in r["attempts"]]

            def wait_for(self, done):
                deadline = time.time() + 5
                while time.time() < deadline and not done():
                    time.sleep(0.01)

            def __call__(self, prompt, config, api_key):
                if prompt.startswith("Write a program"):
                    kind = "second" if config["model"] == "second" else "planner"
                    with self.gate:
                        self.writes[kind] += 1
                        n = self.writes[kind]
                    if kind == "planner" and n == 2:  # the rewrite started at the first drop
                        self.wait_for(lambda: any(a.get("source") == "second_program" and a["outcome"] == "ADOPTED"
                                                  for a in self.attempts()))
                    if kind == "second" and n == 2:  # the check on the adopted second program
                        self.wait_for(lambda: any(a["outcome"] == "NOT_NEEDED" for a in self.attempts())
                                      and not self.router._busy)
                return super().__call__(prompt, config, api_key)
        fake = Gated()
        router = self.router(fake, rule_probes=20, rule_adjudications=3, rule_probes_after=True,
                             rule_drop_first=True, adopt_second_on_drop=True, second_programs_uncounted=True,
                             rewrite_at_drop=True, rewrite_probes=0, **CHAIN, **overrides)
        fake.router = router
        router.handle(request(1))
        router.drain()
        router.handle(request(2))  # the second example: the program is written, and both drops follow
        router.drain()
        return router.summary(next(iter(router._records)))

    def outcomes(self, summary):
        return [(a["outcome"], a.get("source") or "model") for a in summary["attempts"]]

    def test_without_the_setting_no_rewrite_follows_the_second_drop(self):
        summary = self.gated_chain()
        self.assertEqual([d["reason"] for d in summary["demotions"]], ["RULE_PROBE", "RULE_PROBE"])
        self.assertEqual(self.outcomes(summary), [("ADOPTED", "model"), ("ADOPTED", "second_program"),
                                                  ("NOT_NEEDED", "model"), ("REJECTED", "second_program")])
        self.assertIsNone(summary["program"])  # 2 of 2 attempts used: the task stays on the race

    def test_with_the_setting_a_rewrite_follows_the_second_drop(self):
        summary = self.gated_chain(not_needed_uncounted=True)
        self.assertEqual([d["reason"] for d in summary["demotions"]], ["RULE_PROBE", "RULE_PROBE"])
        outcomes = self.outcomes(summary)
        self.assertEqual(outcomes[:3], [("ADOPTED", "model"), ("ADOPTED", "second_program"),
                                        ("NOT_NEEDED", "model")])
        # the rewrite started at the second drop; here the planted third's trial and the
        # rewrite end at once, so either may be recorded first (or the rewrite may serve
        # before the third is tried, which is then skipped)
        later = summary["attempts"][3:]
        self.assertIn(("ADOPTED", "model"), self.outcomes({"attempts": later}))
        self.assertLessEqual(set(self.outcomes({"attempts": later})),
                             {("ADOPTED", "model"), ("REJECTED", "second_program")})
        self.assertTrue(next(a for a in later if a["outcome"] == "ADOPTED")["rewrite"])
        self.assertEqual(summary["program"]["code"], RIGHT["code"])


# Rule probes V25: a rewrite that gets every example wrong by one (as a '£' sign would)
OFF_BY_ONE = ("def solve(inputs, readings):\n    t = inputs['n'] * 3\n"
              "    return (t // 2 if readings['day'] == 'sale' else t) + 1\n")
# Rule probes V28: right on SALE_EXAMPLES (sale days only), wrong on every normal day;
# written apart from SHARED_MISTAKE, so the plant chain does not take it for the planted program
WRONG_ON_NORMAL = "def solve(inputs, readings):\n    return (inputs['n'] * 3) // 2\n"
SALE_EXAMPLES = [{"inputs": {"n": 1, "note": "big sale today"}, "expected": 1},
                 {"inputs": {"n": 2, "note": "big sale today"}, "expected": 3}]


class RewriteRepairTests(unittest.TestCase):
    """Rule probes V25: with ``rewrite_repairs``, a rewrite that fails its trial is shown,
    with the examples it got wrong, to the writer for a corrected program, within the
    same attempt."""

    def write(self, programs, rewrite=True, **overrides):
        fake = Fake(programs)
        calls = []

        def remote(prompt, config, api_key):
            calls.append(prompt)
            return fake(prompt, config, api_key)
        router = RuleProbeTests.build(self, remote, **overrides)
        return router._write(DESCRIPTION, SALE_EXAMPLES, rewrite=rewrite), calls

    def test_a_failed_rewrite_is_repaired_and_adopted_in_one_attempt(self):
        attempt, calls = self.write([{"readings": READING, "code": OFF_BY_ONE}, RIGHT], rewrite_repairs=1)
        self.assertEqual(attempt["outcome"], "ADOPTED")
        self.assertEqual(attempt["program"]["code"], RIGHT["code"])
        self.assertEqual(attempt["trial"], {"examples": 2, "passed": 2})
        (repair,) = attempt["repairs"]
        self.assertEqual((repair["first_passed"], repair["shown"], repair["passed"]), (0, 2, 2))
        self.assertEqual(repair["from_program"]["code"], OFF_BY_ONE)
        self.assertEqual(repair["program"]["code"], RIGHT["code"])  # kept, even if the attempt is not needed
        self.assertEqual([(c["expected"], c["got"]) for c in repair["shown_cases"]], [(1, 2), (3, 4)])
        self.assertNotIn("planted", repair)
        prompt = [c for c in calls if c.startswith("Write a program")][-1]
        self.assertIn("gave wrong results on worked examples", prompt)
        self.assertIn(json.dumps(OFF_BY_ONE), prompt)  # the failing program is shown
        self.assertIn('expected 1; it returned 2', prompt)  # with what it got wrong
        self.assertIn('its readings gave {"day": "sale"}', prompt)

    def test_without_the_setting_a_failed_rewrite_is_rejected(self):
        attempt, _ = self.write([{"readings": READING, "code": OFF_BY_ONE}, RIGHT])
        self.assertEqual(attempt["outcome"], "REJECTED")
        self.assertNotIn("repairs", attempt)

    def test_a_first_program_is_not_repaired(self):
        attempt, _ = self.write([{"readings": READING, "code": OFF_BY_ONE}, RIGHT], rewrite=False, rewrite_repairs=1)
        self.assertEqual(attempt["outcome"], "REJECTED")
        self.assertNotIn("repairs", attempt)

    def test_a_repair_that_still_fails_is_rejected_after_one_try(self):
        bad = {"readings": READING, "code": OFF_BY_ONE}
        attempt, calls = self.write([bad, bad, RIGHT], rewrite_repairs=1)
        self.assertEqual(attempt["outcome"], "REJECTED")
        self.assertEqual([r["passed"] for r in attempt["repairs"]], [0])
        self.assertEqual(sum(c.startswith("Write a program") for c in calls), 2)

    def test_a_passing_rewrite_is_not_repaired(self):
        attempt, calls = self.write([RIGHT, RIGHT], rewrite_repairs=1)
        self.assertEqual(attempt["outcome"], "ADOPTED")
        self.assertNotIn("repairs", attempt)
        self.assertEqual(sum(c.startswith("Write a program") for c in calls), 1)

    def test_a_planted_rewrite_replaces_the_rewrite_only_and_is_repaired(self):
        attempt, _ = self.write([RIGHT, RIGHT], rewrite_repairs=1, plant_rewrite_faults={DESCRIPTION: OFF_BY_ONE})
        self.assertIn("planted_rewrite", attempt)
        self.assertEqual(attempt["repairs"][0]["from_program"]["code"], OFF_BY_ONE)
        self.assertEqual(attempt["program"]["code"], RIGHT["code"])  # the model's repair
        first, _ = self.write([RIGHT], rewrite=False, plant_rewrite_faults={DESCRIPTION: OFF_BY_ONE})
        self.assertNotIn("planted_rewrite", first)
        self.assertEqual(first["outcome"], "ADOPTED")

    def test_a_planted_repair_replaces_the_repaired_program_as_written(self):
        attempt, _ = self.write([RIGHT, RIGHT], rewrite_repairs=1, plant_rewrite_faults={DESCRIPTION: OFF_BY_ONE},
                                plant_repair_faults={DESCRIPTION: WRONG_ON_NORMAL})
        self.assertEqual(attempt["outcome"], "ADOPTED")  # sale days only: the trial cannot see it
        self.assertEqual(attempt["trial"], {"examples": 2, "passed": 2})
        self.assertEqual(attempt["program"]["code"], WRONG_ON_NORMAL)
        self.assertEqual(attempt["program"]["readings"], RIGHT["readings"])  # the repair's readings kept
        self.assertEqual(attempt["sha256"], hashlib.sha256(WRONG_ON_NORMAL.encode("utf-8")).hexdigest())
        (repair,) = attempt["repairs"]
        self.assertEqual(repair["program"]["code"], WRONG_ON_NORMAL)
        self.assertEqual(repair["planted"]["over_program"]["code"], RIGHT["code"])  # the model's repair, kept
        self.assertEqual(repair["planted"]["over"], hashlib.sha256(RIGHT["code"].encode("utf-8")).hexdigest())

    def test_a_planted_repair_that_fails_its_trial_is_rejected(self):
        attempt, _ = self.write([RIGHT, RIGHT], rewrite_repairs=1, plant_rewrite_faults={DESCRIPTION: OFF_BY_ONE},
                                plant_repair_faults={DESCRIPTION: OFF_BY_ONE})
        self.assertEqual(attempt["outcome"], "REJECTED")
        self.assertEqual(attempt["repairs"][0]["passed"], 0)
        self.assertEqual(attempt["rejected_program"]["code"], OFF_BY_ONE)

    def test_a_rewrite_that_needs_no_repair_is_not_planted(self):
        attempt, _ = self.write([RIGHT], rewrite_repairs=1, plant_repair_faults={DESCRIPTION: WRONG_ON_NORMAL})
        self.assertEqual(attempt["outcome"], "ADOPTED")
        self.assertNotIn("repairs", attempt)
        self.assertEqual(attempt["program"]["code"], RIGHT["code"])

    def test_in_a_run_a_planted_repair_is_adopted_then_dropped_by_its_held_audit(self):
        # right on every job the run has seen (sale days, and the normal day of 4 items),
        # wrong on a normal day of 5 or more
        late = ("def solve(inputs, readings):\n    t = inputs['n'] * 3\n"
                "    return t // 2 if readings['day'] == 'sale' or inputs['n'] >= 5 else t\n")

        class RightRace(Fake):
            def __call__(self, prompt, config, api_key):
                if prompt.startswith("Carry out the task"):
                    i = job_inputs(prompt)
                    label = "sale" if "sale" in i["note"] else "normal"
                    return RemoteResult(True, text=f"ANSWER: {right_total(i['n'], label)}",
                                        model=config["model"], total_ms=1.0)
                if "ordinary day" in prompt and not prompt.startswith(("Write", "Two programs")):
                    return RemoteResult(True, text='ANSWER: "normal"', model=config["model"], total_ms=1.0)
                return super().__call__(prompt, config, api_key)
        router = RuleProbeTests.build(self, RightRace([RIGHT, RIGHT, RIGHT]), rule_probes=20,
                                      rule_adjudications=2, rule_probes_after=True, adopt_second_on_drop=True,
                                      probation_jobs=10, probation_hold=True, second_programs_uncounted=True,
                                      rewrite_at_drop=True, rewrite_probes=0, rewrite_repairs=1,
                                      plant_faults={DESCRIPTION: SHARED_MISTAKE["code"]},
                                      plant_second_faults={DESCRIPTION: SHARED_ALIKE},
                                      plant_rewrite_faults={DESCRIPTION: OFF_BY_ONE},
                                      plant_repair_faults={DESCRIPTION: late})
        for n in range(1, 6):
            router.handle(request(n))
            router.drain()
        router.handle(request(4, note="an ordinary day"))  # the planted first program's audit drop
        router.drain()
        template = next(iter(router._records))
        summary = router.summary(template)
        rewrite = next(a for a in summary["attempts"] if a.get("rewrite"))
        self.assertEqual(rewrite["outcome"], "ADOPTED")
        self.assertEqual(summary["program"]["code"], late)  # the planted repair serves
        self.assertEqual(rewrite["repairs"][0]["planted"]["over_program"]["code"], RIGHT["code"])
        result = router.handle(request(5, note="an ordinary day"))  # where the planted repair is wrong
        router.drain()
        self.assertEqual((result["value"], result["route"]), (15, write_once.HELD_ROUTE))  # held: the audit's answer
        summary = router.summary(template)
        self.assertEqual((summary["demotions"][-1]["reason"], summary["demotions"][-1]["sha256"]),
                         ("AUDIT_MISMATCH", hashlib.sha256(late.encode("utf-8")).hexdigest()))

    def test_in_a_run_the_repaired_rewrite_follows_a_rejected_second_program(self):
        def run(**overrides):
            class RightRace(Fake):
                def __call__(self, prompt, config, api_key):
                    if prompt.startswith("Carry out the task"):
                        i = job_inputs(prompt)
                        label = "sale" if "sale" in i["note"] else "normal"
                        return RemoteResult(True, text=f"ANSWER: {right_total(i['n'], label)}",
                                            model=config["model"], total_ms=1.0)
                    if "ordinary day" in prompt and not prompt.startswith(("Write", "Two programs")):
                        return RemoteResult(True, text='ANSWER: "normal"', model=config["model"], total_ms=1.0)
                    return super().__call__(prompt, config, api_key)
            router = RuleProbeTests.build(self, RightRace([RIGHT, RIGHT, RIGHT]), rule_probes=20,
                                          rule_adjudications=2, rule_probes_after=True, adopt_second_on_drop=True,
                                          probation_jobs=10, second_programs_uncounted=True, rewrite_at_drop=True,
                                          rewrite_probes=0, plant_faults={DESCRIPTION: SHARED_MISTAKE["code"]},
                                          plant_second_faults={DESCRIPTION: SHARED_ALIKE},
                                          plant_rewrite_faults={DESCRIPTION: OFF_BY_ONE}, **overrides)
            for n in range(1, 6):
                router.handle(request(n))
                router.drain()
            router.handle(request(4, note="an ordinary day"))  # the planted fault shows here: an audit drop
            router.drain()
            return router.summary(next(iter(router._records)))
        before = run()
        self.assertEqual(sorted((a["outcome"], a.get("source") or "model") for a in before["attempts"]),
                         sorted([("ADOPTED", "model"), ("REJECTED", "second_program"), ("REJECTED", "model")]))
        self.assertIsNone(before["program"])  # 2 of 2 used: the task stays on the race
        after = run(rewrite_repairs=1)
        rewrite = next(a for a in after["attempts"] if a.get("rewrite"))
        self.assertEqual(rewrite["outcome"], "ADOPTED")
        self.assertEqual(len(rewrite["repairs"]), 1)
        self.assertEqual(after["program"]["code"], RIGHT["code"])


CAR = ("Price a mobile car-valeting visit. cars is the number of vehicles of the same kind (at least 1), "
       "interior is 1 if the inside of every vehicle is cleaned too and 0 if not, and miles is the distance "
       "to the customer in whole miles (0 or more); the vehicle_note input is the customer's message. An "
       "outside wash costs per vehicle 15.00 for a hatchback, 20.00 for an SUV and 25.00 for a van. Travel "
       "costs 0.40 for each mile beyond the first 10.")
LOCK = ("Price a locksmith callout. locks is the number of locks worked on (at least 1) and hour the hour "
        "the call comes in, from 0 to 23; the job_note input is the customer's message. The callout fee is "
        "60.00 for a lockout, 50.00 for a replacement and 90.00 for a safe. At most 10 locks are worked on.")


class StatedRangeTests(unittest.TestCase):
    """Rule probes V18: generated inputs keep to each input's stated range."""

    def test_each_input_is_read_from_its_own_clause(self):
        got = rule_probes.stated_ranges(CAR, ["cars", "interior", "miles", "vehicle_note"])
        self.assertEqual(got, {"cars": {"low": 1.0, "high": None, "values": None},
                               "interior": {"low": None, "high": None, "values": [0, 1]},
                               "miles": {"low": 0.0, "high": None, "values": None}})
        got = rule_probes.stated_ranges(LOCK, ["locks", "hour", "job_note"])
        # "At most 10" is in another sentence, so it does not bound locks
        self.assertEqual(got, {"locks": {"low": 1.0, "high": None, "values": None},
                               "hour": {"low": 0.0, "high": 23.0, "values": None}})

    def test_an_input_with_no_stated_range_is_left_out(self):
        self.assertEqual(rule_probes.stated_ranges(DESCRIPTION, ["n", "note"]), {})

    def test_generated_inputs_with_ranges_stay_inside_them(self):
        inputs = {"cars": 2, "interior": 1, "miles": 12, "vehicle_note": "x"}
        labels = {"vehicle_note": ["hatchback", "suv", "van"]}
        ranges = rule_probes.stated_ranges(CAR, ["cars", "interior", "miles"])
        free = rule_probes.generated_inputs(CAR, inputs, labels, 200, 3)
        self.assertTrue(any(c["interior"] not in (0, 1) for c in free))  # what V17 met
        kept = rule_probes.generated_inputs(CAR, inputs, labels, 200, 3, ranges)
        self.assertEqual(len(kept), 200)
        self.assertTrue(all(c["interior"] in (0, 1) and c["cars"] >= 1 and c["miles"] >= 0 for c in kept))
        self.assertEqual({c["interior"] for c in kept}, {0, 1})
        self.assertGreater(len({c["cars"] for c in kept}), 3)  # other inputs still vary

    def test_a_check_records_the_ranges_it_used_only_with_the_setting(self):
        build = RuleProbeTests.build
        for on in (False, True):
            router = build(self, Fake([]), rule_probes=20, rule_adjudications=1, rule_inputs_in_range=on)
            summary = rule_probes.check(router, DESCRIPTION.replace("the number of items", "the number of items "
                                                                     "(at least 1)"),
                                        {"n": 2, "note": "x"}, {**SHARED_MISTAKE, "sha256": "s"})
            self.assertEqual("ranges" in summary, on)
            if on:
                self.assertEqual(summary["ranges"], {"n": {"low": 1.0, "high": None, "values": None}})


class DropFirstTests(unittest.TestCase):
    """Rule probes V18: with ``rule_drop_first`` the check ends at its first case decided
    against the program. The program would fail on that case anyway; the rest only
    delayed the drop."""

    build = RuleProbeTests.build
    run_jobs = RuleProbeTests.run_jobs

    def test_the_check_stops_at_the_first_case_against_the_program(self):
        router = self.build(Fake([]), rule_probes=20, rule_adjudications=4, rule_drop_first=True)
        summary = rule_probes.check(router, DESCRIPTION, {"n": 2, "note": "x"}, {**SHARED_MISTAKE, "sha256": "s"})
        self.assertEqual((summary["adjudicated"], summary["failed"], summary["stopped"]), (1, 1, "first_against"))
        self.assertEqual([v["verdict"] for v in summary["verdicts"]], ["second"])
        self.assertEqual(len(summary["rule_cases"]), 1)

    def test_without_the_setting_every_picked_case_is_judged(self):
        router = self.build(Fake([]), rule_probes=20, rule_adjudications=4)
        summary = rule_probes.check(router, DESCRIPTION, {"n": 2, "note": "x"}, {**SHARED_MISTAKE, "sha256": "s"})
        self.assertGreater(summary["adjudicated"], 1)
        self.assertNotIn("stopped", summary)
        self.assertEqual(summary["failed"], summary["adjudicated"])

    def test_cases_that_back_the_program_do_not_stop_the_check(self):
        router = self.build(Fake([], adjudicators_right=False), rule_probes=20, rule_adjudications=4,
                            rule_drop_first=True)
        summary = rule_probes.check(router, DESCRIPTION, {"n": 2, "note": "x"}, {**SHARED_MISTAKE, "sha256": "s"})
        self.assertGreater(summary["adjudicated"], 1)
        self.assertEqual((summary["failed"], summary["program_won"]), (0, summary["adjudicated"]))

    def test_after_adoption_the_program_is_dropped_after_one_case(self):
        summary, _ = self.run_jobs(Fake([SHARED_MISTAKE]), rule_probes=20, rule_adjudications=4,
                                   rule_probes_after=True, adopt_second_on_drop=True, rule_drop_first=True)
        self.assertEqual(summary["demotions"][0]["reason"], "RULE_PROBE")
        check = summary["rule_checks"][0]
        self.assertEqual((check["adjudicated"], check["stopped"]), (1, "first_against"))
        self.assertEqual(summary["program"]["code"], RIGHT["code"])  # the second program serves


class ListedValueTests(unittest.TestCase):
    def test_strings_are_drawn_from_values_the_task_lists(self):
        description = "The vehicles input is a JSON array of vehicle types (car, suv or van). Van washes cost 10."
        cases = rule_probes.generated_inputs(description, {"vehicles": ["car", "car"], "note": "x"},
                                             ["note"], 100, 1)
        kinds = {v for c in cases for v in c["vehicles"]}
        self.assertEqual(kinds, {"car", "suv", "van"})
        self.assertTrue(any(c["vehicles"].count("van") >= 3 for c in cases))

    def test_a_listed_group_not_holding_the_value_is_ignored(self):
        description = "Choose a size (small, medium or large) for the box."
        cases = rule_probes.generated_inputs(description, {"colour": "red", "note": "x"}, ["note"], 50, 1)
        self.assertEqual({c["colour"] for c in cases}, {"red"})


class PickTests(unittest.TestCase):
    def case(self, labels, program, second):
        return {"inputs": {}, "labels": labels, "program": program, "second": second}

    def test_a_rare_kind_is_judged_ahead_of_more_of_a_common_one(self):
        common = [self.case({"t": "a"}, f"a: total {n} | n 1", f"a: total {n + 1} | n 1") for n in range(400)]
        rare = [self.case({"t": "b"}, "b: total 5 | n 2", "b: total 5 | n 3")]
        chosen = rule_probes._pick(common + rare, 3)
        self.assertIn(rare[0], chosen)
        self.assertEqual(len(chosen), 3)

    def test_kinds_differ_by_label_set_and_by_which_fields_differ(self):
        a = self.case({"t": "a"}, "x 1 y 2", "x 9 y 2")
        b = self.case({"t": "a"}, "x 1 y 2", "x 1 y 9")
        c = self.case({"t": "b"}, "x 1 y 2", "x 9 y 2")
        d = self.case({"t": "a"}, "x 1", "x 1 y 2")
        self.assertEqual(len({rule_probes._kind(k) for k in (a, b, c, d)}), 4)
        self.assertEqual(rule_probes._kind(a), rule_probes._kind(self.case({"t": "a"}, "x 5 y 6", "x 7 y 6")))

    def test_fewer_disagreements_than_the_limit_are_all_judged(self):
        cases = [self.case({"t": "a"}, str(n), str(n + 1)) for n in range(4)]
        self.assertEqual(rule_probes._pick(cases, 12), cases)


class AuditQuorumTests(unittest.TestCase):
    """``audit_decide_at_quorum``: an audit is decided as racers answer (rule probes V12)."""

    def build(self, **overrides):
        router = RuleProbeTests.build(self, Fake([]), **overrides)  # no store: nothing saved
        router._records["t"] = {"program": {"sha256": "p", "readings": [], "code": ""},
                                "attempts": [], "demotions": [], "examples": [], "rule_cases": []}
        return router

    @staticmethod
    def future(value=None, valid=True):
        from concurrent.futures import Future
        f = Future()
        if value is not None or not valid:
            f.set_result({"valid": valid, "value": value, "model": "m"})
        return f

    def audit(self, router, futures, served=10, wait=5):
        import threading
        import types
        req = types.SimpleNamespace(template="t", inputs={"n": 1}, description="d")
        done = threading.Event()
        threading.Thread(target=lambda: (router._audit(req, futures, served, "p"), done.set()),
                         daemon=True).start()
        self.done = done
        return done.wait(wait)

    def test_a_mismatch_is_decided_when_a_quorum_agree_without_waiting_for_the_rest(self):
        router = self.build(audit_decide_at_quorum=True)
        slow = self.future()
        self.assertTrue(self.audit(router, [self.future(12), self.future(12), slow]))
        record = router._records["t"]
        self.assertIsNone(record["program"])
        self.assertEqual(record["demotions"][0]["reason"], "AUDIT_MISMATCH")
        entry = record["audit_log"][0]
        self.assertEqual((entry["decision"], entry["audit"], entry["answers"]), ("mismatch", 12, 2))
        self.assertNotIn("all_racers", entry)
        slow.set_result({"valid": True, "value": 10, "model": "m"})  # the last racer backs the program
        self.assertEqual(entry["all_racers"]["mismatch"], False)  # the all-racer rule would not drop
        self.assertEqual(record["audits"], {"checked": 1, "inconclusive": 1, "mismatches": 0})

    def test_an_answer_equal_to_the_served_one_ends_the_audit_with_no_drop(self):
        router = self.build(audit_decide_at_quorum=True)
        self.assertTrue(self.audit(router, [self.future(10), self.future(), self.future()]))
        record = router._records["t"]
        self.assertEqual(record["program"]["sha256"], "p")
        self.assertEqual(record["audit_log"][0]["decision"], "match")
        self.assertEqual(record["demotions"], [])

    def test_disagreeing_racers_leave_it_to_the_all_racer_rule(self):
        router = self.build(audit_decide_at_quorum=True)
        self.assertTrue(self.audit(router, [self.future(12), self.future(13), self.future(valid=False)]))
        record = router._records["t"]
        self.assertEqual(record["audit_log"][0]["decision"], "all_racers_no_mismatch")
        self.assertEqual(record["program"]["sha256"], "p")
        self.assertEqual(record["audit_log"][0]["all_racers"]["agreed"], False)

    def test_invalid_answers_do_not_count_toward_the_quorum(self):
        router = self.build(audit_decide_at_quorum=True)
        self.assertTrue(self.audit(router, [self.future(12), self.future(valid=False), self.future(12)]))
        entry = router._records["t"]["audit_log"][0]
        self.assertEqual((entry["decision"], entry["answers"]), ("mismatch", 2))

    def test_without_the_setting_the_audit_waits_for_every_racer(self):
        router = self.build()
        slow = self.future()
        self.assertFalse(self.audit(router, [self.future(12), self.future(12), slow], wait=0.3))  # waiting
        slow.set_result({"valid": True, "value": 10, "model": "m"})
        self.assertTrue(self.done.wait(5))
        record = router._records["t"]
        self.assertEqual(record["program"]["sha256"], "p")  # 12, 12, 10: no agreement, no drop
        self.assertNotIn("audit_log", record)

    def test_an_attempt_recorded_as_not_needed_gets_no_rule_check(self):
        import types
        router = self.build(rule_probes=20, rule_probes_after=True)
        checked = []
        router._rule_check = lambda *args: checked.append(args)
        router._write = lambda *args, **kwargs: {"outcome": "ADOPTED", "program": {"sha256": "y"}}
        router._busy["t"] = True
        req = types.SimpleNamespace(template="t", inputs={"n": 1}, description="d")
        router._attempt(req, None, [{"inputs": {"n": 1}, "expected": 3}])
        self.assertEqual(router._records["t"]["attempts"][0]["outcome"], "NOT_NEEDED")
        self.assertEqual(checked, [])


class ProbationHoldTests(unittest.TestCase):
    """``probation_hold``: a program answer on probation waits for its audit (rule probes V14)."""

    build = AuditQuorumTests.build
    future = staticmethod(AuditQuorumTests.future)

    def held(self, router, futures, served=10):
        import time
        import types
        req = types.SimpleNamespace(template="t", inputs={"n": 1}, description="d")
        return router._held(req, time.perf_counter(), futures, served, "p", None, False)

    def test_a_held_answer_the_audit_finds_wrong_is_replaced_by_the_audit_answer(self):
        router = self.build(audit_decide_at_quorum=True, probation_hold=True)
        result = self.held(router, [self.future(12), self.future(12), self.future()])
        self.assertEqual((result["value"], result["route"]), (12, write_once.HELD_ROUTE))
        self.assertEqual(result["program_value"], 10)
        self.assertIn("held_ms", result)
        record = router._records["t"]
        self.assertIsNone(record["program"])
        self.assertEqual(record["demotions"][0]["reason"], "AUDIT_MISMATCH")
        self.assertTrue(record["audit_log"][0]["held"])

    def test_a_held_answer_the_audit_backs_is_served(self):
        router = self.build(audit_decide_at_quorum=True, probation_hold=True)
        result = self.held(router, [self.future(10), self.future(), self.future()])
        self.assertEqual((result["value"], result["route"]), (10, write_once.PROGRAM_ROUTE))
        self.assertEqual(router._records["t"]["program"]["sha256"], "p")

    def test_an_excused_mismatch_serves_the_program_answer(self):
        router = self.build(audit_decide_at_quorum=True, probation_hold=True, audit_reading_check=True)
        router._reading_explains = lambda *args: True
        result = self.held(router, [self.future(12), self.future(12), self.future()])
        self.assertEqual((result["value"], result["route"]), (10, write_once.PROGRAM_ROUTE))
        record = router._records["t"]
        self.assertEqual(record["program"]["sha256"], "p")
        self.assertEqual(record["audits"]["reading_mismatches"], 1)  # counted before all racers answered

    def test_in_a_run_the_wrong_answer_is_never_served_and_the_second_program_takes_over(self):
        class RightRace(Fake):
            def __call__(self, prompt, config, api_key):
                if prompt.startswith("Carry out the task"):
                    i = job_inputs(prompt)
                    label = "sale" if "sale" in i["note"] else "normal"
                    return RemoteResult(True, text=f"ANSWER: {right_total(i['n'], label)}",
                                        model=config["model"], total_ms=1.0)
                if "ordinary day" in prompt and not prompt.startswith(("Write", "Two programs")):
                    return RemoteResult(True, text='ANSWER: "normal"', model=config["model"], total_ms=1.0)
                return super().__call__(prompt, config, api_key)
        router = RuleProbeTests.build(self, RightRace([SHARED_MISTAKE], adjudicators_right=False),
                                      rule_probes=20, rule_adjudications=2, rule_probes_after=True,
                                      adopt_second_on_drop=True, probation_jobs=10,
                                      audit_decide_at_quorum=True, probation_hold=True)
        for n in range(1, 6):
            router.handle(request(n))
            router.drain()
        result = router.handle(request(4, note="an ordinary day"))  # the shared mistake shows here
        router.drain()
        self.assertEqual((result["value"], result["route"]), (12, write_once.HELD_ROUTE))  # 4 x 3, not halved
        summary = router.summary(next(iter(router._records)))
        self.assertEqual(summary["demotions"][0]["reason"], "AUDIT_MISMATCH")
        self.assertEqual(summary["program"]["code"], RIGHT["code"])  # the second program serves

    def test_a_second_program_is_held_unless_hold_second_programs_is_off(self):
        second = {"sha256": "s", "source": "second_program", "served": 0}
        first = {"sha256": "f", "served": 0}
        held = self.build(probation_hold=True, probation_jobs=10)
        self.assertTrue(held._holds(second) and held._holds(first))
        unheld = self.build(probation_hold=True, probation_jobs=10, hold_second_programs=False)
        self.assertFalse(unheld._holds(second))
        self.assertTrue(unheld._holds(first))  # a written program is still held
        self.assertFalse(unheld._holds({**first, "served": 10}))  # off probation

    def test_in_a_run_the_second_program_serves_unheld_but_is_still_audited(self):
        class RightRace(Fake):
            def __call__(self, prompt, config, api_key):
                if prompt.startswith("Carry out the task"):
                    i = job_inputs(prompt)
                    label = "sale" if "sale" in i["note"] else "normal"
                    return RemoteResult(True, text=f"ANSWER: {right_total(i['n'], label)}",
                                        model=config["model"], total_ms=1.0)
                if "ordinary day" in prompt and not prompt.startswith(("Write", "Two programs")):
                    return RemoteResult(True, text='ANSWER: "normal"', model=config["model"], total_ms=1.0)
                return super().__call__(prompt, config, api_key)
        router = RuleProbeTests.build(self, RightRace([SHARED_MISTAKE], adjudicators_right=False),
                                      rule_probes=20, rule_adjudications=2, rule_probes_after=True,
                                      adopt_second_on_drop=True, probation_jobs=10,
                                      audit_decide_at_quorum=True, probation_hold=True,
                                      hold_second_programs=False)
        for n in range(1, 6):
            router.handle(request(n))
            router.drain()
        held = router.handle(request(4, note="an ordinary day"))
        router.drain()
        self.assertEqual(held["route"], write_once.HELD_ROUTE)  # the written program was held
        later = []
        for n in range(6, 9):
            later.append(router.handle(request(n)))
            router.drain()
        summary = router.summary(next(iter(router._records)))
        self.assertEqual(summary["program"]["code"], RIGHT["code"])
        self.assertEqual(summary["program"]["source"], "second_program")
        served = [r for r in later if r["route"] == write_once.PROGRAM_ROUTE]
        self.assertTrue(served)
        self.assertTrue(all("held_ms" not in r for r in served))  # not held
        audited = [e for e in summary["audit_log"] if not e["held"]]
        self.assertGreaterEqual(len(audited), len(served))  # but still audited on probation

    def test_after_probation_answers_are_not_held(self):
        router = RuleProbeTests.build(self, Fake([RIGHT]), probation_jobs=2, probation_hold=True,
                                      audit_decide_at_quorum=True)
        results = []
        for n in range(1, 9):
            results.append(router.handle(request(n)))
            router.drain()
        served = [r for r in results if r["route"] == write_once.PROGRAM_ROUTE]
        self.assertGreaterEqual(len(served), 3)
        self.assertTrue(all("held_ms" in r for r in served[:2]))
        self.assertTrue(all("held_ms" not in r for r in served[2:]))



class TooFewComparedTests(unittest.TestCase):
    """Bank weekly V1 (2026-12-15): a rule check that compared 1 of its 200 made-up cases
    passed. Under ``rule_min_compared_share`` of them, it is not run, not passed."""

    build = RuleProbeTests.build

    class CrashingSecond(HoldUntilCheckedTests.RightRace):
        def __call__(self, prompt, config, api_key):
            if prompt.startswith("Write a program") and config["model"] == "second":
                crashing = {"readings": READING, "code": "def solve(inputs, readings):\n"
                            "    if inputs['n'] != 1:\n        raise ValueError('no')\n"
                            "    t = inputs['n'] * 3\n    return t // 2 if readings['day'] == 'sale' else t\n"}
                return RemoteResult(True, text=json.dumps(crashing), model="second")
            return super().__call__(prompt, config, api_key)

    def run_check(self, share):
        router = self.build(self.CrashingSecond([RIGHT]), **HoldUntilCheckedTests.SETTINGS, rule_second_attempts=1,
                            hold_until_checked=True, hold_unchecked=True, rule_check_retries=1,
                            rule_min_compared_share=share)
        for n in range(1, 4):
            router.handle(request(n))
            router.drain()
        return router, router._records[next(iter(router._records))]

    def test_too_few_compared_is_not_a_pass_and_keeps_the_program_held(self):
        router, record = self.run_check(0.5)
        check = record["rule_checks"][0]
        self.assertLess(check["compared"], check["generated"] / 2)
        self.assertEqual((check["failed"], check["not_run"], check["too_few_compared"]), (0, True, True))
        self.assertEqual(len(record["rule_checks"]), 1)  # the same cases would come again: no retry
        self.assertEqual(record["checks_pending"], [record["program"]["sha256"]])
        later = router.handle(request(5))
        self.assertIn("held_ms", later)  # still held and audited

    def test_without_the_floor_the_same_check_passes_as_before(self):
        _, record = self.run_check(0)
        check = record["rule_checks"][0]
        self.assertLess(check["compared"], check["generated"] / 2)
        self.assertNotIn("not_run", check)
        self.assertEqual(record["checks_pending"], [])


class ConfirmedProbationTests(unittest.TestCase):
    """Bank weekly V1 (2026-12-15): 7 of 11 audits were undecided, yet probation ended after
    10 answers. With ``probation_confirmed`` only an audit that agreed counts."""

    build = RuleProbeTests.build

    def router(self, confirmed):
        router = self.build(Fake([]), probation_jobs=2, probation_confirmed=confirmed)
        router._records["t"] = {"program": {"sha256": "x", "served": 50}}
        return router

    def test_undecided_and_disagreeing_audits_do_not_end_probation(self):
        router = self.router(True)
        program = router._records["t"]["program"]
        job = type("Request", (), {"template": "t", "inputs": {"n": 1}})()
        self.assertTrue(router._probation_left(program))
        self.assertEqual(router._audit_act(job, 5, "x", False, None), "none")  # undecided
        router._confirm("t", "y")  # another program's audit
        self.assertEqual(program.get("confirmed", 0), 0)
        self.assertEqual(router._audit_act(job, 5, "x", True, 5), "none")  # agreed: confirmed
        self.assertTrue(router._probation_left(program))
        router._audit_act(job, 5, "x", True, 5)
        self.assertEqual(program["confirmed"], 2)
        self.assertFalse(router._probation_left(program))

    def test_without_the_setting_every_answer_served_counts(self):
        router = self.router(False)
        self.assertFalse(router._probation_left(router._records["t"]["program"]))

    def run_held(self, fake, jobs=8):
        router = self.build(fake, probation_hold=True, probation_jobs=2, probation_confirmed=True,
                            audit_decide_at_quorum=True)
        results = []
        for n in range(1, jobs + 1):
            results.append(router.handle(request(n)))
            router.drain()
        return results, router._records[next(iter(router._records))]

    def test_at_quorum_a_racer_matching_the_answer_confirms_it_and_probation_ends(self):
        results, record = self.run_held(Fake([RIGHT]))
        program = [r for r in results if r["route"] == write_once.PROGRAM_ROUTE]
        self.assertGreaterEqual(record["program"]["confirmed"], 2)
        self.assertIn("held_ms", program[0])
        self.assertNotIn("held_ms", program[-1])  # two matches: probation over

    def test_at_quorum_an_audit_no_racer_matches_does_not_end_probation(self):
        class Scattered(Fake):
            """After the first two jobs, every racer gives its own wrong answer."""
            def __call__(self, prompt, config, api_key):
                if prompt.startswith("Carry out the task") and job_inputs(prompt)["n"] > 2:
                    self.calls.append(prompt[:24])
                    wrong = 1000 + "abc".index(config["model"]) if config["model"] in "abc" else 999
                    return RemoteResult(True, text=f"ANSWER: {wrong}", model=config["model"], total_ms=1.0)
                return super().__call__(prompt, config, api_key)
        results, record = self.run_held(Scattered([RIGHT]))
        program = [r for r in results if r["route"] == write_once.PROGRAM_ROUTE]
        self.assertGreater(len(program), 2)
        self.assertEqual(record["program"].get("confirmed", 0), 0)
        self.assertTrue(all("held_ms" in r for r in program))  # still on probation

