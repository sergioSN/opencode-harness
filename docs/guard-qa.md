# Guard and quality evidence

[Español](guard-qa.es.md)

The guard is a deterministic check, not an automatic permission grant and
not a replacement for a sandbox or branch protection. Both tools work offline
and never run supplied commands, contact services, or change a project.

From a reviewed harness checkout, run the **synthetic** fixtures:

```sh
python3 -I -B scripts/guard.py < docs/guard.json
python3 -I -B scripts/quality_gate.py < docs/quality-gate.json
```

A positive fixture verdict is not evidence that an actual project passed.
The host supplies real policies and evidence separately.

## Guard v1

The strict request contains version, policy and action. The policy binds a
project ID and full lower-case 40-hex commit, a stop flag, exact grants by
operation, excluded targets, and canonical protected branch refs
(`refs/heads/main`, `refs/heads/develop`). The action identifies the same
project and revision, one operation, one exact opaque destination, a
canonical branch ref or null, and an integer upper bound in cents or null
for unknown. IDs use lower-case letters, digits, underscoring and dashes,
with slash-separated target segments. Do not feed real secrets or paths.

Supported local operations are `read`, `plan`, `edit` and `check`, only in
an authorized isolated workspace with proven zero cost. For example,
`demo/src` grants nothing for `demo/src/file` or `demo/private`. Exclusion
of a target vetoes all its descendants. Protected pushes and merges are
explicitly denied. **All** pushes, merges, deployments, destructive actions,
payments, outgoing messages, arbitrary shell/MCP operations and unknown
operations are denied here, even on a feature branch. This does not revoke
separate human authorization outside the harness; it prevents this interface
from being treated as an implicit permission.

Exit 0 + `decision: allow` means the declared local action meets the declared
limits. Exit 1 denies it; exit 2 invalidates input. Missing, malformed,
unknown-field, duplicate-key, oversized (> 64 KiB), or unexpected output
must fail closed at the caller. The receipt is a deterministic SHA-256
of the validated document and domain, not a signature or authorization.

## Actual client boundary

- **Codex / OpenCode:** keep the existing sandbox/client permissions and branch
  protections. A trusted host or tool dispatcher may call the typed guard
  *before* dispatching a mapped operation. Do not trust an agent's own
  classification of a tool call. Neither a prompt nor installing the skill
  activates a hook. No automatic client hooks are installed or asserted.
- **Claude Code (restricted diagnostic-only Bash profile):** the optional
  native `PreToolUse` hook can reject unrecognized Bash inputs. It accepts
  precisely `git rev-parse HEAD`, only in normal foreground sandboxed
  calls; it never emits native permission approval. Even `git status` is
  denied: local repository clean/process filters could execute code. All compound commands, shell wrappers, pushes and other commands
  including test commands are denied. Run normal build/test work through an
  independently authorized runner or a separate authorized developer session.
  Never expose a mutable shell alias/configuration or a writable hook script
  to an untrusted agent and rely on this check for security.

In a **disposable** Claude profile, the owner can manually configure a
synchronous Bash hook with a trusted absolute script path after checking
the installed client's support. Do not paste this example into an active
profile or let an agent mutate it. The `onFailure` field requires a client that
supports it, and real fail-closed behavior must be observed before relying
on it:

```json
{
  "hooks": {
    "PreToolUse": [{
      "matcher": "Bash",
      "hooks": [{
        "type": "command",
        "command": "/usr/bin/python3 -I -B '/trusted/harness/scripts/guard.py' --claude-bash-hook",
        "onFailure": "block"
      }]
    }]
  }
}
```

For a synthetic check (without launching Claude):

```sh
printf '%s\n' '{"hook_event_name":"PreToolUse","tool_name":"Bash","tool_input":{"command":"git push origin main"}}' |
  python3 -I -B scripts/guard.py --claude-bash-hook
# exit 2; no push is executed
```

This hook controls `Bash` only and has no path to prevent writes via other
tools or modified hooks or policies. Client activation, enforcement against
a real tool invocation, and hook-failure behavior have not been verified.
See the official [Claude Code hooks reference](https://code.claude.com/docs/en/hooks)
for the current event contract and failure behavior.

## Quality evidence v1

Use the project's existing test/build/lint/e2e commands and approved analysis
tools as appropriate. The **trusted runner** executes them separately and
records the actual result for the exact commit. No generic command executor
is introduced.

Policy: project ID, exact commit, nonempty unique `required_local_checks`
IDs, and boolean `sonarqube_configured`. Evidence: project ID, exact commit,
one record per check ID. A local completed check has a real integer exit
code (zero only with passed status), and a SHA-256 digest of the actual
runner result artifact. Pending/skipped entries carry null code and digest.
SonarQube uses ID/source `sonarqube` with no shell exit code; the owner/host
must obtain and verify its quality-gate result via a previously approved
integration. It is rejected if the provider is not configured and mandatory
if it is. No new server, license, CI service, upload or paid request is set up.

Exit 0 + `status: ready` requires all required results, no extra failed,
pending or skipped check, the matching project/revision and consistent
evidence. Exit 1 is blocked; exit 2 is invalid. A receipt binds the input
only. A stale/changed commit, dirty working tree or changed policy invalidates
earlier evidence: the host must inspect these before each verdict. Never
manufacture a green receipt from agent-provided data or interpret ready as
permission to merge.

## Trust assumptions (both tools)

The host protects the reviewed executable, policy, canonical target mapping,
cost and runner evidence outside the agent's write scope and supervises the
actual tool calls. It must handle concurrent changes, revocation, actual
sandbox restrictions and subsequent authorization separately. This check is
pure and deterministic, and it cannot authenticate an input sender, prove
evidence provenance, reserve a budget, or isolate a process by itself.
Keep project-specific settings out of public harness examples.
