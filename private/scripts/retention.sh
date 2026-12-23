#!/usr/bin/env bash
# Retention for backup dumps: keep the N newest nightly files plus one
# snapshot per week bucket for the last W weeks.
#
# Files must be named johnson-YYYYMMDDTHHMMSSZ.sql.gz — the timestamp in
# the name sorts newest-first (sort -r) and carries the week bucket.
#
#   source retention.sh
#   retain_backups <dir> [nightly] [weekly]   # echoes a summary line
retain_backups() {
  local dir="$1"
  local nightly="${2:-7}"
  local weekly="${3:-4}"

  local files=()
  while IFS= read -r f; do
    files+=("$f")
  done < <(find "$dir" -name 'johnson-*.sql.gz' 2>/dev/null | sort -r)

  local kept=0
  local dropped=0
  local weeks=""
  local nweeks=0
  local week base ts

  for f in "${files[@]}"; do
    base=$(basename "$f")
    ts=${base#johnson-}
    ts=${ts%.sql.gz}
    # ts is basic ISO (20260109T030000Z); GNU date wants the extended form
    week=$(date -u -d "${ts:0:4}-${ts:4:2}-${ts:6:2}T${ts:9:2}:${ts:11:2}Z" +%G%V 2>/dev/null || echo "")

    if (( kept < nightly )); then
      kept=$((kept + 1))
    elif [[ -n "$week" && " $weeks " != *" $week "* ]]; then
      # first file (newest) of an uncounted week bucket: keep it
      if (( nweeks < weekly )); then
        weeks="$weeks $week"
        nweeks=$((nweeks + 1))
        kept=$((kept + 1))
      else
        rm -f "$f" && dropped=$((dropped + 1))
      fi
    else
      rm -f "$f" && dropped=$((dropped + 1))
    fi
  done

  echo "retained: $kept files (nightly=$nightly, weekly=$weekly, dropped=$dropped)"
}