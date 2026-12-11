"""Jobs in parallel processes on the product path (``main.py --task-json``): each process
loads the task record when its job starts and saves the whole record as it goes, so a
process that started earlier could overwrite what another saved meanwhile. Two routers on
one store stand in for two processes."""

import json
from pathlib import Path
import shutil
import tempfile
import threading
import time
import unittest

import planner
import write_once
from tests.test_leave_calls import adopt, build
from tests.test_rule_probes import RIGHT, Fake, request


class ParallelProcessTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.store = self.tmp / "programs"

    def process(self, programs=()):
        # as shipped: audits decided at quorum (and logged), readings wait for a second answer
        fast, router = build(Fake(list(programs)), self.store, probation_jobs=10,
                             audit_decide_at_quorum=True, uncertainty_gate=True)
        self.addCleanup(fast.close)
        return router

    def on_disk(self):
        return json.loads(next(self.store.glob("*.json")).read_text(encoding="utf-8"))

    def seeded(self):
        """A record on disk with a program adopted, as earlier jobs would leave it."""
        seed = self.process([RIGHT])
        adopt(seed)
        seed.close()
        return self.on_disk()

    def test_a_process_that_started_earlier_does_not_undo_an_adoption(self):
        early = self.process()
        early.handle(request(9))  # no program yet: it races
        early.drain()
        adopting = self.process([RIGHT])
        adopt(adopting)
        adopting.close()
        self.assertIsNotNone(self.on_disk()["program"])
        early.close()  # saves what it loaded before the adoption
        record = self.on_disk()
        self.assertIsNotNone(record["program"])
        self.assertEqual(record["program"]["sha256"], adopting._records[record["template"]]["program"]["sha256"])
        self.assertTrue(any(a["outcome"] == "ADOPTED" for a in record["attempts"]))

    def test_a_dropped_program_does_not_come_back(self):
        seed = self.seeded()
        sha = seed["program"]["sha256"]
        serving = self.process()
        self.assertEqual(serving.handle(request(7))["route"], "program")  # loads the program
        dropping = self.process()
        dropping.handle(request(8))
        task = planner.TaskRequest.from_mapping(request(8))
        self.assertEqual(dropping._audit_act(task, 12, sha, True, 99), "dropped")
        dropping.close()
        serving.close()  # saves the program it loaded, served once more
        record = self.on_disk()
        self.assertIsNone(record["program"])
        self.assertEqual([d["sha256"] for d in record["demotions"]], [sha])

    def test_counts_from_both_processes_are_kept(self):
        seed = self.seeded()
        first, second = self.process(), self.process()
        self.assertEqual(first.handle(request(7))["route"], "program")
        self.assertEqual(second.handle(request(8))["route"], "program")
        first.close()
        second.close()
        record = self.on_disk()
        self.assertEqual(record["program"]["served"], seed["program"]["served"] + 2)
        self.assertEqual(record["jobs"], seed["jobs"] + 2)
        self.assertEqual(len(record["audit_log"]), len(seed.get("audit_log", [])) + 2)
        self.assertEqual(record["audits"]["checked"], seed.get("audits", {}).get("checked", 0) + 2)

    def test_examples_from_both_processes_are_kept(self):
        first, second = self.process(), self.process()
        first.handle(request(3))
        second.handle(request(4))
        first.drain()
        second.drain()
        first.close()
        second.close()
        inputs = sorted(e["inputs"]["n"] for e in self.on_disk()["examples"])
        self.assertEqual(inputs, [3, 4])

    def test_saves_at_the_same_moment_do_not_fail(self):
        self.seeded()
        routers = [self.process(), self.process()]
        for n, router in enumerate(routers):
            router.handle(request(20 + n))
        errors = []

        def save_often(router):
            template = next(iter(router._records))
            try:
                for _ in range(200):
                    router._save(template)
            except Exception as exc:  # the test reports it
                errors.append(repr(exc))
        threads = [threading.Thread(target=save_often, args=(r,)) for r in routers]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(30)
        self.assertEqual(errors, [])
        self.assertIsNotNone(self.on_disk()["program"])


