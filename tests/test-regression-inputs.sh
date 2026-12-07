#!/usr/bin/env bash
# Exercise the exact Bash comparison published in verification.
set -eu
skill="$(dirname "$0")/../skills/verification/SKILL.md"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
sed -n '/^```bash$/,/^```$/{ /^```/!p; }' "$skill" > "$tmp/compare"
test -s "$tmp/compare" || { echo 'Missing executable comparison' >&2; exit 1; }
cd "$tmp"
git init -q
git config user.name Fixture
git config user.email fixture@example.invalid
printf '%s\n' 'on_visible() { state=paused; }' > player.sh
echo playing > expected
cat > resume.sh <<'TEST'
set -eu
source ./player.sh
state=paused
on_visible
[[ $state == "$(cat expected)" ]] || { echo "visible: got $state, expected $(cat expected)"; exit 1; }
TEST
git add player.sh expected resume.sh
git commit -qm red
red=$(git rev-parse HEAD)
if output=$(bash resume.sh); then exit 1; else test "$?" = 1; fi
test "$output" = 'visible: got paused, expected playing'
printf '%s\n' 'on_visible() { state=playing; }' > player.sh
git commit -qam green
green=$(git rev-parse HEAD)
inputs=(resume.sh expected)
source "$tmp/compare"
bash resume.sh
reject() {
  if (source "$tmp/compare"); then echo 'Unexpected match' >&2; exit 1; fi
}
inputs+=(absent)
reject
inputs=(resume.sh expected)
git restore --source="$red" -- player.sh
echo paused > expected
git commit -qam 'mask regression with changed fixture'
bash resume.sh
green=$(git rev-parse HEAD)
reject
git rm -q expected
git commit -qm 'remove fixture'
green=$(git rev-parse HEAD)
reject
echo 'PASS: expected red, matching green, changed fixture and missing paths'
