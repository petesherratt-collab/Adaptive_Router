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


class NeedsThreeTests(unittest.TestCase):
    """``race_needs_three`` (after bank weekly V11): two agreeing answers never settle a race."""

    @staticmethod
    def gate(answers, **settings):
        import write_once
        router = object.__new__(write_once.WriteOnceRouter)
        router.settings = {"race_agree_across_providers": True, "race_split_needs_three": True,
                           "race_needs_three": True, **settings}
        return router._gate_answer({"model": m, "valid": v is not None, "value": v} for m, v in answers)

    def test_the_v11_week_5_shape_is_served_right(self):
        week = [("p/a", 9), ("q/b", 9), ("q/c", 7), ("r/d", 7), ("s/e", 7)]
        self.assertEqual(self.gate(week), ("q/c", 7, False, True))
        self.assertEqual(self.gate(week, race_needs_three=False), ("p/a", 9, False, False))

    def test_three_agreeing_settle_it_without_a_split(self):
        self.assertEqual(self.gate([("p/a", 7), ("q/b", 7), ("r/c", 7), ("s/d", 9)]), ("p/a", 7, False, False))

    def test_three_from_one_provider_wait_for_another(self):
        self.assertEqual(self.gate([("p/a", 9), ("p/b", 9), ("p/c", 9), ("q/d", 9)]), ("p/a", 9, False, False))
        self.assertEqual(self.gate([("p/a", 9), ("p/b", 9), ("p/c", 9)]), ("p/a", 9, True, False))

    def test_fewer_than_three_valid_answers_are_flagged(self):
        self.assertEqual(self.gate([("p/a", 7), ("q/b", None), ("r/c", 7)]), ("p/a", 7, True, False))
        self.assertEqual(self.gate([("p/a", None)]), (None, None, False, False))


class SplitNeedsThreeTests(unittest.TestCase):
    """``race_split_needs_three`` (after bank weekly V7): once the first two answers differ,
    three answers from at least two providers must agree before a value is served
    unflagged. The racers are named by provider and place in the roster; weeks 11, 23 and
    25 are V7's, with their answers in the order they came."""

    def gate(self, *answers, across=True):
        fast, router = build(Fake([]), None, uncertainty_gate=True, race_third_on_disagree=True,
                             race_agree_across_providers=across, race_split_needs_three=True)
        self.addCleanup(fast.close)
        stream = Counted(*answers)
        return router._gate_answer(stream), stream.read

    def test_bank_weekly_v7_week_11_three_providers_settle_on_the_right_answer(self):
        got, read = self.gate(answer("q/m2", "w1"), answer("e/m5", "right"), answer("q/m1", "w2"),
                              answer("a/m3", "right"), answer("g/m4", "right"))
        self.assertEqual(got, ("e/m5", "right", False, True))
        self.assertEqual(read, 5)

    def test_bank_weekly_v7_week_25_the_slower_racers_settle_it(self):
        got, read = self.gate(answer("a/m3", "w1"), answer("q/m1", "w2"), answer("q/m2", "right"),
                              answer("g/m4", "right"), answer("e/m5", "right"))
        self.assertEqual(got, ("q/m2", "right", False, True))
        self.assertEqual(read, 5)

    def test_bank_weekly_v7_week_23_no_three_agree_so_the_first_is_flagged(self):
        got, read = self.gate(answer("g/m4", "w1"), answer("q/m2", "right"), answer("a/m3", "w2"),
                              answer("q/m1", "w3"), answer("e/m5", "w4"))
        self.assertEqual(got, ("g/m4", "w1", True, True))
        self.assertEqual(read, 5)

    def test_a_third_agreeing_no_longer_settles_a_split(self):
        # bank weekly V6 week 23: the third racer gave the first racer's wrong figure
        got, read = self.gate(answer("q/m2", "right"), answer("q/m1", "wrong"), answer("a/m3", "wrong"),
                              answer("g/m4", "right"), answer("e/m5", "right"))
        self.assertEqual(got, ("q/m2", "right", False, True))
        self.assertEqual(read, 5)

    def test_three_giving_the_same_wrong_figure_still_settle_it(self):
        # its limit: three racers making the same slip outvote the rest
        got, read = self.gate(answer("q/m2", "right"), answer("q/m1", "wrong"), answer("a/m3", "wrong"),
                              answer("g/m4", "wrong"), answer("e/m5", "right"))
        self.assertEqual(got, ("q/m1", "wrong", False, True))
        self.assertEqual(read, 4)

    def test_it_stops_reading_once_three_agree(self):
        got, read = self.gate(answer("p/a", 1), answer("q/b", 2), answer("r/c", 2), answer("s/d", 2),
                              answer("t/e", 1))
        self.assertEqual(got, ("q/b", 2, False, True))
        self.assertEqual(read, 4)

    def test_three_from_one_provider_do_not_settle_a_split(self):
        got, read = self.gate(answer("p/a", 1), answer("q/b", 2), answer("q/c", 2), answer("q/d", 2))
        self.assertEqual(got, ("p/a", 1, True, True))
        self.assertEqual(read, 4)

    def test_without_the_provider_rule_any_three_settle_it(self):
        got, _ = self.gate(answer("p/a", 1), answer("q/b", 2), answer("q/c", 2), answer("q/d", 2),
                           across=False)
        self.assertEqual(got, ("q/b", 2, False, True))
        got, _ = self.gate(answer("p/a", 1), answer("q/b", 2), answer("r/c", 3), answer("s/d", 1),
                           across=False)
        self.assertEqual(got, ("p/a", 1, True, True))

    def test_empty_replies_are_passed_over(self):
        got, read = self.gate(answer("p/a", 1), answer("q/b", None, valid=False), answer("r/c", 2),
                              answer("s/d", None, valid=False), answer("t/e", 2), answer("u/f", 2))
        self.assertEqual(got, ("r/c", 2, False, True))
        self.assertEqual(read, 6)

    def test_a_race_without_a_split_is_unchanged(self):
        got, read = self.gate(answer("p/a", 5), answer("q/b", 5), answer("r/c", 6))
        self.assertEqual((got, read), (("p/a", 5, False, False), 2))
        # a pair from one provider still waits for another provider, which disputes it
        got, read = self.gate(answer("q/m1", 5), answer("q/m2", 5), answer("p/x", 6), answer("r/y", 5))
        self.assertEqual((got, read), (("q/m1", 5, True, False), 3))

    def test_with_only_three_racers_a_split_is_always_flagged(self):
        got, read = self.gate(answer("p/a", "slip"), answer("q/b", "right"), answer("r/c", "right"))
        self.assertEqual((got, read), (("p/a", "slip", True, True), 3))

    def test_it_is_on_by_default(self):
        settings = json.loads((ROOT / "config_fast_path.json").read_text(encoding="utf-8"))["fast_path"]
        self.assertIs(settings["race_split_needs_three"], True)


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
    a and b answer first. With three racers a split can never reach three agreeing
    answers, so ``race_split_needs_three`` and ``race_needs_three`` are off here: these tests are of the third
    racer's rule (``tests/test_plant_slip.py`` runs the split rule with five)."""

    def run_main(self, offsets, third):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        settings = json.loads((ROOT / "config_fast_path.json").read_text(encoding="utf-8"))
        settings["fast_path"].update({"race_models": ["a", "b", "c"], "exit_grace_seconds": 0.5,
                                      "rule_probes": 0, "program_probes": 0, "plan_audit_rate": 0.0,
                                      "race_third_on_disagree": third, "race_split_needs_three": False,
                                      "race_needs_three": False})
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
