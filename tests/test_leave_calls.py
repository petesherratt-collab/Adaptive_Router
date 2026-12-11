"""Leaving unneeded model calls behind at exit (task-path smoke test V3: one racer kept a
2.3 s job's ``main.py --task-json`` process alive for 61 s)."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import types
import unittest

from fast_path import CallPool, FastPathRouter
from remote import RemoteResult
import write_once
from tests.test_rule_probes import RIGHT, SETTINGS, Fake, request

ROOT = Path(__file__).resolve().parent.parent


class SlowFake(Fake):
    """``Fake``, but once ``slow`` is set every call to model ``c`` waits for ``release``."""

    def __init__(self, programs):
        super().__init__(programs)
        self.slow = False
        self.release = threading.Event()

    def __call__(self, prompt, config, api_key):
        if self.slow and config["model"] == "c":
            self.release.wait(30)
        return super().__call__(prompt, config, api_key)


def build(fake, store_dir=None, **overrides):
    fast = FastPathRouter({"remote": {"model": "x"}, "fast_path": {**SETTINGS, **overrides}},
                          Path(tempfile.mkdtemp()) / "s", Path(tempfile.mkdtemp()) / "r.jsonl",
                          remote_fn=fake, api_key="k")
    return fast, write_once.WriteOnceRouter(fast, store_dir)


def adopt(router):
    for n in range(1, 6):
        router.handle(request(n))
        router.drain()
    record = next(iter(router._records.values()))
    assert record["program"] is not None, record["attempts"]
    deadline = time.monotonic() + 5
    while router._unsettled and time.monotonic() < deadline:  # the last audit's all-racer count
        time.sleep(0.02)
    return record


class CallPoolTests(unittest.TestCase):
    def test_it_knows_which_calls_have_not_finished(self):
        pool = CallPool(max_workers=2)
        self.addCleanup(pool.shutdown)
        gate = threading.Event()
        slow = pool.submit(gate.wait, 10)
        quick = pool.submit(lambda: 1)
        quick.result(5)
        self.assertEqual(pool.unfinished(), {slow})
        gate.set()
        slow.result(5)
        self.assertEqual(pool.unfinished(), set())


class RouterWaitTests(unittest.TestCase):
    def test_wait_for_calls_returns_the_calls_still_running(self):
        fake = SlowFake([])
        fake.slow = True
        fast, _ = build(fake)
        self.addCleanup(fake.release.set)
        futures = fast.start_prompt_race("Carry out the task below.\n- n (JSON): 2\n")
        started = time.monotonic()
        left = fast.wait_for_calls(0.3)
        self.assertLess(time.monotonic() - started, 2.0)
        self.assertEqual(left, {f for f, m in futures.items() if m == "c"})
        fast.close(leave_calls=True)  # does not wait for the call left behind
        self.assertLess(time.monotonic() - started, 2.0)


class LeaveAtCloseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.fake = SlowFake([RIGHT])
        self.addCleanup(self.fake.release.set)
        # as shipped: audits decided at quorum, readings wait for a second answer
        self.fast, self.router = build(self.fake, self.tmp / "programs", probation_jobs=10,
                                       audit_decide_at_quorum=True, uncertainty_gate=True)
        self.record = adopt(self.router)
        self.fake.slow = True

    def saved(self):
        return json.loads(next((self.tmp / "programs").glob("*.json")).read_text(encoding="utf-8"))

    def test_close_leaves_the_slow_racers_and_counts_the_audit_from_those_that_answered(self):
        checked = self.record.get("audits", {}).get("checked", 0)
        result = self.router.handle(request(7))  # on probation: audited in the background
        self.assertEqual(result["route"], "program")
        self.assertEqual(result["value"], 7 * 3 // 2)
        started = time.monotonic()
        left = self.router.close(leave_calls_after=0.3)
        self.assertLess(time.monotonic() - started, 3.0)
        self.assertGreaterEqual(left, 2)  # model c's reading and its audit answer
        self.assertEqual(self.record["audits"]["checked"], checked + 1)
        entry = self.record["audit_log"][-1]
        self.assertEqual(entry["decision"], "match")
        self.assertEqual(entry["all_racers"]["left_behind"], 1)
        self.assertTrue(entry["all_racers"]["agreed"])  # a and b agreed
        self.assertEqual(self.saved()["audits"]["checked"], checked + 1)
        self.assertEqual(self.saved()["program"]["served"], self.record["program"]["served"])
        # the slow racer answers after close: the audit is not counted again
        self.fake.release.set()
        deadline = time.monotonic() + 5
        while self.fast.unfinished_calls() and time.monotonic() < deadline:
            time.sleep(0.05)
        time.sleep(0.1)
        self.assertEqual(self.record["audits"]["checked"], checked + 1)
        self.assertEqual(self.router._unsettled, {})
        self.fast.close()

    def test_without_leave_calls_after_closing_waits_for_every_call_as_before(self):
        self.router.handle(request(7))
        closed = threading.Event()
        threading.Thread(target=lambda: (self.router.close(), self.fast.close(), closed.set()),
                         daemon=True).start()
        self.assertFalse(closed.wait(0.5))
        self.fake.release.set()
        self.assertTrue(closed.wait(5))
        entry = self.record["audit_log"][-1]
        self.assertNotIn("left_behind", entry["all_racers"])

    def test_nothing_is_left_when_every_call_finishes_within_the_grace(self):
        self.fake.slow = False
        self.router.handle(request(7))
        self.assertEqual(self.router.close(leave_calls_after=2.0), 0)
        self.assertNotIn("left_behind", self.record["audit_log"][-1]["all_racers"])
        self.fast.close()


# A child process runs main.py --task-json, unchanged, with a fake provider: one racer
# model answers 20 s late. The program and its record are already on disk.
CHILD = r"""
import json, sys, time
from pathlib import Path
root = Path(sys.argv[1])
sys.path.insert(0, sys.argv[2])
import remote
fake = None
def generate(prompt, config, api_key, *args, **kwargs):
    if config["model"] == "slow":
        time.sleep(20)
    return fake(prompt, config, api_key)
