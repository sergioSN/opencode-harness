# Thread-watch v1: a conservative local resumption proposal

## Problem and scope

A crash, model limit or disconnect must not turn a retry into a duplicate
side effect. Provide a deterministic offline entry point for a trusted host
that already keeps task checkpoints, current authorization and actual
accounting. It never resumes a session itself, changes files, calls Git,
models or services, launches commands or grants permissions. There is no
universal thread watcher or background scheduler in this change.

## Contract

The host supplies a checkpoint for a single task/action, its independently
retained expected identity and receipt, fresh approval, and the current
routine-policy v1 document. The receipt is SHA-256 over canonical JSON and
binds the project, full source SHA, task/action IDs, generation, counters,
operation, destination and reconciled result. It is not a signature.
The host owns the checkpoint and receipt, never the requesting agent.
Only interrupted, known-not-started or confirmed-not-applied local actions
(read, plan, isolated edit) are eligible. Unknown, already-applied, reserved,
completed, or stale state cannot be retried. The same action identity and
destination must match the current policy. Both authorized scopes must allow
the action with current cost and retry bounds. Neither counters nor attempts
may go backwards. An additional current-authorization flag permits explicit
revocation independent of the routine/project stop flags.

On success the output is a deterministic *proposal*: expected receipt,
reservation ID, next checkpoint with incremented generation/attempts and
unknown result, and proposed counters including the bound. The host must
compare-and-swap the expected receipt against its current durable record,
check authority and resource binding, atomically reserve both scopes and
persist the new state **before** dispatching any effect. It must not dispatch
a duplicate reservation. On crash, an unknown reservation stops further
attempts until independently reconciled. A new trusted checkpoint may be
written only with observed outcome and accounting; an applied action is not
retried. The output alone is not consent or evidence of any transition.

## Acceptance

- T1: matching known interruption produces stable proposal; successful
  reservation representation cannot be resumed; identical inputs never cause
  a side effect.
- T2: stale receipt, generation, task/action/project/SHA mismatches, changed
  destination, invalid counters and malformed data deny.
- T3: unknown/applied/reserved/complete or revoked state denies, as do
  unsupported external operations even if policy permits them.
- T4: reuse routine-policy for unknown cost, mode, exact grant, exclusion,
  stop, budget and retry; reject rolled-back accounting.
- T5: runnable CLI, synthetic fixture, no dependencies or side effects.

## Risks and assumptions

Host trust and CAS are prerequisites, not implemented here. SHA binds the
reviewed input to the host's independently verified source; it does not read
or verify Git. Receipt detects changed bytes relative to a retained reference,
not forgery, replay by the owner or concurrent copies. Unknown effect
reconciliation depends on the system of record. Current approvals and cost
bounds must be proven by the host, never inferred from this JSON. No runtime
integration, paid calls, push, deployment, merge or PR opening is enabled.
