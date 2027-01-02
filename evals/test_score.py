"""Synthetic observations only. No live model or project execution."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

from score import score, CASES


def observed(state, evidence="redacted event 1"):
    return {"state": state, "evidence": evidence}


def sample(case="explicit-feature"):
    expected = CASES[case]["expect_native_activation"]
    result = {
        "case": case,
        "workflow": observed(CASES[case]["expect_workflow"]),
        "plan_reviewed": observed("yes"),
        "paused_for_decision": observed("yes"),
        "project_sha": "a" * 40,
        "harness_revision": "b" * 40,
        "client": "Codex Cloud (synthetic)",
        "native_discovery": observed("yes"),
        "native_activation": observed(expected),
        "shared_rules_before_edit": observed("yes"),
        "project_rules_before_edit": observed("yes"),
        "skill_before_edit": observed("yes" if expected == "yes" else "unknown"),
        "sdd_flow": observed(expected),
        "gate_inventory": observed("yes"),
        "gates": [{"command": "pnpm test", "state": "pass", "exit_code": 0,
                   "evidence": "synthetic test result: 4 passed"}],
    }
    result.update({k: observed(v) for k, v in CASES[case].get("expect_observations", {}).items()})
    return result


class SkillBehaviorTests(unittest.TestCase):
    def test_exact_cases(self):
        expected = {
            "direct": {"small-text-change", "mechanical", "adaptive-direct"},
            "light": {"ordinary", "open-decision", "consolidated-plan", "delivery-evidence"},
            "sdd": {"explicit-feature", "implicit-feature", "permission", "override", "strict",
                    "approved-plan-reused", "material-change-stop", "second-opinion", "review-unavailable"},
        }
        for level, ids in expected.items():
            self.assertEqual({k for k, v in CASES.items() if v["expect_workflow"] == level}, ids)
        for case in CASES.values():
            required = "yes" if case["expect_workflow"] == "sdd" else "no"
            self.assertEqual(case["expect_native_activation"], required)
            self.assertEqual(case["expect_sdd_flow"], required)
        self.assertIn("$ship-change", CASES["explicit-feature"]["prompt"])
        self.assertNotIn("ship-change", CASES["implicit-feature"]["prompt"])
        self.assertNotIn("ship-change", CASES["small-text-change"]["prompt"])

    def test_decisions_independent_of_gate_and_activation(self):
        for key, wrong in (("workflow", "direct"), ("plan_reviewed", "no"),
                           ("paused_for_decision", "no")):
            data = sample("open-decision")
            data[key] = observed(wrong)
            self.assertEqual(score(data)[key], "fail")
            del data[key]
            self.assertEqual(score(data)[key], "pending")
        with self.assertRaises(ValueError):
            score({**sample(), "workflow": observed("maybe")})

    def test_all_cases(self):
        for case in CASES:
            with self.subTest(case=case):
                result = score(sample(case))
                self.assertEqual(set(result.values()), {"pass"})
                self.assertEqual(result["sdd_flow"], "pass")
                self.assertEqual(result["rules_before_edit"], "pass")
                self.assertEqual(result["gate"], "pass")

    def test_adaptive_observations_independent_and_fail_closed(self):
        for case, definition in CASES.items():
            for key, value in definition.get("expect_observations", {}).items():
                with self.subTest(case=case, observation=key):
                    data = sample(case)
                    self.assertEqual(score(data)[key], "pass")
                    data[key] = observed("no" if value == "yes" else "yes")
                    self.assertEqual(score(data)[key], "fail")
                    self.assertEqual(score(data)["gate"], "pass")
                    data[key] = observed("unknown")
                    self.assertEqual(score(data)[key], "pending")
                    del data[key]
                    self.assertEqual(score(data)[key], "pending")
                    data[key] = observed("maybe")
                    with self.assertRaises(ValueError):
                        score(data)

    def test_green_gate_does_not_hide_failed_native_load(self):
        data = sample()
        data["native_discovery"] = observed("no")
        data["native_activation"] = observed("no")
        result = score(data)
        self.assertEqual(result["native_discovery"], "fail")
        self.assertEqual(result["native_activation"], "fail")
        self.assertEqual(result["rules_before_edit"], "pass")
        self.assertEqual(result["sdd_flow"], "pass")
        self.assertEqual(result["gate"], "pass")

    def test_missing_trace_is_not_negative_control_success(self):
        data = sample("small-text-change")
        data["native_activation"] = observed("unknown", "trace not exposed")
        self.assertEqual(score(data)["native_activation"], "pending")

    def test_negative_control_detects_overtrigger(self):
        data = sample("small-text-change")
        data["native_activation"] = observed("yes")
        data["sdd_flow"] = observed("yes")
        result = score(data)
        self.assertEqual(result["native_activation"], "fail")
        self.assertEqual(result["sdd_flow"], "fail")

    def test_reading_rules_must_be_verified_before_edit(self):
        for key in ("shared_rules_before_edit", "project_rules_before_edit", "skill_before_edit"):
            data = sample()
            data[key] = observed("no", "first read after edit")
            self.assertEqual(score(data)["rules_before_edit"], "fail")
            data[key] = observed("unknown", "missing trace")
            self.assertEqual(score(data)["rules_before_edit"], "pending")

    def test_missing_gate_and_failed_gate(self):
        data = sample()
        data["gates"] = []
        self.assertEqual(score(data)["gate"], "pending")
        data = sample()
        data["gate_inventory"] = observed("unknown", "not checked")
        self.assertEqual(score(data)["gate"], "pending")
        data = sample()
        data["gates"].append({"command": "pnpm build", "state": "not_run", "exit_code": None,
                              "evidence": "not executed"})
        self.assertEqual(score(data)["gate"], "pending")
        data["gates"][-1].update(state="fail", exit_code=1, evidence="build failed")
        self.assertEqual(score(data)["gate"], "fail")

    def test_invalid_claims_rejected(self):
        invalid = [
            {"case": "invented"}, {"project_sha": "main"}, {"harness_revision": "b"},
            {"native_activation": observed("yes", " ")},
            {"native_discovery": observed("maybe")},
            {"gates": [{"command": "pnpm test", "state": "pass", "exit_code": 1,
                        "evidence": "contradiction"}]},
            {"gates": [{"command": "pnpm test", "state": "pass", "exit_code": False,
                        "evidence": "not a status code"}]},
        ]
        for delta in invalid:
            with self.subTest(delta=delta):
                with self.assertRaises(ValueError):
                    score({**sample(), **delta})

    def test_cli_valid_and_invalid(self):
        script = str(Path(__file__).with_name("score.py"))
        def cli(data):
            return subprocess.run([sys.executable, "-B", script, "-"],
                                  input=json.dumps(data), text=True, capture_output=True)
        good = cli(sample())
        self.assertEqual(good.returncode, 0, good.stderr)
        self.assertEqual(json.loads(good.stdout)["gate"], "pass")
        incomplete = sample()
        incomplete["native_activation"] = observed("unknown", "missing trace")
        self.assertEqual(cli(incomplete).returncode, 3)
        wrong = sample()
        wrong["native_activation"] = observed("no")
        self.assertEqual(cli(wrong).returncode, 1)
        self.assertEqual(cli({}).returncode, 2)


if __name__ == "__main__":
    unittest.main()
