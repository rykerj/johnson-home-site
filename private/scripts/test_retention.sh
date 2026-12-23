#!/usr/bin/env bash
# Unit test for retention.sh: 12 fake dump files, 2 per week across 6 weeks.
# Assert the retained set: 7 newest nightly + 1 snapshot per week bucket
# for weeks without a kept nightly = 10 total.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/retention.sh"

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

for week in 0 1 2 3 4 5; do
  for j in 0 1; do
    day=$(( week * 7 + j ))
    ts=$(date -u -d "2026-01-01 +$day days" +%Y%m%dT030000Z)
    touch -d "2026-01-01 +$day days" "$tmp/johnson-$ts.sql.gz"
  done
done

before=$(find "$tmp" -name '*.sql.gz' | wc -l)
echo "files before: $before"

retain_backups "$tmp" 7 4

after=$(find "$tmp" -name '*.sql.gz' | wc -l)
echo "files after: $after"

# 12 files, 2/week over 6 weeks:
#   newest 7 kept nightly (weeks 0-2 both files + 1 from week 3)
#   week 3 second file -> weekly snapshot (1)
#   week 4: first -> weekly (2), second dropped
#   week 5: first -> weekly (3), second dropped
expected=10
if [[ "$after" -eq "$expected" ]]; then
  echo "PASS: $after == $expected"
else
  echo "FAIL: $after != $expected"
  find "$tmp" -name '*.sql.gz' | sort
  exit 1
fi