remote.generate = generate  # before fast_path is imported, which binds it as the default
from tests.test_rule_probes import Fake
fake = Fake([])
import main
main.ROOT = root
sys.argv = ["main.py", "--task-json", str(root / "task.json")]
main.main()
"""


# no real provider call can leave the child: the key is a dummy and the proxy goes nowhere
OFFLINE = {"OPENROUTER_API_KEY": "k", "HTTPS_PROXY": "http://127.0.0.1:9", "HTTP_PROXY": "http://127.0.0.1:9",
           "https_proxy": "http://127.0.0.1:9", "http_proxy": "http://127.0.0.1:9", "NO_PROXY": "", "no_proxy": ""}


# The smoke-test driver's child, run offline: the fake provider is put in place first,
# and the driver's own wrapper makes model "slow" return 20 s late.
DRIVER_PRELUDE = r"""
import sys, threading
sys.path.insert(0, sys.argv.pop())
import remote
fakes, fake_lock = [], threading.Lock()
def generate(prompt, config, api_key, *args, **kwargs):
    with fake_lock:
        if not fakes:  # imported late: the test module imports fast_path, which must bind the wrapper
            from tests.test_rule_probes import Fake
            fakes.append(Fake([]))
    return fakes[0](prompt, config, api_key)
remote.generate = generate
"""


class MainExitTests(unittest.TestCase):
    def seed(self):
        """A product root with a program adopted on probation, and the shipped config with
        three racers, one of them "slow", and a grace of 0.5 s."""
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        fake = Fake([RIGHT])
        fast, router = build(fake, tmp / "fast_path_programs", probation_jobs=10)
        record = adopt(router)
        router.close()
        fast.close()
        settings = json.loads((ROOT / "config_fast_path.json").read_text(encoding="utf-8"))
        settings["fast_path"].update({"race_models": ["a", "b", "slow"], "exit_grace_seconds": 0.5,
                                      "rule_probes": 0, "plan_audit_rate": 0.0})
        (tmp / "config_fast_path.json").write_text(json.dumps(settings), encoding="utf-8")
        shutil.copy(ROOT / "config.json", tmp / "config.json")
        (tmp / "task.json").write_text(json.dumps(request(7)), encoding="utf-8")
        return tmp, record

    def test_the_driver_child_records_what_was_left_behind(self):
        import run_task_path_smoke_v1 as smoke
        tmp, record = self.seed()
        calls, result = tmp / "calls.jsonl", tmp / "result.json"
        started = time.monotonic()
        done = subprocess.run([sys.executable, "-c", DRIVER_PRELUDE + smoke.CHILD, str(tmp / "task.json"),
                               str(calls), str(result), "slow", "20", str(tmp), str(ROOT)],
                              cwd=tmp, capture_output=True, text=True, timeout=60, env={**os.environ, **OFFLINE})
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])
        self.assertLess(time.monotonic() - started, 12.0)
        self.assertEqual(smoke.parse_stdout(done.stdout)[2], 7 * 3 // 2)
        kept = json.loads(result.read_text(encoding="utf-8"))
        self.assertEqual(kept["route"], "program")
        self.assertGreaterEqual(kept["left_behind"], 2)  # slow's reading and its audit answer
        self.assertGreater(kept["closed"], kept["returned"])
        self.assertRegex(kept["holder"], r"^\d+-[0-9a-f]{8}$")  # process id and router
        self.assertEqual(kept["write_claims"], [])  # a program serves: no write asked for
        summary = smoke.summarise_calls([json.loads(line) for line in calls.read_text().splitlines()])
        self.assertEqual(summary["unfinished_by_purpose_model"], {"step_answer slow": 1, "whole_task slow": 1})
        saved = smoke.final_record_summary(smoke.read_record(tmp))
        self.assertEqual(saved["audit_log"][-1]["left_behind"], 1)

    def test_the_process_exits_without_waiting_for_a_slow_racer(self):
        tmp, record = self.seed()
        served = record["program"]["served"]
        started = time.monotonic()
        done = subprocess.run([sys.executable, "-c", CHILD, str(tmp), str(ROOT)], cwd=tmp, capture_output=True,
                              text=True, timeout=60, env={**os.environ, **OFFLINE})
        seconds = time.monotonic() - started
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])
        lines = done.stdout.strip().splitlines()
        self.assertTrue(lines[0].startswith("[route: PROGRAM |"), done.stdout)
        self.assertEqual(json.loads(lines[1]), 7 * 3 // 2)
        self.assertLess(seconds, 12.0)  # the slow racer takes 20 s
        saved = json.loads(next((tmp / "fast_path_programs").glob("*.json")).read_text(encoding="utf-8"))
        self.assertEqual(saved["program"]["served"], served + 1)
        held = saved["audit_log"][-1]
        self.assertTrue(held["held"])  # on probation, held for its audit, decided at quorum
        self.assertEqual(held["all_racers"]["left_behind"], 1)
        self.assertEqual(saved["audits"]["checked"], record.get("audits", {}).get("checked", 0) + 1)


if __name__ == "__main__":
    unittest.main()
