"""``audit_agree_across_providers`` (2026-12-24, after bank weekly V9): an audit drops a
program only when answers from at least two providers agree on another value, as a race
settles a value only across providers. In 120 bank races two models of one provider agreed
on a wrong figure once (V6 week 21); an audit at quorum would have dropped a right program
on that pair. Most tests call the decision itself (``_quorum_verdict``) with answers in a
known order; the rest go through an audit, a held answer and the audit without a quorum."""

from concurrent.futures import Future
import unittest

from tests import test_rule_probes as probes  # a module, so its tests are not collected twice
import write_once


def said(model, value=None, valid=True):
    return {"valid": valid and value is not None, "value": value, "model": model}


def done(model, value=None, valid=True):
    future = Future()
    future.set_result(said(model, value, valid))
    return future


def verdict(answers, served=10, **settings):
    router = object.__new__(write_once.WriteOnceRouter)  # the decision reads only settings
    router.settings = {"agreement_quorum": 2, **settings}
    return router._quorum_verdict(iter(answers), served, lambda: list(answers))


ON = {"audit_agree_across_providers": True}


class VerdictTests(unittest.TestCase):
    def test_without_the_setting_one_providers_pair_is_a_mismatch(self):
        self.assertEqual(verdict([said("p/a", 12), said("p/b", 12)]), ("mismatch", True, 12, 2))

    def test_with_it_one_providers_pair_waits_for_another_provider(self):
        self.assertEqual(verdict([said("p/a", 12), said("p/b", 12), said("q/c", 12)], **ON),
                         ("mismatch", True, 12, 3))

    def test_the_v6_week_21_shape_ends_in_a_match(self):
        # one provider's two models agree on a wrong figure; the next provider gives the program's
        self.assertEqual(verdict([said("p/a", 12), said("p/b", 12), said("q/c", 10)], **ON),
                         ("match", False, None, 3))

    def test_a_pair_across_providers_is_decided_as_soon_as_before(self):
        self.assertEqual(verdict([said("p/a", 12), said("q/b", 12), said("r/c", 10)], **ON),
                         ("mismatch", True, 12, 2))

    def test_a_match_is_unchanged(self):
        self.assertEqual(verdict([said("p/a", 10), said("p/b", 12)], **ON), ("match", False, None, 1))

    def test_a_later_dissent_leaves_it_to_the_all_racer_rule(self):
        self.assertEqual(verdict([said("p/a", 12), said("p/b", 12), said("q/c", 13), said("r/d", 14)], **ON),
                         ("all_racers_no_mismatch", False, None, 4))

    def test_the_all_racer_rule_also_needs_two_providers(self):
        answers = [said("p/a", 12), said("p/b", 12), said("q/c", valid=False), said("r/d", valid=False)]
        self.assertEqual(verdict(answers, **ON), ("all_racers_no_mismatch", False, None, 2))
        self.assertEqual(verdict(answers), ("mismatch", True, 12, 2))

    def test_a_majority_needs_two_providers_too(self):
        one = [said("p/a", 12), said("p/b", 12), said("q/c", 13)]
        self.assertEqual(verdict(one, job_agreement_min=2, **ON), ("all_racers_no_mismatch", False, None, 3))
        two = [said("p/a", 12), said("q/c", 13), said("r/d", 12)]
        self.assertEqual(verdict(two, job_agreement_min=2, **ON), ("all_racers_mismatch", True, 12, 3))

    def test_invalid_answers_are_passed_over(self):
        self.assertEqual(verdict([said("p/a", 12), said("q/x", valid=False), said("p/b", 12), said("r/c", 12)], **ON),
                         ("mismatch", True, 12, 3))


SPLIT = {"audit_split_needs_three": True}


