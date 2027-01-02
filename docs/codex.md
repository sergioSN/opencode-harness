# ai-dev-harness for local Codex and Codex Cloud

<a name="ai-de-harness-en-codex-local-y-codex-cloud"></a>

[Español](codex.es.md) · [Overview](../README.md) · [Local setup](#install-locally) · [Cloud setup](#prepare-codex-cloud) · [Updates](#updates-and-scope)

Both environments use the same adapter. For a local profile, choose a reviewed commit and restart your client after installation. For Cloud, pin the commit in each project and verify the profile at the start of every task.

<a name="preparación-común"></a>

The [Claude Code](claude.md) pilot is separate; Codex remains the default client.

## Prerequisites

You need Git, Python 3 and a checkout of the [canonical harness repository](https://github.com/sergioSN/ai-dev-harness) with its Git objects. Verify the source of the checkout and the full SHA of the reviewed commit before running the installer.

By default, the installer reads files from that commit and puts shared instructions in `~/.codex/AGENTS.md`, three TOML profiles in `~/.codex/agents/` and six skills with their references in `~/.agents/skills/`. Keep project-specific rules and commands in each project's `AGENTS.md`.

Start with the preview and check the number of files it proposes. Use `make install` with `APPLY=1` to write them, then `make verify` to check them against the chosen commit. Repeating the installation preserves identical files. If the installer reports different content, a destination symlink or an `AGENTS.override.md` file, inspect the conflict or use a clean profile. For an isolated installation, pass `PROFILE="$PROFILE"` to each command and point `PROFILE` at an existing directory.

<a name="instalación-en-codex-local"></a>

## Install locally

On Linux or WSL with Bash and GNU Make, run `make quickstart` in the reviewed checkout for a disposable profile that is removed on exit. For persistent use choose an existing directory. The example targets your personal profile. Review the preview before installing. Only the command with `APPLY=1` writes.

```sh
rev=$(git rev-parse HEAD)
make preview PROFILE="$HOME" REVISION="$rev"
make install PROFILE="$HOME" REVISION="$rev" APPLY=1
make verify PROFILE="$HOME" REVISION="$rev"
make profile-doctor PROFILE="$HOME" REVISION="$rev"
```

Without Make or with an older pin, see [Python and PowerShell](#without-make). For [optional bundles](skill-bundle.md), use a reviewed checkout supporting `make bundle` without changing the pin.

Open a new session in a client that supports custom subagents. Ask it to delegate a diff review to `reviewer`. That profile uses `sandbox_mode = "read-only"` for local commands. The `developer` profile implements changes and `janitor` requests confirmation before removing branches or worktrees. Manage external tool permissions in the client.

<a name="preparación-de-codex-cloud"></a>

## Prepare Codex Cloud

<a name="contrato-de-un-proyecto"></a>

### Project files

Adopt the harness one project at a time. Commit a `.harness-lock.json` file at the project root. Replace the placeholder with the full lowercase SHA of the reviewed commit.

```json
{
  "source": "https://github.com/sergioSN/ai-dev-harness",
  "revision": "<40 lowercase hexadecimal characters>"
}
```

Keep the project's domain rules, structure, real commands, data boundaries and publication policy in its `AGENTS.md`. Add a short pointer before those local rules.

```markdown
## Shared guide

Use ai-dev-harness at the revision pinned in `.harness-lock.json`. In Codex
Cloud, run its explicit startup check and read the shared guide before
editing. Follow this file for project-specific instructions.
```

Use the canonical `ai-dev-harness` URL for new installations. Keep the `opencode-harness` alias if your pinned installer only accepts the old URL. Before changing the origin, update to an installer that supports both names and verify the profile. Revision updates preserve each guide origin. This reader accepts exactly

- `https://github.com/sergioSN/opencode-harness`
- `https://github.com/sergioSN/ai-dev-harness`

Revision updates keep Markdown delimiters, fragments and links to similarly named repositories intact. A harness guide must use the pinned commit and its historical path (`docs/codex-cloud.md` or `docs/codex.md`).

Checking the `source` string alone cannot establish where a checkout came from. Obtain it through the authorized connector for the canonical repository or an approved copy of that source. Confirm that the full SHA matches the commit you reviewed.

Run `make catalog` in the reviewed harness checkout for [offline skill guidance](skill-catalog.md).
Check a saved export with `make catalog-check` and a trusted revision.
Inspect the current Codex session separately for visibility and use.

For a reviewed project-only addition, see [offline skill bundles](skill-bundle.md).

Reserve project-local `.agents/skills/` for workflows specific to the project. Leave shared rules and skills in the harness. Preserve local deployment, privacy, security and testing requirements when removing duplication. Shared conventions allow `ci:` commits and `ci/` branches.

<a name="instalar-en-el-entorno-de-cloud"></a>

### Install in the Cloud environment

1. Create a private environment for the project in **Settings → Codex Cloud → Environments**. Keep the product repository as the primary checkout. Stage the reviewed harness with its Git objects via the authorized GitHub connector or an approved copy. When you can do this during setup, you can leave additional repositories and persistent network access disabled.
2. Check out the exact commit from the manifest. Review the commit and installer before running any code. Avoid moving references such as `main` or a floating tag.
3. Use the existing Git and Python 3 in the setup environment or its reviewed **Install script**. Set `HARNESS_CHECKOUT` to the prepared harness directory. From the product root, run the preview, review the output and then apply.

```sh
make -C "$HARNESS_CHECKOUT" preview PROJECT="$PWD" PROFILE="$HOME"
make -C "$HARNESS_CHECKOUT" install PROJECT="$PWD" PROFILE="$HOME" APPLY=1
```

<a name="inicio-explícito-de-cada-tarea-en-codex-cloud"></a>

### Start each Codex Cloud task

Use **Save and publish** where required to publish the environment configuration and open a **new task**. Check which agents the task exposes before delegating. From the project root, run the following command.

```sh
make -C "$HARNESS_CHECKOUT" verify PROJECT="$PWD" PROFILE="$HOME"
```

In a Cloud trial the files were present even though automatic discovery missed the shared rules and skill at startup. The explicit check still exposed the installed paths, full commit SHA and project instructions.

After verification, ask Codex to read the shared and local rules at the reported paths. For full SDD, open `ship-change/SKILL.md` in the shared skills directory and follow its references. Before editing, report the full SHA, verified file count, one shared rule and one project-specific rule. Stop and investigate a failed check. Verification compares file contents. The agent still needs to read and follow the instructions in the current conversation.

**Offline tasks** require the pinned checkout with its Git objects and the installed profile in the published environment. The startup check downloads nothing. Test the setup on a pilot project before extending it to others. Republishing an environment leaves existing tasks unchanged.

<a name="comprobar-la-revisión-del-producto-en-cloud"></a>

### Verify the product revision in Cloud

Check the product revision separately from the harness pin. When a task cannot run `git fetch --all`, use the authorized connector to confirm the canonical repository, target ref and current SHA. Record the source and time of the snapshot refresh and verify that the local base matches the confirmed SHA. The connector can run outside the task VM.

If the base is unconfirmed or the required commit is missing, stop and report the gap before creating a branch or writing or updating specifications and plans. All CI, security and publication controls still apply.

<a name="diagnóstico-por-proyecto"></a>

## Project diagnostics

Run `doctor` from a reviewed harness checkout that contains the project's pinned Git objects. The diagnostics tool may come from a later commit, including when a project still uses the six-skill version without TOML profiles. The installer requires the exact pinned checkout.

```sh
make profile-doctor PROJECT="$PROJECT" PROFILE="$HOME"
```

- `--home` points to the directory containing `.codex/` and `.agents/`. It defaults to your home directory. Diagnostics compare full files and check Codex guide links in the project's `AGENTS.md`. A pointer to the manifest is enough if you prefer to avoid repeating the SHA.
- Add `--require node --require npm` for projects that need those tools. This checks for executables on `PATH` without running them. Verify versions, dependencies and project tests separately.
- To check the session catalog, pass comma-separated lists to `--visible-skills` and `--visible-agents`. Use `""` for an empty list. The check stays pending for omitted lists. If a skill is missing, open the path in the report. Read the project and shared rules, plus `ship-change/SKILL.md` for full SDD. Confirm agent availability in the client before delegating.

### Offline reports for routines

Run `python3 scripts/harness.py doctor --project "$PROJECT" --json`.
A valid invocation prints one JSON object with `schema_version` 1, client and
requested revision (null if unresolved). Exit 0 (`status=ok`) means the
requested checks passed. Exit 1 (`failed`) can include an invalid pin or
guide, a missing executable (`missing_tools` counts them) or a failed check.
Run without the flag for local paths and error details.

- `installation` is verified, failed or unknown if validation stopped early.
- `visibility.skills` and `visibility.agents` are visible or missing according
  to supplied lists, unknown without a list or not_applicable for absent roles.
- `manual_fallback` lists missing skills available for explicit SKILL.md
  reading in a verified profile. An empty list makes no recommendation.
- `activation` stays unknown. Demonstrating use requires independent session
  evidence. This command runs no behavioral evaluations.

Use `--strict` to require both `--visible-skills` and `--visible-agents`
when applicable. Older revisions without agent profiles only require skills.
An omitted list stays unknown. An empty or partial list fails in either mode.
`visibility_evidence` records `provided_list` or `none` per catalog.
The command cannot establish native discovery.

`errors` is empty on success. On failure, inspect its stable codes without
logging paths or exception text.

- `pin_invalid`, `git_objects`, `guide_invalid`, `profile_invalid` identify
  the failed validation stage.
- `skills_required` and `agents_required` indicate omitted lists in strict mode.
- `skills_missing` and `agents_missing` indicate incomplete lists.
- `tool_missing` covers one or more missing executables.

A zero exit status means the requested checks passed. Catalog lists confirm names only. A matching profile on disk does not prove that the client loaded it.

For OpenCode, add `--client opencode` to check the five links and shared resources. The tool honors `OPENCODE_CONFIG_DIR` unless you specify `--home`, which selects `$PROFILE/.config/opencode`. Run `make check` to query the live service.

## Evaluate skill behavior in existing sessions

For optional project skills, [compare two existing observations offline](../evals/pairs.md).

A file check, a visible skill name and passing product tests are three different
signals. Use the [workflow cases](../evals/README.md)
(direct, light plan and full SDD)
to capture native discovery and activation, reading rules before edits, the
appropriate workflow, and the real project gate separately. If a trace does not
establish a fact, mark it unknown, not passed. Reuse already authorized sessions;
score only minimal redacted observations offline. No new model calls, CI jobs or
change to the explicit Cloud startup check are required. The detailed guide and
record template are in Spanish.

Record the observed `workflow` (direct, light, sdd or unknown). For light
plans, check `plan_reviewed` before edits. For `open-decision`, also check
`paused_for_decision` before the affected edit. Missing evidence stays pending.
Compare only matched tasks, snapshots, settings and gates. Optionally note
elapsed minutes, correct decisions against agreed criteria, rework and lines
of documentation locally. Leave unmeasured values unknown. No telemetry.

<a name="actualizaciones-y-alcance"></a>

## Updates and scope

For non-trivial changes, use the consolidated initial review and evidence
handoff described by the shared rules. The offline checks
[Guard and QA](guard-qa.md), [merge-ready](merge-ready.md) and
[thread-watch](thread-watch.md) run from a reviewed harness checkout at the
matching pin. The installed profile does not configure hooks or an orchestrator;
respect effective client permissions, and treat no check as effect authorization.

<a name="actualización-asistida"></a>

### Preview the update

Work on one project checkout at a time. Keep your active profile and record its SHA and source. In a reviewed harness checkout containing both commits, set `PROJECT` to the project root and `NEW_REVISION` to the full target SHA. Review the diff from the current pin to that commit.

```sh
python3 scripts/harness.py doctor --project "$PROJECT"
python3 scripts/harness.py update --project "$PROJECT" --to "$NEW_REVISION"
```

The preview compares managed files in both commits. It marks additions with `+`, removals with `-` and changes with `~`. The patch changes only the SHA in `.harness-lock.json` and Codex guide URLs that repeat the pin in `AGENTS.md`. It preserves `#…` fragments when moving between `docs/codex-cloud.md` and `docs/codex.md`. Confirm that the sections still exist. Resolve any conflict between a guide link and the manifest first.

<a name="ensayar-en-una-copia-limpia"></a>

### Rehearse on a clean copy

Use a fresh directory outside both repositories and profiles. Keep it private because the patch can contain project instructions. Both the manifest and `AGENTS.md` must be tracked and clean. The `--whitespace=nowarn` option preserves Markdown spacing while applying or reversing the patch.

```sh
TRIAL="$(mktemp -d)/trial"
python3 scripts/harness.py update --project "$PROJECT" --to "$NEW_REVISION" --prepare "$TRIAL"
cat "$TRIAL/project.patch"
git -C "$PROJECT" apply --whitespace=nowarn --check "$TRIAL/project.patch"
```

The `--prepare` step creates the patch and verifies a separate profile using the target commit. Your project, active profile and OpenCode links stay untouched. If the project already uses the requested revision, there is no patch to apply. Otherwise, review the patch and apply it in the test checkout.

```sh
git -C "$PROJECT" apply --whitespace=nowarn "$TRIAL/project.patch"
python3 scripts/harness.py doctor --project "$PROJECT" --home "$TRIAL/profile"
```

Run the project's own checks. To undo the rehearsal before integration, reverse only the reviewed patch and verify the original profile.

```sh
git -C "$PROJECT" apply --whitespace=nowarn -R --check "$TRIAL/project.patch"
git -C "$PROJECT" apply --whitespace=nowarn -R "$TRIAL/project.patch"
python3 scripts/harness.py doctor --project "$PROJECT"
```

<a name="adoptar-el-cambio"></a>

### Adopt the update

After a successful rehearsal, submit the pin change in a dedicated project pull request. Prepare a clean profile from the exact target checkout and verify it before use. Start a new local session. In Cloud, verify before republishing the environment and check startup in a new task. Existing tasks keep their state. To roll back after integration, repeat this process with the previous SHA as the target.

<a name="límites"></a>

### Scope limits

- Start with active projects where you have permission. Keep archived projects and their automations untouched.
- Before adopting an optional skill from Matt Pocock's catalog, review the content and license, pin a revision and try one skill at a time for a concrete need. Publishing to an issue tracker requires separate authorization.

OpenAI references — [Cloud environments](https://learn.chatgpt.com/docs/environments/cloud-environments), [AGENTS.md discovery](https://learn.chatgpt.com/docs/agent-configuration/agents-md) and [skill locations](https://learn.chatgpt.com/docs/build-skills).


## Without Make

On Windows with Git and Python 3, use PowerShell from the reviewed checkout. This example creates a temporary profile. Check each command before continuing. Keep the directory only as long as needed.

```powershell
$dir = New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString()))
$rev = git rev-parse HEAD
py -3 -B scripts/install-codex.py --home $dir.FullName --revision $rev
py -3 -B scripts/install-codex.py --home $dir.FullName --revision $rev --apply
py -3 -B scripts/install-codex.py --home $dir.FullName --revision $rev --verify
py -3 -B scripts/harness.py doctor --home $dir.FullName --revision $rev
```

In Cloud without Make or with an older pin, use Python from the project root. Separate installation and verification into the same phases described above.

```sh
python3 "$HARNESS_CHECKOUT/scripts/install-codex.py" --project "$PWD"
python3 "$HARNESS_CHECKOUT/scripts/install-codex.py" --project "$PWD" --apply
python3 "$HARNESS_CHECKOUT/scripts/install-codex.py" --project "$PWD" --verify
python3 "$HARNESS_CHECKOUT/scripts/harness.py" doctor --project "$PWD"
```
