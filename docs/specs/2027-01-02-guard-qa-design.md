# Guard and quality evidence (phase 3)

## Problem and scope
An agent prompt is not a security boundary. A protected-branch push, an
unapproved action, or a failed check must not acquire a positive verdict.
Add local, deterministic policy/evidence contracts that can be used by a
trusted host without a paid service or model. The scope is an enforcement
adapter for Claude Bash and a typed host-side policy filter for other clients,
not a replacement for their sandbox, branch protection, credentials or approvals.

## Interfaces
- `scripts/guard.py`: strict versioned UTF-8 JSON on stdin, bounded to 64 KiB;
  return allow/deny and reason; non-zero blocks. A trusted host supplies an
  isolated project's ID, current revision, explicit exact scoped grants,
  exclusions, protected branch refs and cost bound. Allow only local read,
  plan, edit, or check through this interface. All external/critical effects
  remain denied, even if a policy tried to grant them. No command execution.
- `scripts/guard.py --claude-bash-hook`: local synchronous PreToolUse hook for
  Bash, opt-in and manually installed by the owner from a trusted copy.
  Refuse malformed requests, compound or unknown shell commands, sandbox
  bypass or background execution. Only the exact `git rev-parse HEAD`
  diagnostic can continue to the native permission decision; `git status`
  is denied because repository clean/process filters may execute code. Do not output an allow
  decision that could override native permissions. Exit 2 on refusal.
  The user invokes normal development/test commands via their separately
  authorized workflow, not through this restricted diagnostic-only hook.
- `scripts/quality_gate.py`: strict versioned offline JSON on stdin. The host
  supplies its required local checks, exact commit and verified runner evidence
  with output digest and observed exit code. Check duplicates, missing and
  stale results, skipped/pending/failed checks, status/exit-code inconsistency.
  SonarQube evidence is accepted only if the host declares an existing approved
  integration, in which case it is required. No Sonar installation, API call,
  credentials, uploads or commands. Return ready only for a complete passing
  set; no ready verdict grants any effect, including merge. Hashes bind the
  receipt to the supplied evidence; they do not prove its origin.

## Trust boundaries and decision
The runner/gate policy and trusted executable must be protected from the agent.
A handler maps actual tool calls and canonical refs to typed operations,
determines real cost and checks current policy independently. Never accept
agent-provided identity, operation, SHA, cost, result, digest or configuration
as proof. Client hooks are optional, cannot protect other clients/tools, and
must be tested in the real client before relying on them. Native branch
protection/sandbox/permissions are still mandatory. A free-form shell parser is
not an enforcement boundary; default-deny all unknown shell syntax.

## Acceptance
- P3-G1: valid local exact grant accepted; unknown destination/project, stale
  revision, excluded target, unknown/nonzero cost, stopped policy denied.
- P3-G2: push to main/develop and other push/merge/deploy/spend/delete/send
  rejected; malformed, duplicate or oversized input cannot allow operations.
- P3-G3: synthetic Claude hook inputs exercise normal permission continuation
  and deny push and evasions (compound, newline, redirection, shell wrappers,
  backticks, sandbox bypass, background). Current client real activation is
  pending; no installation.
- P3-Q1: exact revision and complete passing local checks yield ready;
  required absent, failed, pending, skipped, duplicate, malformed and stale
  evidence never ready. Extra failed controls also block.
- P3-Q2: pre-existing Sonar is opt-in and then mandatory; absent/unconfigured
  provider cannot present Sonar as passed. No tool/network execution.
- Existing Codex, Claude and OpenCode gates remain unchanged.

## Exclusions
Do not edit other adapters, install hooks, enable an auto-merge, configure
SonarQube, modify project pins, contact services, or publish. Integration and
rollout are separate steps. No paid dependencies.
