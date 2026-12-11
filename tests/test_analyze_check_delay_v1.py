import unittest

import analyze_check_delay_v1 as analysis


def row(shape, index, arm, ms, route="program", started_at=None):
    return {"record_type": "job", "shape": shape, "index": index, "arm": arm, "answer_ms": ms,
            "route": route, "started_at": started_at if started_at is not None else 1000.0 + index * 3,
            "correct": True}


def stream(shape, held_extra, probation=2, held_after=(), race_first=1):
    """P and U answer 8 jobs; the first ``race_first`` race. P's first ``probation``
    program answers and the jobs in ``held_after`` cost ``held_extra`` ms more."""
    jobs = []
    for index in range(8):
        route = "race" if index < race_first else "program"
        u = 1500.0 if route == "race" else 800.0
        p = u
        program_number = index - race_first
        if route == "program" and (program_number < probation or index in held_after):
            p += held_extra
        jobs += [row(shape, index, "P", p, route), row(shape, index, "U", u, route),
                 row(shape, index, "R", 1200.0, "race")]
    return jobs


class CompareTests(unittest.TestCase):
    def test_program_only_leaves_out_jobs_either_arm_raced(self):
        jobs = stream("a", 400.0) + stream("b", 400.0)
        jobs[0]["answer_ms"] = 9000.0  # P's race answer on job 0 of "a": slow, but no hold
        everything = analysis.compare(jobs, "P", "U", replicates=200)
        programs = analysis.compare(jobs, "P", "U", replicates=200, program_only=True)
        self.assertEqual(programs["jobs"], 14)
        self.assertEqual(everything["jobs"], 16)
        # 7 program jobs a shape; P's first 2 program answers held 400 ms longer
        self.assertAlmostEqual(programs["mean_ratio"], (14 * 800 + 4 * 400) / (14 * 800))
        self.assertGreater(everything["mean_ratio"], programs["mean_ratio"])

    def test_reading_against_the_line(self):
        def comparison(low, high):
            return {"mean_ratio_interval_95": [low, high]}
        self.assertEqual(analysis.reading(comparison(1.02, 1.08), 1.10), "SMALL")
        self.assertEqual(analysis.reading(comparison(1.12, 1.20), 1.10), "LARGE")
        self.assertEqual(analysis.reading(comparison(1.05, 1.15), 1.10), "UNDECIDED")
        self.assertIsNone(analysis.reading(None, 1.10))


