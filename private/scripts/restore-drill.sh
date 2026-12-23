#!/usr/bin/env bash
# Quarterly restore drill: newest dump -> scratch postgres container ->
# per-table row-count comparison against prod -> drop scratch.
#
# Host-side, no subagents. Run manually (quarterly) or wire into cron.
#
#   restore-drill.sh [dump-file]   # default: newest dump in BACKUP_DIR
#
# Env: BACKUP_DIR (default ~/johnson-backups), PG_CONTAINER (default
# johnson-postgres), DRILL_CONTAINER (default johnson-drill), DB_USER/DB_NAME.
set -euo pipefail

DIR="${BACKUP_DIR:-$HOME/johnson-backups}"
PG="${PG_CONTAINER:-johnson-postgres}"
SCRATCH="${DRILL_CONTAINER:-johnson-drill}"
DB_USER="${DB_USER:-johnson}"
DB_NAME="${DB_NAME:-johnson}"

dump="${1:-}"
if [[ -z "$dump" ]]; then
  dump=$(find "$DIR" -name 'johnson-*.sql.gz' 2>/dev/null | sort -r | head -1)
fi
[[ -n "$dump" && -s "$dump" ]] || { echo "no dump found in $DIR" >&2; exit 1; }
echo "drilling: $dump"

# fresh scratch container (password only for the local socket-less exec path)
docker rm -f "$SCRATCH" >/dev/null 2>&1 || true
docker run -d --name "$SCRATCH" \
  -e POSTGRES_USER="$DB_USER" -e POSTGRES_DB="$DB_NAME" \
  -e POSTGRES_PASSWORD='drill' postgres:17 >/dev/null

# wait for readiness (max 60s)
for _ in $(seq 1 60); do
  if docker exec "$SCRATCH" pg_isready -U "$DB_USER" -d "$DB_NAME" >/dev/null 2>&1; then
    break
  fi
  sleep 1
done
docker exec "$SCRATCH" pg_isready -U "$DB_USER" -d "$DB_NAME" >/dev/null 2>&1 || {
  echo "scratch never became ready" >&2; exit 1;
}

# restore
zcat "$dump" | docker exec -i "$SCRATCH" psql -U "$DB_USER" -d "$DB_NAME" -v ON_ERROR_STOP=1 >/dev/null
echo "restored into $SCRATCH"

# compare per-table row counts: prod vs drill
tables=$(docker exec "$PG" psql -U "$DB_USER" -d "$DB_NAME" -tA -c \
  "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename")
fail=0
echo "== row counts (prod vs drill) =="
while IFS= read -r t; do
  [[ -z "$t" ]] && continue
  a=$(docker exec "$PG" psql -U "$DB_USER" -d "$DB_NAME" -tA -c "SELECT count(*) FROM \"$t\"")
  b=$(docker exec "$SCRATCH" psql -U "$DB_USER" -d "$DB_NAME" -tA -c "SELECT count(*) FROM \"$t\"")
  if [[ "$a" == "$b" ]]; then
    echo "  OK    $t ($a)"
  else
    echo "  MISMATCH $t prod=$a drill=$b"
    fail=1
  fi
done <<< "$tables"

docker rm -f "$SCRATCH" >/dev/null 2>&1 || true
echo "drill done (scratch dropped)"

if (( fail )); then
  echo "RESULT: DRILL FAILED — counts differ" >&2
  exit 1
fi
echo "RESULT: DRILL OK — all table counts match"