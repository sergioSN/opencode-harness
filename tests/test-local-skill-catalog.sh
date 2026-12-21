#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKILLS_DIR="$REPO_DIR/skills"
required=(tdd diagnosing-bugs code-review codebase-design verification)
failures=0

fail() {
  printf 'FAIL: %s\n' "$*" >&2
  failures=$((failures + 1))
}

for skill_id in "${required[@]}"; do
  skill_file="$SKILLS_DIR/$skill_id/SKILL.md"
  if [ ! -f "$skill_file" ]; then
    fail "missing local skill: $skill_id"
    continue
  fi

  if ! grep -q "^name: $skill_id$" "$skill_file"; then
    fail "$skill_id has no matching name in frontmatter"
  fi
  if ! grep -q '^description: .\+' "$skill_file"; then
    fail "$skill_id has no discoverable description"
  fi

  matches="$(grep -RIl --include=SKILL.md "^name: $skill_id$" "$SKILLS_DIR" || true)"
  count="$(printf '%s\n' "$matches" | sed '/^$/d' | wc -l)"
  if [ "$count" -ne 1 ]; then
    fail "$skill_id has $count local definitions; expected exactly one"
  fi
done

tdd_file="$SKILLS_DIR/tdd/SKILL.md"
if [ -f "$tdd_file" ]; then
  grep -q 'Red before green' "$tdd_file" || fail 'tdd does not require red before green'
  grep -q 'No test is written at an unconfirmed seam' "$tdd_file" && fail 'tdd requires a separate user approval before every test seam'
fi

review_file="$SKILLS_DIR/code-review/SKILL.md"
if [ -f "$review_file" ]; then
  grep -q 'reviewer' "$review_file" || fail 'code-review is not adapted to the local reviewer agent'
  grep -q '^### 6\. Verify the refactor' "$review_file" || fail 'code-review has no refactor handoff'
  grep -q 'outside the diff' "$review_file" || fail 'code-review skips existing implementations'
  grep -q 'Dependency maintenance.*verification' "$review_file" || fail 'code-review skips dependency evidence'
  grep -q 'setup-matt-pocock-skills' "$review_file" && fail 'code-review still requires Matt Pocock tracker setup'
fi

for role in reviewer developer; do
  for profile in "$REPO_DIR/agents/$role.md" "$REPO_DIR/codex/agents/$role.toml"; do
    grep -qw 'code-review' "$profile" || fail "$profile does not use the shared review skill"
  done
done

verification_file="$SKILLS_DIR/verification/SKILL.md"
if [ -f "$verification_file" ]; then
  grep -q '^## Dependency maintenance' "$verification_file" || fail 'missing development dependency check'
  grep -q 'npm outdated' "$verification_file" || fail 'missing version check'
  grep -q 'npm audit' "$verification_file" || fail 'missing advisory check'
  grep -q 'advisory source was actually consulted' "$verification_file" || fail 'trusts an empty offline audit'
  grep -q 'even when nothing changes' "$verification_file" || fail 'dependency report only covers upgrades'
fi

notice="$REPO_DIR/THIRD_PARTY_NOTICES.md"
if [ ! -f "$notice" ] || ! grep -q 'MIT License' "$notice" || ! grep -q 'Copyright (c) 2026 Matt Pocock' "$notice"; then
  fail "missing MIT attribution for adapted Matt Pocock skills"
fi

if [ "$failures" -ne 0 ]; then
  exit 1
fi

printf 'PASS: required local skills have unique, discoverable definitions\n'
