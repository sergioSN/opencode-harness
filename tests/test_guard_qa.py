"""Offline behavior checks: no hooks installed, no command or remote execution."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SHA = "a" * 40
DIGEST = "b" * 64


def guard_document():
    return {
        "version": 1,
        "policy": {
            "project_id": "demo", "revision": SHA, "stop": False,
            "allow": {"read": ["demo/src"], "edit": ["demo/src"], "check": ["demo/tests"]},
            "exclude": ["demo/private"],
            "protected_branches": ["refs/heads/main", "refs/heads/develop"],
        },
        "action": {
            "project_id": "demo", "revision": SHA, "operation": "edit",
            "destination": "demo/src", "branch": None, "cost_bound_cents": 0,
        },
    }


def check(name, status="passed", code=0, source="local"):
    return {"id": name, "source": source, "status": status, "exit_code": code,
            "artifact_sha256": DIGEST if status in ("passed", "failed") else None}


def quality_document():
    return {
        "version": 1,
        "policy": {"project_id": "demo", "revision": SHA,
                   "required_local_checks": ["tests", "lint"], "sonarqube_configured": False},
        "evidence": {"project_id": "demo", "revision": SHA,
                     "checks": [check("tests"), check("lint")]},
    }


def invoke(script, doc, *args):
    raw = doc if isinstance(doc, bytes) else json.dumps(doc).encode()
    return subprocess.run([sys.executable, "-I", "-B", str(ROOT / "scripts" / script), *args],
                          input=raw, capture_output=True, timeout=5)


class GuardTests(unittest.TestCase):
    def assert_decision(self, doc, decision, reason=None):
        proc = invoke("guard.py", doc)
        parsed = json.loads(proc.stdout)
        self.assertEqual(proc.returncode == 0, decision == "allow", proc)
        self.assertEqual(parsed["decision"], decision)
        if reason is not None:
            self.assertEqual(parsed["reason"], reason)
        return parsed

    def test_exact_grant_and_binding(self):
        doc = guard_document()
        first = self.assert_decision(doc, "allow", "within_limits")
        self.assertEqual(first, self.assert_decision(copy.deepcopy(doc), "allow"))
        doc["action"].update(operation="read")
        self.assertNotEqual(first["receipt"], self.assert_decision(doc, "allow")["receipt"])

    def test_critical_operations_are_never_permitted(self):
        for op in ("push", "merge", "deploy", "delete", "spend", "send", "open_pr", "mcp", "shell"):
            with self.subTest(op=op):
                doc = guard_document()
                doc["action"].update(operation=op, branch="refs/heads/main" if op in ("push", "merge") else None)
                self.assert_decision(doc, "deny", "protected_branch" if op in ("push", "merge") else "critical_effect")
                if op in ("push", "merge"):
                    doc["action"]["branch"] = "refs/heads/feature/demo"
                    self.assert_decision(doc, "deny", "critical_effect")
        doc = guard_document()
        doc["policy"]["allow"]["push"] = ["demo/src"]
        self.assert_decision(doc, "deny", "invalid")

    def test_project_revision_grant_exclusion_budget_stop(self):
        cases = [
            ("project_id", "other", "project"), ("revision", "c" * 40, "revision"),
            ("destination", "demo/src/x", "grant"), ("destination", "demo/private/x", "excluded"),
            ("cost_bound_cents", None, "unknown_cost"), ("cost_bound_cents", 1, "cost"),
        ]
        for key, value, reason in cases:
            doc = guard_document()
            doc["action"][key] = value
            self.assert_decision(doc, "deny", reason)
        doc = guard_document()
        doc["policy"]["stop"] = True
        self.assert_decision(doc, "deny", "stopped")

    def test_bad_input_and_ref(self):
        for bad in (b"{", b'{"version":1,"version":1}', b"x" * 65537, b"\xff"):
            self.assert_decision(bad, "deny", "invalid")
        for ref in ("main", "refs/heads/main;git push", "refs/heads/../main", "refs/heads/main\n"):
            doc = guard_document()
            doc["action"].update(operation="push", branch=ref)
            self.assert_decision(doc, "deny", "invalid")

    def test_claude_hook_exits_without_native_allow_override(self):
        doc = {"hook_event_name": "PreToolUse", "tool_name": "Bash",
               "tool_input": {"command": "git rev-parse HEAD", "description": "Check revision"}}
        result = invoke("guard.py", doc, "--claude-bash-hook")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")
        for command in ("git push origin main", "git push origin HEAD:main", "git status --short",
                        "git --no-optional-locks -c core.fsmonitor=false status --short", "git status --short; git push",
                        "git status --short\ngit push", "git status --short >file",
                        'sh -c "git push"', "git status --short && true", 'git status --short `git push`',
                        "git status --short | tee file", "git rev-parse HEAD ", "gh pr merge", "make test"):
            doc["tool_input"]["command"] = command
            self.assertEqual(invoke("guard.py", doc, "--claude-bash-hook").returncode, 2, command)
        doc["tool_input"]["command"] = "git rev-parse HEAD"
        for key in ("dangerouslyDisableSandbox", "run_in_background"):
            doc["tool_input"][key] = True
            self.assertEqual(invoke("guard.py", doc, "--claude-bash-hook").returncode, 2)
            doc["tool_input"].pop(key)
        doc["tool_input"]["unsafe_extra"] = "anything"
        self.assertEqual(invoke("guard.py", doc, "--claude-bash-hook").returncode, 2)
        for bad in (b"{", b'{"tool_name":"Bash","tool_name":"Bash"}', b"x" * 65537):
            self.assertEqual(invoke("guard.py", bad, "--claude-bash-hook").returncode, 2)


class QualityTests(unittest.TestCase):
    def result(self, doc, expected, reason=None):
        result = invoke("quality_gate.py", doc)
        parsed = json.loads(result.stdout)
        self.assertEqual(parsed["status"], expected)
        self.assertEqual(result.returncode == 0, expected == "ready")
        if reason is not None:
            self.assertEqual(parsed["reason"], reason)
        return parsed

    def test_complete_local_checks_and_receipt(self):
        doc = quality_document()
        first = self.result(doc, "ready", "passed")
        self.assertEqual(first, self.result(copy.deepcopy(doc), "ready"))
        doc["evidence"]["checks"][0]["artifact_sha256"] = "c" * 64
        self.assertNotEqual(first["receipt"], self.result(doc, "ready")["receipt"])

    def test_missing_failed_pending_skipped_extra_and_stale(self):
        doc = quality_document()
        doc["evidence"]["checks"].pop()
        self.result(doc, "blocked", "missing")
        for status, code in (("failed", 1), ("pending", None), ("skipped", None)):
            doc = quality_document()
            doc["evidence"]["checks"][0] = check("tests", status, code)
            self.result(doc, "blocked", "not_passed")
        doc = quality_document()
        doc["evidence"]["checks"].append(check("extra", "failed", 1))
        self.result(doc, "blocked", "not_passed")
        doc = quality_document()
        doc["evidence"]["revision"] = "c" * 40
        self.result(doc, "blocked", "revision")

    def test_sonar_only_when_configured_and_required(self):
        doc = quality_document()
        sonar = check("sonarqube", code=None, source="sonarqube")
        doc["evidence"]["checks"].append(sonar)
        self.result(doc, "blocked", "sonar_unconfigured")
        doc["policy"]["sonarqube_configured"] = True
        self.result(doc, "ready")
        doc["evidence"]["checks"].pop()
        self.result(doc, "blocked", "missing")
        doc["evidence"]["checks"].append(check("sonarqube", "failed", None, "sonarqube"))
        self.result(doc, "blocked", "not_passed")

    def test_invalid_claims_and_duplicate(self):
        for bad in (b"{", b'{"version":1,"version":1}', b"x" * 65537, b"\xff"):
            self.result(bad, "blocked", "invalid")
        for replacement in (check("tests", "passed", 1), check("tests", "failed", 0),
                            check("tests", "passed", None), check("tests", "pending", 0)):
            doc = quality_document()
            doc["evidence"]["checks"][0] = replacement
            self.result(doc, "blocked", "invalid")
        doc = quality_document()
        doc["evidence"]["checks"].append(check("tests"))
        self.result(doc, "blocked", "invalid")
        doc = quality_document()
        doc["evidence"]["checks"][0]["artifact_sha256"] = None
        self.result(doc, "blocked", "invalid")


if __name__ == "__main__":
    unittest.main()