class SplitTests(unittest.TestCase):
    """``audit_split_needs_three``: once the answers against the served value differ among
    themselves, three agreeing find a mismatch, as in a split race."""

    # one provider's pair, a dissent from another, then two more providers with the pair
    PAIR_THEN_DISSENT = [said("p/a", 12), said("p/b", 12), said("q/c", 13), said("r/d", 12), said("s/e", 12)]

    def test_with_the_provider_rule_alone_a_dissent_lets_a_wrong_program_stay(self):
        self.assertEqual(verdict(self.PAIR_THEN_DISSENT, **ON), ("all_racers_no_mismatch", False, None, 5))

    def test_with_the_split_rule_three_agreeing_across_providers_find_it(self):
        self.assertEqual(verdict(self.PAIR_THEN_DISSENT, **ON, **SPLIT), ("mismatch", True, 12, 4))

    def test_three_from_one_provider_are_not_enough_with_the_provider_rule(self):
        answers = [said("p/a", 12), said("q/c", 13), said("p/b", 12), said("p/c", 12)]
        self.assertEqual(verdict(answers, **ON, **SPLIT), ("all_racers_no_mismatch", False, None, 4))
        self.assertEqual(verdict(answers, **SPLIT), ("mismatch", True, 12, 4))

    def test_a_match_still_ends_it_first(self):
        answers = [said("p/a", 12), said("q/c", 13), said("r/d", 12), said("s/e", 10), said("t/f", 12)]
        self.assertEqual(verdict(answers, **ON, **SPLIT), ("match", False, None, 4))

    def test_without_a_dissent_the_split_rule_changes_nothing(self):
        answers = [said("p/a", 12), said("q/b", 12)]
        self.assertEqual(verdict(answers, **ON, **SPLIT), verdict(answers, **ON))

    def test_both_are_shipped_on_as_the_replay_decided(self):
        # AUDIT_ACROSS_PROVIDERS_PLAN.md: on 66 fully kept weeks, a planted wrong program was
        # caught on 65 with both, against 35 before; no right program was dropped
        import json
        from pathlib import Path
        shipped = json.loads((Path(__file__).resolve().parents[1] / "config_fast_path.json").read_text())["fast_path"]
        self.assertIs(shipped["audit_agree_across_providers"], True)
        self.assertIs(shipped["audit_split_needs_three"], True)


TWO = {**ON, **SPLIT, "audit_match_needs_two": True}


class MatchTwoTests(unittest.TestCase):
    """``audit_match_needs_two``: one racer giving the served value does not pass it."""

    def test_a_match_needs_two_providers(self):
        self.assertEqual(verdict([said("p/a", 10), said("q/b", 10)], **TWO), ("match", False, None, 2))
        self.assertEqual(verdict([said("p/a", 10), said("p/b", 10), said("q/c", 10)], **TWO), ("match", False, None, 3))

    def test_a_program_sharing_one_racers_slip_is_caught(self):
        answers = [said("p/a", 10), said("p/b", 12), said("q/c", 12), said("r/d", 12), said("s/e", 12)]
        self.assertEqual(verdict(answers, **ON, **SPLIT), ("match", False, None, 1))
        self.assertEqual(verdict(answers, **TWO), ("mismatch", True, 12, 4))

    def test_one_backing_answer_means_two_against_are_not_enough(self):
        answers = [said("p/a", 10), said("q/b", 12), said("r/c", 12), said("s/d", 10)]
        self.assertEqual(verdict(answers, **TWO), ("match", False, None, 4))

    def test_a_lone_backing_answer_leaves_it_undecided(self):
        self.assertEqual(verdict([said("p/a", 10), said("q/b", 12), said("r/c", 13)], **TWO),
                         ("all_racers_no_mismatch", False, None, 3))
        self.assertEqual(verdict([said("p/a", 10), said("p/b", 10)], **TWO),
                         ("all_racers_no_mismatch", False, None, 2))


