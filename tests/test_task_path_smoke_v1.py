import json
from pathlib import Path
import tempfile
import unittest

from fast_path import FastPathRouter
import planner
import run_task_path_smoke_v1 as smoke
from tests.test_write_once import Fake, GOOD, SETTINGS, request
import write_once


class ParseStdoutTests(unittest.TestCase):
    def test_reads_route_time_and_value(self):
        self.assertEqual(smoke.parse_stdout('[route: PROGRAM | 812 ms]\n"van: total 46.00 | cars 1"\n'),
                         ("program", 812, "van: total 46.00 | cars 1", True))

    def test_no_answer(self):
        self.assertEqual(smoke.parse_stdout("[route: NONE | 3 ms]\nNo answer was returned.\n"),
                         ("none", 3, None, False))

    def test_unexpected_output(self):
        self.assertEqual(smoke.parse_stdout(""), (None, None, None, False))
        self.assertEqual(smoke.parse_stdout("Traceback (most recent call last):\n"), (None, None, None, False))


class PurposeTests(unittest.TestCase):
    def test_names_each_prompt_kind(self):
        self.assertEqual(smoke.purpose_of(planner.build_task_prompt("Do it.", {"n": 1})[:60]), "whole_task")
        self.assertEqual(smoke.purpose_of("Write a program that carries out the task below."), "program")
        self.assertEqual(smoke.purpose_of("Two programs gave different results for the task"), "adjudication")
        self.assertEqual(smoke.purpose_of("List edge-case inputs for testing a program that"),
                         "job_probe_proposal")
        self.assertEqual(smoke.purpose_of("Something else"), "other")


class DocumentTests(unittest.TestCase):
    def test_documents_are_valid_task_requests_from_the_seeded_stream(self):
        bench = smoke.load_bench(Path(smoke.ROOT) / "fast_path_planned_bench_v30.py")
        shape, documents, golds, labels = smoke.build_documents(bench, "car_valeting", 15, 70)
        self.assertEqual(len(documents), 15)
        self.assertEqual(len(golds), 15)
        stream = bench.stream(shape, length=70)
        for document, (inputs, _labels) in zip(documents, stream):
            request = planner.TaskRequest.from_mapping(document)
            self.assertEqual(request.inputs, inputs)
        self.assertEqual(golds[1], "van: total 46.00 | cars 1")  # 25 + 16 + 5, no travel beyond 10 miles

    def test_documents_can_start_later_in_the_stream(self):
        bench = smoke.load_bench(str(smoke.ROOT / "fast_path_planned_bench_v30.py"))
        _shape, every, every_gold, every_labels = smoke.build_documents(bench, "car_valeting", 70, 70)
        _shape, later, later_gold, later_labels = smoke.build_documents(bench, "car_valeting", 30, 70, first=25)
        self.assertEqual(later, every[25:55])
        self.assertEqual(later_gold, every_gold[25:55])
        self.assertEqual(later_labels, every_labels[25:55])
        self.assertIn("suv", [l["vehicle"] for l in later_labels])  # V9: SUVs from job 30

    def test_shipped_example_is_job_zero(self):
        example = json.loads((Path(smoke.ROOT) / "examples" / "fast_path_task_car_valeting.json").read_text())
        bench = smoke.load_bench(Path(smoke.ROOT) / "fast_path_planned_bench_v30.py")
        _shape, documents, _golds, _labels = smoke.build_documents(bench, "car_valeting", 1, 70)
        self.assertEqual(example, documents[0])
        planner.TaskRequest.from_mapping(example)


