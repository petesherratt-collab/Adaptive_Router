"""``main.py --task-json`` marks an answer served though uncertain (2026-12-12). In task-path
smoke tests V9 and V10 the only wrong answers were race answers whose first two racers
differed: flagged uncertain by the uncertainty gate and served, with nothing printed to
say so."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from main import render_task_result
import run_task_path_smoke_v1 as smoke
from tests.test_leave_calls import OFFLINE, ROOT
from tests.test_rule_probes import request

# Racers answer the whole task; each model's answer is the right one plus its offset,
# from SMOKE_TEST_OFFSETS (JSON, model -> offset). Nothing else is called on a first job.
PRELUDE = r"""
import json, os, re, sys
sys.path.insert(0, sys.argv.pop())
import remote
from remote import RemoteResult
OFFSETS = json.loads(os.environ["SMOKE_TEST_OFFSETS"])
def generate(prompt, config, api_key, *args, **kwargs):
    if prompt.startswith("Carry out the task"):
        n = json.loads(re.search(r"^- n \(JSON\): (.*)$", prompt, re.M).group(1))
        value = n * 3 // 2 + OFFSETS[config["model"]]
        return RemoteResult(True, text=f"ANSWER: {value}", model=config["model"], total_ms=1.0)
    return RemoteResult(False, error="OPENROUTER_TIMEOUT", model=config["model"])
remote.generate = generate
"""


class RenderTests(unittest.TestCase):
    def result(self, route, uncertain, value="suv: total 70.00 | cars 2"):
        return {"route": route, "value": value, "uncertain": uncertain, "total_ms": 1680.6}

    def test_an_uncertain_race_answer_is_marked(self):
        self.assertEqual(render_task_result(self.result("race", True)),
                         '[route: RACE | 1681 ms | uncertain]\n"suv: total 70.00 | cars 2"')

    def test_a_certain_answer_is_not_marked(self):
        self.assertEqual(render_task_result(self.result("race", False)),
                         '[route: RACE | 1681 ms]\n"suv: total 70.00 | cars 2"')

    def test_an_uncertain_program_answer_is_marked(self):
        self.assertTrue(render_task_result(self.result("program", True)).startswith(
            "[route: PROGRAM | 1681 ms | uncertain]\n"))

    def test_no_answer_is_never_marked(self):
        self.assertEqual(render_task_result(self.result("none", True, value=None)),
                         "[route: NONE | 1681 ms]\nNo answer was returned.")

    def test_a_result_without_the_flag_is_not_marked(self):
        result = self.result("held_audit", False)
        del result["uncertain"]
        self.assertEqual(render_task_result(result).splitlines()[0], "[route: HELD_AUDIT | 1681 ms]")


class DriverParseTests(unittest.TestCase):
    def test_the_smoke_driver_reads_a_marked_line(self):
        text = '[route: RACE | 1681 ms | uncertain]\n"suv: total 70.00 | cars 2"\n'
        self.assertEqual(smoke.parse_stdout(text), ("race", 1681, "suv: total 70.00 | cars 2", True))
        self.assertTrue(smoke.printed_uncertain(text))

    def test_an_unmarked_line_is_not_uncertain(self):
        self.assertFalse(smoke.printed_uncertain('[route: PROGRAM | 812 ms]\n"x"\n'))
        self.assertFalse(smoke.printed_uncertain(""))
        self.assertFalse(smoke.printed_uncertain("[route: RACE | 5 ms | other]\n"))


class ProcessTests(unittest.TestCase):
    """main.py's own main() in a child process, offline, on a first job (no program yet,
    so it races)."""

    def run_main(self, offsets):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        settings = json.loads((ROOT / "config_fast_path.json").read_text(encoding="utf-8"))
        settings["fast_path"].update({"race_models": ["a", "b", "c"], "exit_grace_seconds": 0.5,
                                      "rule_probes": 0, "program_probes": 0, "plan_audit_rate": 0.0})
        (tmp / "config_fast_path.json").write_text(json.dumps(settings), encoding="utf-8")
        shutil.copy(ROOT / "config.json", tmp / "config.json")
        (tmp / "task.json").write_text(json.dumps(request(4)), encoding="utf-8")
        env = {**os.environ, **OFFLINE, "SMOKE_TEST_OFFSETS": json.dumps(offsets)}
        done = subprocess.run([sys.executable, "-c", PRELUDE + smoke.CHILD, str(tmp / "task.json"),
                               str(tmp / "calls.jsonl"), str(tmp / "result.json"), "none", "0", str(tmp),
                               str(ROOT)],
                              cwd=tmp, capture_output=True, text=True, timeout=60, env=env)
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])
        return done.stdout, json.loads((tmp / "result.json").read_text(encoding="utf-8"))

    def test_racers_that_differ_give_a_marked_answer(self):
        stdout, kept = self.run_main({"a": 0, "b": 1, "c": 2})  # every pair differs
        self.assertEqual(kept["route"], "race")
        self.assertTrue(kept["uncertain"])
        self.assertTrue(stdout.splitlines()[0].endswith(" ms | uncertain]"), stdout)
        route, _, value, answered = smoke.parse_stdout(stdout)
        self.assertEqual((route, answered), ("race", True))
        self.assertIn(value, [4 * 3 // 2 + k for k in (0, 1, 2)])

    def test_racers_that_agree_give_an_unmarked_answer(self):
        stdout, kept = self.run_main({"a": 0, "b": 0, "c": 0})
        self.assertFalse(kept["uncertain"])
        self.assertTrue(stdout.splitlines()[0].endswith(" ms]"), stdout)
        self.assertEqual(smoke.parse_stdout(stdout)[2], 4 * 3 // 2)


if __name__ == "__main__":
    unittest.main()
