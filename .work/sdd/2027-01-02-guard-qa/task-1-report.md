# Task 1 report

The scope is a local typed guard plus a quality-evidence checker, neither
executing the proposed action. The strict input limits, operation/destination
grants, canonical protected refs, revision comparison, zero-cost bound, and
stop/exclusion checks are applied fail-closed. Critical or unrecognized
operations cannot receive an allow verdict. A tiny diagnostic-only Claude
hook demonstrates native PreToolUse blocking without emitting permission
approval. It is not a universal shell parser or a universal guard. The QA
gate accepts only complete consistent host-verified check evidence, requiring
SonarQube only when an existing integration is explicitly configured. The
receipt does not authenticate its sender or authorize merge.

## Evidence
- Red: `python3 -B tests/test_guard_qa.py` before CLI implementation ran all
  nine test methods and failed because the new interfaces did not yet exist
  (one failure and 17 subcase errors; exit 1). Green: same command after
  implementation, all nine pass (exit 0).
- Synthetic fixtures: guard returns allow/within_limits, QA returns
  ready/passed. Critical push/merge actions and shell evasions denied.
- `python3 -B -m unittest discover -s tests`: 124 tests, 118 passed, six
  failures in test_routine_reader.py due to environment checkout protection.
  At base 6d3a0e5, independent clean worktree + `python3 -B -m unittest
  discover -s tests -p test_routine_reader.py`: 8 tests, same six fail with
  stopped/checkout. No attempt to bypass or weaken protection.
- `python3 -B -m unittest discover -s evals`: 18 passed.
- All ten existing tests/*.sh suites passed.
- `make quickstart` and `make quickstart CLIENT=claude`: passed, both managed
  profiles installed and verified in disposable temporary directories.
- `git diff --check`: clean. No runtime/package dependencies added; existing CI
  actions and versions untouched. No new advisory check beyond existing gate.
- No real Claude Code session, sandbox/hook activation, SonarQube server,
  project pipeline, external request or modification occurred.

## Review and next actions
Self-reviewed the exact scope and adversarial tests. Independent review from
coordinator pending. The coordinator integrates CLI entry points and README.
A project host must authenticate current policy and observed runner results,
protect the executable, bind exact operation and cost, and apply existing
permission gates. No hook activation until a specifically authorized
disposable client verifies actual refusal and failure handling.

Independent P2 follow-up: a reviewer demonstrated in a synthetic repository
that status can invoke clean/process filters even with fsmonitor disabled.
New denial assertions ran red (old admitted status, exit 0 rather than 2), then
green after removing status from the allowlist. The hook admits only exact
`git rev-parse HEAD` and will still never grant native permission; no real
hook/profile was activated.
