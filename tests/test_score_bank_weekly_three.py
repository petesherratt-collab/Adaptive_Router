"""The replay of ``race_needs_three`` on made-up weeks."""
import unittest

import score_bank_weekly_three as three
from tests import test_score_bank_weekly_audits as made


def report(*weeks):
    return three.score([("run", [made.kept(values, i) for i, values in enumerate(weeks)])])


class ThreeReplayTests(unittest.TestCase):
    def test_two_providers_sharing_a_slip_first_are_outvoted(self):
        # the first two of MODELS share a provider, so the pair here is the second and third
        out = report([None, "W", "W", "R", "R"], ["R", "R", "R", "R", "R"])
        self.assertEqual(out["outcomes"]["two_agree"], {"wrong unmarked": 1, "right unmarked": 1})
        self.assertEqual(out["outcomes"]["needs_three"], {"wrong marked": 1, "right unmarked": 1})
        self.assertTrue(out["ship"])

    def test_nothing_to_fix_does_not_ship(self):
        out = report(["R", "R", "R", "R", "R"])
        self.assertFalse(out["checks"]["fewer wrong unmarked"])
        self.assertFalse(out["ship"])


if __name__ == "__main__":
    unittest.main()
