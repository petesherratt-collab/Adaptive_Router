"""An audit's drop is decided on the record as merged with the disk (2026-12-12). In
task-path smoke test V13 two jobs, in two processes, answered from the planted program at
once. Both were held, both audits found it wrong, and each process logged its own drop,
0.9 s apart: the second process decided on the record it had loaded, which still showed
the program. The second also asked to write a rewrite, and the claim refused it. Routers
on one store stand in for processes, as in ``tests/test_check_stands_down.py``."""

import copy
import json
from pathlib import Path
import shutil
import tempfile
import time
import unittest

import planner
import write_once
from tests.test_leave_calls import adopt, build
from tests.test_rule_probes import Fake, RIGHT, request, right_total


def task(n):
    return planner.TaskRequest.from_mapping(request(n))


def caught(n):
    """``(served, audit)`` for a job the program got wrong: the audit's answer is the
    right total, the served one is not."""
    right = right_total(n, "sale")
    return right + 1, right


class AuditDropTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.store = self.tmp / "programs"

    def process(self, store=True):
        fast, router = build(Fake([RIGHT]), self.store if store else None)
        self.addCleanup(fast.close)
        return router

    def on_disk(self):
        return json.loads(next(self.store.glob("*.json")).read_text(encoding="utf-8"))

    def two_processes(self):
        """The writer, with the program adopted, and a second process that has loaded the
        record with it, as a job does before it answers. Returns both and the sha."""
        writer = self.process()
        sha = adopt(writer)["program"]["sha256"]
        other = self.process()
        record, created = other._record(task(6))
        self.assertFalse(created)
        self.assertEqual(record["program"]["sha256"], sha)
        return writer, other, sha

    def test_a_second_audit_does_not_drop_again_what_another_process_dropped(self):
        writer, other, sha = self.two_processes()
        served, audit = caught(7)
        self.assertEqual(writer._audit_act(task(7), served, sha, True, audit), "dropped")
        served, audit = caught(8)
        self.assertEqual(other._audit_act(task(8), served, sha, True, audit), "found")
        saved = self.on_disk()
        self.assertIsNone(saved["program"])
        self.assertEqual([(d["reason"], d["inputs"]["n"]) for d in saved["demotions"]],
                         [("AUDIT_MISMATCH", 7)])  # logged once, by the first audit
        # both cases are kept, so no rewrite that repeats either is adopted
        self.assertEqual(sorted(c["inputs"]["n"] for c in saved["counterexamples"]), [7, 8])
        self.assertIsNone(other._records[task(8).template]["program"])  # its own record now knows

    def test_a_second_audit_leaves_a_rewrite_adopted_elsewhere_alone(self):
        writer, other, sha = self.two_processes()
        served, audit = caught(7)
        writer._audit_act(task(7), served, sha, True, audit)
        # another process adopts a rewrite before the second audit decides
        record = self.on_disk()
        loaded = other._records[task(8).template]["program"]  # still the dropped one, in memory
        record["program"] = {**copy.deepcopy(loaded), "sha256": "a-rewrite", "served": 0}
        next(self.store.glob("*.json")).write_text(json.dumps(record), encoding="utf-8")
        served, audit = caught(8)
        self.assertEqual(other._audit_act(task(8), served, sha, True, audit), "found")
        saved = self.on_disk()
        self.assertEqual(saved["program"]["sha256"], "a-rewrite")
        self.assertEqual(len(saved["demotions"]), 1)
        self.assertEqual(other._records[task(8).template]["program"]["sha256"], "a-rewrite")

    def test_an_audit_still_drops_a_program_that_serves(self):
        writer, other, sha = self.two_processes()
        served, audit = caught(8)
        self.assertEqual(other._audit_act(task(8), served, sha, True, audit), "dropped")
        saved = self.on_disk()
        self.assertIsNone(saved["program"])
        self.assertEqual([d["reason"] for d in saved["demotions"]], ["AUDIT_MISMATCH"])
        self.assertEqual(saved["demotions"][0]["served"], served)
        self.assertEqual(saved["demotions"][0]["audit"], audit)

    def test_the_second_process_does_not_start_a_rewrite(self):
        writer, other, sha = self.two_processes()
        served, audit = caught(7)
        writer._audit_act(task(7), served, sha, True, audit)
        tried = []
        other._adopt_second = lambda *args, **kwargs: tried.append(args)
        other._audit_verdict = lambda *args, **kwargs: (True, caught(8)[1])
        other._audit(task(8), [], caught(8)[0], sha)
        self.assertEqual(tried, [])
        self.assertEqual(len(self.on_disk()["demotions"]), 1)

    def test_a_held_answer_is_still_served_from_the_audit_after_a_drop_elsewhere(self):
        writer, other, sha = self.two_processes()
        served, audit = caught(7)
        writer._audit_act(task(7), served, sha, True, audit)
        submitted = []
        other._submit = lambda fn, *args, **kwargs: submitted.append(fn)
        served, audit = caught(8)
        other._audit_verdict = lambda *args, **kwargs: (True, audit)
        result = other._held(task(8), time.perf_counter(), [], served, sha, {}, False)
        self.assertEqual(result["route"], write_once.HELD_ROUTE)
        self.assertEqual(result["value"], audit)
        self.assertEqual(result["program_value"], served)
        self.assertEqual(submitted, [])  # no rewrite: the process that dropped it writes that
        self.assertEqual(len(self.on_disk()["demotions"]), 1)

    def test_with_no_store_the_drop_is_decided_in_memory(self):
        router = self.process(store=False)
        sha = adopt(router)["program"]["sha256"]
        served, audit = caught(7)
        self.assertEqual(router._audit_act(task(7), served, sha, True, audit), "dropped")
        served, audit = caught(8)
        self.assertEqual(router._audit_act(task(8), served, sha, True, audit), "found")
        record = router._records[task(8).template]
        self.assertIsNone(record["program"])
        self.assertEqual(len(record["demotions"]), 1)
        self.assertEqual(len(record["counterexamples"]), 2)


if __name__ == "__main__":
    unittest.main()
