#!/usr/bin/env bash
# @linked docs/codex.md
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT
repo="$tmp/harness"
mkdir -p "$repo/scripts" "$tmp/home" "$tmp/collision/.agents/skills/tdd"
cp "$root/AGENTS.md" "$repo/"
cp -R "$root/codex" "$root/skills" "$repo/"
cp "$root/scripts/install-codex.py" "$root/scripts/harness_profile.py" "$repo/scripts/"
git -C "$repo" init -q
git -C "$repo" add AGENTS.md codex skills scripts/install-codex.py scripts/harness_profile.py
git -C "$repo" -c user.name=Harness -c user.email=fixture@example.invalid commit -qm fixture
rev="$(git -C "$repo" rev-parse HEAD)"
installer="$repo/scripts/install-codex.py"

python3 "$installer" --revision "$rev" --home "$tmp/home" | grep -q '^Previsualización:'
test ! -e "$tmp/home/.codex" && test ! -e "$tmp/home/.agents"
python3 "$installer" --revision "$rev" --home "$tmp/home" --apply | grep -q '^Aplicado:'
guide="$tmp/home/.codex/AGENTS.md"
grep -q "$rev" "$guide"
grep -q 'Un commit, un cambio lógico' "$guide"
! grep -q 'PowerShell' "$guide"
diff -q "$repo/skills/ship-change/references/brief.md" "$tmp/home/.agents/skills/ship-change/references/brief.md"
test "$(find "$tmp/home/.agents/skills" -name SKILL.md | wc -l)" -eq 6
for role in reviewer developer janitor; do
    cmp "$repo/codex/agents/$role.toml" "$tmp/home/.codex/agents/$role.toml"
done
mkdir -p "$tmp/custom/.codex/agents"
echo personal > "$tmp/custom/.codex/agents/reviewer.toml"
if python3 "$installer" --revision "$rev" --home "$tmp/custom" --apply; then exit 1; fi
grep -qx personal "$tmp/custom/.codex/agents/reviewer.toml"
test ! -e "$tmp/custom/.codex/AGENTS.md"
python3 "$installer" --revision "$rev" --home "$tmp/home" --apply | grep -q '0 por instalar'
if python3 "$installer" --revision "$(printf '%040d' 0)" --home "$tmp/home" --apply; then exit 1; fi

printf 'personal\n' > "$tmp/collision/.agents/skills/tdd/SKILL.md"
if python3 "$installer" --revision "$rev" --home "$tmp/collision" --apply; then exit 1; fi
test ! -e "$tmp/collision/.codex"
grep -qx personal "$tmp/collision/.agents/skills/tdd/SKILL.md"

mkdir -p "$tmp/override/.codex" "$tmp/symlink" "$tmp/untouched"
touch "$tmp/override/.codex/AGENTS.override.md"
if python3 "$installer" --revision "$rev" --home "$tmp/override" --apply; then exit 1; fi
test ! -e "$tmp/override/.agents"
ln -s "$tmp/untouched" "$tmp/symlink/.codex"
if python3 "$installer" --revision "$rev" --home "$tmp/symlink" --apply; then exit 1; fi
test -z "$(ls -A "$tmp/untouched")"

mkdir -p "$tmp/project" "$tmp/pinned-home"
printf '# Project rules\n' > "$tmp/project/AGENTS.md"
printf '{"source":"https://github.com/sergioSN/opencode-harness","revision":"%s"}\n' "$rev" > "$tmp/project/.harness-lock.json"
if python3 "$installer" --project "$tmp/project" --home "$tmp/pinned-home" --verify; then exit 1; fi
test ! -e "$tmp/pinned-home/.codex"
python3 "$installer" --project "$tmp/project" --home "$tmp/pinned-home" --apply | grep -q '^Aplicado:'
verification="$(python3 "$installer" --project "$tmp/project" --home "$tmp/pinned-home" --verify)"
grep -Fq "Verificado: $rev; 17 ficheros gestionados." <<< "$verification"
grep -Fq "Reglas del proyecto: $tmp/project/AGENTS.md" <<< "$verification"
if python3 "$installer" --project "$tmp/project" --revision "$(printf '%040d' 0)" --home "$tmp/pinned-home" --verify; then exit 1; fi
printf 'drift\n' >> "$tmp/pinned-home/.agents/skills/tdd/SKILL.md"
if python3 "$installer" --project "$tmp/project" --home "$tmp/pinned-home" --verify; then exit 1; fi
grep -qx drift "$tmp/pinned-home/.agents/skills/tdd/SKILL.md"

printf '{"source":"https://example.invalid/elsewhere","revision":"%s"}\n' "$rev" > "$tmp/project/.harness-lock.json"
if python3 "$installer" --project "$tmp/project" --home "$tmp/pinned-home" --apply; then exit 1; fi
printf '%s\n' 'PASS: adapter install, idempotency, SHA, collisions and explicit project preflight'
