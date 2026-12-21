# ai-de-harness

[Español](README.es.md) · [Install](#install) · [Codex guide](docs/codex.md) · [Operating notes](NOTES.md)

Share a development workflow across projects in **OpenCode**, **Codex locally** and **Codex Cloud**. This repository provides agent profiles, instructions and six skills for implementing and reviewing changes. It also includes OpenChamber launchers for OpenCode users.

Choose the [OpenCode setup](#opencode-and-openchamber) or the [Codex adapter](#local-codex-and-codex-cloud). You can use either independently. Some agent instructions, script messages and historical project records are in Spanish. The guides below cover setup and troubleshooting in English.

<a name="cómo-se-trabaja-con-el-arnés"></a>

## How it works

For a bug fix, the agent reads your project's `AGENTS.md`, finds the test command, reproduces the failure and checks the fix. For larger changes, the `ship-change` skill organizes a specification, plan, tasks and review. In OpenCode, run `/ship <feature>`. In Codex, try “Use the `ship-change` skill for this change.”

<a name="qué-contiene"></a>

## What's included

| Component | Where to find it |
| --- | --- |
| Shared development rules and repository conventions | [AGENTS.md](AGENTS.md) |
| Testing, diagnosis, design, review, verification and delivery guides | [skills/](skills/) |
| Agent profiles | [OpenCode](agents/) · [Codex](codex/agents/) |
| OpenCode `/ship` command | [commands/ship.md](commands/ship.md) |
| OpenCode plugins and MCP servers | [opencode.jsonc](opencode.jsonc) |
| Launchers, setup and maintenance | [Makefile](Makefile) and [scripts/](scripts/) |
| Codex installation and per-project updates | [Local and Cloud guide](docs/codex.md) |

<a name="agentes-de-opencode-y-codex"></a>

### OpenCode and Codex agents

OpenCode reads Markdown profiles. The Codex adapter installs the corresponding TOML profiles.

| Agent | Role |
| --- | --- |
| `developer` | Writes tests, implements the change, refactors once tests pass, updates documentation and verifies the result. |
| `reviewer` | Reviews the change and any fixes for bugs, duplication, unclear names, missing tests and unsupported claims. **Read-only.** |
| `janitor` | Identifies merged branches and worktrees that can be removed and requests confirmation before cleanup. In OpenCode it can also clean up associated sessions. |

Keep project-specific commands, business rules and restrictions in the project's own `AGENTS.md`. Agents read that file and the project's build files to identify the right checks and explain where they found them.

### Code quality and dependencies

At the start of each development task, the agent follows [verification](skills/verification/SKILL.md#dependency-maintenance) to check for newer versions and known advisories separately. If a source is unavailable, the agent reports what remains unverified. Authorized updates are tested in separate changes. The harness does not enable bots or schedule periodic jobs.

With [code-review](skills/code-review/SKILL.md), the reviewer compares new logic with existing code. For example, if a new shipping calculation duplicates a rate already defined in a function, `reviewer` points to both locations. The `developer` reuses that function, reruns the same tests and returns the change for review. A review-only request ends with the findings and leaves files untouched.

<a name="instalar"></a>

## Install

<a name="opencode-y-openchamber"></a>

### OpenCode and OpenChamber

Use WSL, Linux or macOS with GNU tools. You'll need **OpenCode v2** on your `PATH`, Bash, Make, Git, Python 3, Node.js and npm. Review [the configuration](opencode.jsonc) and [the five paths it links](NOTES.md#linked-configuration) before running setup. It changes your global OpenCode profile under `~/.config/opencode/`.

> **Claude Code.** The configuration pins `@openchamber/opencode-claude@1.4.1`. The [npm deprecation notice](https://www.npmjs.com/package/@openchamber/opencode-claude) reports native Claude Code support in OpenCode 2.2.3 and later. Check your OpenCode version and provider settings before using the integration.

```sh
git clone https://github.com/sergioSN/opencode-harness.git
cd opencode-harness
mkdir -p "$HOME/projects"  # Parent of the compatibility link
make setup                 # Link the configuration, install CodeGraph and check OpenCode
make check                 # Repeat the check against the running service
```

Keep the checkout in a stable location. Older project Makefiles may look for it at `~/projects/_openchamber`. The `compat` step creates a link there if the path is available. See [operating notes](NOTES.md) for what each target changes.

To use OpenChamber, install its web UI with `npm --prefix ~/.local i -g @openchamber/web`. The desktop launcher also needs WSL and OpenChamber Desktop installed on **Windows**. OpenCode agents work independently of these optional launchers.

<a name="codex-local-y-codex-cloud"></a>

### Local Codex and Codex Cloud

The adapter installs the shared rules, six skills and the three agent profiles. Choose the instructions for your environment.

- **Local Codex** — [install a reviewed revision](docs/codex.md#install-locally), open a new session and ask Codex to delegate a diff review to `reviewer`.
- **Codex Cloud** — [pin a revision in your project](docs/codex.md#project-files), prepare the environment and [verify it at the start of each task](docs/codex.md#start-each-codex-cloud-task).

<a name="comprobar-y-actualizar-el-arnés-de-un-proyecto"></a>

## Check and update a project

From this checkout, set `PROJECT` to the root of a project containing `.harness-lock.json`. The first example includes a check for Node.js.

```sh
python3 scripts/harness.py doctor --project "$PROJECT" --require node
python3 scripts/harness.py doctor --project "$PROJECT" --client opencode
```

The first command checks the local or Cloud Codex profile. The second inspects OpenCode links and files without contacting or restarting its service. Both compare the installed profile with the project's pinned revision without writing or downloading files. See [project diagnostics](docs/codex.md#project-diagnostics) to check which skills and agents are visible.

Set `NEW_REVISION` to the full commit SHA you reviewed to preview an update.

```sh
python3 scripts/harness.py update --project "$PROJECT" --to "$NEW_REVISION"
```

The preview shows the pin change, affected guide links and differences between Codex profiles. Follow the [assisted update guide](docs/codex.md#preview-the-update) to create a reversible patch and try the profile in isolation.

<a name="uso-de-los-lanzadores-de-opencode-y-openchamber"></a>

## Launch OpenCode and OpenChamber

Set `PROJECT` to an existing project directory. Run the desired command from the harness checkout.

```sh
make opencode            PROJECT="$PROJECT"  # Terminal UI
make opencode-web        PROJECT="$PROJECT"  # OpenCode web UI on port 4096
make openchamber-web     PROJECT="$PROJECT"  # OpenChamber web UI on port 3001
make status                                  # List running servers
make stop                                    # Stop both servers
```

**Save your work in every OpenChamber Desktop window before launching from WSL.** The Windows launcher force-closes existing OpenChamber processes. Check that WSL can find `cmd.exe` and pass your current `PATH` to Make so the launcher can reach it.

```sh
command -v cmd.exe && make openchamber-desktop PROJECT="$PROJECT" PATH="$PATH"
```

The `desktop` and `web` aliases also require `PROJECT`. The web and desktop launchers check for updates on startup. Add `SKIP_UPGRADE=1` to skip the check.

**Keep the password printed by `make opencode-web` private.** The OpenCode server requires authentication. A browser without the password may show a blank page because the API returns HTTP 401.

<a name="sincronizar-copias-de-sesiones-wslwindows"></a>

### Copy sessions between WSL and Windows

Run these commands from Ubuntu on WSL with OpenCode v2 and its local service available on both systems. You'll need Python 3, WSL interoperability, Windows PowerShell and `wslpath`. Start with the preview.

```sh
make sync-sessions                    # Preview both directions
make sync-sessions APPLY=1            # Copy in both directions
make sync-sessions APPLY=1 DIRECTION=wsl-to-windows
make sync-sessions APPLY=1 DIRECTION=windows-to-wsl
```

The tool reads full exports through the local HTTP APIs. A PowerShell bridge reaches Windows from WSL. It imports parents before children and assigns each new copy its own deterministic ID. Repeated runs skip existing copies. It never overwrites a session or propagates deletions. If both the source and its last copy have changed, it records a conflict and leaves that version alone. Copies do not travel back as new source sessions.

The tool verifies existing directories and uses `wslpath` to translate Linux paths, WSL UNC paths and mounted drives. It skips any location it cannot map and validate. Arbitrary project root mappings are unsupported.

The private manifest at `~/.local/state/opencode/session-sync.json` stores IDs and SHA-256 hashes of exports. It excludes messages. The preview imports nothing and writes no manifest. Avoid concurrent runs. Error reports exclude conversation bodies and credentials.

Transfers to Windows use a private temporary JSON file in WSL to stay within the Windows argument limit. The request normally removes the file when it closes. An abrupt termination can leave it in the temporary directory. Service connection details come from `~/.local/state/opencode/service.json` and the equivalent Windows profile file. Sessions stay between the two local services. The tool does not send them to RuleSync or any external service.

<a name="skills-opcionales-para-otros-proyectos"></a>

## Optional skills for other projects

The harness works without external skills. OpenCode discovers the six skills in this repository. The Codex adapter installs the same six locally and in Cloud. These optional catalogs can complement them.

| Catalog | When to use it |
| --- | --- |
| [Matt Pocock — Skills for Real Engineers](https://github.com/mattpocock/skills) | Additional skills such as `improve-codebase-architecture`, `triage` and `retro`. This repository already includes local adaptations for testing, diagnosis, module design, review and verification. |
| [Impeccable](https://github.com/pbakaus/impeccable) | UI design, critique and accessibility reviews for projects with a user interface. |

Neither `make setup` nor `make check` installs or requires these catalogs.

<a name="si-algo-falla"></a>

## Troubleshooting

<a name="codex-local-y-codex-cloud-1"></a>

### Troubleshoot Codex

If a skill or agent is missing, run the [profile verification](docs/codex.md#project-diagnostics). Open a fresh local session after installation. In Cloud, inspect the task's available agents and follow the [startup steps](docs/codex.md#start-each-codex-cloud-task) when a skill is missing from the catalog.

<a name="opencode-y-openchamber-1"></a>

### Troubleshoot OpenCode and OpenChamber

Run `make check` to see what the OpenCode service has loaded.

| Symptom | What to check |
| --- | --- |
| OpenCode web shows a blank page | Use the password printed by the launcher. |
| `openchamber: not found` | Check the launcher's `PATH` and npm installation prefix. |
| `Unable to locate the opencode CLI` | Check `OPENCODE_BINARY` in the Desktop launcher. |
| Desktop shows no WSL sessions | Check whether it started its own Windows server. |
| `[ipc] rejected ... from non-local origin` | Check that Desktop loaded its bundled UI. |
| The UI and server versions differ | Review [upgrade behavior](NOTES.md#updates) and check both installations before allowing a major upgrade. |

Inspect the last 30 log lines from Windows PowerShell.

```sh
wsl -d Ubuntu -e tail -n 30 /tmp/openchamber-serve.log
wsl -d Ubuntu -e tail -n 30 /tmp/opencode-serve/4096.log
```

<a name="notas"></a>

## Notes

[Operating notes](NOTES.md) explain the linked configuration, permissions, updates and eight OpenCode troubleshooting rules. In particular, `opencode debug agents` queries a background service that can still have an older configuration in memory.

<a name="licencia"></a>

## License

[MIT license](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)
