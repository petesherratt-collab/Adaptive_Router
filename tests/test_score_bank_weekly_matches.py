"""The replay of ``audit_match_needs_two`` (2026-12-26) on made-up weeks."""

import unittest

import score_bank_weekly_matches as matches
from tests import test_score_bank_weekly_audits as made


def report(*weeks):
    return matches.score([("run", [made.kept(values, i) for i, values in enumerate(weeks)])])


class MatchReplayTests(unittest.TestCase):
    def test_a_program_sharing_one_slip_is_passed_today_and_caught_with_two(self):
        out = report(["W", "R", "R", "R", "R"])
        self.assertEqual(out["outcomes"]["shared by 1 / today"], {"passed": 1})
        self.assertEqual(out["outcomes"]["shared by 1 / two"], {"caught, right value": 1})
        self.assertEqual(out["outcomes"]["right / two"], {"kept, matched": 1})
        self.assertEqual(out["right_extra_seconds"], {"median": 1.0, "max": 1.0})
        self.assertTrue(out["ship"])

    def test_a_slip_two_providers_share_can_still_pass(self):
        out = report(["W", "R", "W", "R", "R"])
        self.assertEqual(out["outcomes"]["shared by 2 / two"], {"passed": 1})
        self.assertFalse(out["checks"]["shared slips caught more often"])
        self.assertFalse(out["ship"])

    def test_it_does_not_ship_if_right_programs_are_often_left_undecided(self):
        out = report(["W", "R", "R", "R", "R"], ["R", "W1", "W2", "W3", "W4"])
        self.assertEqual(out["outcomes"]["right / two"], {"kept, matched": 1, "kept, undecided": 1})
        self.assertFalse(out["checks"]["right programs matched on 90% of weeks"])
        self.assertFalse(out["ship"])

    def test_weeks_without_every_answer_are_left_out(self):
        week = made.kept(["R", "R", "R", "R", "R"])
        week["race_answers"].pop()
        self.assertEqual(matches.score([("run", [week])])["weeks"], 0)


if __name__ == "__main__":
    unittest.main()
