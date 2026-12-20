"""Exercise the public harness commands against disposable Git repositories."""
import json
import os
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
        self.env = {**os.environ, "HOME": str(self.home),
                    "OPENCODE_CONFIG_DIR": str(self.home / "custom-opencode")}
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
            cwd=self.project, capture_output=True, text=True, env=self.env,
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

    def legacy_project(self, link=True):
        self.pin(self.old)
        self.lock.write_bytes(self.lock.read_bytes().rstrip(b"\n"))
        if link:
            self.rules.write_bytes((
                f"Historial {self.old}\r\n"
                f"[Guía]({SOURCE}/blob/{self.old}/docs/codex-cloud.md#inicio-en-cloud)\r\n"
                "Conserva las reglas específicas."
            ).encode())
        git(self.project, "init", "-q")
        git(self.project, "config", "core.autocrlf", "false")
        git(self.project, "add", ".harness-lock.json", "AGENTS.md")
        git(self.project, "commit", "-qm", "pin harness")

    def update(self, *args, expected=0):
        return self.cli("update", "--project", ".", "--to", self.new, *args, expected=expected)

    def test_update_previews_only_the_new_pin_and_guide_without_writing(self):
        self.legacy_project()
        before = snapshot(self.base)
        report = self.update()
        self.assertIn(self.old, report)
        self.assertIn(self.new, report)
        self.assertIn(".harness-lock.json", report)
        self.assertIn("AGENTS.md", report)
        self.assertIn(f"/{self.new}/docs/codex.md", report)
        self.assertIn("+ .codex/agents/reviewer.toml", report)
        self.assertIn("~ .agents/skills/verification/SKILL.md", report)
        self.assertNotIn("Conserva las reglas específicas", report)
        self.assertIn("17 ficheros", report)
        self.assertEqual(snapshot(self.base), before)
        self.assertEqual(git(self.project, "status", "--porcelain"), "")

    def test_prepared_patch_round_trips_bytes_and_preserves_the_original_profile(self):
        self.legacy_project()
        git(self.repo, "switch", "-q", "--detach", self.old)
        self.install()
        git(self.repo, "switch", "-q", "--detach", self.new)
        (self.project / "local.md").write_text("untracked\n")
        before = snapshot(self.project)
        initial = snapshot(self.home)
        kit = self.base / "new profile"
        self.update("--prepare", kit)
        self.assertEqual(snapshot(self.project), before)
        self.assertEqual(snapshot(self.home), initial)
        self.cli("doctor", "--project", ".")
        patch = kit / "project.patch"
        git(self.project, "apply", "--check", patch)
        git(self.project, "apply", patch)
        expected = before.copy()
        expected[Path(self.lock.name)] = before[Path(self.lock.name)].replace(
            self.old.encode(), self.new.encode())
        expected[Path(self.rules.name)] = before[Path(self.rules.name)].replace(
            f"{self.old}/docs/codex-cloud.md".encode(), f"{self.new}/docs/codex.md".encode())
        self.assertEqual(snapshot(self.project), expected)
        self.cli("--project", ".", "--home", kit / "profile", "--verify", script="install-codex.py")
        self.cli("doctor", "--project", ".", "--home", kit / "profile")
        self.assertIn("Sin cambios", self.update("--prepare", kit))
        git(self.project, "apply", "--reverse", "--check", patch)
        git(self.project, "apply", "--reverse", patch)
        self.assertEqual(snapshot(self.project), before)
        self.assertEqual(snapshot(self.home), initial)
        self.doctor()

    def test_update_changes_only_the_lock_if_there_is_no_guide_link(self):
        self.legacy_project(link=False)
        kit = self.base / "candidate"
        self.update("--prepare", kit)
        git(self.project, "apply", kit / "project.patch")
        self.assertEqual(git(self.project, "diff", "--name-only"), self.lock.name)
        self.assertEqual(json.loads(self.lock.read_bytes())["revision"], self.new)

    def test_prepare_refuses_staged_or_unstaged_edits_to_affected_files(self):
        self.legacy_project()
        kit = self.base / "candidate"
        self.rules.write_bytes(self.rules.read_bytes() + b"\nlocal work\n")
        for staged in (False, True):
            if staged:
                git(self.project, "add", "AGENTS.md")
            before = snapshot(self.base)
            self.assertIn("cambios locales", self.update("--prepare", kit, expected=1))
            self.assertEqual(snapshot(self.base), before)
            self.assertFalse(kit.exists())

    def test_prepare_checks_the_guide_even_if_a_local_edit_removed_its_url(self):
        self.legacy_project()
        kit = self.base / "candidate"
        self.rules.write_text("Use the lock only.\n")
        for staged in (False, True):
            if staged:
                git(self.project, "add", "AGENTS.md")
            self.assertIn("cambios locales", self.update("--prepare", kit, expected=1))
            self.assertFalse(kit.exists())

    def test_prepare_requires_git_to_check_both_inputs_for_edits(self):
        self.legacy_project()
        kit = self.base / "candidate"
        git(self.project, "update-index", "--assume-unchanged", "AGENTS.md")
        self.rules.write_text("Use the lock only.\n")
        self.assertIn("AGENTS.md", self.update("--prepare", kit, expected=1))
        self.assertFalse(kit.exists())

    def test_prepare_rejects_occupied_or_nested_destinations(self):
        self.legacy_project()
        redirect = self.base / "redirect"
        redirect.symlink_to(self.project, target_is_directory=True)
        dangling = self.base / "dangling"
        dangling.symlink_to(self.base / "absent")
        (self.home / "custom").write_text("unchanged")
        empty = self.base / "empty"
        empty.mkdir()
        before = snapshot(self.base)
        for dest in (empty, self.home, self.repo / "kit", redirect / "kit", dangling):
            with self.subTest(dest=dest):
                self.update("--prepare", dest, expected=1)
                self.assertEqual(snapshot(self.base), before)
        self.assertTrue(dangling.is_symlink())
        self.assertTrue(empty.is_dir())

    def test_prepare_cannot_nest_its_files_inside_an_existing_profile(self):
        self.legacy_project()
        self.env["CODEX_HOME"] = str(self.home / "custom-codex")
        for config in (".agents/skills/verification", ".codex/agents", ".config/opencode",
                       "custom-opencode/skills", "custom-codex/agents"):
            directory = self.home / config
            directory.mkdir(parents=True)
            kit = directory / "candidate"
            self.update("--prepare", kit, expected=1)
            self.assertFalse(kit.exists())

    def test_prepare_protects_opencode_links_to_a_different_checkout(self):
        self.legacy_project()
        for root in (self.home / ".config/opencode", Path(self.env["OPENCODE_CONFIG_DIR"])):
            root.mkdir(parents=True)
            for name in ("skills", "agents", "commands"):
                resources = self.base / "other" / root.name / name
                resources.mkdir(parents=True)
                (root / name).symlink_to(resources, target_is_directory=True)
                for destination in (root / name / "trial", resources / "trial"):
                    self.update("--prepare", destination, expected=1)
                    self.assertFalse(destination.exists())

    def test_git_whitespace_settings_cannot_strip_a_markdown_line_break(self):
        self.legacy_project()
        original = self.rules.read_bytes().replace(b")\r\n", b")  \r\n")
        self.rules.write_bytes(original)
        git(self.project, "add", "AGENTS.md")
        git(self.project, "commit", "-qm", "keep Markdown hard break")
        git(self.project, "config", "apply.whitespace", "error-all")
        kit = self.base / "candidate"
        self.update("--prepare", kit)
        git(self.project, "config", "apply.whitespace", "fix")
        git(self.project, "apply", "--whitespace=nowarn", kit / "project.patch")
        self.assertIn(b")  \r\n", self.rules.read_bytes())
        git(self.project, "apply", "--whitespace=nowarn", "-R", kit / "project.patch")
        self.assertEqual(self.rules.read_bytes(), original)

    def test_concurrent_preparations_publish_only_one_complete_bundle(self):
        self.legacy_project()
        kit = self.base / "candidate"
        command = [sys.executable, self.repo / "scripts/harness.py",
                   "update", "--project", ".", "--to", self.new, "--prepare", kit]
        processes = [subprocess.Popen(command, cwd=self.project, env=self.env, stdout=subprocess.PIPE,
                                      stderr=subprocess.PIPE) for _ in range(2)]
        for proc in processes:
            stdout, stderr = proc.communicate(timeout=20)
            self.assertNotIn(b"Traceback", stdout + stderr)
        self.assertEqual(sorted(proc.returncode for proc in processes), [0, 1])
        git(self.project, "apply", kit / "project.patch")
        self.cli("doctor", "--project", ".", "--home", kit / "profile")

    def test_downgrade_restores_legacy_guide_and_skills_without_toml_profiles(self):
        self.legacy_project()
        self.update("--prepare", self.base / "upgrade")
        git(self.project, "apply", self.base / "upgrade/project.patch")
        git(self.project, "add", "AGENTS.md", ".harness-lock.json")
        git(self.project, "commit", "-qm", "upgrade")
        kit = self.base / "rollback"
        report = self.cli("update", "--project", ".", "--to", self.old, "--prepare", kit)
        self.assertIn("- .codex/agents/reviewer.toml", report)
        git(self.project, "apply", kit / "project.patch")
        self.assertIn("docs/codex-cloud.md#inicio-en-cloud", self.rules.read_text())
        self.assertEqual((kit / "profile/.agents" / self.skill).read_bytes(), self.legacy_skill)
        self.assertFalse((kit / "profile/.codex/agents").exists())
        self.cli("doctor", "--project", ".", "--home", kit / "profile")

    def test_update_requires_two_real_commits_and_a_consistent_project(self):
        self.legacy_project()
        kit = self.base / "candidate"
        for ref in ("main", self.new[:8], "0" * 40, git(self.repo, "rev-parse", "HEAD:AGENTS.md")):
            self.cli("update", "--project", ".", "--to", ref, "--prepare", kit, expected=1)
        self.pin("0" * 40)
        self.assertIn("objetos Git locales", self.update(expected=1))
        self.pin(self.new)
        self.assertIn("AGENTS.md", self.update(expected=1))
        self.lock.write_text(json.dumps({"source": "other", "revision": self.old}))
        self.assertIn("fuente canónica", self.update(expected=1))
        self.pin(self.old)
        target = self.base / "outside"
        self.lock.rename(target)
        self.lock.symlink_to(target)
        self.assertIn("fichero normal", self.update("--prepare", kit, expected=1))
        self.assertFalse(kit.exists())

    def test_prepare_uses_only_candidate_data_and_rejects_symlinked_resources(self):
        self.legacy_project()
        marker = self.base / "executed"
        installer = self.repo / "scripts/install-codex.py"
        installer.write_text(f"from pathlib import Path\nPath({str(marker)!r}).touch()\n")
        git(self.repo, "add", "scripts/install-codex.py")
        git(self.repo, "commit", "-qm", "candidate code")
        candidate = git(self.repo, "rev-parse", "HEAD")
        guide = self.repo / "docs/codex.md"
        guide.unlink()
        guide.symlink_to("../AGENTS.md")
        git(self.repo, "add", "docs/codex.md")
        git(self.repo, "commit", "-qm", "invalid guide")
        invalid = git(self.repo, "rev-parse", "HEAD")
        git(self.repo, "switch", "-q", "--detach", self.new)
        kit = self.base / "candidate"
        self.cli("update", "--project", ".", "--to", invalid, "--prepare", kit, expected=1)
        self.assertFalse(kit.exists())
        self.cli("update", "--project", ".", "--to", candidate, "--prepare", kit)
        self.assertIn(candidate, (kit / "profile/.codex/AGENTS.md").read_text())
        self.assertEqual(git(self.repo, "rev-parse", "HEAD"), self.new)
        self.assertFalse(marker.exists())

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
