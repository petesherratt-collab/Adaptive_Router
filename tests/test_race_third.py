"""A third racer settles a race whose first two answers differ (2026-12-13). With the
uncertainty gate, the race served its first answer and waited for a second; if the two
differed, the answer was served flagged uncertain. In task-path smoke tests V1 to V16
that happened in 4 of 205 races, and 3 times the first answer, the one served, was wrong
(a wrong total in V9, a label in capitals in V10, a total with a pound sign in V16); once,
in V9, it was right. In V16 the third answer came 0.02 s after the second. With ``race_third_on_disagree`` the race waits for a third
valid answer: if it gives either earlier value, that value is served, two racers
agreeing on it; if not, the first is served, flagged, as before."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import run_task_path_smoke_v1 as smoke
from tests.test_leave_calls import OFFLINE, ROOT, build
from tests.test_rule_probes import Fake, RIGHT, request
from tests.test_uncertain_output import PRELUDE


def answer(model, value, valid=True):
    return {"model": model, "value": value, "valid": valid}


class Counted:
    """The racers' answers in the order they come, counting how many were read."""

    def __init__(self, *answers):
        self.answers, self.read = list(answers), 0

    def __iter__(self):
        for item in self.answers:
            self.read += 1
            yield item


class GateTests(unittest.TestCase):
    def router(self, **overrides):
        fast, router = build(Fake([]), None, uncertainty_gate=True, **overrides)
        self.addCleanup(fast.close)
        return router

    def gate(self, *answers, third=True):
        stream = Counted(*answers)
        return self.router(race_third_on_disagree=third)._gate_answer(stream), stream.read

    def test_two_that_agree_are_served_unflagged(self):
        got, read = self.gate(answer("a", "120.00"), answer("b", "120.00"), answer("c", "x"))
        self.assertEqual(got, ("a", "120.00", False, False))
        self.assertEqual(read, 2)  # no third is waited for

    def test_a_third_that_agrees_with_the_second_settles_it(self):
        # V16, position 12: the first racer put a pound sign in the total
        got, read = self.gate(answer("a", "£120.00"), answer("b", "120.00"), answer("c", "120.00"),
                              answer("d", "£120.00"))
        self.assertEqual(got, ("b", "120.00", False, True))
        self.assertEqual(read, 3)

    def test_a_third_that_agrees_with_the_first_settles_it(self):
        got, _ = self.gate(answer("a", "70.00"), answer("b", "suv"), answer("c", "70.00"))
        self.assertEqual(got, ("a", "70.00", False, True))

    def test_three_that_all_differ_serve_the_first_flagged(self):
        got, read = self.gate(answer("a", 1), answer("b", 2), answer("c", 3), answer("d", 2))
        self.assertEqual(got, ("a", 1, True, True))
        self.assertEqual(read, 3)  # waits for a third only, not a fourth

    def test_invalid_answers_are_skipped(self):
        got, _ = self.gate(answer("a", None, valid=False), answer("b", 1), answer("c", None, valid=False),
                           answer("d", 2), answer("e", 2))
        self.assertEqual(got, ("d", 2, False, True))

    def test_values_are_compared_canonically(self):
        got, _ = self.gate(answer("a", {"x": 1, "y": 2}), answer("b", {"x": 2}), answer("c", {"y": 2, "x": 1}))
        self.assertEqual(got, ("a", {"x": 1, "y": 2}, False, True))

    def test_two_that_differ_with_no_third_serve_the_first_flagged(self):
        got, _ = self.gate(answer("a", 1), answer("b", 2), answer("c", None, valid=False))
        self.assertEqual(got, ("a", 1, True, True))

    def test_a_lone_answer_is_served_flagged(self):
        self.assertEqual(self.gate(answer("a", 1))[0], ("a", 1, True, False))

    def test_no_answer(self):
        self.assertEqual(self.gate(answer("a", None, valid=False))[0], (None, None, False, False))

    def test_off_the_first_of_two_that_differ_is_served_flagged(self):
        got, read = self.gate(answer("a", "£120.00"), answer("b", "120.00"), answer("c", "120.00"), third=False)
        self.assertEqual(got, ("a", "£120.00", True, True))
        self.assertEqual(read, 2)  # as before: no third is waited for

    def test_it_is_on_by_default(self):
        settings = json.loads((ROOT / "config_fast_path.json").read_text(encoding="utf-8"))["fast_path"]
        self.assertIs(settings["race_third_on_disagree"], True)


class AcrossProvidersSameCasesTests(GateTests):
    """``race_agree_across_providers`` on: every case above, its models all from different
    providers, comes out as before."""

    def gate(self, *answers, third=True):
        stream = Counted(*answers)
        router = self.router(race_third_on_disagree=third, race_agree_across_providers=True)
        return router._gate_answer(stream), stream.read


