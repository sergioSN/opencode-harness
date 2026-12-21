# Operating notes

[Español](NOTAS.md) · [Setup and usage](README.md) · [Codex guide](docs/codex.md)

This guide explains how the OpenCode v2 configuration works and how to diagnose the problems that prompted these checks.

## Linked configuration

`make link` creates five symlinks under `~/.config/opencode/` pointing back to this checkout. Check the active paths with `opencode debug paths` and inspect the links with `bash scripts/link.sh --check`.

| Repository path | Destination in the profile | Purpose |
| --- | --- | --- |
| `opencode.jsonc` | `opencode.jsonc` | Plugins and MCP servers |
| `AGENTS.md` | `AGENTS.md` | Global instructions |
| `agents/` | `agents/` | Agent profiles |
| `skills/` | `skills/` | Skills |
| `commands/` | `commands/` | Slash commands |

Keep `service.json` outside the repository. It contains the service password in plain text. OpenCode v2 still recognizes the legacy singular `command/` directory. Use `commands/` for new files.

### Edit the configuration

Edit [opencode.jsonc](opencode.jsonc) in the checkout. Commands such as `opencode plugin add` and `opencode mcp add` can serialize the entire configuration, losing comments. A tool that replaces the symlink with a regular file also disconnects the active configuration from Git. Run `make check` to diagnose this.

- **Plugins** are code that runs in OpenCode. Declare them in the `plugins` array.
- **MCP servers** expose tools. In v2 they live under `mcp.servers` and use the `disabled` flag.
- **Skills** are Markdown instructions that the model loads as needed. OpenCode discovers standard locations and supports additional paths in `skills`.

### Make targets

| Target | Effect |
| --- | --- |
| `make setup` | Links the profile, creates the compatibility link, installs the CodeGraph CLI and runs checks. |
| `make context7` | Checks the remote Context7 MCP server. |
| `make context7-cli` | Installs the optional Context7 CLI for terminal use. |
| `make codegraph` | Installs the CodeGraph CLI. Run `codegraph init` in each project you want to index. |
| `make codegraph-snippet` | Prints the configuration CodeGraph would write. |
| `make compat` | Creates a link at the previous checkout path for older Makefiles. |
| `make upgrade` | Requests plugin updates, then checks OpenCode and OpenChamber. |
| `make doctor` | Runs `make check` and prints paths, MCP status and server instances. |

