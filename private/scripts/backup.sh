#!/usr/bin/env bash
# Nightly pg_dump of the johnson DB + retention + optional off-box copy.
# Host-side: runs where the compose containers run (Ryker's host), wired
# into cron — no subagents, no Hermes session needed.
#
#   crontab -e
#   0 3 * * * BACKUP_DIR=/var/backups/johnson /path/to/private/scripts/backup.sh
#
# Env knobs:
#   BACKUP_DIR        staging dir for dumps (default: ~/johnson-backups)
#   BACKUP_OFFBOX     none | r2 | rsync   (default: none)
#   BACKUP_R2_REMOTE  rclone remote, e.g. r2:johnson-backups (for offbox=r2)
#   BACKUP_RSYNC      rsync target, e.g. ryker@laptop:/backups/johnson
#   PG_CONTAINER      postgres container name (default: johnson-postgres)
#   DB_USER/DB_NAME   dump credentials (default: johnson/johnson)
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

PG_CONTAINER="${PG_CONTAINER:-johnson-postgres}"
DB_USER="${DB_USER:-johnson}"
DB_NAME="${DB_NAME:-johnson}"
DIR="${BACKUP_DIR:-$HOME/johnson-backups}"
OFFBOX="${BACKUP_OFFBOX:-none}"

mkdir -p "$DIR"
lock="$DIR/.backup.lock"
exec 9>"$lock"
flock -n 9 || { echo "backup already running (lock: $lock)"; exit 1; }

stamp=$(date -u +%Y%m%dT%H%M%SZ)
out="$DIR/johnson-$stamp.sql.gz"

echo "dumping $DB_NAME from $PG_CONTAINER ..."
docker exec "$PG_CONTAINER" pg_dump -U "$DB_USER" -d "$DB_NAME" | gzip > "$out"
echo "dumped: $out ($(du -h "$out" | cut -f1))"

# retention: newest 7 nightly + 1 per week bucket for the last 4 weeks
# shellcheck source=retention.sh
source "$SCRIPT_DIR/retention.sh"
retain_backups "$DIR" 7 4

case "$OFFBOX" in
  none)
    echo "offbox: none (staging only — pick a destination: BACKUP_OFFBOX=r2|rsync)"
    ;;
  r2)
    remote="${BACKUP_R2_REMOTE:?BACKUP_R2_REMOTE required for BACKUP_OFFBOX=r2}"
    echo "offbox: rclone copy -> $remote"
    rclone copy "$DIR" "$remote" --include 'johnson-*.sql.gz'
    ;;
  rsync)
    target="${BACKUP_RSYNC:?BACKUP_RSYNC required for BACKUP_OFFBOX=rsync}"
    echo "offbox: rsync -> $target"
    rsync -az --include 'johnson-*.sql.gz' --exclude '*' "$DIR/" "$target/"
    ;;
  *)
    echo "offbox: unknown value '$OFFBOX' (expected none|r2|rsync) — staging only" >&2
    ;;
esac

echo "done."