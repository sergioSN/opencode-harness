"""Exercise the actual offline thread-watch CLI with synthetic state."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/thread_watch.py"
SHA = "1" * 40


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()


def document(retry=True):
    checkpoint = dict(project_id="demo", task_id="task-1", action_id="step-1",
                      revision=SHA, generation=3, status="interrupted",
                      outcome="not_applied" if retry else "not_started",
                      operation="edit", destination="demo/src", attempts=int(retry),
                      routine_spent_cents=2, project_spent_cents=3,
                      routine_retries=0, project_retries=0)
    scope = dict(project_id="demo", mode="workspace", allow={"edit": ["demo/src"]},
                 exclude=[], budget_cents=10, spent_cents=3, max_retries=2,
                 retries=0, stop=False)
    return dict(version=1, checkpoint=checkpoint,
                expected={k: checkpoint[k] for k in ("project_id", "task_id", "action_id", "revision", "generation")} |
                         {"receipt": digest(checkpoint)},
                authorization_current=True,
                policy=dict(version=1, routine=copy.deepcopy(scope), project=copy.deepcopy(scope),
                            action=dict(project_id="demo", operation="edit", destination="demo/src",
                                        cost_bound_cents=2, retry=retry)))


def renew(item):
    item["expected"]["receipt"] = digest(item["checkpoint"])


class ThreadWatchTest(unittest.TestCase):
    def call(self, doc=None, raw=None):
        data = json.dumps(doc).encode() if raw is None else raw
        result = subprocess.run([sys.executable, "-I", "-B", str(SCRIPT)], input=data,
                                capture_output=True, timeout=5)
        return result.returncode, json.loads(result.stdout)

    def deny(self, item, reason):
        code, result = self.call(item)
        self.assertIn(code, (1, 2))
        self.assertEqual(result, {"version": 1, "decision": "deny", "reason": reason})

    def test_retry_reservation_deterministic(self):
        item = document()
        code, result = self.call(item)
        self.assertEqual(code, 0)
        self.assertEqual(result["decision"], "propose_reservation")
        proposal = result["reservation"]
        self.assertEqual(proposal["expected_receipt"], item["expected"]["receipt"])
        self.assertEqual(proposal["checkpoint"]["generation"], 4)
        self.assertEqual(proposal["checkpoint"]["attempts"], 2)
        self.assertEqual(proposal["checkpoint"]["status"], "reserved")
        self.assertEqual(proposal["checkpoint"]["outcome"], "unknown")
        self.assertEqual(proposal["checkpoint"]["routine_spent_cents"], 5)
        self.assertEqual(proposal["checkpoint"]["project_retries"], 1)
        self.assertEqual(proposal["receipt"], digest(proposal["checkpoint"]))
        self.assertEqual(self.call(item), (code, result))
        # CAS host would persist this reservation: it is now unavailable for retry.
        item["checkpoint"] = proposal["checkpoint"]
        item["expected"]["generation"] = 4
        renew(item)
        self.deny(item, "not_interrupted")

    def test_first_attempt_does_not_spend_retry(self):
        item = document(False)
        code, result = self.call(item)
        self.assertEqual(code, 0)
        self.assertEqual(result["reservation"]["checkpoint"]["attempts"], 1)
        self.assertEqual(result["reservation"]["checkpoint"]["routine_retries"], 0)

    def test_stale_identity_and_receipt(self):
        for field in ("task_id", "action_id", "project_id", "revision", "generation", "receipt"):
            with self.subTest(field=field):
                item = document()
                item["expected"][field] = {"revision": "2" * 40, "receipt": "0" * 64,
                                           "generation": 2}.get(field, "different")
                self.deny(item, "stale_checkpoint")
        item = document()
        item["checkpoint"]["destination"] = "demo/other"
        self.deny(item, "stale_checkpoint")

    def test_uncertain_applied_and_noninterrupted(self):
        for state in ("reserved", "complete", "running", "paused"):
            item = document()
            item["checkpoint"]["status"] = state
            renew(item)
            self.deny(item, "not_interrupted")
        for outcome in ("unknown", "applied"):
            item = document()
            item["checkpoint"]["outcome"] = outcome
            renew(item)
            self.deny(item, "unreconciled_result")

    def test_revocation_and_policy(self):
        item = document()
        item["authorization_current"] = False
        self.deny(item, "authorization")
        for modify, reason in [
            (lambda x: x["policy"]["routine"].update(stop=True), "stopped"),
            (lambda x: x["policy"]["project"].update(mode="inspect"), "mode"),
            (lambda x: x["policy"]["project"].update(exclude=["demo"]), "excluded"),
            (lambda x: x["policy"]["project"].update(allow={}), "grant"),
            (lambda x: x["policy"]["routine"].update(budget_cents=4), "budget"),
            (lambda x: x["policy"]["routine"].update(max_retries=0), "retries"),
            (lambda x: x["policy"]["action"].update(cost_bound_cents=None), "unknown_cost"),
        ]:
            item = document()
            modify(item)
            self.deny(item, reason)

    def test_no_external_action_even_when_scope_permits(self):
        for operation in ("open_pr", "push", "merge", "deploy", "model"):
            item = document()
            item["checkpoint"]["operation"] = operation
            renew(item)
            item["policy"]["action"]["operation"] = operation
            for scope in ("project", "routine"):
                item["policy"][scope]["mode"] = "publish"
                if operation == "open_pr":
                    item["policy"][scope]["allow"] = {"open_pr": ["demo/src"]}
            self.deny(item, "unsupported")

    def test_action_and_accounting_binding(self):
        item = document()
        item["policy"]["action"]["destination"] = "demo/other"
        self.deny(item, "action_mismatch")
        item = document()
        item["policy"]["action"]["retry"] = False
        self.deny(item, "action_mismatch")
        item = document()
        item["policy"]["project"]["spent_cents"] = 1
        self.deny(item, "accounting_rollback")
        item = document()
        item["checkpoint"]["attempts"] = 2
        renew(item)
        self.deny(item, "accounting_rollback")
        item = document()
        item["checkpoint"]["routine_retries"] = 1
        renew(item)
        self.deny(item, "accounting_rollback")

    def test_local_read_and_plan(self):
        for operation, mode in (("read", "inspect"), ("plan", "plan")):
            item = document(False)
            item["checkpoint"]["operation"] = operation
            renew(item)
            item["policy"]["action"]["operation"] = operation
            for scope in ("project", "routine"):
                item["policy"][scope].update(mode=mode, allow={operation: ["demo/src"]})
            self.assertEqual(self.call(item)[0], 0)

    def test_synthetic_host_cas_demo(self):
        result = subprocess.run([sys.executable, "-I", "-B", str(ROOT / "scripts/thread_watch_demo.py")],
                                capture_output=True, timeout=5)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout), {"first_reservation": True,
                         "duplicate_reservation": False, "dispatch_count": 1,
                         "retry_without_reconciliation": "not_interrupted"})

    def test_invalid_and_duplicate_json(self):
        item = document()
        item["version"] = True
        self.deny(item, "invalid")
        item = document()
        item["checkpoint"]["attempts"] = True
        renew(item)
        self.deny(item, "invalid")
        item = document()
        item["extra"] = "untrusted"
        self.deny(item, "invalid")
        for raw in (b'{"version":1,"version":1}', b"x" * 65537, b"\xff", b"[]"):
            code, result = self.call(raw=raw)
            self.assertEqual(code, 2)
            self.assertEqual(result["reason"], "invalid")


if __name__ == "__main__":
    unittest.main()
