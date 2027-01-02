# ai-dev-harness in Claude Code (local)

[Español](claude.es.md) · [Usage guide](../README.md)

The adapter reuses the shared rules from `AGENTS.md`, six skills with references,
and three roles without relying on Codex or OpenCode. Claude Code must be
installed and configured separately. These commands only work with local files;
they do not launch Claude or consume tokens.

## Install and verify

Review the origin and full commit of the harness checkout (Git, Bash, GNU Make
and Python 3). Try a temporary profile first; it is removed after verification.
Codex remains the default client.

```sh
rev=$(git rev-parse HEAD)
make quickstart CLIENT=claude
make preview CLIENT=claude PROFILE="$HOME" REVISION="$rev"
make install CLIENT=claude PROFILE="$HOME" REVISION="$rev" APPLY=1
make verify CLIENT=claude PROFILE="$HOME" REVISION="$rev"
make profile-doctor CLIENT=claude PROFILE="$HOME" REVISION="$rev"
```

Only `make install` with `APPLY=1` writes into your profile in the example.
It installs 17 revision-bound files in `PROFILE/.claude`: `CLAUDE.md` (shared
rules), `skills/` (the same six as Codex, including other clients' unused
metadata) and `agents/` (native Markdown profiles). It does not change settings,
credentials, local rules, other profiles or projects. Pins predating the adapter,
different files, extra skill files, and symlinks in managed paths are rejected.
If you already have a CLAUDE.md, keep it and use an isolated root or review the
manual integration.

For a project with `.harness-lock.json` and `AGENTS.md`, pass
`PROJECT=/path/to/project` instead of `REVISION`. Read the [common project
contract](codex.md#project-files). Existing pinned Codex guide links in AGENTS.md
remain unchanged. Claude Code v2.1.277 and later can load AGENTS.md as a fallback
when no applicable CLAUDE.md exists. Verify this with `/memory`: instructions
in parent directories, CLAUDE.local.md and client configuration can change
what loads. For older clients or if
it does not load, manually integrate `@AGENTS.md` in its existing
`CLAUDE.md` without removing the current instructions. Do not duplicate rules.
The installer only handles `PROFILE/.claude`. For an isolated trial, set
`CLAUDE_CONFIG_DIR=<profile>/.claude` when launching the reviewed client.
A different configured directory is not auto-discovered.

## Check the live session

After installation, open a fresh compatible client session and check effective
instructions with `/memory`, available skills and agent names. In particular,
check name collisions (Claude may already include `code-review`) and local
rules. A name list does not prove origin: identify the managed path, explicitly
invoke the reviewed skill and confirm actual use. Run the CLI diagnostic with
observed lists and `--strict`, without inferring activation from installation:

```sh
python3 -B scripts/harness.py doctor --client claude --revision "$rev" --home "$HOME" \
  --visible-skills ship-change,tdd,diagnosing-bugs,codebase-design,code-review,verification \
  --visible-agents developer,reviewer,janitor --strict
```

- `developer` implements and tests with authorized client tools.
- `reviewer` has only read, search and file-list tools. Provide the diff and
  commits as input. Verify in a live session that it cannot edit or delegate.
- `janitor` proposes an inventory; the main session executes cleanup only
  after checking it and receiving explicit confirmation.

The first pilot tests files and declared permissions, not Claude's runtime.
It does not enable permission bypass, hooks or automated merging. The JSON
catalog v1 still documents Codex and OpenCode, not Claude. Optional skill
bundles, extending the catalog, assisted updates and Claude Code in the cloud
are outside this pilot: the local personal profile does not automatically load
in Cloud/Cowork sessions. Manual use of the shared skills remains
available without a specific client.

The offline [Guard and QA](guard-qa.md), [merge-ready](merge-ready.md) and
[thread-watch](thread-watch.md) checks can be used from the reviewed checkout.
The Guard hook adapter needs separate configuration and acceptance; it is not
installed or enabled by the Claude profile. Check actual blocked operations
in a live session and preserve client restrictions.

Official documentation: [instructions](https://code.claude.com/docs/en/memory),
[skills](https://code.claude.com/docs/en/skills),
[subagents](https://code.claude.com/docs/en/sub-agents).
