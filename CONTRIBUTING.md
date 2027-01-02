# Contributing to ai-dev-harness

[Español](CONTRIBUTING.es.md) · [Start here](README.md)

Update the matching rows together. Keep examples synthetic and never commit local profiles or live traces.

| Change | Files and checks |
| --- | --- |
| Command or flag | Update the CLI in scripts/, Makefile and its help, both READMEs, both runtime guides and CLI tests. Run make help and the documented examples. |
| Profile, skill or agent | Check skills/, agents/, codex/agents/, claude/agents/, scripts/harness_profile.py, manifests, installer and doctor. Test collisions and earlier pins. Update both guides. |
| Runtime or configuration | Review opencode.jsonc, launchers, NOTES.md and NOTAS.md or both Codex guides. Test compatibility without moving consumer pins. |
| Security or licensing | Review rules, permissions, provenance, LICENSE and THIRD_PARTY_NOTICES.md. Add rejection tests and request independent review. |
| Product UI | Contribute in the owning product repository. Keep product data out of the harness. |

Run offline from a clean checkout with Git, Python 3, Bash and GNU Make.

```sh
make quickstart
python3 -B -m unittest discover -s tests
python3 -B -m unittest discover -s evals
for test in tests/*.sh; do bash "$test" || exit 1; done
git diff --check
```

Report observed checks and anything unverified. Live OpenCode checks can reload the service. Keep them separate.