class AcrossProvidersTests(unittest.TestCase):
    """``race_agree_across_providers`` (after bank weekly V4): two answers from one
    provider do not settle a value on their own."""

    def gate(self, *answers):
        fast, router = build(Fake([]), None, uncertainty_gate=True, race_third_on_disagree=True,
                             race_agree_across_providers=True)
        self.addCleanup(fast.close)
        stream = Counted(*answers)
        return router._gate_answer(stream), stream.read

    def test_bank_weekly_v4_week_2_a_same_provider_pair_another_provider_disputes(self):
        # the right answer first, then one provider's two models with the same wrong figure
        got, read = self.gate(answer("p/x", "right"), answer("q/m1", "wrong"), answer("q/m2", "wrong"),
                              answer("r/y", "right"), answer("s/z", "wrong"))
        self.assertEqual(got, ("p/x", "right", True, True))  # served flagged, not the pair's value
        self.assertEqual(read, 4)

    def test_another_provider_confirming_the_pair_settles_it(self):
        got, read = self.gate(answer("p/x", "right"), answer("q/m1", "wrong"), answer("q/m2", "wrong"),
                              answer("r/y", "wrong"))
        self.assertEqual(got, ("q/m1", "wrong", False, True))
        self.assertEqual(read, 4)

    def test_more_answers_from_the_pairs_provider_are_passed_over(self):
        got, read = self.gate(answer("p/x", 1), answer("q/m1", 2), answer("q/m2", 2), answer("q/m3", 2),
                              answer("r/y", None, valid=False), answer("s/z", 2))
        self.assertEqual(got, ("q/m1", 2, False, True))
        self.assertEqual(read, 6)

    def test_a_pair_left_unconfirmed_serves_the_first_flagged(self):
        got, _ = self.gate(answer("p/x", 1), answer("q/m1", 2), answer("q/m2", 2), answer("q/m3", 2))
        self.assertEqual(got, ("p/x", 1, True, True))

    def test_first_two_from_one_provider_wait_for_another(self):
        got, read = self.gate(answer("q/m1", 5), answer("q/m2", 5), answer("p/x", 5), answer("r/y", 6))
        self.assertEqual(got, ("q/m1", 5, False, False))
        self.assertEqual(read, 3)
        got, read = self.gate(answer("q/m1", 5), answer("q/m2", 5), answer("p/x", 6), answer("r/y", 5))
        self.assertEqual(got, ("q/m1", 5, True, False))  # disputed: served flagged
        self.assertEqual(read, 3)

    def test_a_third_from_another_provider_settles_at_once(self):
        got, read = self.gate(answer("q/m1", 1), answer("p/x", 2), answer("r/y", 2), answer("q/m2", 1))
        self.assertEqual(got, ("p/x", 2, False, True))
        self.assertEqual(read, 3)

    def test_it_is_on_by_default(self):
        settings = json.loads((ROOT / "config_fast_path.json").read_text(encoding="utf-8"))["fast_path"]
        self.assertIs(settings["race_agree_across_providers"], True)


class NoWriteTests(unittest.TestCase):
    """``max_plan_attempts`` 0, as the smoke driver's ``--race-only`` sets it (V17): no
    program is written, so every job races, and no claim on writing is asked for."""

    def test_no_program_is_written_and_every_job_races(self):
        store = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, store, True)
        fast, router = build(Fake([RIGHT]), store, max_plan_attempts=0, write_claim_seconds=120)
        self.addCleanup(fast.close)
        routes = []
        for n in range(1, 7):
            routes.append(router.handle(request(n))["route"])
            router.drain()
        record = next(iter(router._records.values()))
        self.assertEqual(routes, ["race"] * 6)
        self.assertIsNone(record["program"])
        self.assertEqual(record["attempts"], [])
        self.assertGreaterEqual(len(record["examples"]), 2)  # enough to write, had it been allowed
        self.assertNotIn("write_claim_skips", record)
        self.assertIsNone(record.get("write_claim"))


class ProcessTests(unittest.TestCase):
    """``main.py``'s own ``main()`` in a child process, offline, on a first job (no program
    yet, so it races), as in ``tests/test_uncertain_output.py``. Racer c is held back, so
    a and b answer first."""

    def run_main(self, offsets, third):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        settings = json.loads((ROOT / "config_fast_path.json").read_text(encoding="utf-8"))
        settings["fast_path"].update({"race_models": ["a", "b", "c"], "exit_grace_seconds": 0.5,
                                      "rule_probes": 0, "program_probes": 0, "plan_audit_rate": 0.0,
                                      "race_third_on_disagree": third})
        (tmp / "config_fast_path.json").write_text(json.dumps(settings), encoding="utf-8")
        shutil.copy(ROOT / "config.json", tmp / "config.json")
        (tmp / "task.json").write_text(json.dumps(request(4)), encoding="utf-8")
        env = {**os.environ, **OFFLINE, "SMOKE_TEST_OFFSETS": json.dumps(offsets)}
        done = subprocess.run([sys.executable, "-c", PRELUDE + smoke.CHILD, str(tmp / "task.json"),
                               str(tmp / "calls.jsonl"), str(tmp / "result.json"), "c", "0.3", str(tmp),
                               str(ROOT)],
                              cwd=tmp, capture_output=True, text=True, timeout=60, env=env)
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])
        return done.stdout, json.loads((tmp / "result.json").read_text(encoding="utf-8"))

    def test_the_third_racer_settles_a_split_race(self):
        right = 4 * 3 // 2
        stdout, kept = self.run_main({"a": 0, "b": 1, "c": 0}, third=True)
        self.assertEqual(kept["route"], "race")
        self.assertFalse(kept["uncertain"])
        self.assertTrue(kept["disagreed"])  # the first two differed
        self.assertEqual(kept["model"], "a")
        self.assertTrue(stdout.splitlines()[0].endswith(" ms]"), stdout)  # not marked
        self.assertEqual(smoke.parse_stdout(stdout)[2], right)

    def test_off_a_split_race_is_served_marked(self):
        stdout, kept = self.run_main({"a": 0, "b": 1, "c": 0}, third=False)
        self.assertTrue(kept["uncertain"])
        self.assertTrue(kept["disagreed"])
        self.assertTrue(stdout.splitlines()[0].endswith(" ms | uncertain]"), stdout)

    def test_a_race_that_agrees_does_not_wait_for_the_slow_racer(self):
        stdout, kept = self.run_main({"a": 0, "b": 0, "c": 1}, third=True)
        self.assertFalse(kept["uncertain"])
        self.assertIsNone(kept.get("disagreed"))
        self.assertLess(kept["total_ms"], 300)  # c is held back 0.3 s


if __name__ == "__main__":
    unittest.main()