class StateTests(unittest.TestCase):
    def test_reports_existing_product_state(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(smoke.product_state_present(root), [])
            (Path(root) / "fast_path_programs").mkdir()
            self.assertEqual(smoke.product_state_present(root), ["fast_path_programs"])

    def test_record_state_reads_what_the_next_job_sees(self):
        self.assertEqual(smoke.record_state(None), {"record": False})
        record = {"examples": [1, 2], "program": {"sha256": "ab" * 32, "served": 3},
                  "checks_pending": ["cd" * 32], "rule_checks": []}
        self.assertEqual(smoke.record_state(record),
                         {"record": True, "examples": 2, "program": "ab" * 6, "served_on_disk": 3,
                          "checks_pending": ["cd" * 6], "rule_checks": 0, "write_claim": None})
        record["write_claim"] = {"holder": "12-ab", "claimed": 1.0, "expires": 121.0}
        self.assertEqual(smoke.record_state(record)["write_claim"], "12-ab")

    def test_final_summary_keeps_claims_and_skips(self):
        claim = {"holder": "12-ab", "claimed": 1.0, "expires": 121.0}
        record = {"examples": [], "attempts": [{"outcome": "ADOPTED", "claim": claim, "sha256": "ef",
                                                "times": {"started": 1.0, "recorded": 20.0}}],
                  "program": None, "write_claim": None,
                  "write_claim_skips": [{"at": 5.0, "by": "13-cd", "holder": "12-ab"}]}
        summary = smoke.final_record_summary(record)
        self.assertEqual(summary["attempts"][0]["claim"], claim)
        self.assertEqual(summary["attempts"][0]["times"]["recorded"], 20.0)
        self.assertIsNone(summary["write_claim"])
        self.assertEqual(summary["write_claim_skips"][0]["by"], "13-cd")

    def test_final_summary_marks_rewrites_and_counts_repairs(self):
        record = {"examples": [], "program": None,
                  "attempts": [{"outcome": "ADOPTED", "sha256": "ab"},
                               {"outcome": "ADOPTED", "sha256": "cd", "rewrite": True,
                                "repairs": [{"from_sha256": "ef", "from_program": {"code": "x"}}]}]}
        attempts = smoke.final_record_summary(record)["attempts"]
        self.assertEqual(attempts[0], {"outcome": "ADOPTED", "sha256": "ab"})
        self.assertEqual(attempts[1], {"outcome": "ADOPTED", "sha256": "cd", "rewrite": True, "repairs": 1})

    def test_summarise_calls_counts_purposes_and_errors(self):
        calls = [{"prefix": "Carry out the task below", "success": True, "error": None},
                 {"prefix": "Carry out the task below", "success": False, "error": "OPENROUTER_HTTP_429"},
                 {"prefix": "Write a program that", "success": True, "error": None}]
        self.assertEqual(smoke.summarise_calls(calls),
                         {"total": 3, "by_purpose": {"whole_task": 2, "program": 1},
                          "errors": {"OPENROUTER_HTTP_429": 1}, "unfinished": 0,
                          "unfinished_by_purpose_model": {}})

    def test_calls_that_start_and_never_finish_are_counted_as_left_behind(self):
        calls = [{"event": "start", "id": 0, "prefix": "Carry out the task below", "model": "a"},
                 {"event": "start", "id": 1, "prefix": "Work out what the function described below returns",
                  "model": "slow"},
                 {"id": 0, "prefix": "Carry out the task below", "model": "a", "success": True, "error": None}]
        summary = smoke.summarise_calls(calls)
        self.assertEqual(summary["total"], 1)
        self.assertEqual(summary["unfinished"], 1)
        self.assertEqual(summary["unfinished_by_purpose_model"], {"step_answer slow": 1})


class ProbationAcrossProcessesTests(unittest.TestCase):
    """``main.py --task-json`` builds a new router for every job. Found before the task-path
    smoke test V1 (2026-12-11), and confirmed by it: a program's served count was kept in
    memory and saved only when something else saved the record, which an agreed audit did
    not. So with one router per job, probation never ended and every program answer waited
    for its audit. Since then ``close`` saves every record once its work has finished."""

    def _answer_in_new_router(self, store, fake, n):
        fast = FastPathRouter({"remote": {"model": "x"},
                               "fast_path": {**SETTINGS, "probation_jobs": 3, "probation_hold": True,
                                             "audit_decide_at_quorum": True}},
                              store / "s", store / "r.jsonl", remote_fn=fake, api_key="k")
        router = write_once.WriteOnceRouter(fast, store / "programs")
        try:
            return router.handle(request(n))
        finally:
            router.close()
            fast.close()

    def test_one_router_per_job_still_ends_probation(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake = Fake([GOOD])
            results = [self._answer_in_new_router(Path(tmp), fake, n) for n in range(1, 9)]
        program = [r for r in results if r["route"] == "program"]
        self.assertGreater(len(program), 3)
        self.assertTrue(all("held_ms" in r for r in program[:3]))  # on probation: held
        self.assertFalse(any("held_ms" in r for r in program[3:]))  # after it: not held

    def test_served_and_audit_counts_reach_disk(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp)
            fake = Fake([GOOD])
            results = [self._answer_in_new_router(store, fake, n) for n in range(1, 7)]
            record = json.loads(next((store / "programs").glob("*.json")).read_text())
        served = sum(r["route"] == "program" for r in results)
        self.assertEqual(record["program"]["served"], served)
        self.assertEqual(record["jobs"], served)
        # every probation answer was audited, and each audit counted once all racers answered
        self.assertEqual(record["audits"]["checked"], 3)
        self.assertEqual(record["audits"]["mismatches"], 0)
        self.assertEqual(len(record["audit_log"]), 3)
        self.assertTrue(all("all_racers" in entry for entry in record["audit_log"]))

    def test_one_router_for_all_jobs_ends_probation(self):
        """The control: the research runner's way, one router for the stream."""
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp)
            fast = FastPathRouter({"remote": {"model": "x"},
                                   "fast_path": {**SETTINGS, "probation_jobs": 3, "probation_hold": True,
                                                 "audit_decide_at_quorum": True}},
                                  store / "s", store / "r.jsonl", remote_fn=Fake([GOOD]), api_key="k")
            router = write_once.WriteOnceRouter(fast, store / "programs")
            results = []
            for n in range(1, 9):
                results.append(router.handle(request(n)))
                router.drain()
            router.close()
            fast.close()
        program = [r for r in results if r["route"] == "program"]
        self.assertTrue(all("held_ms" in r for r in program[:3]))
        self.assertFalse(any("held_ms" in r for r in program[3:]))


class ParallelDriverTests(unittest.TestCase):
    """``--parallel N`` (smoke test V5), with the child process faked."""

    def run_driver(self, jobs, parallel, fail_index=None, extra=(), result_extra=None):
        result_extra = result_extra or {}
        import subprocess
        import sys
        import threading
        import time
        from unittest import mock
        state = {"now": 0, "most": 0, "started": [], "envs": []}
        lock = threading.Lock()

        def fake_run(command, **kwargs):
            doc, calls_path, result_path = command[3:6]
            index = int(Path(doc).stem.split("_")[1])
            with lock:
                state["now"] += 1
                state["most"] = max(state["most"], state["now"])
                state["started"].append(index)
                state["envs"].append(kwargs.get("env"))
            time.sleep(0.05)
            Path(result_path).write_text(json.dumps({"route": "race", "total_ms": 5.0, "returned": time.time(),
                                                     **result_extra}))
            with lock:
                state["now"] -= 1
            code = 1 if index == fail_index else 0
            return subprocess.CompletedProcess(command, code, stdout='[route: RACE | 5 ms]\n"x"\n', stderr="")

        tmp = Path(tempfile.mkdtemp())
        output = tmp / "out.jsonl"
        argv = ["driver", "--output", str(output), "--jobs", str(jobs), "--parallel", str(parallel), *extra]
        with mock.patch.object(smoke.subprocess, "run", fake_run), \
                mock.patch.object(smoke, "credit_used", lambda key: 0.0), \
                mock.patch.object(smoke, "product_state_present", lambda root: []), \
                mock.patch.object(smoke, "read_record", lambda root: None), \
                mock.patch.object(sys, "argv", argv), mock.patch.dict("os.environ", {"OPENROUTER_API_KEY": "k"}):
            smoke.main()
        rows = [json.loads(line) for line in output.read_text().splitlines()]
        return rows, state

    def test_up_to_n_jobs_run_at_once_and_every_row_is_written(self):
        rows, state = self.run_driver(jobs=7, parallel=3)
        self.assertEqual(state["most"], 3)
        self.assertEqual(sorted(state["started"][:3]), [0, 1, 2])  # submitted in order; threads may start in any
        jobs = [r for r in rows if r["record_type"] == "job"]
        self.assertEqual(sorted(r["index"] for r in jobs), list(range(7)))
        self.assertEqual(rows[0]["parallel"], 3)
        self.assertEqual(rows[-1]["status"], "COMPLETED")
        self.assertEqual(rows[-1]["jobs_run"], 7)

    def test_one_at_a_time_by_default(self):
        rows, state = self.run_driver(jobs=3, parallel=1)
        self.assertEqual(state["most"], 1)
        self.assertEqual(state["started"], [0, 1, 2])

    def test_a_planted_fault_reaches_every_child_and_the_header(self):
        rows, state = self.run_driver(jobs=2, parallel=1, extra=["--plant-fault"])
        bench = smoke.load_bench(str(smoke.ROOT / "fast_path_planned_bench_v30.py"))
        shape = next(s for s in bench.SHAPES if s["name"] == "car_valeting")
        paths = {env["SMOKE_PLANT_SETTINGS"] for env in state["envs"]}
        self.assertEqual(len(paths), 1)
        planted = json.loads(Path(paths.pop()).read_text(encoding="utf-8"))
        self.assertEqual(planted, {"plant_faults": {shape["description"]: bench.PLANTED["car_valeting"]}})
        self.assertEqual(rows[0]["plant_fault"]["shape"], "car_valeting")
        self.assertEqual(len(rows[0]["plant_fault"]["code_sha256"]), 64)

    def test_rows_keep_their_place_in_the_stream(self):
        rows, state = self.run_driver(jobs=3, parallel=1, extra=["--first-job", "25"])
        self.assertEqual(rows[0]["first_job"], 25)
        jobs = [r for r in rows if r["record_type"] == "job"]
        self.assertEqual([(r["index"], r["stream_index"]) for r in jobs], [(0, 25), (1, 26), (2, 27)])

    def test_jobs_past_the_stream_are_refused(self):
        with self.assertRaises(SystemExit):
            self.run_driver(jobs=30, parallel=1, extra=["--first-job", "45"])

    def test_nothing_is_planted_by_default(self):
        rows, state = self.run_driver(jobs=2, parallel=1)
        self.assertEqual(state["envs"], [None, None])  # the child inherits the environment
        self.assertIsNone(rows[0]["plant_fault"])
        self.assertIsNone(rows[0]["check_delay"])
        self.assertIs(rows[0]["race_only"], False)

    def planted_settings(self, state):
        paths = {env["SMOKE_PLANT_SETTINGS"] for env in state["envs"]}
        self.assertEqual(len(paths), 1)
        return json.loads(Path(paths.pop()).read_text(encoding="utf-8"))

    def test_a_check_delay_reaches_every_child_with_the_fault_and_the_header(self):
        rows, state = self.run_driver(jobs=2, parallel=1, extra=["--plant-fault", "--check-delay", "60"])
        bench = smoke.load_bench(str(smoke.ROOT / "fast_path_planned_bench_v30.py"))
        shape = next(s for s in bench.SHAPES if s["name"] == "car_valeting")
        self.assertEqual(self.planted_settings(state),
                         {"plant_faults": {shape["description"]: bench.PLANTED["car_valeting"]},
                          "plant_check_delay": {shape["description"]: 60.0}})
        self.assertEqual(rows[0]["check_delay"], 60.0)
        self.assertEqual(rows[0]["plant_fault"]["shape"], "car_valeting")

    def test_a_check_delay_alone_plants_no_fault(self):
        rows, state = self.run_driver(jobs=2, parallel=1, extra=["--check-delay", "60"])
        self.assertEqual(list(self.planted_settings(state)), ["plant_check_delay"])
        self.assertIsNone(rows[0]["plant_fault"])

    def test_a_negative_check_delay_is_refused(self):
        with self.assertRaises(SystemExit):
            self.run_driver(jobs=2, parallel=1, extra=["--check-delay", "-1"])

    def test_job_agreement_min_reaches_every_child_and_the_header(self):
        # bank weekly V4: a week is learned from when 4 of the 5 racers agree
        rows, state = self.run_driver(jobs=2, parallel=1, extra=["--job-agreement-min", "4"])
        self.assertEqual(self.planted_settings(state), {"job_agreement_min": 4})
        self.assertEqual(rows[0]["job_agreement_min"], 4)
        self.assertIsNone(rows[0]["plant_fault"])

    def test_job_agreement_min_is_unset_by_default_and_below_two_is_refused(self):
        rows, state = self.run_driver(jobs=2, parallel=1)
        self.assertIsNone(rows[0]["job_agreement_min"])
        with self.assertRaises(SystemExit):
            self.run_driver(jobs=2, parallel=1, extra=["--job-agreement-min", "1"])

    def test_race_only_writes_no_program_in_any_child(self):
        # V17: every job races, to see the race's own decisions on a whole stream
        rows, state = self.run_driver(jobs=2, parallel=1, extra=["--race-only"])
        self.assertEqual(self.planted_settings(state), {"max_plan_attempts": 0})
        self.assertIs(rows[0]["race_only"], True)
        self.assertIsNone(rows[0]["plant_fault"])

    def test_race_only_with_a_planted_fault_is_refused(self):
        with self.assertRaises(SystemExit):  # no program is written, so none can be planted
            self.run_driver(jobs=2, parallel=1, extra=["--race-only", "--plant-fault"])

    def test_a_race_whose_first_two_answers_differed_is_kept_in_its_row(self):
        rows, _ = self.run_driver(jobs=1, parallel=1, result_extra={"disagreed": True, "uncertain": False})
        job = next(r for r in rows if r["record_type"] == "job")
        self.assertIs(job["disagreed"], True)
        self.assertIs(job["uncertain"], False)
        rows, _ = self.run_driver(jobs=1, parallel=1)
        self.assertIsNone(next(r for r in rows if r["record_type"] == "job")["disagreed"])

    def test_a_slip_is_planted_on_every_other_job(self):
        # V18: the slip goes by each job's environment, on even positions only
        rows, state = self.run_driver(jobs=4, parallel=1, extra=["--race-only", "--plant-slip"])
        self.assertEqual([env["SMOKE_PLANT_SLIP"] for env in state["envs"]], ["1", "0", "1", "0"])
        self.assertEqual(len({env["SMOKE_PLANT_SETTINGS"] for env in state["envs"]}), 1)  # race-only kept
        self.assertEqual(self.planted_settings(state), {"max_plan_attempts": 0})
        self.assertEqual(rows[0]["plant_slip"]["jobs"], "even positions")

    def test_a_slip_without_race_only_is_refused(self):
        with self.assertRaises(SystemExit):  # a program would answer most jobs, not the race
            self.run_driver(jobs=2, parallel=1, extra=["--plant-slip"])

    def test_no_slip_by_default(self):
        rows, state = self.run_driver(jobs=2, parallel=1, extra=["--race-only"])
        self.assertTrue(all("SMOKE_PLANT_SLIP" not in env for env in state["envs"]))
        self.assertIsNone(rows[0]["plant_slip"])

    def test_the_slip_and_the_gates_answers_are_kept_in_the_row(self):
        slip = {"model": "a", "value": "suv: total 70.00 | cars 2", "spoiled": "SUV: total 70.00 | cars 2"}
        seen = [{"model": "a", "valid": True, "value": "SUV: total 70.00 | cars 2", "ms": 900.0}]
        rows, _ = self.run_driver(jobs=1, parallel=1, result_extra={"slip": slip, "gate_answers": seen})
        job = next(r for r in rows if r["record_type"] == "job")
        self.assertEqual(job["slip"], slip)
        self.assertEqual(job["gate_answers"], seen)

    def test_a_failed_process_stops_new_jobs(self):
        rows, state = self.run_driver(jobs=9, parallel=2, fail_index=1)
        self.assertEqual(rows[-1]["status"], "PROCESS_FAILURE_STOP")
        self.assertLess(len(state["started"]), 9)
        self.assertEqual(rows[-1]["jobs_run"], len(state["started"]))


if __name__ == "__main__":
    unittest.main()
