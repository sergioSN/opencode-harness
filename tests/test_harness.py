"""Exercise the public harness commands against disposable Git repositories."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SOURCE = "https://github.com/sergioSN/opencode-harness"


def git(directory, *args):
    return subprocess.check_output(
        ["git", "-C", str(directory), "-c", "user.name=Fixture",
         "-c", "user.email=fixture@example.invalid", *args], text=True
    ).strip()


def snapshot(root):
    return {p.relative_to(root): p.read_bytes() for p in root.rglob("*")
            if p.is_file() and ".git" not in p.parts}


class HarnessTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.repo = self.base / "harness"
        self.project = self.base / "project with spaces"
        self.home = self.base / "profile"
        self.repo.mkdir()
        self.project.mkdir()
        self.home.mkdir()
        self.lock = self.project / ".harness-lock.json"
        self.rules = self.project / "AGENTS.md"
        git(self.repo, "init", "-q")
        for directory in ("skills", "commands", "agents"):
            shutil.copytree(ROOT / directory, self.repo / directory)
        (self.repo / "scripts").mkdir()
        for name in ("install-codex.py", "harness.py", "harness_profile.py"):
            shutil.copyfile(ROOT / "scripts" / name, self.repo / "scripts" / name)
        shutil.copyfile(ROOT / "AGENTS.md", self.repo / "AGENTS.md")
        shutil.copyfile(ROOT / "opencode.jsonc", self.repo / "opencode.jsonc")
        docs = self.repo / "docs"
        docs.mkdir()
        (docs / "codex-cloud.md").write_text("## Inicio en Cloud\n")
        git(self.repo, "add", "skills", "scripts", "AGENTS.md", "docs",
            "commands", "agents", "opencode.jsonc")
        git(self.repo, "commit", "-qm", "legacy layout")
        self.old = git(self.repo, "rev-parse", "HEAD")
        (docs / "codex-cloud.md").rename(docs / "codex.md")
        self.skill = Path("skills/verification/SKILL.md")
        self.legacy_skill = (self.repo / self.skill).read_bytes()
        (self.repo / self.skill).write_bytes(self.legacy_skill + b"\nNew verification step\n")
        shutil.copytree(ROOT / "codex", self.repo / "codex")
        git(self.repo, "add", "codex", "docs", self.skill)
        git(self.repo, "commit", "-qm", "native agents")
        self.new = git(self.repo, "rev-parse", "HEAD")
        self.pin(self.new)
        self.rules.write_text("Use .harness-lock.json\n")

    def pin(self, revision):
        self.lock.write_text(json.dumps({"source": SOURCE, "revision": revision}) + "\n")

    def cli(self, *args, script="harness.py", expected=0):
        result = subprocess.run(
            [sys.executable, self.repo / "scripts" / script, *args],
            cwd=self.project, capture_output=True, text=True,
        )
        output = result.stdout + result.stderr
        self.assertNotIn("Traceback", output)
        self.assertEqual(result.returncode, expected, output)
        return output

    def install(self, flag="--apply", expected=0):
        return self.cli("--project", ".", "--home", self.home, flag,
                        script="install-codex.py", expected=expected)

    def doctor(self, *args, expected=0):
        return self.cli("doctor", "--project", ".", "--home", self.home,
                        *args, expected=expected)

    def test_verify_rejects_a_stale_guide_even_when_installed_files_match(self):
        self.install()
        for guide in (f"[Guide]({SOURCE}/blob/{self.old}/docs/codex-cloud.md)",
                      f"See {SOURCE}/blob/{self.old}/docs/codex-cloud.md.",
                      f"See {SOURCE}/blob/{self.new}/docs/codex-local.md"):
            with self.subTest(guide=guide):
                self.rules.write_text(guide + "\n")
                self.assertIn("AGENTS.md", self.install("--verify", expected=1))
                self.assertIn("AGENTS.md", self.doctor(expected=1))
        self.rules.write_text(f"[Guide]({SOURCE}/blob/{self.new}/docs/codex.md#inicio-en-cloud)\n")
        self.install("--verify")

    def test_installer_rejects_a_modified_helper_before_import(self):
        helper = self.repo / "scripts/harness_profile.py"
        marker = self.base / "executed"
        with helper.open("a") as out:
            out.write(f"\nPath({str(marker)!r}).touch()\n")
        self.assertIn("instalador", self.install(expected=1))
        self.assertFalse(marker.exists())
        self.assertEqual(snapshot(self.home), {})

    def test_doctor_checks_the_pin_without_switching_checkout_or_writing_files(self):
        self.install()
        before = snapshot(self.base)
        report = self.doctor()
        self.assertIn(self.new, report)
        self.assertIn("17 ficheros", report)
        self.assertIn("reviewer", report)
        self.assertIn("ship-change/SKILL.md", report)
        self.assertIn("pendiente", report)
        self.assertEqual(snapshot(self.base), before)

        # A profile produced before the native Codex agents were introduced.
        self.pin(self.old)
        self.rules.write_text(f"[Guide]({SOURCE}/blob/{self.old}/docs/codex-cloud.md)\n")
        report = self.doctor("--require", "missing-tool-1234", expected=1)
        self.assertIn("AGENTS.md", report)
        self.assertIn(f"Revisión del perfil: {self.new}", report)
        self.assertIn("missing-tool-1234", report)
        guide = self.home / ".codex/AGENTS.md"
        guide.write_text(guide.read_text().replace(self.new, self.old))
        shutil.rmtree(self.home / ".codex/agents")
        self.assertIn(str(self.skill), self.doctor(expected=1))
        (self.home / ".agents" / self.skill).write_bytes(self.legacy_skill)
        before = snapshot(self.base)
        report = self.doctor()
        self.assertIn(self.old, report)
        self.assertIn("14 ficheros", report)
        self.assertIn("sin perfiles TOML", report)
        self.assertEqual(git(self.repo, "rev-parse", "HEAD"), self.new)
        self.assertEqual(snapshot(self.base), before)

    def test_doctor_rejects_an_ambiguous_pin_or_a_wrong_guide_path(self):
        self.install()
        self.rules.write_text(f"[Guide]({SOURCE}/blob/{self.new}/docs/codex-cloud.md)\n")
        self.assertIn("AGENTS.md", self.doctor(expected=1))
        self.rules.write_text("Use .harness-lock.json\n")
        self.lock.write_text(
            f'{{"source":"{SOURCE}","revision":"{self.old}","revision":"{self.new}"}}'
        )
        self.assertIn("revision", self.doctor(expected=1))
        self.pin("0" * 40)
        self.assertIn("objetos Git locales", self.doctor(expected=1))

    def test_doctor_reports_missing_session_entries_and_executables_without_running_them(self):
        self.install()
        marker = self.base / "executed"
        tool = self.base / "demo"
        tool.write_text(f'#!/bin/sh\ntouch "{marker}"\n')
        tool.chmod(0o755)
        report = self.doctor("--visible-skills", "tdd", "--visible-agents", "developer",
                             "--require", tool, "--require", "missing-tool-1234", expected=1)
        self.assertIn("17 ficheros", report)
        self.assertIn("ausente en la sesión: reviewer", report)
        self.assertIn("verification/SKILL.md", report)
        self.assertIn("missing-tool-1234", report)
        self.assertNotIn("ausente en la sesión: developer", report)
        self.assertFalse(marker.exists())
        self.cli("doctor", "--revision", self.new, "--home", self.home,
                 "--require", "git", "--visible-agents", "developer,reviewer,janitor")

    def test_doctor_names_missing_files_and_keeps_customizations(self):
        self.install()
        helper = self.home / ".agents/skills/tdd/tests.md"
        helper.unlink()
        self.assertIn("tdd/tests.md", self.doctor(expected=1))
        helper.write_text("custom")
        self.assertIn("tdd/tests.md", self.doctor(expected=1))
        self.assertEqual(helper.read_text(), "custom")
        helper.unlink()
        helper.symlink_to(self.repo / "skills/tdd/tests.md")
        self.assertIn("tdd/tests.md", self.doctor(expected=1))
        self.assertTrue(helper.is_symlink())

    def test_opencode_checks_linked_files_without_starting_the_service(self):
        config = self.home / ".config/opencode"
        config.mkdir(parents=True)
        for name in ("skills", "agents", "commands", "AGENTS.md", "opencode.jsonc"):
            (config / name).symlink_to(self.repo / name)
        report = self.doctor("--client", "opencode")
        self.assertIn(str(config / "skills/ship-change/SKILL.md"), report)
        self.assertIn("reviewer", report)
        default = self.repo / "agents/build.md"
        original = default.read_bytes()
        default.write_text("edited")
        self.assertIn("build.md", self.doctor("--client", "opencode", expected=1))
        default.write_bytes(original)
        (self.repo / "agents/reviewer.md").write_text("edited")
        self.assertIn("reviewer.md", self.doctor("--client", "opencode", expected=1))
        self.assertFalse((self.home / ".codex").exists())


if __name__ == "__main__":
    unittest.main()
