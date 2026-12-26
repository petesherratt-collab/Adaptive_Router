"""The shipped fast-path defaults are the configuration measured as arm P in rule
probes V33 (the control run): every check, hold, retry and recovery setting on, and
nothing planted. ``plan_shadow`` is the planner's own setting and was turned off in
V33 only because no planning arm ran. ``exit_grace_seconds`` came after V33 and is read
only by ``main.py`` at exit (task-path smoke test V4), so no research run uses it.
``write_claim_seconds`` (task-path smoke test V6) is read only when task records are kept
on disk, as on the product path; the research runner keeps none.
``race_third_on_disagree`` (2026-12-13, after task-path smoke test V16) came after V33:
a third racer settles a race whose first two answers differ. ``probation_confirmed`` and
``rule_min_compared_share`` (2026-12-15, after bank weekly V1) came after V33 too: only
audits that agreed end probation, and a rule check comparing under half its made-up cases
does not count as passed. ``job_probe_same_precision`` (2026-12-20, after bank weekly V3)
came after V33 as well: a program's edge-case probes keep to the example's precision. So did
``race_agree_across_providers`` (2026-12-20, after bank weekly V4): two race answers settle a
value only if their models come from different providers. ``answer_max_tokens`` was raised
from V33's 4096 to 16000 on 2026-12-21: a racer that reasons spent all 4096 on hidden
reasoning and came back empty on 20 of 30 bank weeks (``EMPTY_RACER_CHECK_PLAN.md``); a racer
stops when it has answered, so the cap only changes calls that would have come back empty.
``race_split_needs_three`` (2026-12-24, after bank weekly V7) came after V33 too: once a race's
first two answers differ, three answers from two providers must agree before one is served
unflagged. ``audit_agree_across_providers`` (2026-12-24, after bank weekly V9) came after V33
too: an audit drops a program only on answers from two providers agreeing on another value.
So did ``audit_split_needs_three`` (same day): once the answers against the program differ
among themselves, three agreeing find a mismatch (``AUDIT_ACROSS_PROVIDERS_PLAN.md``).
``audit_match_needs_two`` (2026-12-26, after bank weekly V10) came after V33 too: one racer giving
the program's answer no longer passes it (``AUDIT_MATCH_TWO_PLAN.md``). ``flag_undecided_audits``
(same day): a held answer whose audit could not decide is served flagged uncertain.
``race_needs_three`` (same day, after bank weekly V11): every race needs three agreeing answers."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def defaults():
    return json.loads((ROOT / "config_fast_path.json").read_text(encoding="utf-8"))["fast_path"]


class ShippedDefaultsTests(unittest.TestCase):
    def test_defaults_are_v33_arm_p(self):
        with (ROOT / "fast_path_rule_probes_v33.jsonl").open(encoding="utf-8") as handle:
            measured = json.loads(handle.readline())["settings"]
        shipped = defaults()
        self.assertEqual(set(shipped) - set(measured),
                         {"exit_grace_seconds", "write_claim_seconds", "race_third_on_disagree",
                          "probation_confirmed", "rule_min_compared_share", "job_probe_same_precision",
                          "race_agree_across_providers", "race_split_needs_three",
                          "audit_agree_across_providers", "audit_split_needs_three",
                          "audit_match_needs_two", "flag_undecided_audits", "race_needs_three"})
        self.assertEqual(set(measured) - set(shipped), set())
        differ = {key for key in measured if shipped[key] != measured[key]}
        self.assertEqual(differ, {"plan_shadow", "answer_max_tokens"})
        self.assertEqual((measured["answer_max_tokens"], shipped["answer_max_tokens"]), (4096, 16000))

    def test_the_product_path_leaves_unneeded_calls_after_a_short_grace(self):
        self.assertEqual(defaults()["exit_grace_seconds"], 5)

    def test_a_claim_on_writing_a_program_lasts_two_minutes(self):
        # about 5 times a write's 24 s in task-path smoke test V5
        self.assertEqual(defaults()["write_claim_seconds"], 120)

    def test_safety_net_is_on_and_nothing_is_planted(self):
        shipped = defaults()
        for key in ("probation_hold", "hold_until_checked", "hold_unchecked", "rule_probes_after",
                    "adopt_second_on_drop", "audit_reading_check", "rewrite_at_drop"):
            self.assertIs(shipped[key], True, key)
        self.assertEqual(shipped["rule_probes"], 200)
        self.assertEqual(shipped["rule_check_retries"], 1)
        self.assertIs(shipped["probation_confirmed"], True)
        self.assertEqual(shipped["rule_min_compared_share"], 0.5)
        self.assertIs(shipped["job_probe_same_precision"], True)
        self.assertIs(shipped["race_agree_across_providers"], True)
        self.assertIs(shipped["race_split_needs_three"], True)
        self.assertIs(shipped["audit_agree_across_providers"], True)
        self.assertIs(shipped["audit_split_needs_three"], True)
        self.assertIs(shipped["audit_match_needs_two"], True)
        self.assertIs(shipped["flag_undecided_audits"], True)
        self.assertIs(shipped["race_needs_three"], True)
        self.assertEqual(shipped["plant_faults"], {})

    def test_main_task_path_reads_these_defaults(self):
        import main
        loaded = main.load_fast_path_config({"remote": {}})["fast_path"]
        self.assertEqual(loaded, defaults())


if __name__ == "__main__":
    unittest.main()