class HoldTests(unittest.TestCase):
    def summary(self, holds_at, check_finished):
        return {"check_holds": [{"at": at, "held_ms": 300.0, "outcome": "none"} for at in holds_at],
                "rule_checks": [{"times": {"started": 1000.0, "finished": check_finished}, "failed": 0,
                                 "planted_delay": {"seconds": 10}}],
                "demotions": []}

    def test_check_holds_are_matched_to_jobs_and_split_at_probation(self):
        jobs = stream("a", 300.0, probation=2, held_after=(3, 4))
        # program answers begin at jobs 1, 2 (probation), 3, 4 ...; a hold is logged just after its answer
        summary = self.summary([1000.0 + 2 * 3 + 1.1, 1000.0 + 3 * 3 + 1.1, 1000.0 + 4 * 3 + 1.1],
                               check_finished=1000.0 + 4 * 3 + 1.0)
        holds = analysis.holds(jobs, summary, probation_jobs=2)
        self.assertEqual(holds["probation_held"], 2)
        self.assertEqual(holds["check_holds_unmatched"], 0)
        self.assertEqual(holds["check_holds_on_probation"], 1)
        self.assertEqual(holds["check_holds_after_probation"], 2)
        self.assertEqual(holds["held_after_probation_indexes"], [3, 4])
        self.assertEqual(holds["held_answers"], 4)
        timing = analysis.check_timing(jobs, summary, probation_jobs=2)
        self.assertTrue(timing["outlasted_probation"])  # finished after the 3rd program answer began
        self.assertEqual(timing["program_answers_begun_before_finish"], 4)

    def test_a_check_inside_probation_did_not_outlast_it(self):
        jobs = stream("a", 300.0, probation=2)
        timing = analysis.check_timing(jobs, self.summary([], check_finished=1000.0 + 3 + 0.5), probation_jobs=2)
        self.assertFalse(timing["outlasted_probation"])

    def test_analyse_reads_the_run(self):
        jobs = stream("a", 300.0, probation=2, held_after=(3,)) + stream("b", 300.0, probation=2, held_after=(3,))
        summaries = []
        for shape in ("a", "b"):
            summaries.append({"record_type": "shape", "shape": shape,
                              "write_once_probed": self.summary([1000.0 + 3 * 3 + 1.1], 1000.0 + 3 * 3 + 1.0),
                              "write_once_unheld": {"rule_checks": [{"planted_delay": {"seconds": 10}}]}})
        result = analysis.analyse({"header": [{"label": "t", "settings": {"probation_jobs": 2,
                                                                          "plant_check_delay": {"d": 10}}}],
                                   "footer": [{"status": "COMPLETED"}], "job": jobs, "shape": summaries},
                                  replicates=200)
        self.assertEqual(result["delay_reading"], "MET")
        self.assertEqual(result["held_answers"], 6)
        self.assertEqual(result["held_after_probation"], 2)
        self.assertAlmostEqual(result["p_vs_u_program_mean"]["mean_ratio"], (14 * 800 + 6 * 300) / (14 * 800))
        self.assertEqual(result["extra_wait"]["held"]["answers"], 6)
        self.assertEqual(result["extra_wait"]["held"]["median_p_minus_u_ms"], 300.0)
        self.assertEqual(result["extra_wait"]["unheld"]["median_p_minus_u_ms"], 0.0)
        self.assertEqual(result["per_shape"]["a"]["unheld_arm_checks"], [True])
        self.assertEqual(result["check_holds"], 2)
        # the one answer after probation begun before the check finished was held for it
        self.assertEqual(result["unheld_while_check_pending"], 0)
        self.assertEqual(result["line"], analysis.LINE)

    def test_without_the_check_hold_answers_after_probation_serve_while_the_check_is_pending(self):
        # rule probes V35: hold_until_checked off, so no check holds; the check finishes
        # just after job 5 began, so P's program answers 3, 4 and 5 served while it was pending
        jobs = stream("a", 300.0, probation=2) + stream("b", 300.0, probation=2)
        summaries = [{"record_type": "shape", "shape": shape,
                      "write_once_probed": self.summary([], 1000.0 + 5 * 3 + 1.0),
                      "write_once_unheld": {"rule_checks": []}} for shape in ("a", "b")]
        result = analysis.analyse({"header": [{"label": "t", "settings": {"probation_jobs": 2,
                                                                          "hold_until_checked": False}}],
                                   "footer": [{"status": "COMPLETED"}], "job": jobs, "shape": summaries},
                                  replicates=200, line=1.0925)
        self.assertEqual(result["check_holds"], 0)
        self.assertEqual(result["held_answers"], 4)
        self.assertEqual(result["per_shape"]["a"]["unheld_while_check_pending_indexes"], [3, 4, 5])
        self.assertEqual(result["unheld_while_check_pending"], 6)
        self.assertEqual(result["delay_reading"], "MET")
        self.assertIs(result["hold_until_checked"], False)
        self.assertEqual(result["line"], 1.0925)
        # 7 program jobs a shape, the first 2 held 300 ms: 1.107, read against 1.0925
        self.assertAlmostEqual(result["p_vs_u_program_mean"]["mean_ratio"], (14 * 800 + 4 * 300) / (14 * 800))
        self.assertEqual(result["p_vs_u_program_mean_reading"], "LARGE")

    def test_no_check_means_nothing_served_while_pending(self):
        jobs = stream("a", 300.0, probation=2)
        self.assertEqual(analysis.unheld_while_pending(jobs, None, set(), 2), [])


if __name__ == "__main__":
    unittest.main()
