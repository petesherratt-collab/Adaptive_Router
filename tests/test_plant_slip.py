"""The smoke driver's test-only slip (``--plant-slip``, V18): in the child process, the
first valid answer the race's gate reads is spoiled, so the race's first two answers
differ and the third racer must settle it. V17 ran 70 races and none split by itself.
Only the gate's copy is spoiled; learning reads the racers' own answers.

``main.py``'s own ``main()`` runs in a child process, offline, on a first job (no program
yet, so it races), as in ``tests/test_race_third.py``. Racer c is held back 0.3 s, so a
and b answer first; all three give the right answer, 6."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import run_task_path_smoke_v1 as smoke
from tests.test_leave_calls import OFFLINE, ROOT
from tests.test_rule_probes import request
from tests.test_uncertain_output import PRELUDE

RIGHT = 4 * 3 // 2


class SlipTests(unittest.TestCase):
    def run_main(self, slip, third=True, racers=("a", "b", "c"), split_needs_three=False):
        """With three racers, ``race_split_needs_three`` is off unless asked for: a split can
        never reach three agreeing answers, and these tests are of the third racer's rule."""
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        settings = json.loads((ROOT / "config_fast_path.json").read_text(encoding="utf-8"))
        settings["fast_path"].update({"race_models": list(racers), "exit_grace_seconds": 2.0,
                                      "rule_probes": 0, "program_probes": 0, "plan_audit_rate": 0.0,
                                      "max_plan_attempts": 0, "race_third_on_disagree": third,
                                      "race_split_needs_three": split_needs_three,
                                      "race_needs_three": split_needs_three})
        (tmp / "config_fast_path.json").write_text(json.dumps(settings), encoding="utf-8")
        shutil.copy(ROOT / "config.json", tmp / "config.json")
        (tmp / "task.json").write_text(json.dumps(request(4)), encoding="utf-8")
        env = {**os.environ, **OFFLINE, "SMOKE_TEST_OFFSETS": json.dumps({r: 0 for r in racers}),
               "SMOKE_PLANT_SLIP": slip}
        done = subprocess.run([sys.executable, "-c", PRELUDE + smoke.CHILD, str(tmp / "task.json"),
                               str(tmp / "calls.jsonl"), str(tmp / "result.json"), "c", "0.3", str(tmp),
                               str(ROOT)],
                              cwd=tmp, capture_output=True, text=True, timeout=60, env=env)
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])
        records = [json.loads(p.read_text(encoding="utf-8")) for p in (tmp / "fast_path_programs").glob("*.json")]
        return done.stdout, json.loads((tmp / "result.json").read_text(encoding="utf-8")), records

    def test_the_slip_splits_the_race_and_the_third_racer_settles_it(self):
        stdout, kept, records = self.run_main("1")
        slip = kept["slip"]
        self.assertIn(slip["model"], ("a", "b"))
        self.assertEqual((slip["value"], slip["spoiled"]), (RIGHT, f"{RIGHT} (slip)"))
        self.assertTrue(kept["disagreed"])
        self.assertFalse(kept["uncertain"])
        self.assertNotEqual(kept["model"], slip["model"])  # the real second answer, agreed by the third
        self.assertEqual(smoke.parse_stdout(stdout)[2], RIGHT)
        self.assertFalse(smoke.printed_uncertain(stdout))
        seen = kept["gate_answers"]
        self.assertEqual([a["value"] for a in seen], [f"{RIGHT} (slip)", RIGHT, RIGHT])
        self.assertEqual(seen[2]["model"], "c")
        self.assertGreaterEqual(seen[2]["ms"], 250)  # c is held back 0.3 s
        self.assertLessEqual(seen[0]["ms"], seen[1]["ms"])

    def test_with_five_racers_the_split_rule_waits_for_three_agreeing(self):
        """``race_split_needs_three`` (after bank weekly V7), as shipped, end to end: the slip
        splits the race; the next two right answers make three, and the held-back racer c
        is not waited for."""
        stdout, kept, _ = self.run_main("1", racers=("a", "b", "c", "d", "e"), split_needs_three=True)
        self.assertTrue(kept["disagreed"])
        self.assertFalse(kept["uncertain"])
        self.assertEqual(smoke.parse_stdout(stdout)[2], RIGHT)
        self.assertFalse(smoke.printed_uncertain(stdout))
        seen = kept["gate_answers"]
        self.assertEqual([a["value"] for a in seen], [f"{RIGHT} (slip)", RIGHT, RIGHT, RIGHT])
        self.assertNotIn("c", [a["model"] for a in seen])
        self.assertNotEqual(kept["model"], kept["slip"]["model"])
        self.assertLess(seen[-1]["ms"], 250)  # c, held back 0.3 s, was not waited for

    def test_learning_reads_the_racers_own_answers(self):
        _, kept, records = self.run_main("1")
        self.assertIsNotNone(kept["slip"])
        (record,) = records
        self.assertEqual([e["expected"] for e in record["examples"]], [RIGHT])
        self.assertEqual(record["disagreements"], 0)

    def test_with_the_third_racer_off_the_slip_is_served_marked(self):
        stdout, kept, _ = self.run_main("1", third=False)
        self.assertEqual(smoke.parse_stdout(stdout)[2], f"{RIGHT} (slip)")
        self.assertTrue(kept["uncertain"])
        self.assertTrue(smoke.printed_uncertain(stdout))
        self.assertEqual(len(kept["gate_answers"]), 2)

    def test_no_slip_on_the_other_jobs(self):
        stdout, kept, _ = self.run_main("0")
        self.assertIsNone(kept["slip"])
        self.assertIsNone(kept.get("disagreed"))
        self.assertFalse(kept["uncertain"])
        self.assertEqual([a["value"] for a in kept["gate_answers"]], [RIGHT, RIGHT])
        self.assertLess(kept["total_ms"], 250)  # no wait for c


class SlippedValueTests(unittest.TestCase):
    """The spoiled value: the label before the first colon in capitals, as in V10; a
    value that has no lower-case label is marked instead, so it always differs."""

    def slipped(self, value):
        namespace = {}
        source = smoke.CHILD
        start = source.index("def slipped_value")
        exec(source[start:source.index("def gate_answer")], namespace)
        return namespace["slipped_value"](value)

    def test_label_in_capitals(self):
        self.assertEqual(self.slipped("suv: total 70.00 | cars 2"), "SUV: total 70.00 | cars 2")

    def test_no_colon_whole_text_in_capitals(self):
        self.assertEqual(self.slipped("van"), "VAN")

    def test_already_in_capitals_or_not_text_is_marked(self):
        self.assertEqual(self.slipped("SUV: total 1"), "SUV: total 1 (slip)")
        self.assertEqual(self.slipped(6), "6 (slip)")

    def test_every_car_valeting_gold_is_changed(self):
        bench = smoke.load_bench(str(smoke.ROOT / "fast_path_planned_bench_v30.py"))
        _, _, golds, _ = smoke.build_documents(bench, "car_valeting", 70, 70)
        for gold in golds:
            self.assertNotEqual(self.slipped(gold), gold)
            self.assertEqual(self.slipped(gold).lower(), gold.lower())  # only the case changes


if __name__ == "__main__":
    unittest.main()
