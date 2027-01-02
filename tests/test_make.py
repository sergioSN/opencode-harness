"""Exercise the documented GNU Make entry points without a client or network."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
URL = "https://github.com/sergioSN/ai-dev-harness"


class MakeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.home = self.base / "home"
        self.home.mkdir()
        self.env = dict(HOME=str(self.home), PATH="/usr/bin:/bin", GIT_ALLOW_PROTOCOL="file",
                        GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0=f"url.{ROOT.as_uri()}.insteadOf",
                        GIT_CONFIG_VALUE_0=URL + ".git")

    def command(self, cwd, *args, ok=True, data=None, **env):
        run = subprocess.run(args, cwd=cwd, env={**self.env, **env}, timeout=40,
                             capture_output=True, text=True, input=data)
        self.assertEqual(run.returncode == 0, ok, run.stderr + run.stdout)
        return run.stdout

    def test_guides(self):
        help_text = self.command(ROOT, "make")
        self.assertIn("ai-dev-harness", help_text)
        self.assertEqual(help_text, self.command(ROOT, "make", "help"))
        docs = self.command(ROOT, "make", "docs")
        for guide in ("docs/skill-catalog.md", "docs/skill-catalog.es.md", "docs/claude.md", "docs/claude.es.md"):
            self.assertIn(guide, docs)
        self.command(ROOT, "make", "help", "PROJECT=$(error expansion)", "REVISION=$(error expansion)")
        seen = {}
        for stem in ("README", "docs/codex", "docs/claude", "docs/skill-bundle",
                     "docs/skill-catalog", "CONTRIBUTING"):
            for suffix in (".md", ".es.md"):
                path = ROOT / (stem + suffix)
                text = path.read_text()
                targets = set(re.findall(r'(?:^ *|`)make (?:-C "\$HARNESS_CHECKOUT" )?([a-z][a-z-]+)', text, re.M))
                for target in targets:
                    self.assertIn(target, help_text.split())
                    self.command(ROOT, "make", "-n", target)
                self.assertEqual(targets, seen.setdefault(stem, targets))
                for link in re.findall(r'\]\(([^)]+)\)', text):
                    if "://" in link:
                        continue
                    file, _, anchor = link.partition("#")
                    target = path.parent / file if file else path
                    self.assertTrue(target.exists(), link)
                    if anchor:
                        source = target.read_text()
                        headings = re.findall(r"^#+ (.+)$", source, re.M)
                        slugs = [re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings]
                        self.assertTrue(anchor in slugs or f'name="{anchor}"' in source, link)
        for alias, full in (("web", "openchamber-web"), ("desktop", "openchamber-desktop")):
            self.assertIn(f"{alias}: {full} ", (ROOT / "Makefile").read_text())
        self.command(ROOT, "make", "-n", "setup", "link", "check", "doctor", "compat",
                     "opencode", "opencode-web", "desktop", "web")
        self.assertEqual(list(self.home.iterdir()), [])

    def test_readme_and_project(self):
        commands = [f"git clone {URL}.git", "cd ai-dev-harness", "make quickstart", "make help"]
        for file in ("README.md", "README.es.md"):
            self.assertEqual((ROOT / file).read_text().split("```sh\n")[1].split("```")[0].splitlines(), commands)
        for name in ("plain", "with space"):
            folder = self.base / name
            folder.mkdir()
            self.command(folder, *commands[0].split())
            repo = folder / "ai-dev-harness"
            self.assertIn("17 ficheros", self.command(repo, "make", "quickstart"))
            self.command(repo, "make", "help")
            marker = self.base / "with"
            marker.write_text("outside")
            scratch = repo / "scripts/tmp-fixture.sh"
            scratch.touch()
            self.command(repo, "make", "clean")
            self.assertFalse(scratch.exists())
            self.assertEqual(marker.read_text(), "outside")
            rev = self.command(repo, "git", "rev-parse", "HEAD").strip()
            profile = folder / "profile"
            project = folder / "project"
            profile.mkdir()
            project.mkdir()
            (project / "AGENTS.md").write_text("# Example")
            (project / ".harness-lock.json").write_text(json.dumps(dict(source=URL, revision=rev)))
            args = [f"PROFILE={profile}", f"PROJECT={project}"]
            self.command(project, "make", "-C", str(repo), "preview", "PROJECT=" + str(project),
                         "PROFILE=" + str(profile))
            self.command(repo, "make", "preview", *args)
            self.command(repo, "make", "install", *args, ok=False, APPLY="1")
            for key in ("PROJECT", "REVISION"):
                self.command(repo, "make", "install", "APPLY=1", f"PROFILE={profile}",
                             key + '=$(error expansion)"; touch sentinel; #', ok=False)
                self.assertFalse((repo / "sentinel").exists())
            self.assertEqual(list(profile.iterdir()), [])
            self.command(repo, "make", "install", *args, "APPLY=1")
            self.command(repo, "make", "verify", *args)
            self.command(repo, "make", "profile-doctor", f"PROFILE={profile}", f"REVISION={rev}")
            self.command(repo, "make", "verify", *args, "REVISION=" + "0"*40, ok=False)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_catalog(self):
        rev = self.command(ROOT, "git", "rev-parse", "HEAD").strip()
        expected = self.command(ROOT, "python3", "-B", "scripts/skill_catalog.py", "--revision", rev)
        raw = self.command(ROOT, "make", "catalog")
        self.assertEqual(raw, expected)
        self.assertEqual(json.loads(raw)["revision"], rev)
        make = ("make", "--no-print-directory", "-C", str(ROOT))
        self.assertEqual(raw, self.command(self.home, *make, "catalog", f"REVISION={rev}"))
        check = (*make, "catalog-check")
        self.assertEqual(self.command(self.home, *check, f"REVISION={rev}", data=raw), "")
        self.command(self.home, *check, data=raw, ok=False)
        self.command(self.home, *check, data=raw, ok=False, REVISION=rev)
        self.command(self.home, *check, f"REVISION={rev}", data="{}", ok=False)
        for bad in ("", "HEAD", "0" * 40, '$(error expansion)"; touch sentinel; #',
                    '$(shell touch "$$HOME/sentinel")'):
            for target in ("catalog", "catalog-check"):
                self.command(self.home, *make, target, f"REVISION={bad}", data=raw, ok=False)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_workflow_checks(self):
        make = ("make", "--no-print-directory", "-C", str(ROOT))
        for target, fixture, key, expected in (
            ("guard", "guard.json", "decision", "allow"),
            ("quality-gate", "quality-gate.json", "status", "ready"),
            ("thread-watch", "thread-watch.json", "decision", "propose_reservation"),
        ):
            with self.subTest(target=target):
                document = (ROOT / "docs" / fixture).read_text()
                observed = json.loads(self.command(self.home, *make, target, data=document))
                self.assertEqual(observed[key], expected)
                self.command(self.home, *make, target, data="{}", ok=False)
        demo = json.loads(self.command(self.home, *make, "thread-watch-demo"))
        self.assertEqual(demo["dispatch_count"], 1)
        self.assertFalse(demo["duplicate_reservation"])
        self.command(self.home, *make, "merge-ready", ok=False)
        self.command(self.home, *make, "merge-ready", f"PROJECT={self.home}",
                     'MERGE_CONTRACT=$(error expansion)"; touch sentinel; #',
                     "MERGE_CONTRACT_SHA256=" + "0" * 64, "MERGE_EVIDENCE=-", data="{}", ok=False)
        self.assertFalse((ROOT / "sentinel").exists())
        self.assertEqual(list(self.home.iterdir()), [])

    def test_merge_ready_make_candidate(self):
        project = self.base / "candidate with spaces"
        project.mkdir()
        git = ("git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid")
        self.command(project, *git, "init", "-q", "-b", "main")
        path = project / "sample.txt"
        path.write_text("Base\n")
        self.command(project, *git, "add", "sample.txt")
        self.command(project, *git, "commit", "-qm", "base")
        base = self.command(project, *git, "rev-parse", "HEAD").strip()
        self.command(project, *git, "switch", "-qc", "feature/example")
        path.write_text("Candidate\n")
        self.command(project, *git, "commit", "-qam", "change")
        head = self.command(project, *git, "rev-parse", "HEAD").strip()
        gate = {"id": "unit", "command": "pnpm test"}
        contract = {"version": 1, "enabled": True, "base_sha": base,
                    "target_ref": "refs/heads/main", "gates": [gate],
                    "criteria": [{"id": "C1", "description": "Sample", "kind": "automated", "gates": ["unit"]}],
                    "review_policy": {"independent_required": True, "second_opinion_required": False}}
        contract_path = self.base / "approved contract.json"
        contract_path.write_text(json.dumps(contract))
        digest = hashlib.sha256(contract_path.read_bytes()).hexdigest()
        revision = {"head_sha": head, "base_sha": base}
        evidence = {"version": 1, "contract_sha256": digest, **revision,
                    "gates": [{**gate, **revision, "state": "pass", "exit_code": 0, "evidence": "Synthetic test"}],
                    "criteria": [{"id": "C1", **revision, "state": "pass", "evidence": "Synthetic result"}],
                    "review": {**revision, "reviewer": "reviewer-a", "kind": "independent", "standards": "clean", "spec": "clean", "evidence": "Synthetic review"},
                    "discrepancy": False, "second_opinion": None}
        before = self.command(project, *git, "show-ref")
        result = json.loads(self.command(self.home, "make", "--no-print-directory", "-C", str(ROOT),
            "merge-ready", f"PROJECT={project}", f"MERGE_CONTRACT={contract_path}",
            f"MERGE_CONTRACT_SHA256={digest}", "MERGE_EVIDENCE=-", data=json.dumps(evidence)))
        self.assertEqual(result["status"], "candidate")
        self.assertEqual(result["authorization"], "not_granted")
        self.assertEqual(result["head_sha"], head)
        self.assertEqual(self.command(project, *git, "show-ref"), before)

    def test_optional(self):
        bundle = self.base / "offline bundle"
        payload = bundle / "payload"
        payload.mkdir(parents=True)
        (payload / "SKILL.md").write_text("---\nname: sample\ndescription: Check labels\n---\nExample")
        (payload / "LICENSE").write_text("Fixture")
        raw = json.dumps(dict(version=1, mode="alternative", source="https://github.com/example/sample",
                              revision="b"*40, name="sample", license="MIT",
                              files={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                     for p in payload.iterdir()})).encode()
        (bundle / "manifest.json").write_bytes(raw)
        project = self.base / "project"
        project.mkdir()
        args = [f"PROJECT={project}", f"BUNDLE={bundle}", "RUNTIME=opencode", "SKILL=sample",
                "DIGEST=" + hashlib.sha256(raw).hexdigest()]
        self.command(ROOT, "make", "bundle", *args)
        self.command(ROOT, "make", "bundle", *args, "APPLY=1", ok=False)
        self.assertEqual(list(project.iterdir()), [])
        self.command(ROOT, "make", "bundle", *args, "APPLY=1", "CATALOG_CHECKED=1")
        self.command(ROOT, "make", "bundle-verify", *args)
