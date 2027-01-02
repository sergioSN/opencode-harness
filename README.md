# ai-dev-harness

[Español](README.es.md) · [Codex](docs/codex.md) · [Claude Code](docs/claude.md) · [OpenCode](NOTES.md#opencode-setup-guide)

A reusable workflow for AI coding agents to implement, test and review changes in Codex, OpenCode and Claude Code (local pilot).

If you switch between repositories or work with several agents, you can share a review process while keeping each project's commands and constraints in its own `AGENTS.md`.

<a name="cómo-se-trabaja-con-el-arnés"></a>
<a name="whats-included"></a>
<a name="qué-contiene"></a>
<a name="opencode-and-codex-agents"></a>
<a name="agentes-de-opencode-y-codex"></a>
<a name="code-quality-and-dependencies"></a>

## How it works

**Example.** Search loses its filter when navigating back. Ask `developer` for a failing test and a minimal fix. Have `reviewer` inspect the diff without editing, then rerun the project checks. After merging, `janitor` can propose cleanup subject to confirmation.

| Included skills | When to use them |
| --- | --- |
| `diagnosing-bugs` · `tdd` | Isolate a cause and make progress with small tests |
| `codebase-design` · `ship-change` | Review interfaces and coordinate delivery with full SDD |
| `code-review` · `verification` | Catch regressions and check results before claiming completion |

Fix clear issues directly. Review a short plan for everyday work. Use [full SDD](skills/ship-change/SKILL.md) for critical risks, coordinated changes or explicit requests. OpenCode’s `/ship` adapts to risk. Request full SDD in `/ship` or explicitly invoke `ship-change` even for a typo.

For non-trivial changes, consolidate decisions at the initial plan review and leave only outstanding human checks for the final review. Request an independent, read-only second opinion for high-risk changes or conflicting findings; never pretend one is available if it is not.

| Optional check from the reviewed checkout | What it checks offline |
| --- | --- |
| `make guard` / `make quality-gate` | [Operation policy and quality evidence](docs/guard-qa.md), including SAST if already configured. |
| `make merge-ready` | [Integration candidate](docs/merge-ready.md) bound to the SHA and required checks; never merges. |
| `make thread-watch` / `make thread-watch-demo` | [Bounded recovery](docs/thread-watch.md); the host must verify and reserve the resume. |

These checks require evidence from a trusted host. They neither authorize nor execute effects, install hooks, start models, resume live sessions or enable deployment. A new pin does not prove client activation.

<a name="instalar"></a>
<a name="local-codex-and-codex-cloud"></a>
<a name="codex-local-y-codex-cloud"></a>
<a name="opencode-and-openchamber"></a>
<a name="opencode-y-openchamber"></a>

## Install

On Linux or WSL with Git, Bash, GNU Make and Python 3, review the checkout before running the trial.

```sh
git clone https://github.com/sergioSN/ai-dev-harness.git
cd ai-dev-harness
make quickstart
make help
```

The trial installs, verifies and diagnoses a temporary profile, then removes it. Your active profile stays unchanged. Run `make docs` to locate the guides.

| Environment | Next step |
| --- | --- |
| [Local Codex and Windows](docs/codex.md#install-locally) | Preview with `make preview PROFILE="$HOME" REVISION="$(git rev-parse HEAD)"`. |
| [Codex Cloud](docs/codex.md#project-files) | Pin a commit per project. Verify the profile at task startup. |
| [Claude Code](docs/claude.md) | Try a local profile with `make quickstart CLIENT=claude`; verify the live session separately. |
| [OpenCode](NOTES.md#opencode-setup-guide) | Review [the configuration](opencode.jsonc). `make setup` changes global links and installs tools. |
| [OpenChamber](NOTES.md#launch-opencode-and-openchamber) | Use the connected OpenCode catalog. |

[Profile diagnostics](docs/codex.md#project-diagnostics) compare installed files with the project pin. Check visibility in the client and actual use in the session. Installation cannot prove activation.

<a name="check-and-update-a-project"></a>
<a name="comprobar-y-actualizar-el-arnés-de-un-proyecto"></a>
<a name="launch-opencode-and-openchamber"></a>
<a name="uso-de-los-lanzadores-de-opencode-y-openchamber"></a>
<a name="copy-sessions-between-wsl-and-windows"></a>
<a name="sincronizar-copias-de-sesiones-wslwindows"></a>
<a name="troubleshooting"></a>
<a name="si-algo-falla"></a>
<a name="optional-skills-for-other-projects"></a>
<a name="skills-opcionales-para-otros-proyectos"></a>

## Guides

[Updates](docs/codex.md#preview-the-update) · [Launchers](NOTES.md#launch-opencode-and-openchamber) · [Session copies](NOTES.md#copy-sessions-between-wsl-and-windows) · [Troubleshooting](NOTES.md#troubleshooting) · [Routine limits](docs/routine-policy.md)

**Optional skills.** The harness works without external skills. Explore [improve-codebase-architecture](https://github.com/mattpocock/skills) for architecture, [Impeccable](https://github.com/pbakaus/impeccable) for UI consistency and [Hallmark](https://github.com/Nutlope/hallmark/tree/04977e15f3dfd6ee4b74c887dac3eb52665d6c92/skills/hallmark) for new pages. [Design examples](NOTES.md#hallmark)

Use `make catalog` to compare [skill recommendations](docs/skill-catalog.md) offline. [Optional text bundles](docs/skill-bundle.md) have a separate review.

## Contributing

See [which files, guides and tests to update](CONTRIBUTING.md) for each change.

<a name="notes"></a>
<a name="notas"></a>
<a name="license"></a>
<a name="licencia"></a>
<a name="troubleshoot-codex"></a>
<a name="troubleshoot-opencode-and-openchamber"></a>
<a name="codex-local-y-codex-cloud-1"></a>
<a name="opencode-y-openchamber-1"></a>

[MIT license](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)
