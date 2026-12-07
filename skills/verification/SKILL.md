---
name: verification
description: Use before claiming a fix, task, test suite, or release is complete or safe.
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
