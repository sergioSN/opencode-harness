# Merge-ready: verify evidence, never merge

[Español](merge-ready.es.md) · [SDD and handoff](../skills/ship-change/SKILL.md)

A repository may opt into this **local, read-only** check. It is not enabled by
default and never runs tests, CI, hooks, merge, push or deployment. Review the
plan's actual required gates, acceptance criteria and review policy before
implementation. Gather results from authorized work at the exact candidate
revision. The plan reviewer retains the SHA-256 of the reviewed contract,
outside the implementer's changes. Keep both redacted JSON records outside the
repository.

## Reviewed contract (JSON v1)

Synthetic example; use real Git SHAs and project checks. `target_ref` is an
explicit non-symbolic local branch or remote-tracking ref (`refs/heads/main`,
`refs/remotes/origin/main`) that must resolve to the reviewed base SHA. No
server is contacted. `enabled: true` documents the agreed opt-in; the checker
does not authenticate its authority.

```json
{
  "version": 1,
  "enabled": true,
  "base_sha": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "target_ref": "refs/remotes/origin/main",
  "gates": [
    {"id": "unit", "command": "pnpm test"},
    {"id": "build", "command": "pnpm build"}
  ],
  "criteria": [
    {"id": "C1", "description": "Filter by title", "kind": "automated", "gates": ["unit", "build"]},
    {"id": "H1", "description": "Physical accessibility check", "kind": "human", "gates": []}
  ],
  "review_policy": {"independent_required": true, "second_opinion_required": false}
}
```

Include all applicable gates, including quality/regression checks if required
by the project. If the project has no test command, agree on a real check
instead. Each criterion has a distinct ID; automated criteria link their exact
required gates, human ones represent only checks or decisions the agent cannot
complete. Require at least one gate and one criterion. Commands are evidence
labels, never commands run by the checker. Gate/criterion IDs use letters,
digits, `_`, `-`, max 63 characters, starting with an alphanumeric character.

A read-only second opinion is needed when required by the plan or when there
is a material discrepancy. Agree on a way to obtain one within authorization
and budget for high-impact risks. Missing required independence cannot be
replaced by a self-review presented as independent.

## Observed evidence (JSON v1)

Synthetic example for the same contract. Replace `contract_sha256` with the
actually approved digest; each row carries the SHAs of its observation/run.
Evidence is a small, redacted reference to an observed result, not a command
or authenticated proof. Do not retain real names, secrets, private URLs, full
logs or user data.

```json
{
  "version": 1,
  "contract_sha256": "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",
  "head_sha": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
  "base_sha": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "gates": [
    {"id":"unit","command":"pnpm test","head_sha":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","base_sha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","state":"pass","exit_code":0,"evidence":"12 observed passing tests"},
    {"id":"build","command":"pnpm build","head_sha":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","base_sha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","state":"pass","exit_code":0,"evidence":"Observed successful build"}
  ],
  "criteria": [
    {"id":"C1","head_sha":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","base_sha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","state":"pass","evidence":"Filter tested by unit gate"},
    {"id":"H1","head_sha":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","base_sha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","state":"pending","evidence":"Physical check outstanding"}
  ],
  "review": {
    "reviewer":"reviewer-a", "kind":"independent",
    "head_sha":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
    "base_sha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "standards":"clean", "spec":"clean", "evidence":"Exact candidate diff reviewed"
  },
  "discrepancy": false,
  "second_opinion": null
}
```

- Gate `pass`: exit 0 and actual required checks observed, not a command that
  skipped the checks. `fail`: nonzero integer; `unknown`/`not_run`: `null` exit
  code. A missing gate cannot pass.
- Criterion `pass|fail|pending`: observed test or acceptance; an automated
  criterion cannot pass unless all its gates passed. Keep human criteria
  pending until actually completed; never turn one green for convenience.
- Review: `review` is null if absent; `kind` is `independent` or `self`. The
  `standards` and `spec` axes are `clean` (no unresolved material findings;
  record any accepted rejection/deferral), `findings` or `pending`. Reviewer
  identity is a pseudonymous label, not authenticated.
- `discrepancy: true` requires a read-only second opinion with an identity
  distinct from the primary, clean axes, and explicit resolution. If
  `second_opinion_required` is true it is also required without a registered
  discrepancy. `second_opinion` has the same fields as `review` plus `reason`
  (text) and `discrepancy_resolved` (boolean; true means no material discrepancy
  remains). Do not conceal disagreements or invent independence.

Exact v1 fields are required (review/second_opinion can be literal `null`); no
extra rows/IDs, duplicate keys, ambiguous states or records beyond 64 KiB.
Files/URLs referenced inside evidence are never read.

## Check the local snapshot

Use a trusted, reviewed checkout. Compute the hash of the exact contract bytes
when approving it. Use the digest retained by the reviewer, not a blindly
recomputed hash after a contract changed. From the harness checkout:

```sh
python3 -B scripts/merge_ready.py --project /path/to/project \
  --contract /path/to/reviewed-contract.json --contract-sha256 "$APPROVED_SHA256" \
  --evidence /path/to/observed-evidence.json
```

`--evidence -` reads only evidence from stdin. Reproduce the offline example
without credentials or server: `python3 -B tests/test_merge_ready.py` creates
synthetic Git history and checks the refs, index and files remain intact.

The checker compares HEAD and the target local ref with the contract/record,
requires the base to be an ancestor with effective changes, a Git-clean tree
including untracked files (ignored files are outside normal status), no pending
Git operations, no assume-unchanged/skip-worktree index entries and no symbolic
base ref. Before status it rejects local/worktree configuration with includes
or clean/process/smudge filters and uninspected submodules (gitlinks), since
status could otherwise run configured code. Global/system settings and Git
environment redirects are ignored; trustctime, checkStat and ignoreStat are
fixed to avoid hiding same-mtime changes; filemode and symlinks are forced true
to avoid hiding POSIX changes. This can conservatively block filesystems without
those attributes; the pilot requires a filesystem that supports them. Rejects
`info/grafts`, which could
change apparent ancestry. Use a trusted Git executable/PATH and checkout/config
without concurrent writers. It rechecks the snapshot at the end. Use reviewed Git configuration;
this is not a sandbox for untrusted repositories nor a guarantee against
concurrent changes after returning. Results describe only that snapshot and
submitted evidence.

| Status / exit code | Meaning |
| --- | --- |
| `candidate` / 0 | Local snapshot and submitted evidence are consistent; does not authenticate evidence sources or grant merge permission. |
| `blocked` / 1 | Not enabled, stale SHA/base, dirty tree, missing criterion, gate or review, or unresolved disagreement. |
| `invalid` / 2 | Invalid contract/digest, schema, contradictory data or unreadable input. |

JSON output always says `remote_state: unverified`, `evidence_origin:
submitted_unverified` and `authorization: not_granted`, listing reasons by ID
without echoing logs. A local candidate cannot prove CI actually ran, the remote
ref remains unchanged or protection/permissions allow merging. Revalidate any
change to the SHA, base, contract or relevant evidence. When the user authorizes
an integration, verify current remote conditions and permissions at that time;
this CLI never merges or publishes.
