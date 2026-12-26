#!/usr/bin/env bash
set -euo pipefail

APP_DIR="/srv/familymiro/app"
ENV_FILE="${APP_DIR}/deploy/.env.vps"
BACKUP_ROOT="/srv/familymiro/backups"
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-14}"
STAMP="$(date -u +%Y%m%d_%H%M%S)"
LOG_FILE="/var/log/familymiro-backup.log"

if [[ -f "${ENV_FILE}" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "${ENV_FILE}"
  set +a
fi

mkdir -p "${BACKUP_ROOT}/db" "${BACKUP_ROOT}/media_mirror" "${BACKUP_ROOT}/vault_snapshots"

DB_MODE="${DB_ENGINE:-sqlite}"
if [[ "${DB_MODE}" == "postgres" || "${DB_MODE}" == "postgresql" ]]; then
  OUT_DB="${BACKUP_ROOT}/db/${DB_NAME:-familymiro}_${STAMP}.dump"
  PGPASSWORD="${DB_PASSWORD:-}" pg_dump \
    -h "${DB_HOST:-127.0.0.1}" \
    -p "${DB_PORT:-5432}" \
    -U "${DB_USER:-familymiro}" \
    -Fc \
    -f "${OUT_DB}" \
    "${DB_NAME:-familymiro}"
else
  OUT_DB="${BACKUP_ROOT}/db/sqlite_${STAMP}.sqlite3"
  sqlite3 "${APP_DIR}/db.sqlite3" ".backup '${OUT_DB}'"
  gzip -f "${OUT_DB}"
  OUT_DB="${OUT_DB}.gz"
fi

rsync -a --delete "${APP_DIR}/media/" "${BACKUP_ROOT}/media_mirror/"

if [[ -d "${APP_DIR}/media/eternity_vault" ]]; then
  tar -czf "${BACKUP_ROOT}/vault_snapshots/eternity_vault_${STAMP}.tar.gz" -C "${APP_DIR}/media" eternity_vault
fi

find "${BACKUP_ROOT}/db" -type f -mtime +"${RETENTION_DAYS}" -delete
find "${BACKUP_ROOT}/vault_snapshots" -type f -mtime +"${RETENTION_DAYS}" -delete

echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) OK mode=${DB_MODE} db=${OUT_DB}" >> "${LOG_FILE}"
