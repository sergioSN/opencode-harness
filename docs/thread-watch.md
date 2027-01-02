# Thread-watch: propose a local restart safely

[Español](thread-watch.es.md) · [Example input](thread-watch.json) ·
[Routine policy](routine-policy.md) · [Existing Git reader](routine-reader.md)

Run offline with Python 3, from a reviewed checkout:

```sh
python3 -I -B scripts/thread_watch.py < docs/thread-watch.json
python3 -I -B scripts/thread_watch_demo.py
```

The example is an interrupted local edit with a confirmed non-applied prior
attempt. The first command proposes a reservation; the second demonstrates
one synthetic dispatch journal entry in an in-memory SQLite transaction:
first reservation accepted, duplicate rejected, and an unreconciled
reservation cannot be retried. Neither executes a real task, creates a
persistent record, discovers sessions, or contacts a client or service.

## Version 1 input and decisions

The UTF-8 JSON has a maximum of 65,536 bytes, with exact fields as in the
example, no duplicates, and integer (not Boolean) nonnegative counters.
The trusted host builds the request, not the agent asking to resume.

- **checkpoint**: project, task and action IDs, full Git SHA-1, monotonically
  increasing generation, operation and destination, state, observed outcome,
  attempt count, and last known accounting for both scopes.
- **expected**: the separately retained current identity/generation and
  receipt (SHA-256 of checkpoint encoded as sorted-key compact JSON,
  ASCII escaped with no newline). The host checks independently that the
  actual project, source revision, task, action and generation still match.
- **authorization_current**: true only after the host verifies live
  authorization; false denies even when policy is unchanged.
- **policy**: current [routine-policy v1](routine-policy.md), including both
  scopes and reserved expenditure/retries. Its action must match project,
  operation and destination in the checkpoint; retry must equal
  `attempts > 0`. No open PR, publication, push, merge, model call,
  deployment or external operation is supported; only read, plan and
  isolated local edit. An unknown cost is always denied.

Only `interrupted` with `not_started` (zero attempts) or `not_applied`
(at least one attempt) is eligible. The latter is a retry and consumes one
retry under both scopes. `not_applied` must be proven by the system of record;
absence of a reply is not proof. `applied`, `unknown`, `reserved`,
`complete`, `running` and `paused` do not authorize a retry. Monotonic
accounting must include attempts and reservations across both scopes. Policy
stop, grants, exact exclusions, mode and budget retain their original
meaning. Failed access or malformed output must stop the host.

Exit 0 returns `decision: propose_reservation` and a proposed `reservation`
with `expected_receipt`, deterministic `id`, updated `checkpoint` and its
new `receipt`. Generation and attempts increment; state becomes
`reserved`, outcome `unknown`. Costs are reserved at the current upper bound
and a retry increments both scopes. Exit 1 returns a stable denial reason;
exit 2 returns `invalid`. Repeating exactly the same input returns the same
proposal, never a second execution.

## Host contract and recovery

The proposal is not permission, dispatch, or proof of a state change. A
trusted host must hold authoritative task state, verify receipts, permissions,
live source and resource mapping, and reconcile unknown outcomes from a
system of record. Before acting it must atomically compare-and-swap the
current receipt and authority/policy revision plus both counters, reserve
the bound, persist the proposed checkpoint and unique dispatch ID, then
dispatch at most once. Protect records against rollback/concurrent copies.
Unknown completion after a crash must stop; never dispatch blindly from a
pending reservation. After independent reconciliation, mark applied as
complete without replay, or create a fresh authorized checkpoint confirming
the action was not applied, increment generation, preserve accounting and
obtain a current trusted receipt. A distinct action needs its own identity
and authorization.

The synthetic SQLite demo exercises a conditional reservation and duplicate
rejection for one simulated task and scope pair. It is not a production
scheduler, a persistent multi-task budget store, or a native integration of
Codex/Claude/OpenCode. SHA-256 binds content to a trusted reference but is
not authentication, a freshness proof or rollback protection. The host,
not this script, guarantees those properties and establishes actual
permissions and costs. Run no external action solely because this output
is green; stop when any requirement cannot be verified.
