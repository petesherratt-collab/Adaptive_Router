"""The smoke driver's call log keeps why a call failed and its token counts (2026-12-21).
In bank weekly V5 one racer came back empty on 20 of 30 calls, and the log kept only the
error name, not the reason the provider client had recorded."""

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

PRELUDE = r"""
import json, re, sys
sys.path.insert(0, sys.argv.pop())
import remote
from remote import RemoteResult
def generate(prompt, config, api_key, *args, **kwargs):
    if prompt.startswith("Carry out the task") and config["model"] == "c":
        return RemoteResult(False, error="OPENROUTER_EMPTY_CONTENT", model="c",
                            error_detail="empty reply: 4096 of 4096 completion tokens were reasoning",
                            finish_reason="length", completion_tokens=4096, reasoning_tokens=4096)
    if prompt.startswith("Carry out the task"):
        n = json.loads(re.search(r"^- n \(JSON\): (.*)$", prompt, re.M).group(1))
        return RemoteResult(True, text=f"ANSWER: {n * 3 // 2}", model=config["model"], total_ms=1.0,
                            finish_reason="stop", completion_tokens=12)
    return RemoteResult(False, error="OPENROUTER_TIMEOUT", model=config["model"])
remote.generate = generate
"""

# Racer c answers late and differently, after a and b have agreed and been served.
LATE = PRELUDE.replace(
    'if prompt.startswith("Carry out the task") and config["model"] == "c":\n',
    'if prompt.startswith("Carry out the task") and config["model"] == "c":\n'
    '        import time; time.sleep(0.3)\n'
    '        return RemoteResult(True, text="ANSWER: 99", model="c", total_ms=300.0)\n'
    '    if False:\n')
assert LATE != PRELUDE


class CallDetailTests(unittest.TestCase):
    def test_an_empty_reply_keeps_its_reason_and_token_counts(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        settings = json.loads((ROOT / "config_fast_path.json").read_text(encoding="utf-8"))
        settings["fast_path"].update({"race_models": ["a", "b", "c"], "exit_grace_seconds": 0.5,
                                      "rule_probes": 0, "program_probes": 0, "plan_audit_rate": 0.0})
        (tmp / "config_fast_path.json").write_text(json.dumps(settings), encoding="utf-8")
        shutil.copy(ROOT / "config.json", tmp / "config.json")
        (tmp / "task.json").write_text(json.dumps(request(4)), encoding="utf-8")
        done = subprocess.run([sys.executable, "-c", PRELUDE + smoke.CHILD, str(tmp / "task.json"),
                               str(tmp / "calls.jsonl"), str(tmp / "result.json"), "none", "0", str(tmp),
                               str(ROOT)],
                              cwd=tmp, capture_output=True, text=True, timeout=60, env={**os.environ, **OFFLINE})
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])
        calls = [json.loads(line) for line in (tmp / "calls.jsonl").read_text(encoding="utf-8").splitlines()]
        finished = {c["model"]: c for c in calls if "finished" in c}
        self.assertEqual(finished["c"]["error"], "OPENROUTER_EMPTY_CONTENT")
        self.assertIn("were reasoning", finished["c"]["detail"])
        self.assertEqual((finished["c"]["finish_reason"], finished["c"]["reasoning_tokens"]), ("length", 4096))
        self.assertEqual((finished["a"]["finish_reason"], finished["a"]["completion_tokens"]), ("stop", 12))
        self.assertIsNone(finished["a"]["detail"])

    def test_every_racers_answer_is_kept_including_those_the_gate_never_read(self):
        """2026-12-23: in bank weekly V6 a split was settled wrong and the later racers'
        answers were lost. Here a and b agree at once and are served; c answers later,
        differently, and is kept with its value and times."""
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        settings = json.loads((ROOT / "config_fast_path.json").read_text(encoding="utf-8"))
        settings["fast_path"].update({"race_models": ["a", "b", "c"], "exit_grace_seconds": 5,
                                      "race_needs_three": False,  # so a and b settle it
                                      "rule_probes": 0, "program_probes": 0, "plan_audit_rate": 0.0})
        (tmp / "config_fast_path.json").write_text(json.dumps(settings), encoding="utf-8")
        shutil.copy(ROOT / "config.json", tmp / "config.json")
        (tmp / "task.json").write_text(json.dumps(request(4)), encoding="utf-8")
        done = subprocess.run([sys.executable, "-c", LATE + smoke.CHILD, str(tmp / "task.json"),
                               str(tmp / "calls.jsonl"), str(tmp / "result.json"), "none", "0", str(tmp),
                               str(ROOT)],
                              cwd=tmp, capture_output=True, text=True, timeout=60, env={**os.environ, **OFFLINE})
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])
        result = json.loads((tmp / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(a["model"] for a in result["gate_answers"]), ["a", "b"])
        kept = {a["model"]: a for a in smoke.race_answers(result)}
        self.assertEqual(sorted(kept), ["a", "b", "c"])
        self.assertEqual((kept["a"]["value"], kept["b"]["value"], kept["c"]["value"]), (6, 6, 99))
        self.assertTrue(all(a["valid"] and a["purpose"] == "whole_task" for a in kept.values()))
        self.assertGreater(kept["c"]["finished"], kept["a"]["finished"])
        self.assertNotIn("prefix", kept["c"])
        self.assertEqual((kept["a"]["finish_reason"], kept["a"]["completion_tokens"]), ("stop", 12))
        self.assertIsNone(kept["c"]["completion_tokens"])

    def test_a_result_without_kept_answers_gives_none(self):
        self.assertEqual(smoke.race_answers({}), [])


if __name__ == "__main__":
    unittest.main()
