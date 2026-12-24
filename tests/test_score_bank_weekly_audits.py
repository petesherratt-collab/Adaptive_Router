"""The audit replay (2026-12-24, after bank weekly V9): the product's audit at quorum under
four rules, against a right and a planted wrong program, on kept racer answers, and the
frozen rule choosing what ships. The shapes are those in ``AUDIT_ACROSS_PROVIDERS_PLAN.md``."""

import unittest

import score_bank_weekly_audits as audits

MODELS = ("p/a", "p/b", "q/c", "r/d", "s/e")  # two from one provider, as among the racers


def kept(values, index=0, gold="R"):
    """A week with every racer's answer kept, finishing one second apart in this order."""
    answers = [{"model": m, "valid": v is not None, "value": v, "purpose": "whole_task",
                "started": 100.0, "finished": 101.0 + i} for i, (m, v) in enumerate(zip(MODELS, values))]
    return {"index": index, "gold": gold, "race_answers": list(reversed(answers))}


# V6 week 21: one provider's two models agree on a wrong figure, then the rest are right.
PAIR_WRONG = ["W", "W", "R", "R", "R"]
# One provider's pair is right, then another provider dissents.
PAIR_RIGHT_THEN_DISSENT = ["R", "R", "W", "R", "R"]
# Three providers agree on one wrong figure after a dissent.
THREE_WRONG = ["W1", "W2", "W1", "W1", "R"]


def report(*weeks):
    return audits.score([("run", list(weeks))])


class WeekAnswerTests(unittest.TestCase):
    def test_answers_are_each_racers_first_in_the_order_they_finished(self):
        week = kept(PAIR_WRONG)
        week["race_answers"].append({"model": "q/c", "valid": True, "value": "X", "purpose": "whole_task",
                                     "started": 140.0, "finished": 141.0})  # a probe race, later
        answers, full = audits.week_answers(week)
        self.assertEqual([a["model"] for a in answers], list(MODELS))
        self.assertEqual([a["t"] for a in answers], [1.0, 2.0, 3.0, 4.0, 5.0])
        self.assertTrue(full)

    def test_gate_answers_are_partial(self):
        answers, full = audits.week_answers({"gate_answers": [{"model": "p/a", "valid": True, "value": "R", "ms": 1500.0}]})
        self.assertEqual(answers[0]["t"], 1.5)
        self.assertFalse(full)


class ReplayTests(unittest.TestCase):
    def outcomes(self, values, program):
        answers, full = audits.week_answers(kept(values))
        served = "R" if program == "right" else audits.PLANTED
        return {rule: (audits.outcome(program, kind, value, "R"), t)
                for rule, (kind, value, t) in
                ((rule, audits.audit(answers, served, settings, full)) for rule, settings in audits.RULES.items())}

    def test_the_v6_week_21_shape_drops_a_right_program_only_without_the_provider_rule(self):
        self.assertEqual(self.outcomes(PAIR_WRONG, "right"),
                         {"before": ("dropped", 2.0), "across": ("kept, matched", 3.0),
                          "split": ("dropped", 2.0), "across_split": ("kept, matched", 3.0)})

    def test_it_catches_a_wrong_program_with_the_right_value_only_with_both(self):
        self.assertEqual(self.outcomes(PAIR_WRONG, "wrong"),
                         {"before": ("caught, wrong value", 2.0), "across": ("missed", 5.0),
                          "split": ("caught, wrong value", 2.0), "across_split": ("caught, right value", 5.0)})

    def test_a_dissent_after_a_right_pair_needs_the_split_rule(self):
        self.assertEqual(self.outcomes(PAIR_RIGHT_THEN_DISSENT, "wrong"),
                         {"before": ("caught, right value", 2.0), "across": ("missed", 5.0),
                          "split": ("caught, right value", 2.0), "across_split": ("caught, right value", 4.0)})

    def test_three_agreeing_on_a_wrong_figure_are_trusted_by_the_split_rule(self):
        right = self.outcomes(THREE_WRONG, "right")
        self.assertEqual((right["before"], right["across_split"]), (("kept, matched", 5.0), ("dropped", 4.0)))

    def test_a_partial_week_needing_every_answer_cannot_be_told(self):
        week = {"index": 0, "gold": "R", "gate_answers": [
            {"model": "p/a", "valid": True, "value": "W", "ms": 1000.0},
            {"model": "q/c", "valid": True, "value": "X", "ms": 2000.0}]}
        answers, full = audits.week_answers(week)
        self.assertEqual(audits.audit(answers, "R", audits.RULES["before"], full), ("cannot tell", None, None))


class DecisionTests(unittest.TestCase):
    def test_both_ship_when_only_the_pair_shipped_together_passes(self):
        out = report(kept(PAIR_WRONG, 0), kept(PAIR_RIGHT_THEN_DISSENT, 1))
        self.assertEqual(out["full"]["right_program_before"]["outcomes"], {"dropped": 1, "kept, matched": 1})
        self.assertEqual(out["decision"], {"audit_agree_across_providers": True, "audit_split_needs_three": True})

    def test_the_provider_rule_alone_ships_when_the_split_rule_adds_nothing(self):
        out = report(kept(["R", "W", "R", "R", "R"]), kept(THREE_WRONG, 1))
        self.assertEqual(out["decision"], {"audit_agree_across_providers": True, "audit_split_needs_three": False})

    def test_neither_ships_when_both_fail(self):
        out = report(kept(PAIR_RIGHT_THEN_DISSENT, 0), kept(THREE_WRONG, 1))
        self.assertEqual(out["decision"], {"audit_agree_across_providers": False, "audit_split_needs_three": False})

    def test_changed_weeks_are_listed_against_before(self):
        out = report(kept(PAIR_WRONG))
        rows = [(c["rule"], c["program"], c["before"], c["now"], c["extra_seconds"]) for c in out["full"]["changed"]]
        self.assertIn(("across", "right", "dropped", "kept, matched", 1.0), rows)
        self.assertIn(("across_split", "wrong", "caught, wrong value", "caught, right value", 3.0), rows)
        self.assertNotIn("split", [r[0] for r in rows if r[1] == "right"])


if __name__ == "__main__":
    unittest.main()
