"""The smoke driver's child with ``--plant-fault`` (task-path smoke test V8), run offline:
the first program adopted for the task is swapped for a planted one, and each job's row
names the program it ran. With ``--check-delay`` (V10) its rule checks start late."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from tests.test_leave_calls import OFFLINE, ROOT, build
from tests.test_rule_probes import DESCRIPTION, RIGHT, SHARED_MISTAKE, request

# DRIVER_PRELUDE of tests/test_leave_calls.py, with a program to write
PRELUDE = r"""
import sys, threading
sys.path.insert(0, sys.argv.pop())
import remote
fakes, fake_lock = [], threading.Lock()
def generate(prompt, config, api_key, *args, **kwargs):
    with fake_lock:
        if not fakes:  # imported late: the test module imports fast_path, which must bind the wrapper
            from tests.test_rule_probes import Fake, RIGHT
            fakes.append(Fake([RIGHT]))
    return fakes[0](prompt, config, api_key)
remote.generate = generate
"""


class PlantedChildTests(unittest.TestCase):
    def test_the_first_adopted_program_is_swapped_and_each_job_names_what_it_ran(self):
        import hashlib
        import run_task_path_smoke_v1 as smoke
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        fast, router = build(None, tmp / "fast_path_programs")
        router._record(__import__("planner").TaskRequest.from_mapping(request(1)))
        record = next(iter(router._records.values()))
        record["examples"].append({"inputs": request(1)["inputs"], "expected": 1 * 3 // 2})
        router._save(record["template"])  # one example on disk, no program
        router.close()
        fast.close()
        settings = json.loads((ROOT / "config_fast_path.json").read_text(encoding="utf-8"))
        settings["fast_path"].update({"race_models": ["a", "b", "c"], "exit_grace_seconds": 0.5,
                                      "rule_probes": 0, "program_probes": 0, "plan_audit_rate": 0.0})
        (tmp / "config_fast_path.json").write_text(json.dumps(settings), encoding="utf-8")
        shutil.copy(ROOT / "config.json", tmp / "config.json")
        plant = tmp / "plant_settings.json"
        plant.write_text(json.dumps({"plant_faults": {DESCRIPTION: SHARED_MISTAKE["code"]}}), encoding="utf-8")
        env = {**os.environ, **OFFLINE, "SMOKE_PLANT_SETTINGS": str(plant)}

        def run(n):
            (tmp / "task.json").write_text(json.dumps(request(n)), encoding="utf-8")
            result = tmp / f"result_{n}.json"
            done = subprocess.run([sys.executable, "-c", PRELUDE + smoke.CHILD, str(tmp / "task.json"),
                                   str(tmp / f"calls_{n}.jsonl"), str(result), "none", "0", str(tmp), str(ROOT)],
                                  cwd=tmp, capture_output=True, text=True, timeout=60, env=env)
            self.assertEqual(done.returncode, 0, done.stderr[-2000:])
            return json.loads(result.read_text(encoding="utf-8")), smoke.read_record(tmp)

        kept, saved = run(2)  # races, then writes RIGHT, which is swapped before it serves
        self.assertEqual(kept["route"], "race")
        self.assertIsNone(kept["ran_sha"])
        planted_sha = hashlib.sha256(SHARED_MISTAKE["code"].encode("utf-8")).hexdigest()
        attempt = saved["attempts"][0]
        self.assertEqual(attempt["outcome"], "ADOPTED")
        self.assertEqual(attempt["planted"]["over"], hashlib.sha256(RIGHT["code"].encode("utf-8")).hexdigest())
        self.assertEqual(saved["program"]["code"], SHARED_MISTAKE["code"])
        self.assertTrue(saved["planted"])
        kept, saved = run(3)  # answers from the planted program
        self.assertEqual(kept["route"], "program")
        self.assertEqual(kept["ran_sha"], planted_sha)
        self.assertEqual(saved["program"]["served"], 1)

    def test_a_check_delay_makes_the_childs_rule_check_start_late(self):
        """``--check-delay`` (V10): the child loads ``plant_check_delay`` too, so the rule
        check on the program it adopts starts that many seconds late."""
        import run_task_path_smoke_v1 as smoke
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        fast, router = build(None, tmp / "fast_path_programs")
        router._record(__import__("planner").TaskRequest.from_mapping(request(1)))
        record = next(iter(router._records.values()))
        record["examples"].append({"inputs": request(1)["inputs"], "expected": 1 * 3 // 2})
        router._save(record["template"])  # one example on disk, no program
        router.close()
        fast.close()
        settings = json.loads((ROOT / "config_fast_path.json").read_text(encoding="utf-8"))
        settings["fast_path"].update({"race_models": ["a", "b", "c"], "exit_grace_seconds": 0.5,
                                      "rule_probes": 20, "second_program_model": "second",
                                      "program_probes": 0, "plan_audit_rate": 0.0})
        (tmp / "config_fast_path.json").write_text(json.dumps(settings), encoding="utf-8")
        shutil.copy(ROOT / "config.json", tmp / "config.json")
        plant = tmp / "plant_settings.json"
        plant.write_text(json.dumps({"plant_check_delay": {DESCRIPTION: 0.5}}), encoding="utf-8")
        env = {**os.environ, **OFFLINE, "SMOKE_PLANT_SETTINGS": str(plant)}
        (tmp / "task.json").write_text(json.dumps(request(2)), encoding="utf-8")
        done = subprocess.run([sys.executable, "-c", PRELUDE + smoke.CHILD, str(tmp / "task.json"),
                               str(tmp / "calls.jsonl"), str(tmp / "result.json"), "none", "0", str(tmp),
                               str(ROOT)],
                              cwd=tmp, capture_output=True, text=True, timeout=60, env=env)
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])
        saved = smoke.read_record(tmp)
        self.assertEqual(saved["attempts"][0]["outcome"], "ADOPTED")
        self.assertFalse(saved.get("planted"))  # no fault planted
        check = saved["rule_checks"][0]
        self.assertEqual(check["planted_delay"]["seconds"], 0.5)
        self.assertGreaterEqual(check["planted_delay"]["ended"] - check["planted_delay"]["started"], 0.5 - 0.002)
        self.assertGreater(check["compared"], 0)  # the check ran, after its delay
        self.assertEqual((check["failed"], check["error"]), (0, None))


if __name__ == "__main__":
    unittest.main()
