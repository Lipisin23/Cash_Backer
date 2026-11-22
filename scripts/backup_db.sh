#!/usr/bin/env sh
set -eu

BACKUP_DIR="${BACKUP_DIR:-./backups}"
TIMESTAMP="$(date -u +%Y%m%d_%H%M%S)"
DOCKER_CMD="${DOCKER_CMD:-docker}"
mkdir -p "$BACKUP_DIR"

if [ -f .env ]; then
  set -a
  # shellcheck disable=SC1091
  . ./.env
  set +a
fi

DB_NAME="${POSTGRES_DB:-cashbacker}"
DB_USER="${POSTGRES_USER:-cashbacker}"
OUT_FILE="${BACKUP_DIR}/cashbacker_${TIMESTAMP}.sql.gz"

if ! $DOCKER_CMD compose exec -T db pg_dump -U "$DB_USER" -d "$DB_NAME" --clean --if-exists </dev/null | gzip > "$OUT_FILE"; then
  rm -f "$OUT_FILE"
  echo "Backup failed" >&2
  exit 1
fi
echo "Backup created: $OUT_FILE"