class AuditTests(unittest.TestCase):
    build = probes.AuditQuorumTests.build
    audit = probes.AuditQuorumTests.audit
    held = probes.ProbationHoldTests.held

    def test_an_audit_waits_past_one_providers_pair_and_keeps_a_backed_program(self):
        router = self.build(audit_decide_at_quorum=True, audit_agree_across_providers=True)
        late = Future()
        self.assertFalse(self.audit(router, [done("p/a", 12), done("p/b", 12), late], wait=0.3))
        late.set_result(said("q/c", 10))
        self.assertTrue(self.done.wait(5))
        record = router._records["t"]
        self.assertEqual(record["program"]["sha256"], "p")
        self.assertEqual(record["demotions"], [])
        self.assertEqual((record["audit_log"][0]["decision"], record["audit_log"][0]["answers"]), ("match", 3))

    def test_another_providers_agreement_drops_it(self):
        router = self.build(audit_decide_at_quorum=True, audit_agree_across_providers=True)
        late = Future()
        self.assertFalse(self.audit(router, [done("p/a", 12), done("p/b", 12), late], wait=0.3))
        late.set_result(said("q/c", 12))
        self.assertTrue(self.done.wait(5))
        record = router._records["t"]
        self.assertIsNone(record["program"])
        self.assertEqual(record["demotions"][0]["reason"], "AUDIT_MISMATCH")
        self.assertEqual((record["audit_log"][0]["decision"], record["audit_log"][0]["answers"]), ("mismatch", 3))

    def test_a_held_answer_is_served_when_only_one_provider_disagrees(self):
        router = self.build(audit_decide_at_quorum=True, probation_hold=True, audit_agree_across_providers=True)
        result = self.held(router, [done("p/a", 12), done("p/b", 12), done("q/c", 10)])
        self.assertEqual((result["value"], result["route"]), (10, write_once.PROGRAM_ROUTE))
        self.assertEqual(router._records["t"]["program"]["sha256"], "p")

    def test_a_held_answer_two_providers_find_wrong_is_replaced(self):
        router = self.build(audit_decide_at_quorum=True, probation_hold=True, audit_agree_across_providers=True)
        result = self.held(router, [done("p/a", 12), done("q/c", 12), Future()])
        self.assertEqual((result["value"], result["route"]), (12, write_once.HELD_ROUTE))
        self.assertIsNone(router._records["t"]["program"])

    def test_a_held_answer_whose_audit_cannot_decide_is_flagged(self):
        undecided = [done("p/a", 10), done("q/b", 12), done("r/c", 13)]
        nothing = [done("p/a", valid=False), done("q/b", valid=False)]
        for futures in (undecided, nothing):
            for flag in (True, False):
                router = self.build(audit_decide_at_quorum=True, probation_hold=True,
                                    flag_undecided_audits=flag, **TWO)
                result = self.held(router, futures)
                self.assertEqual((result["value"], result["route"], result["uncertain"]),
                                 (10, write_once.PROGRAM_ROUTE, flag))
                self.assertEqual(router._records["t"]["program"]["sha256"], "p")
                self.assertFalse(router._records["t"]["program"].get("confirmed"))

    def test_a_decided_held_answer_is_not_flagged(self):
        for futures, value in (([done("p/a", 10), done("q/b", 10)], 10), ([done("p/a", 12), done("q/b", 12)], 12)):
            router = self.build(audit_decide_at_quorum=True, probation_hold=True, flag_undecided_audits=True, **TWO)
            result = self.held(router, futures)
            self.assertEqual((result["value"], result["uncertain"]), (value, False))

    def test_without_a_quorum_an_undecided_held_answer_is_flagged_too(self):
        router = self.build(probation_hold=True, flag_undecided_audits=True)
        self.assertTrue(self.held(router, [done("p/a", 10), done("q/b", 12)])["uncertain"])
        router = self.build(probation_hold=True, flag_undecided_audits=True)
        self.assertFalse(self.held(router, [done("p/a", 10), done("q/b", 10)])["uncertain"])

    def test_without_a_quorum_the_all_racer_rule_needs_two_providers(self):
        router = self.build(audit_agree_across_providers=True)
        self.assertTrue(self.audit(router, [done("p/a", 12), done("p/b", 12)]))
        self.assertEqual(router._records["t"]["program"]["sha256"], "p")
        router = self.build(audit_agree_across_providers=True)
        self.assertTrue(self.audit(router, [done("p/a", 12), done("q/b", 12)]))
        self.assertIsNone(router._records["t"]["program"])


if __name__ == "__main__":
    unittest.main()
