---
name: verification
description: Use at development start to check dependencies and before claiming a fix, task, test suite, or release is complete or safe.
---

# Verification

Evidence before completion claims.

Before saying a task is done, identify the command that proves each claim, run it on the current tree, read its complete result and exit status, then report exactly what it establishes.

## Match claim to evidence

- **Tests pass:** run the project's full test command and report its actual count/result. A prior run, a partial suite, or a green test before the last edit is not evidence for the current tree.
- **Build/lint pass:** run their own commands; one does not substitute for another.
- **Bug fixed:** rerun the regression test that reproduced the user's symptom. For additional evidence that the fix preserved the test, use the optional comparison below.
- **Config works:** parse it and verify the effective runtime state; a valid file alone does not prove it loaded.
- **No test/build command exists:** say so and report the checks that were actually run.

If a required check fails, report the failure and stop before claiming completion. Never infer success from a diff, an agent's report, or what “should” work.

## Handoff and merge readiness

For material changes, report the exact reviewed HEAD/base and each criterion
with its observed test/evidence and status; record the actual required gate
inventory, including failures, skipped checks and unresolved review findings.
A green summary without this inventory is not evidence of completion. Mark
only checks or decisions that require the person as human pending. For a clear,
low-risk direct task a short result and observed check are sufficient.

Use a separate read-only second opinion for high-impact risk or material
review disagreement when one is available and authorized. Report self-review
as such. If required independent review is missing, or a material discrepancy
remains unresolved, keep readiness pending; don't interpret silence as approval.

In a reviewed harness checkout, `docs/guard-qa.md` and `docs/thread-watch.md`
describe optional `scripts/guard.py`, `scripts/quality_gate.py` and
`scripts/thread_watch.py`. They evaluate host-provided policy, observed,
revision-bound quality results, and checkpoint/retry eligibility respectively.
A trusted host must independently verify inputs and authorization, and
atomically reserve a retry before dispatch (a missing response is not proof
that an action did not run). They do not execute actions, grant permissions,
install hooks or start/resume clients. If the scripts or reliable host evidence
are absent, rely on authorized native checks and mark the unavailable checks
pending. Never install or subscribe to SonarQube by default: only include it in
the inventory if already configured and authorized.

Projects may explicitly opt into merge readiness: compare a reviewed gate and
criterion contract with evidence bound to the exact candidate and base SHA.
The offline harness checker `scripts/merge_ready.py` validates submitted evidence
and a clean local snapshot when the harness checkout supports it; it never runs
gates, authenticates CI logs, fetches or merges. A stale SHA or changed contract
requires revalidation. Do not equate `candidate` with remotely mergeable or
with user authorization. Any merge, push or deployment requires separate
applicable authorization and verification of live protections. A demo, page or
video may explain the change but cannot replace observed test evidence.

## Dependency maintenance

At the start of each development task, identify the package manager, runtime,
workspaces, manifests and lockfiles for every root. Include production, dev
and transitive dependencies. Check CI actions, container images and CDN
imports too, even in projects without a package manager.

1. **Respect the environment.** Use approved registries and sources. Check
   what leaves the machine before sending dependency names or versions.
   If network access or disclosure is restricted, use a dated local advisory
   database where available. Work in a disposable copy without credentials.
   Review install scripts before allowing them to run.
2. **Check freshness and known advisories separately.** Use the project's
   tools in each root. Examples include `npm outdated --all` and
   `npm audit --package-lock-only --ignore-scripts`, or `pnpm outdated` and
   `pnpm audit`. In an isolated Python environment compare `pip list --outdated`
   with the project's existing `pip-audit` check on pinned requirements.
   Read the output and exit status. Confirm an advisory source was actually consulted.
   A zero count from `npm audit --offline` with an empty cache is inconclusive.
   An outdated package may have no known advisory, and the newest release
   can still be affected.
3. **Prioritize fixes.** Check the affected range, exposure and supported
   patched versions. Address applicable security fixes first, then compatible
   maintenance updates. When authorized, update a related group in a separate
   change using the native manager. Keep manifests and locks consistent.
   Avoid forced fixes or bulk upgrades. Confirm scope before breaking changes
   or migrations. Record pending updates and the next check if out of scope.
4. **Verify updates.** After a dependency change, inspect the resolved diff,
   perform a clean install from the lock where available, run project gates
   and repeat both checks on the final state.

Report each root even when nothing changes. Include date, sources or commands,
versions, advisory IDs, results and remaining risk. Mark missing data, unresolved
versions, skipped roots and failed checks as unverified. Keep private inventory
out of public reports.

## Optional regression input comparison

Before fixing production code, save the reproducer on the broken implementation
in a test-only commit. Use a temporary worktree or disposable clone to preserve
existing edits. Record its full SHA as `red`. Agree on a nonempty Bash array
`inputs` of exact, repository-relative tracked file paths, including the test
and any fixtures, snapshots, assertion helpers, test utilities, runner scripts
and configuration that affect the result. Record the exact command, selection,
working directory and environment.

Run that command on the clean red commit. Confirm it executed the intended
test and failed at the expected assertion for the reported symptom. A missing
dependency, setup error or skipped test leaves the reproduction unverified.
Commit the production fix on top and record its full SHA as `green`. From the
repo root, set e.g. `inputs=(tests/resume.sh fixtures/expected)` using the
agreed list. Run this block in a Bash subshell and require status zero:

```bash
(
  set -eu
  : "${red:?missing red SHA}" "${green:?missing green SHA}"
  (( ${#inputs[@]} > 0 )) || exit 1
  for path in "${inputs[@]}"; do
    for rev in "$red" "$green"; do
      [[ $(git cat-file -t "$rev:$path") == blob ]] || exit 1
    done
  done
  git --literal-pathspecs diff --quiet --no-ext-diff --no-textconv "$red" "$green" -- "${inputs[@]}"
)
```

On a clean checkout of the green commit, rerun the recorded command with the
same environment and confirm the intended test ran and passed. Report both
SHAs, paths, command, exit statuses and observed assertion/results. If an
expectation or fixture changed intentionally, establish a fresh red with the
revised inputs. Matching tracked files only establishes equality for that
list. Execution needs its own evidence, and semantic equivalence or coverage
of omitted inputs requires separate review.