[The check script](scripts/check.sh) asks OpenCode to parse the configuration and report its active agents, skills, plugins and MCP servers. It checks permission ordering and may reload or restart a stale background service. For a read-only check of installed files, see [project diagnostics](docs/codex.md#project-diagnostics).

The Desktop launcher writes a single shared file at `%USERPROFILE%\.local\bin\openchamber-desktop-wsl.bat`. Its `PROJECT_DIR` belongs to the most recent `make openchamber-desktop` invocation.

## Project rules and reviews

The agent reads the project's `AGENTS.md` and checks files such as `Makefile` and `package.json` before choosing commands. For example, `make test` and `npm run test:unit` may run different suites. Keep branch policy, deployment constraints and project-specific checks in the project's instructions.

The [ship-change workflow](skills/ship-change/SKILL.md) includes six checks drawn from earlier reviews.

1. Give each deferred finding a task or record why it was declined.
2. Check outstanding risks before starting the next task.
3. Treat documentation that contradicts project instructions as a defect.
4. Reproduce the failure before relying on a passing regression test.
5. Support size and performance claims with measurements.
6. Record questions for the product owner separately in the progress log.

## Updates

The web and desktop launchers run [upgrade.sh](scripts/upgrade.sh) before startup unless you set `SKIP_UPGRADE=1`. By default the script checks at most once every 24 hours. An unavailable registry or a permissions error produces a warning and lets startup continue.

The updater avoids automatic major upgrades because a change to the Desktop bridge can break its connection to the WSL server. It checks OpenCode tags to avoid downgrading an installed v2 build when GitHub's latest stable release still points at v1. The Web UI is installed under the configured npm prefix, normally `~/.local`. Using a different global prefix can leave two installations on your path.

```sh
bash scripts/upgrade.sh --check --force  # Report available versions without installing
make upgrade                            # Update plugins and run the normal version check
make upgrade UPGRADE_FLAGS=--force       # Ignore the cooldown
make upgrade UPGRADE_FLAGS="--force --allow-major" # Allow a major change after review
```

Use the script directly for a preview. The Make target calls `opencode plugin update` before passing flags to the script. Even a preview restarts the 24-hour cooldown. Use `--force` if you want to update immediately after reviewing the result. Add `--allow-major` only if you accept a major upgrade.

## Eight OpenCode troubleshooting rules

### 1. Check where skills are loaded

`make link` exposes [skills/](skills/) at `~/.config/opencode/skills`. Each skill has a tracked directory and a `SKILL.md` with a description. The checks verify the required IDs. Personal skills under `~/.agents/skills/` may also appear in the catalog.

The [Matt Pocock catalog](https://github.com/mattpocock/skills) offers additional skills such as `improve-codebase-architecture`, `triage` and `retro`. [Impeccable](https://github.com/pbakaus/impeccable) covers UI work. Both are optional. The local skills suffice for `make setup`, `make check` and `/ship`.

### 2. Keep the CodeGraph configuration in Git

Running `codegraph install` may replace the symlink at `~/.config/opencode/opencode.jsonc`. The older snippet also used the v1 keys `mcp` and `enabled`. Inspect what your version generates with `make codegraph-snippet`. The harness installs only the CLI and keeps a v2 declaration in `mcp.servers`.

### 3. Check the background service

`opencode mcp list`, `opencode plugin list` and `opencode debug agents` query a background service with a snapshot of the configuration. Files on disk can be newer than that snapshot.

- A service starting on demand can briefly return an empty catalog. Wait a few seconds and check again.
- If only built-in agents appear and MCP servers are missing, try `opencode reload`.
- If the catalog stays empty after a reload, check the service process and restart the affected instance. Use `make check` to inspect what OpenCode sees.

### 4. Use the right server check

OpenChamber has a `/health` endpoint. OpenCode can return the web application HTML at the same path. The [OpenCode launcher](scripts/opencode-serve.sh) waits for the server to report its password. The API requires authentication and otherwise returns HTTP 401.

`opencode pair` creates short-lived, single-use links to the background service. That pairing does not select a specific `PROJECT`.

### 5. Verify session directories before cleanup

The `directory` field in `opencode session list --format json` can contain a mix of a Linux path and a Windows UNC path. Compare canonical paths for equality. Substring matches can select sessions from another worktree. Windows and WSL maintain separate session stores with different IDs. See [session copies](README.md#copy-sessions-between-wsl-and-windows).

### 6. Parse JSON structurally

[check-perms.py](scripts/check-perms.py) reads JSON with Python and checks permissions within each agent's list. Removing spaces changes the pattern `"git *"`. Searching an entire JSON blob can mix rules from two agents. Byte offsets also differ from character offsets for accented text.

In shell messages, escape literal backticks inside double quotes or use single quotes to avoid accidental command substitution.

### 7. Check the non-interactive WSL path

A non-interactive shell may omit `~/.local/bin` and `~/.opencode/bin`. The Makefile sets its own `PATH` and npm prefix. The Windows Desktop launcher also sets `OPENCODE_BINARY` explicitly because the WSL command may skip `~/.bashrc`. Verify that path if Desktop reports `Unable to locate the opencode CLI on PATH`.

### 8. Put the specific permission last

OpenCode applies the last matching permission. The [reviewer](agents/reviewer.md) denies shell commands first, then allows two exact diff queries. A broad `git *` rule would also allow changes to the index and branches. The first exception below disables automatic index refresh when only a file's timestamp has changed.

```yaml
- action: shell
  resource: "*"
  effect: deny
- action: shell
  resource: "git --no-pager -c diff.autoRefreshIndex=false diff --no-ext-diff --no-textconv"
  effect: allow
```

Reversing the rules blocks `git diff` too. A broad read allowance at the end could override OpenCode's protection for `.env` files. The reviewer keeps the default read protections.
