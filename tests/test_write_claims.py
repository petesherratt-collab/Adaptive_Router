"""A claim on writing a program, kept in the task record that processes share (task-path
smoke test V6). Before it, a write in progress was known only to its own process, so
processes whose jobs overlapped each wrote a program (V5: 3 adoptions within 3.2 s).
Routers on one store stand in for processes, as in ``tests/test_parallel_records.py``."""

import json
from pathlib import Path
import shutil
import tempfile
import threading
import time
import unittest

from tests.test_leave_calls import adopt, build
from tests.test_rule_probes import RIGHT, Fake, request

# the same calculation as RIGHT in other words, so the two programs differ
RIGHT_TOO = {**RIGHT, "code": RIGHT["code"].replace("t = inputs['n'] * 3", "t = 3 * inputs['n']")}


class GatedFake(Fake):
    """``Fake``, but the first program-writing call waits until ``release`` is set, so a
    write stays in progress while other processes run their jobs."""

    def __init__(self, programs):
        super().__init__(programs)
        self.entered = threading.Event()
        self.release = threading.Event()
        self.writes = 0
        self._count = threading.Lock()

    def __call__(self, prompt, config, api_key):
        if prompt.startswith("Write a program"):
            with self._count:
                self.writes += 1
                first = self.writes == 1
            if first:
                self.entered.set()
                self.release.wait(30)
        return super().__call__(prompt, config, api_key)


class ClaimTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.store = self.tmp / "programs"

    def process(self, fake, store=True, **overrides):
        fast, router = build(fake, self.store if store else None, **overrides)
        self.addCleanup(fast.close)
        return router

    def path(self):
        return next(self.store.glob("*.json"))

    def on_disk(self):
        return json.loads(self.path().read_text(encoding="utf-8"))

    def edit_disk(self, change):
        record = self.on_disk()
        change(record)
        self.path().write_text(json.dumps(record), encoding="utf-8")

    def writing(self, fake, **overrides):
        """Three processes: the first races a job (1 example), the second races one and starts
        writing (2 examples), and the write is held in progress."""
        first, second, third = (self.process(fake, **overrides) for _ in range(3))
        first.handle(request(1))
        first.drain()
        second.handle(request(2))
        self.assertTrue(fake.entered.wait(10), "the second process did not start writing")
        return first, second, third

    def test_a_process_does_not_write_while_another_holds_the_claim(self):
        fake = GatedFake([RIGHT, RIGHT_TOO])
        first, second, third = self.writing(fake, write_claim_seconds=120)
        third.handle(request(3))  # 3 examples, no program, but the second process is writing
        third.drain()
        self.assertEqual(fake.writes, 1)
        record = self.on_disk()
        self.assertEqual(record["write_claim"]["holder"], second._holder)
        self.assertEqual([(s["by"], s["holder"]) for s in record["write_claim_skips"]],
                         [(third._holder, second._holder)])
        fake.release.set()
        second.drain()
        record = self.on_disk()
        self.assertEqual([a["outcome"] for a in record["attempts"]], ["ADOPTED"])
        self.assertEqual(record["attempts"][0]["claim"]["holder"], second._holder)
        self.assertIsNone(record["write_claim"])  # released
        self.assertEqual(record["program"]["code"], RIGHT["code"])
        self.assertEqual(fake.writes, 1)

    def test_an_adoption_by_another_process_is_kept(self):
        # with no claim, as on V5's code: the third process writes too, and adopts first
        fake = GatedFake([RIGHT_TOO, RIGHT])
        first, second, third = self.writing(fake, write_claim_seconds=0)
        third.handle(request(3))
        third.drain()
        self.assertEqual(fake.writes, 2)
        self.assertEqual(self.on_disk()["program"]["code"], RIGHT_TOO["code"])
        fake.release.set()
        second.drain()  # its program passes its trial, but another serves already
        record = self.on_disk()
        self.assertEqual([a["outcome"] for a in record["attempts"]], ["ADOPTED", "NOT_NEEDED"])
        self.assertEqual(record["program"]["code"], RIGHT_TOO["code"])
        self.assertEqual(second._records[record["template"]]["program"]["code"], RIGHT_TOO["code"])
        self.assertNotIn("write_claim", record)

    def test_a_claim_left_by_a_process_that_died_expires(self):
        fake = Fake([RIGHT])
        first, second, third = (self.process(fake, write_claim_seconds=120) for _ in range(3))
        first.handle(request(1))
        first.drain()
        now = time.time()
        dead = {"holder": "4242-dead", "claimed": round(now - 30, 3), "expires": round(now + 90, 3)}
        self.edit_disk(lambda record: record.update(write_claim=dead))
        second.handle(request(2))  # its claim is live: no write
        second.drain()
        self.assertFalse(any(c.startswith("Write a program") for c in fake.calls))
        self.assertEqual(self.on_disk()["write_claim_skips"][0]["holder"], "4242-dead")
        self.edit_disk(lambda record: record["write_claim"].update(expires=round(now - 1, 3)))
        third.handle(request(3))  # now expired: this process takes it over and writes
        third.drain()
        record = self.on_disk()
        self.assertEqual([a["outcome"] for a in record["attempts"]], ["ADOPTED"])
        self.assertEqual(record["attempts"][0]["claim"]["holder"], third._holder)
        self.assertEqual(record["attempts"][0]["claim"]["took_over"]["holder"], "4242-dead")
        self.assertIsNone(record["write_claim"])

    def test_a_release_does_not_clear_a_claim_another_process_took_over(self):
        fake = Fake([])
        first, second = self.process(fake, write_claim_seconds=120), self.process(fake, write_claim_seconds=120)
        first.handle(request(1))
        first.drain()
        second.handle(request(2))
        second.drain()  # its write fails (no program to give): the claim is released
        template = next(iter(first._records))
        anything = lambda record: True  # noqa: E731
        mine = first._claim_write(template, anything)
        self.assertEqual(mine["holder"], first._holder)
        self.assertIsNone(second._claim_write(template, anything))  # live
        # the first process writes for longer than its claim
        self.edit_disk(lambda record: record["write_claim"].update(expires=round(time.time() - 1, 3)))
        theirs = second._claim_write(template, anything)
        self.assertEqual(theirs["took_over"]["holder"], first._holder)
        first._release_write(template, mine)
        self.assertEqual(self.on_disk()["write_claim"]["holder"], second._holder)
        second._release_write(template, theirs)
        self.assertIsNone(self.on_disk()["write_claim"])

    def test_a_claim_is_not_taken_once_a_program_is_on_disk(self):
        fake = Fake([RIGHT])
        late = self.process(fake, write_claim_seconds=120)
        late.handle(request(9))
        late.drain()  # loaded before the adoption: 1 example, no program
        adopting = self.process(fake, write_claim_seconds=120)
        adopt(adopting)
        template = next(iter(late._records))
        self.assertIsNone(late._claim_write(template, late._write_ready))
        self.assertIsNotNone(late._records[template]["program"])  # merged in from the disk
        self.assertIsNone(self.on_disk()["write_claim"])

    def test_without_a_store_or_with_no_claim_time_nothing_is_recorded(self):
        # the research runner keeps no store: its records and attempts are as before
        memory = self.process(Fake([RIGHT]), store=False, write_claim_seconds=120)
        record = adopt(memory)
        self.assertNotIn("write_claim", record)
        self.assertNotIn("claim", record["attempts"][0])
        stored = self.process(Fake([RIGHT]), write_claim_seconds=0)
        adopt(stored)
        self.assertNotIn("write_claim", self.on_disk())
        self.assertNotIn("claim", self.on_disk()["attempts"][0])


# main.py --task-json, unchanged, in a child process with a fake provider (no network) whose
# program writing takes 2 s, so the jobs' processes overlap while a program is written
PROCESS = r"""
import json, sys, time
from pathlib import Path
root, repo, task = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
sys.path.insert(0, repo)
import remote
fakes = []
def generate(prompt, config, api_key, *args, **kwargs):
    if prompt.startswith("Write a program"):
        with open(root / "writes.log", "a", encoding="utf-8") as log:
            log.write(json.dumps({"started": time.time()}) + "\n")
        time.sleep(2.0)
    return fakes[0](prompt, config, api_key)
remote.generate = generate  # before fast_path is imported, which binds it as the default
from tests.test_rule_probes import RIGHT, Fake
fakes.append(Fake([RIGHT]))
import main
main.ROOT = root
sys.argv = ["main.py", "--task-json", task]
main.main()
"""


