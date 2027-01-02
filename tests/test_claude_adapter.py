"""Offline contract tests for the Claude Code profile (never launch Claude)."""
import json
import os
from pathlib import Path
import subprocess
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ClaudeProfileTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name) / "profile with spaces"
        self.home.mkdir()
        self.rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        self.env = {**os.environ, "HOME": str(self.home), "GIT_ALLOW_PROTOCOL": ""}

    def run_cli(self, *args, ok=True, cwd=ROOT):
        proc = subprocess.run(args, cwd=cwd, env=self.env, capture_output=True, text=True, timeout=40)
        self.assertEqual(proc.returncode == 0, ok, proc.stdout + proc.stderr)
        self.assertNotIn("Traceback", proc.stdout + proc.stderr)
        return proc.stdout

    def make(self, target, *args, ok=True):
        return self.run_cli("make", target, "CLIENT=claude", f"PROFILE={self.home}",
                            f"REVISION={self.rev}", *args, ok=ok)

    def install(self):
        return self.make("install", "APPLY=1")

    def test_preview_install_verify_doctor_role_allowlists(self):
        self.assertIn("17 por instalar", self.make("preview"))
        self.assertEqual(list(self.home.iterdir()), [])
        self.make("install", ok=False)
        self.assertIn("17 por instalar", self.install())
        self.assertIn("17 idénticos", self.install())
        self.assertIn("17 ficheros", self.make("verify"))
        target = self.home / ".claude"
        self.assertTrue(target.is_dir(), "CLIENT=claude must install a native profile")
        for path in ("reviewer", "janitor"):
            agent = (target / "agents" / f"{path}.md").read_text()
            self.assertIn("tools: Read, Grep, Glob\n", agent)
            self.assertNotIn("permissionMode:", agent)
        self.assertFalse((target / "settings.json").exists())
        self.assertFalse((self.home / ".codex").exists())
        self.assertFalse((self.home / ".agents").exists())
        rules = (ROOT / "AGENTS.md").read_bytes().split(b"<!-- BEGIN SHARED HARNESS RULES -->", 1)[1]
        rules = rules.split(b"<!-- END SHARED HARNESS RULES -->", 1)[0].strip()
        self.assertEqual((target / "CLAUDE.md").read_bytes(),
                         f"# Harness compartido — {self.rev}\n\n".encode() + rules + b"\n")
        for source in (ROOT / "skills").rglob("*"):
            if source.is_file() and source.name != ".gitkeep":
                self.assertEqual((target / source.relative_to(ROOT)).read_bytes(), source.read_bytes())
        report = json.loads(self.run_cli("python3", "-B", "scripts/harness.py", "doctor",
            "--client", "claude", "--revision", self.rev, "--home", str(self.home), "--json"))
        self.assertEqual(report["installation"], "verified")
        self.assertEqual(report["activation"], "unknown")
        self.assertEqual(report["visibility"], {"skills": "unknown", "agents": "unknown"})
        strict = self.run_cli("python3", "-B", "scripts/harness.py", "doctor", "--client", "claude",
            "--revision", self.rev, "--home", str(self.home), "--json", "--strict", ok=False)
        self.assertEqual(json.loads(strict)["installation"], "verified")
        visible = self.run_cli("python3", "-B", "scripts/harness.py", "doctor", "--client", "claude",
            "--revision", self.rev, "--home", str(self.home), "--json", "--strict", "--visible-agents",
            "developer,reviewer,janitor", "--visible-skills",
            "ship-change,tdd,diagnosing-bugs,codebase-design,code-review,verification")
        self.assertEqual(json.loads(visible)["visibility"], {"skills": "visible", "agents": "visible"})
        self.assertEqual(json.loads(visible)["activation"], "unknown")

    def test_collision_prevents_all_writes(self):
        target = self.home / ".claude"
        target.mkdir()
        (target / "CLAUDE.md").write_text("My actual instructions\n")
        self.make("install", "APPLY=1", ok=False)
        self.make("preview", ok=False)
        self.assertEqual([x.name for x in target.iterdir()], ["CLAUDE.md"])
        self.assertEqual((target / "CLAUDE.md").read_text(), "My actual instructions\n")

    def test_existing_settings_stay_and_extra_skill_files_rejected(self):
        target = self.home / ".claude"
        target.mkdir()
        settings = target / "settings.json"
        settings.write_text('{"model":"unchanged"}')
        self.install()
        self.assertEqual(settings.read_text(), '{"model":"unchanged"}')
        root = target / "skills" / "tdd"
        (root / "unexpected.txt").write_text("existing")
        self.make("verify", ok=False)
        self.make("install", "APPLY=1", ok=False)
        self.assertEqual((root / "unexpected.txt").read_text(), "existing")

    def test_symlink_rejected_without_touching_target(self):
        external = self.home.parent / "outside"
        external.mkdir()
        (self.home / ".claude").symlink_to(external, target_is_directory=True)
        self.make("install", "APPLY=1", ok=False)
        self.assertEqual(list(external.iterdir()), [])

    def test_profile_drift_and_clients_coexist(self):
        self.install()
        self.run_cli("make", "install", f"PROFILE={self.home}", f"REVISION={self.rev}", "APPLY=1")
        self.run_cli("make", "verify", f"PROFILE={self.home}", f"REVISION={self.rev}")
        self.make("verify")
        rules = self.home / ".claude" / "CLAUDE.md"
        rules.write_bytes(rules.read_bytes() + b"\nLocal edit\n")
        self.make("verify", ok=False)
        self.run_cli("make", "verify", f"PROFILE={self.home}", f"REVISION={self.rev}")

    def test_project_pin_and_client_literal(self):
        project = self.home.parent / "project with spaces"
        project.mkdir()
        rules = project / "AGENTS.md"
        rules.write_text("# Project rules\nNo deployment without confirmation.\n")
        lock = project / ".harness-lock.json"
        lock.write_text(json.dumps({"source": "https://github.com/sergioSN/ai-dev-harness",
                                    "revision": self.rev}))
        initial = {p.name: p.read_bytes() for p in project.iterdir()}
        common = ("CLIENT=claude", f"PROJECT={project}", f"PROFILE={self.home}")
        self.run_cli("make", "preview", *common)
        self.run_cli("make", "install", *common, "REVISION=" + "0" * 40, "APPLY=1", ok=False)
        self.assertEqual(list(self.home.iterdir()), [])
        self.run_cli("make", "install", *common, "APPLY=1")
        self.run_cli("make", "verify", *common)
        self.run_cli("make", "profile-doctor", *common)
        self.assertEqual({p.name: p.read_bytes() for p in project.iterdir()}, initial)
        self.run_cli("make", "install", f"PROFILE={self.home}", f"REVISION={self.rev}",
                     "APPLY=1", 'CLIENT=$(error expansion)"; touch sentinel; #', ok=False)
        self.assertFalse((ROOT / "sentinel").exists())

    def test_agent_collision_preserves_existing_content(self):
        path = self.home / ".claude" / "agents"
        path.mkdir(parents=True)
        agent = path / "reviewer.md"
        agent.write_text("Existing profile")
        self.make("install", "APPLY=1", ok=False)
        self.assertEqual(agent.read_text(), "Existing profile")
        self.assertFalse((path.parent / "CLAUDE.md").exists())
        self.assertFalse((path.parent / "skills").exists())

    def test_old_pin_rejected(self):
        repo = self.home.parent / "legacy harness"
        repo.mkdir()
        (repo / "scripts").mkdir()
        for name in ("harness.py", "harness_profile.py", "install-codex.py"):
            shutil.copyfile(ROOT / "scripts" / name, repo / "scripts" / name)
        self.run_cli("git", "init", "-q", cwd=repo)
        self.run_cli("git", "add", "scripts", cwd=repo)
        self.run_cli("git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                     "commit", "-qm", "legacy profile", cwd=repo)
        legacy = self.run_cli("git", "rev-parse", "HEAD", cwd=repo).strip()
        report = self.run_cli("python3", "-B", "scripts/harness.py", "doctor", "--client", "claude",
                     "--revision", legacy, "--home", str(self.home), "--json", ok=False, cwd=repo)
        self.assertEqual(json.loads(report)["revision"], legacy)
        self.assertEqual(json.loads(report)["installation"], "unknown")
        self.run_cli("python3", "-B", "scripts/install-codex.py", "--client", "claude", "--apply",
                     "--revision", legacy, "--home", str(self.home), ok=False, cwd=repo)
        self.assertEqual(list(self.home.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