# main.py --task-json, unchanged, in a child process with a fake provider (no network)
PROCESS = r"""
import sys
from pathlib import Path
root, repo, task = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
sys.path.insert(0, repo)
import remote
fakes = []
def generate(prompt, config, api_key, *args, **kwargs):
    return fakes[0](prompt, config, api_key)
remote.generate = generate  # before fast_path is imported, which binds it as the default
from tests.test_rule_probes import Fake
fakes.append(Fake([]))
import main
main.ROOT = root
sys.argv = ["main.py", "--task-json", task]
main.main()
"""


class RealProcessesTests(unittest.TestCase):
    def test_six_jobs_at_once_lose_nothing(self):
        import os
        import subprocess
        import sys
        from tests.test_leave_calls import OFFLINE, ROOT
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        fast, seed = build(Fake([RIGHT]), tmp / "fast_path_programs", probation_jobs=10,
                           audit_decide_at_quorum=True, uncertainty_gate=True)
        adopt(seed)
        seed.close()
        fast.close()
        before = json.loads(next((tmp / "fast_path_programs").glob("*.json")).read_text(encoding="utf-8"))
        settings = json.loads((ROOT / "config_fast_path.json").read_text(encoding="utf-8"))
        settings["fast_path"].update({"race_models": ["a", "b", "c"], "exit_grace_seconds": 0.5,
                                      "rule_probes": 0, "plan_audit_rate": 0.0})
        (tmp / "config_fast_path.json").write_text(json.dumps(settings), encoding="utf-8")
        shutil.copy(ROOT / "config.json", tmp / "config.json")
        children = []
        for n in range(6):
            task = tmp / f"task_{n}.json"
            task.write_text(json.dumps(request(30 + n)), encoding="utf-8")
            children.append(subprocess.Popen([sys.executable, "-c", PROCESS, str(tmp), str(ROOT), str(task)],
                                             cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                             env={**os.environ, **OFFLINE}))
        for child in children:
            out, err = child.communicate(timeout=60)
            self.assertEqual(child.returncode, 0, err[-2000:])
            self.assertTrue(out.startswith("[route: PROGRAM |"), out)
        after = json.loads(next((tmp / "fast_path_programs").glob("*.json")).read_text(encoding="utf-8"))
        self.assertEqual(after["program"]["sha256"], before["program"]["sha256"])
        self.assertEqual(after["program"]["served"], before["program"]["served"] + 6)
        self.assertEqual(after["jobs"], before["jobs"] + 6)
        self.assertEqual(len(after["audit_log"]), len(before.get("audit_log", [])) + 6)  # all on probation
        self.assertEqual(after["audits"]["checked"], before.get("audits", {}).get("checked", 0) + 6)
        self.assertTrue(all(e.get("all_racers") for e in after["audit_log"]))


