#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
failures=0

fail() {
  printf 'FAIL: %s\n' "$*" >&2
  failures=$((failures + 1))
}

for file in README.md README.es.md NOTES.md NOTAS.md; do
  for url in \
    'https://github.com/pbakaus/impeccable' \
    'https://github.com/mattpocock/skills'; do
    grep -Fq "$url" "$REPO_DIR/$file" || fail "$file does not reference $url"
  done
done

for file in README.md README.es.md; do
  readme="$REPO_DIR/$file"
  grep -Fq 'improve-codebase-architecture' "$readme" || fail "$file omits the optional architecture skill"
  grep -Eqi 'Impeccable.{0,180}(interfaz|UI)|(interfaz|UI).{0,180}Impeccable' "$readme" \
    || fail "$file does not scope Impeccable to UI work"
done

grep -Eqi 'optional skills' "$REPO_DIR/README.md" || fail 'README.md omits the optional skills section'
grep -Eqi 'works without (installing )?external (skills|catalogs)' "$REPO_DIR/README.md" \
  || fail 'README.md does not say the harness works without external skills'
grep -Eqi 'opcional|opcionales' "$REPO_DIR/README.es.md" || fail 'README.es.md omits the optional skills section'
grep -Eqi 'no hace falta instalar|no requiere.*instalar' "$REPO_DIR/README.es.md" \
  || fail 'README.es.md does not say the harness works without external skills'

for file in NOTES.md NOTAS.md; do
  grep -Fq 'triage' "$REPO_DIR/$file" || fail "$file omits the optional triage skill"
done

for file in Makefile opencode.jsonc scripts/check.sh; do
  if grep -qiE 'impeccable|mattpocock/skills' "$REPO_DIR/$file"; then
    fail "$file turns an optional skills catalog into setup/config/check dependency"
  fi
done

if [ "$failures" -ne 0 ]; then
  exit 1
fi

printf 'PASS: optional skill references are documented without becoming dependencies\n'
