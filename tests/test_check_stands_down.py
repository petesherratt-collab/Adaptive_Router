"""A rule check notices a drop made in another process (2026-12-12). In task-path smoke
tests V10 and V11 an audit in one process dropped the planted program while its rule
check waited in the writing process. That process saves nothing while it waits, so it
never saw the drop: 60 s later its check ran on the dropped program anyway and logged a
second drop. Routers on one store stand in for processes, as in
``tests/test_write_claims.py``."""

import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import threading
import time
import unittest

import planner
from tests.test_leave_calls import adopt, build
from tests import test_rule_probes as rule_probe_tests  # its test classes stay out of this module
from tests.test_rule_probes import DESCRIPTION, RIGHT, Fake, request, right_total
from tests.test_write_claims import RIGHT_TOO

CHECK = {"rule_probes": 20, "rule_adjudications": 2, "rule_probes_after": True,
         "audit_decide_at_quorum": True, "hold_until_checked": True}


def sha(program):
    return hashlib.sha256(program["code"].encode("utf-8")).hexdigest()


class GatedRace(rule_probe_tests.HoldUntilCheckedTests.RightRace):
    """``RightRace``; ``entered`` is set when the check's second-program write starts."""

    def __init__(self, programs):
        super().__init__(programs)
        self.entered = threading.Event()

    def __call__(self, prompt, config, api_key):
        if prompt.startswith("Write a program") and config["model"] == "second":
            self.entered.set()
        return super().__call__(prompt, config, api_key)


class StandDownTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.store = self.tmp / "programs"

    def process(self, fake, **overrides):
        fast, router = build(fake, self.store, **overrides)
        self.addCleanup(fast.close)
        return router

    def path(self):
        return next(self.store.glob("*.json"))

    def on_disk(self):
        return json.loads(self.path().read_text(encoding="utf-8"))

    def drop_elsewhere(self, dropped):
        """What another process's audit leaves on disk when it drops ``dropped``."""
        record = self.on_disk()
        inputs = request(3)["inputs"]
        record["program"] = None
        record["demotions"].append({"sha256": dropped, "reason": "AUDIT_MISMATCH", "inputs": inputs,
                                    "audit": right_total(inputs["n"], "sale"), "served": 0, "at": time.time()})
        self.path().write_text(json.dumps(record), encoding="utf-8")

    def adopted(self, router):
        router.handle(request(1))
        router.drain()
        router.handle(request(2))  # the second agreed example: the program is written and adopted
        deadline = time.time() + 5
        while (not list(self.store.glob("*.json")) or self.on_disk()["program"] is None) and time.time() < deadline:
            time.sleep(0.01)
        self.assertIsNotNone(self.on_disk()["program"])
        return next(iter(router._records))

    def wait_for_check(self, router, template, seconds):
        deadline = time.time() + seconds
        while not router._records[template].get("rule_checks") and time.time() < deadline:
            time.sleep(0.02)
        checks = router._records[template].get("rule_checks")
        self.assertTrue(checks, "the check was not logged in time")
        with router._lock:  # the check is logged in memory, then saved, under this lock
            pass
        return checks[0]

    def test_a_waiting_check_stands_down_when_another_process_drops_its_program(self):
        router = self.process(rule_probe_tests.HoldUntilCheckedTests.RightRace([RIGHT]), **CHECK,
                              plant_check_delay={DESCRIPTION: 5})
        template = self.adopted(router)
        self.drop_elsewhere(sha(RIGHT))
        check = self.wait_for_check(router, template, 3)  # well before the 5 s delay ends
        self.assertEqual(check["abandoned"], "before_second_program")
        self.assertLess(check["planted_delay"]["ended"] - check["planted_delay"]["started"], 3)
        saved = self.on_disk()
        self.assertIsNone(saved["program"])
        self.assertEqual([d["reason"] for d in saved["demotions"]], ["AUDIT_MISMATCH"])  # logged once
        self.assertEqual(saved["checks_pending"], [])
        self.assertIsNone(router._records[template]["program"])  # its own record now knows

    def test_a_failed_check_does_not_drop_again_what_another_process_dropped(self):
        router = self.process(Fake([RIGHT]))
        record = adopt(router)
        self.drop_elsewhere(record["program"]["sha256"])
        task = planner.TaskRequest.from_mapping(request(6))
        dropped, entry = router._record_check(task, record["program"]["sha256"],
                                              {"failed": 1, "rule_cases": []}, done=True)
        self.assertFalse(dropped)
        saved = self.on_disk()
        self.assertEqual([d["reason"] for d in saved["demotions"]], ["AUDIT_MISMATCH"])
        self.assertEqual(saved["rule_checks"][-1]["failed"], 1)  # the check is still logged
        self.assertIsNone(router._records[task.template]["program"])

    def test_a_failed_check_still_drops_a_program_that_serves(self):
        router = self.process(Fake([RIGHT]))
        record = adopt(router)
        task = planner.TaskRequest.from_mapping(request(6))
        dropped, _ = router._record_check(task, record["program"]["sha256"],
                                          {"failed": 1, "rule_cases": []}, done=True)
        self.assertTrue(dropped)
        self.assertEqual([d["reason"] for d in self.on_disk()["demotions"]], ["RULE_PROBE"])

    def test_its_second_program_is_still_tried_after_a_drop_elsewhere(self):
        fake = GatedRace([RIGHT_TOO])
        fake.release.clear()  # the check's second-program write waits
        router = self.process(fake, **CHECK, adopt_second_on_drop=True, rewrite_at_drop=False)
        template = self.adopted(router)
        self.assertTrue(fake.entered.wait(5), "the check did not start writing its second program")
        self.drop_elsewhere(sha(RIGHT_TOO))
        fake.release.set()
        deadline = time.time() + 5
        while self.on_disk()["program"] is None and time.time() < deadline:
            time.sleep(0.02)
        saved = self.on_disk()
        self.assertEqual(saved["program"]["sha256"], sha(RIGHT))  # the check's second program
        self.assertEqual(saved["program"]["source"], "second_program")
        self.assertEqual([d["reason"] for d in saved["demotions"]], ["AUDIT_MISMATCH"])
        second = [a for a in saved["attempts"] if a.get("source") == "second_program"]
        self.assertEqual(second[0]["trial"], {"examples": 3, "passed": 3})  # with the audit's case
        router.drain()
        first = next(c for c in router._records[template]["rule_checks"] if c["sha256"] == sha(RIGHT_TOO))
        self.assertEqual(first["failed"], 0)  # logged, and it dropped nothing

    def test_dropped_elsewhere_reads_the_record_on_disk(self):
        router = self.process(Fake([RIGHT]))
        record = adopt(router)
        template, serving = record["template"], record["program"]["sha256"]
        self.assertFalse(router._dropped_elsewhere(template, serving))
        self.assertTrue(router._dropped_elsewhere(template, "another"))
        self.drop_elsewhere(serving)
        self.assertTrue(router._dropped_elsewhere(template, serving))
        self.assertFalse(router._dropped_elsewhere("no such task", serving))  # no record: no drop

    def test_with_no_store_nothing_is_read(self):
        fast, router = build(Fake([RIGHT]))
        self.addCleanup(fast.close)
        record = adopt(router)
        self.assertFalse(router._dropped_elsewhere(record["template"], "another"))


if __name__ == "__main__":
    unittest.main()