class MergeRecordTests(unittest.TestCase):
    @staticmethod
    def merge(base, mine, theirs):
        return write_once.merge_record(base, mine, theirs)

    def test_counts_changed_on_both_sides_add_both_changes(self):
        mine = {"jobs": 7, "audits": {"checked": 3}}
        merged = self.merge({"jobs": 5, "audits": {"checked": 1}}, mine, {"jobs": 6, "audits": {"checked": 4}})
        self.assertEqual(merged, {"jobs": 8, "audits": {"checked": 6}})
        self.assertIs(merged, mine)

    def test_counts_both_sides_started_add_up(self):
        self.assertEqual(self.merge({}, {"audits": {"checked": 1}}, {"audits": {"checked": 2}}),
                         {"audits": {"checked": 3}})

    def test_lists_keep_both_sides_new_items_theirs_first(self):
        base = {"examples": [{"n": 1}]}
        merged = self.merge(base, {"examples": [{"n": 1}, {"n": 3}]}, {"examples": [{"n": 1}, {"n": 2}]})
        self.assertEqual(merged["examples"], [{"n": 1}, {"n": 2}, {"n": 3}])

    def test_an_item_both_sides_added_is_kept_once(self):
        merged = self.merge({"examples": []}, {"examples": [{"n": 2}]}, {"examples": [{"n": 2}]})
        self.assertEqual(merged["examples"], [{"n": 2}])

    def test_string_lists_take_each_sides_additions_and_removals(self):
        base = {"checks_pending": ["a"]}
        # theirs finished check a and started b; mine started c
        merged = self.merge(base, {"checks_pending": ["a", "c"]}, {"checks_pending": ["b"]})
        self.assertEqual(merged["checks_pending"], ["b", "c"])

    def test_a_drop_on_disk_is_not_undone_by_a_count_in_memory(self):
        base = {"program": {"sha256": "p", "served": 4}}
        merged = self.merge(base, {"program": {"sha256": "p", "served": 5}}, {"program": None})
        self.assertIsNone(merged["program"])

    def test_a_drop_in_memory_is_not_undone_by_a_count_on_disk(self):
        base = {"program": {"sha256": "p", "served": 4}}
        merged = self.merge(base, {"program": None}, {"program": {"sha256": "p", "served": 5}})
        self.assertIsNone(merged["program"])

    def test_an_adoption_on_disk_is_kept(self):
        merged = self.merge({"program": None}, {"program": None}, {"program": {"sha256": "p"}})
        self.assertEqual(merged["program"], {"sha256": "p"})

    def test_the_same_program_merges_its_counts_in_place(self):
        program = {"sha256": "p", "served": 5}
        mine = {"program": program}
        merged = self.merge({"program": {"sha256": "p", "served": 4}}, mine, {"program": {"sha256": "p", "served": 6}})
        self.assertIs(merged["program"], program)
        self.assertEqual(program["served"], 7)

    def test_if_both_changed_the_program_a_program_beats_none(self):
        base = {"program": {"sha256": "p"}}
        self.assertEqual(self.merge(base, {"program": None}, {"program": {"sha256": "s"}})["program"],
                         {"sha256": "s"})
        self.assertEqual(self.merge(base, {"program": {"sha256": "s"}}, {"program": None})["program"],
                         {"sha256": "s"})

    def test_other_values_changed_by_both_are_this_processs(self):
        self.assertEqual(self.merge({"c": None}, {"c": {"x": 1}}, {"c": {"y": 2}})["c"], {"x": 1, "y": 2})
        self.assertEqual(self.merge({"c": "a"}, {"c": "b"}, {"c": "d"})["c"], "b")
        self.assertEqual(self.merge({"c": "a"}, {"c": "a"}, {"c": "d"})["c"], "d")


class InMemoryObjectsTests(unittest.TestCase):
    def test_an_entry_changed_after_a_save_still_reaches_disk(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        routers = []
        for _ in range(2):
            fast, router = build(Fake([]), tmp, probation_jobs=10)
            self.addCleanup(fast.close)
            routers.append(router)
        mine, theirs = routers
        mine.handle(request(1))
        mine.drain()
        template = next(iter(mine._records))
        record = mine._records[template]
        entry = {"decision": "match"}
        with mine._lock:
            record.setdefault("audit_log", []).append(entry)
        mine._save(template)
        theirs.handle(request(2))  # loads, adds its own, saves
        theirs.drain()
        theirs.close()
        with mine._lock:
            entry["all_racers"] = {"agreed": True}  # set later, as a quorum audit does
        mine._save(template)
        saved = json.loads((tmp / f"{template}.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["audit_log"], [{"decision": "match", "all_racers": {"agreed": True}}])
        self.assertIs(record["audit_log"][0], entry)
        self.assertEqual(sorted(e["inputs"]["n"] for e in saved["examples"]), [1, 2])


if __name__ == "__main__":
    unittest.main()
