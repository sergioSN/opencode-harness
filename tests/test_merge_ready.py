"""Exercise the offline readiness CLI with disposable synthetic Git history."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts/merge_ready.py"


class ReadyTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        folder = Path(temp.name)
        self.project = folder / "project with spaces"
        self.project.mkdir()
        self.contract_path = folder / "approved.json"
        self.evidence_path = folder / "observed.json"
        self.git("init", "-q", "-b", "main")
        self.file = self.project / "example.txt"
        self.file.write_text("Base\n")
        self.git("add", "example.txt")
        self.git("commit", "-qm", "base")
        self.base = self.git("rev-parse", "HEAD")
        self.git("switch", "-qc", "feature/example")
        self.file.write_text("Candidate\n")
        self.git("commit", "-qam", "change")
        self.head = self.git("rev-parse", "HEAD")
        self.contract = {
            "version": 1, "enabled": True, "base_sha": self.base,
            "target_ref": "refs/heads/main",
            "gates": [{"id": "unit", "command": "pnpm test"},
                      {"id": "build", "command": "pnpm build"}],
            "criteria": [{"id": "C1", "description": "Filter results", "kind": "automated", "gates": ["unit", "build"]},
                         {"id": "H1", "description": "Physical accessibility check", "kind": "human", "gates": []}],
            "review_policy": {"independent_required": True, "second_opinion_required": False},
        }
        revision = {"head_sha": self.head, "base_sha": self.base}
        self.evidence = {
            "version": 1, "contract_sha256": "0" * 64, **revision,
            "gates": [{**gate, **revision, "state": "pass", "exit_code": 0, "evidence": "Redacted check output"}
                      for gate in self.contract["gates"]],
            "criteria": [{"id": item["id"], **revision, "state": "pass", "evidence": "Redacted test/observation"}
                         for item in self.contract["criteria"]],
            "review": {**revision, "reviewer": "reviewer-a", "kind": "independent", "standards": "clean", "spec": "clean", "evidence": "Reviewed exact candidate"},
            "discrepancy": False, "second_opinion": None,
        }

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "-C", str(self.project), *args], text=True, stderr=subprocess.PIPE).strip()

    def cli(self, contract=None, evidence=None, *, status=0, stdin=False, digest=None, raw=None, env=None):
        contract = self.contract if contract is None else contract
        evidence = copy.deepcopy(self.evidence if evidence is None else evidence)
        data = json.dumps(contract, ensure_ascii=False).encode()
        self.contract_path.write_bytes(data)
        sha = hashlib.sha256(data).hexdigest()
        if evidence["contract_sha256"] == "0" * 64:
            evidence["contract_sha256"] = sha
        serialized = json.dumps(evidence).encode() if raw is None else raw
        self.evidence_path.write_bytes(serialized)
        result = subprocess.run([sys.executable, "-B", str(CLI), "--project", str(self.project),
                                 "--contract", str(self.contract_path), "--contract-sha256", digest or sha,
                                 "--evidence", "-" if stdin else str(self.evidence_path)],
                                input=serialized if stdin else None, capture_output=True, timeout=30,
                                env=env)
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        self.assertEqual(result.stderr, b"")
        output = json.loads(result.stdout)
        self.assertEqual(output["status"], {0: "candidate", 1: "blocked", 2: "invalid"}[status])
        self.assertEqual(output["authorization"], "not_granted")
        self.assertEqual(output["remote_state"], "unverified")
        self.assertEqual(output["evidence_origin"], "submitted_unverified")
        return output

    def reasons(self, **args):
        return {r["code"] for r in self.cli(**args)["reasons"]}

    def test_candidate_exact_snapshot_and_no_mutation(self):
        before_refs = self.git("show-ref")
        before_file = self.file.read_bytes()
        log = self.git("log", "--all", "--format=%H")
        index = (self.project / ".git/index").read_bytes()
        report = self.cli(stdin=True)
        self.assertEqual(report["head_sha"], self.head)
        self.assertEqual(report["base_sha"], self.base)
        self.assertEqual(report["contract_sha256"], hashlib.sha256(self.contract_path.read_bytes()).hexdigest())
        self.assertEqual(report["reasons"], [])
        self.assertEqual(self.git("show-ref"), before_refs)
        self.assertEqual(self.git("log", "--all", "--format=%H"), log)
        self.assertEqual(self.file.read_bytes(), before_file)
        self.assertEqual((self.project / ".git/index").read_bytes(), index)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_gate_and_criteria_missing_stale_failure_and_pending(self):
        for field in ("gates", "criteria"):
            record = copy.deepcopy(self.evidence)
            record[field].pop()
            self.assertIn(f"{field}_missing", self.reasons(evidence=record, status=1))
            record = copy.deepcopy(self.evidence)
            record[field][0]["head_sha"] = self.base
            self.assertIn("evidence_stale", self.reasons(evidence=record, status=1))
        for state, exit_code in (("fail", 5), ("not_run", None), ("unknown", None)):
            record = copy.deepcopy(self.evidence)
            record["gates"][0].update(state=state, exit_code=exit_code)
            reasons = self.reasons(evidence=record, status=1)
            self.assertIn("gate_not_pass", reasons)
            self.assertIn("criterion_gate_not_pass", reasons)
        record = copy.deepcopy(self.evidence)
        record["criteria"][1]["state"] = "pending"
        self.assertIn("criterion_not_pass", self.reasons(evidence=record, status=1))

    def test_review_and_second_opinion_blocks(self):
        for changes in ({"kind": "self"}, {"standards": "findings"}, {"spec": "pending"}, {"base_sha": self.head}):
            record = copy.deepcopy(self.evidence)
            record["review"].update(changes)
            self.cli(evidence=record, status=1)
        record = copy.deepcopy(self.evidence)
        record["review"] = None
        self.assertIn("review_missing", self.reasons(evidence=record, status=1))
        record = copy.deepcopy(self.evidence)
        record["discrepancy"] = True
        self.assertIn("second_opinion_missing", self.reasons(evidence=record, status=1))
        record["second_opinion"] = {**record["review"], "reviewer": "reviewer-b", "reason": "Risk disagreement", "discrepancy_resolved": False}
        self.assertIn("discrepancy_unresolved", self.reasons(evidence=record, status=1))
        record["second_opinion"]["discrepancy_resolved"] = True
        self.cli(evidence=record)
        record["second_opinion"]["reviewer"] = "reviewer-a"
        self.assertIn("second_opinion_not_distinct", self.reasons(evidence=record, status=1))
        contract = copy.deepcopy(self.contract)
        contract["review_policy"]["second_opinion_required"] = True
        self.assertIn("second_opinion_missing", self.reasons(contract=contract, status=1))

    def test_local_head_base_dirty_and_git_operation(self):
        self.file.write_text("Uncommitted change")
        self.assertIn("dirty_tree", self.reasons(status=1))
        self.file.write_text("Candidate\n")
        (self.project / "local.txt").write_text("untracked")
        self.assertIn("dirty_tree", self.reasons(status=1))
        (self.project / "local.txt").unlink()
        marker = self.project / ".git/MERGE_HEAD"
        marker.write_text(self.base + "\n")
        self.assertIn("git_operation_pending", self.reasons(status=1))
        marker.unlink()
        self.git("update-ref", "refs/heads/main", self.head)
        self.assertIn("base_ref_moved", self.reasons(status=1))
        self.git("update-ref", "refs/heads/main", self.base)
        self.git("commit", "--allow-empty", "-qm", "later")
        self.assertIn("head_moved", self.reasons(status=1))

    def test_hidden_index_flags_and_symbolic_target_block(self):
        for marker in ("assume-unchanged", "skip-worktree"):
            self.git("update-index", f"--{marker}", "example.txt")
            self.file.write_text("Change hidden by index flag")
            self.assertIn("index_entries_hidden", self.reasons(status=1))
            self.file.write_text("Candidate\n")
            self.git("update-index", f"--no-{marker}", "example.txt")
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/heads/main")
        contract = copy.deepcopy(self.contract)
        contract["target_ref"] = "refs/remotes/origin/HEAD"
        self.assertIn("base_ref_symbolic", self.reasons(contract=contract, status=1))

    def test_unsafe_git_config_never_runs_filter(self):
        marker = self.project / "filter-executed"
        (self.project / ".gitattributes").write_text("*.txt filter=external\n")
        self.file.write_text("Change requiring filter evaluation\n")
        self.git("config", "filter.external.clean", "touch filter-executed; cat")
        self.assertIn("git_filter_configured", self.reasons(status=1))
        self.assertFalse(marker.exists())
        self.git("config", "--unset", "filter.external.clean")
        self.git("config", "filter.external.process", "touch filter-executed")
        self.assertIn("git_filter_configured", self.reasons(status=1))
        self.assertFalse(marker.exists())
        self.git("config", "--unset", "filter.external.process")
        # Unknown included config is rejected even if the condition is inactive.
        self.git("config", "includeIf.onbranch:absent.path", "unreviewed-config")
        self.assertIn("git_config_include", self.reasons(status=1))
        self.assertFalse(marker.exists())

    def test_worktree_filter_and_global_redirect(self):
        marker = self.project / "filter-executed"
        (self.project / ".gitattributes").write_text("*.txt filter=external\n")
        self.file.write_text("Change requiring filter evaluation\n")
        self.git("config", "extensions.worktreeConfig", "true")
        self.git("config", "--worktree", "filter.external.clean", "touch filter-executed; cat")
        self.assertIn("git_filter_configured", self.reasons(status=1))
        self.assertFalse(marker.exists())
        self.git("config", "--worktree", "--unset", "filter.external.clean")
        path = self.project.parent / "unreviewed-global.conf"
        path.write_text("[filter \"external\"]\nclean = touch filter-executed; cat\n")
        report = self.cli(status=1, env={**os.environ, "GIT_CONFIG_GLOBAL": str(path)})
        self.assertIn("dirty_tree", {r["code"] for r in report["reasons"]})
        self.assertFalse(marker.exists())

    def test_config_cannot_hide_modified_same_size_mtime(self):
        self.git("config", "core.trustctime", "false")
        self.git("config", "core.checkStat", "minimal")
        time.sleep(1.05)
        self.git("update-index", "--refresh")
        time.sleep(1.05)
        stamp = self.file.stat()
        self.file.write_text("Different\n")  # same 10 bytes as Candidate + newline
        os.utime(self.file, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
        self.assertIn("dirty_tree", self.reasons(status=1))

    def test_config_cannot_hide_posix_mode_or_symlink_change(self):
        self.git("config", "core.filemode", "false")
        self.file.chmod(0o755)
        self.assertIn("dirty_tree", self.reasons(status=1))
        self.file.chmod(0o644)
        link = self.project / "example-link"
        link.symlink_to("example.txt")
        self.git("add", "example-link")
        self.git("commit", "-qm", "link")
        self.git("config", "core.symlinks", "false")
        link.unlink()
        link.write_text("example.txt")
        self.assertIn("dirty_tree", self.reasons(status=1))

    def test_uninspected_submodule_rejected_before_status(self):
        self.git("update-index", "--add", "--cacheinfo", f"160000,{self.base},nested")
        self.git("commit", "-qm", "gitlink")
        self.assertIn("submodule_snapshot_unverified", self.reasons(status=1))

    def test_empty_change_or_non_ancestor_ref(self):
        self.git("switch", "-q", "main")
        self.evidence["head_sha"] = self.base
        self.assertIn("no_change", self.reasons(status=1))
        self.git("commit", "--allow-empty", "-qm", "other line")
        other = self.git("rev-parse", "HEAD")
        self.git("switch", "-q", "feature/example")
        contract = copy.deepcopy(self.contract)
        contract["base_sha"] = other
        record = copy.deepcopy(self.evidence)
        record.update(base_sha=other, head_sha=self.head)
        self.assertIn("base_not_ancestor", self.reasons(contract=contract, evidence=record, status=1))

    def test_graft_ancestry_cannot_masquerade_as_current_base(self):
        self.git("switch", "--orphan", "unrelated")
        self.file.write_text("Unrelated candidate\n")
        self.git("add", "example.txt")
        self.git("commit", "-qm", "unrelated root")
        head = self.git("rev-parse", "HEAD")
        evidence = copy.deepcopy(self.evidence)
        evidence["head_sha"] = head
        for row in [*evidence["gates"], *evidence["criteria"], evidence["review"]]:
            row["head_sha"] = head
        self.assertIn("base_not_ancestor", self.reasons(evidence=evidence, status=1))
        graft = self.project / ".git/info/grafts"
        graft.write_text(f"{head} {self.base}\n")
        self.assertIn("history_grafts_unverified", self.reasons(evidence=evidence, status=1))

    def test_malformed_unknown_and_unreviewed_inputs(self):
        malformed = copy.deepcopy(self.contract)
        malformed["gates"].append(malformed["gates"][0])
        self.cli(contract=malformed, status=2)
        malformed = copy.deepcopy(self.contract)
        malformed["criteria"][0]["gates"] = ["not-in-contract"]
        self.cli(contract=malformed, status=2)
        malformed = copy.deepcopy(self.contract)
        malformed["enabled"] = 1
        self.cli(contract=malformed, status=2)
        record = copy.deepcopy(self.evidence)
        record["gates"][0]["exit_code"] = 1
        self.cli(evidence=record, status=2)
        record["gates"][0]["exit_code"] = False
        self.cli(evidence=record, status=2)
        record = copy.deepcopy(self.evidence)
        record["gates"][0]["command"] = "different command"
        self.cli(evidence=record, status=2)
        self.cli(raw=b'{"version":1,"version":1}', status=2)
        self.cli(raw=b" " * (65536 + 1), status=2)
        self.cli(digest="a" * 64, status=2)
        disabled = copy.deepcopy(self.contract)
        disabled["enabled"] = False
        self.assertIn("not_enabled", self.reasons(contract=disabled, status=1))

    def test_commands_not_executed_and_private_evidence_not_echoed(self):
        contract = copy.deepcopy(self.contract)
        record = copy.deepcopy(self.evidence)
        supplied = "touch unexpected-sentinel"
        contract["gates"][0]["command"] = supplied
        record["gates"][0]["command"] = supplied
        record["gates"][0]["evidence"] = "DO-NOT-ECHO-private-test-output"
        report = self.cli(contract=contract, evidence=record)
        self.assertNotIn("DO-NOT-ECHO", json.dumps(report))
        self.assertNotIn(supplied, json.dumps(report))
        self.assertFalse((self.project / "unexpected-sentinel").exists())
        self.assertFalse((Path.cwd() / "unexpected-sentinel").exists())


if __name__ == "__main__":
    unittest.main()