class RealProcessesTests(unittest.TestCase):
    def test_jobs_started_together_write_one_program(self):
        import os
        import subprocess
        import sys
        from tests.test_leave_calls import OFFLINE, ROOT
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        settings = json.loads((ROOT / "config_fast_path.json").read_text(encoding="utf-8"))
        settings["fast_path"].update({"race_models": ["a", "b", "c"], "exit_grace_seconds": 0.5,
                                      "rule_probes": 0, "program_probes": 0, "plan_audit_rate": 0.0})
        self.assertEqual(settings["fast_path"]["write_claim_seconds"], 120)  # as shipped
        (tmp / "config_fast_path.json").write_text(json.dumps(settings), encoding="utf-8")
        shutil.copy(ROOT / "config.json", tmp / "config.json")
        children = []
        for n in range(6):
            task = tmp / f"task_{n}.json"
            task.write_text(json.dumps(request(40 + n)), encoding="utf-8")
            children.append(subprocess.Popen([sys.executable, "-c", PROCESS, str(tmp), str(ROOT), str(task)],
                                             cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                             env={**os.environ, **OFFLINE}))
        for child in children:
            out, err = child.communicate(timeout=60)
            self.assertEqual(child.returncode, 0, err[-2000:])
            self.assertTrue(out.startswith("[route: "), out)
        record = json.loads(next((tmp / "fast_path_programs").glob("*.json")).read_text(encoding="utf-8"))
        writes = (tmp / "writes.log").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(writes), 1, record.get("write_claim_skips"))
        self.assertEqual([a["outcome"] for a in record["attempts"]], ["ADOPTED"])
        self.assertIsNotNone(record["program"])
        self.assertIsNone(record["write_claim"])
        self.assertEqual(len(record["examples"]) + record["jobs"], 6)  # each job raced or answered

    def test_the_driver_child_records_each_claim_its_process_asked_for(self):
        import os
        import subprocess
        import sys
        import run_task_path_smoke_v1 as smoke
        from tests.test_leave_calls import DRIVER_PRELUDE, OFFLINE, ROOT
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        fast, router = build(Fake([]), tmp / "fast_path_programs")
        router.handle(request(1))  # one example on disk, no program
        router.close()
        fast.close()
        settings = json.loads((ROOT / "config_fast_path.json").read_text(encoding="utf-8"))
        settings["fast_path"].update({"race_models": ["a", "b", "c"], "exit_grace_seconds": 0.5,
                                      "rule_probes": 0, "program_probes": 0, "plan_audit_rate": 0.0})
        (tmp / "config_fast_path.json").write_text(json.dumps(settings), encoding="utf-8")
        shutil.copy(ROOT / "config.json", tmp / "config.json")
        path = next((tmp / "fast_path_programs").glob("*.json"))

        def run(n, claim):
            record = json.loads(path.read_text(encoding="utf-8"))
            record["write_claim"] = claim
            path.write_text(json.dumps(record), encoding="utf-8")
            (tmp / "task.json").write_text(json.dumps(request(n)), encoding="utf-8")
            result = tmp / f"result_{n}.json"
            done = subprocess.run([sys.executable, "-c", DRIVER_PRELUDE + smoke.CHILD, str(tmp / "task.json"),
                                   str(tmp / f"calls_{n}.jsonl"), str(result), "none", "0", str(tmp), str(ROOT)],
                                  cwd=tmp, capture_output=True, text=True, timeout=60, env={**os.environ, **OFFLINE})
            self.assertEqual(done.returncode, 0, done.stderr[-2000:])
            return json.loads(result.read_text(encoding="utf-8")), smoke.read_record(tmp)

        live = {"holder": "4242-other", "claimed": round(time.time(), 3), "expires": round(time.time() + 60, 3)}
        kept, record = run(2, live)
        self.assertEqual([c["result"] for c in kept["write_claims"]], ["refused"])
        self.assertEqual(record["write_claim_skips"][0]["by"], kept["holder"])
        self.assertEqual(record["attempts"], [])
        kept, record = run(3, None)
        self.assertEqual([c["result"] for c in kept["write_claims"]], ["claimed"])
        self.assertEqual(record["attempts"][0]["claim"]["holder"], kept["holder"])  # the fake had no program
        self.assertIsNone(record["write_claim"])


if __name__ == "__main__":
    unittest.main()
