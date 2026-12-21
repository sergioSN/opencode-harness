#!/usr/bin/env python3
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CHECK_PERMS = ROOT / "scripts" / "check-perms.py"
DIFF = "git --no-pager -c diff.autoRefreshIndex=false diff --no-ext-diff --no-textconv"


def permissions(*rules):
    return [
        {"action": action, "resource": resource, "effect": effect}
        for action, resource, effect in rules
    ]


def catalog(reviewer_permissions=None, janitor_permissions=None):
    reviewer = reviewer_permissions if reviewer_permissions is not None else permissions(
        ("edit", "*", "deny"),
        ("subagent", "*", "deny"),
        ("shell", "*", "deny"),
        ("shell", DIFF, "allow"),
        ("shell", DIFF + " --cached", "allow"),
    )
    janitor = janitor_permissions if janitor_permissions is not None else permissions(
        ("edit", "*", "deny"),
        ("shell", "*", "deny"),
        ("shell", "git *", "allow"),
        ("shell", "opencode session *", "allow"),
    )
    return [
        {"id": "reviewer", "permissions": reviewer},
        {"id": "janitor", "permissions": janitor},
    ]


def check(payload):
    return subprocess.run(
        [sys.executable, str(CHECK_PERMS)],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        check=False,
    )


class RestrictedAgentPermissionsTests(unittest.TestCase):
    def test_shipped_reviewer_uses_only_the_two_read_queries(self):
        profile = (ROOT / "agents/reviewer.md").read_text().split("---", 2)[1]
        rules = profile.split("permissions:\n", 1)[1]
        triples = re.findall(r'  - action: (\w+)\n    resource: "?([^"\n]+)"?\n    effect: (\w+)\n', rules)
        self.assertEqual(len(rules.splitlines()), 3 * len(triples))
        self.assertEqual(permissions(*triples), catalog()[0]["permissions"])

    def test_reviewer_rejects_later_grants(self):
        for action, resource in [
            ("shell", "git *"), ("shell", "git diff *"), ("shell", "git add *"),
            ("edit", "src/*"), ("subagent", "developer"), ("*", "*"),
        ]:
            with self.subTest(action=action, resource=resource):
                data = catalog()
                data[0]["permissions"] += permissions((action, resource, "allow"))
                result = check(data)
                self.assertNotEqual(0, result.returncode)
                self.assertIn("BAD|reviewer", result.stdout)
                self.assertNotIn("OK|reviewer", result.stdout)

    def test_diff_queries_leave_stale_index_untouched(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            sample = root / "example"
            index = root / ".git/index"
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            sample.write_text("staged\n")
            subprocess.run(["git", "add", "--", sample.name], cwd=root, check=True)
            os.utime(sample, (1_000_000_000, 1_000_000_000))
            before = index.read_bytes()
            for args in ([], ["--cached"]):
                result = subprocess.run([*DIFF.split(), *args], cwd=root, check=True,
                                        text=True, capture_output=True)
                self.assertEqual(before, index.read_bytes())
                self.assertEqual(bool(args), "+staged" in result.stdout)

    def test_later_deny_overrides_diff_exception(self):
        data = catalog()
        data[0]["permissions"] += permissions(("shell", "*", "deny"))
        self.assertNotEqual(0, check(data).returncode)

    def test_valid_reviewer_and_janitor_permissions_pass(self):
        result = check(catalog())

        self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_missing_general_shell_deny_fails_check(self):
        unsafe_reviewer = permissions(
            ("edit", "*", "deny"),
            ("shell", "git *", "allow"),
        )
        unsafe_janitor = permissions(
            ("edit", "*", "deny"),
            ("shell", "git *", "allow"),
            ("shell", "opencode session *", "allow"),
        )

        result = check(catalog(reviewer_permissions=unsafe_reviewer))
        janitor_result = check(catalog(janitor_permissions=unsafe_janitor))

        self.assertNotEqual(0, result.returncode)
        self.assertIn("BAD|reviewer", result.stdout)
        self.assertIn("no hay deny general de shell", result.stdout)
        self.assertNotEqual(0, janitor_result.returncode)
        self.assertIn("BAD|janitor", janitor_result.stdout)
        self.assertIn("no hay deny general de shell", janitor_result.stdout)

    def test_exception_after_deny_remains_required(self):
        wrong_order = permissions(
            ("edit", "*", "deny"),
            ("subagent", "*", "deny"),
            ("shell", DIFF, "allow"),
            ("shell", DIFF + " --cached", "allow"),
            ("shell", "*", "deny"),
        )

        result = check(catalog(reviewer_permissions=wrong_order))

        self.assertNotEqual(0, result.returncode)
        self.assertIn("el deny de shell va DESPUÉS", result.stdout)


if __name__ == "__main__":
    unittest.main()
