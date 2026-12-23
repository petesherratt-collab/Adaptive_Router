"""The race-only scorer's replays (2026-12-23): the shipped gate, the old 4,096-token cap,
and a split needing three agreeing answers. Week 23 of bank weekly V6 is the case in
mind: the first answer right, the second different, the third from another provider
agreeing with the second."""

import unittest

import score_bank_weekly_race as score


def answer(model, value, finished, tokens=100):
    return {"model": model, "valid": value is not None, "value": value, "purpose": "whole_task",
            "started": 0.0, "finished": finished, "completion_tokens": tokens}


def week(answers, served, uncertain, gold="right", index=0):
    return {"index": index, "race_answers": answers, "value": served, "uncertain": uncertain, "gold": gold}


# The second provider's answer agrees with the first provider's wrong one; the last two,
# from two more providers, give the right one.
WEEK_23 = [answer("p/one", "right", 14.1), answer("p/two", "wrong", 18.9),
           answer("q/three", "wrong", 20.2, tokens=5518), answer("r/four", "right", 21.1),
           answer("s/five", "right", 21.4)]


class ScoreTests(unittest.TestCase):
    def test_answers_are_taken_in_the_order_they_finished(self):
        shuffled = [WEEK_23[3], WEEK_23[0], WEEK_23[4], WEEK_23[2], WEEK_23[1]]
        self.assertEqual([a["model"] for a in score.race({"race_answers": shuffled})],
                         ["p/one", "p/two", "q/three", "r/four", "s/five"])

    def test_the_shipped_gate_settles_the_split_on_the_third_answer(self):
        self.assertEqual(score.shipped(WEEK_23), ("wrong", False, 20.2))

    def test_under_the_old_cap_the_third_is_empty_and_the_fourth_settles(self):
        self.assertEqual(score.shipped(score.capped(WEEK_23)), ("right", False, 21.1))

    def test_a_split_needing_three_waits_for_the_fifth(self):
        self.assertEqual(score.split_needs_three(WEEK_23), ("right", False, 21.4))

    def test_a_split_needing_three_with_no_three_serves_the_first_marked(self):
        answers = WEEK_23[:4] + [answer("s/five", "other", 21.4)]
        self.assertEqual(score.split_needs_three(answers), ("right", True, 21.4))

    def test_three_from_one_provider_do_not_settle_a_split(self):
        answers = [answer("p/a", "x", 1), answer("q/b", "y", 2), answer("q/c", "y", 3), answer("q/d", "y", 4)]
        self.assertEqual(score.split_needs_three(answers), ("x", True, 4))

    def test_without_a_split_it_is_the_shipped_gate(self):
        answers = [answer("p/a", "x", 1), answer("q/b", "x", 2), answer("r/c", "y", 3)]
        self.assertEqual(score.split_needs_three(answers), score.shipped(answers))
        self.assertEqual(score.shipped(answers), ("x", False, 2))

    def test_the_score_counts_outcomes_and_checks_the_shipped_replay(self):
        result = score.score([week(WEEK_23, "wrong", False, index=23)])
        self.assertEqual(result["rules"]["shipped"]["outcomes"], {"wrong unmarked": 1})
        self.assertEqual(result["rules"]["old_cap"]["outcomes"], {"right unmarked": 1})
        self.assertEqual(result["rules"]["split_needs_three"]["outcomes"], {"right unmarked": 1})
        self.assertEqual(result["rules"]["split_needs_three"]["time"], {"median_s": 21.4, "max_s": 21.4})
        self.assertEqual((result["splits"], result["all_agreed"], result["replay_mismatches"]), (1, 0, []))
        self.assertEqual(result["racers"]["q/three"], {"answers": 1, "valid": 1, "right": 0, "over_old_cap": 1})
        self.assertEqual([w["job"] for w in result["changed"]], [23])

    def test_a_replay_that_differs_from_what_was_served_is_reported(self):
        result = score.score([week(WEEK_23, "right", False)])
        self.assertEqual(result["replay_mismatches"], [{"job": 0, "why": "shipped replay differs from what was served"}])

    def test_a_week_with_no_kept_answers_is_reported(self):
        result = score.score([week([], "right", False)])
        self.assertEqual(result["replay_mismatches"], [{"job": 0, "why": "no kept answers"}])


if __name__ == "__main__":
    unittest.main()
