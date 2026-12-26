#!/usr/bin/env bash
set -euo pipefail

APP_DIR="/srv/familymiro/app"
VENV_DIR="/srv/familymiro/venv"
ENV_FILE="${APP_DIR}/deploy/.env.vps"

if [[ ! -f "${ENV_FILE}" ]]; then
  echo "Missing ${ENV_FILE}. Copy deploy/.env.vps.example and fill production values." >&2
  exit 1
fi

set -a
# shellcheck disable=SC1090
source "${ENV_FILE}"
set +a

DB_MODE="${DB_ENGINE:-sqlite}"
if [[ "${DB_MODE}" == "sqlite" ]]; then
  SQLITE_FILE="${APP_DIR}/db.sqlite3"
  chown familymiro:familymiro "${APP_DIR}"
  chmod 775 "${APP_DIR}"
  if [[ -f "${SQLITE_FILE}" ]]; then
    chown familymiro:familymiro "${SQLITE_FILE}"
    chmod 660 "${SQLITE_FILE}"
  fi
fi

mkdir -p "${APP_DIR}/staticfiles" "${APP_DIR}/media/intake" "${APP_DIR}/media/node_photos" "${APP_DIR}/media/eternity_vault"
chown -R familymiro:familymiro "${APP_DIR}/staticfiles" "${APP_DIR}/media"

sudo -u familymiro -E "${VENV_DIR}/bin/python" "${APP_DIR}/manage.py" migrate --noinput
sudo -u familymiro -E "${VENV_DIR}/bin/python" "${APP_DIR}/manage.py" collectstatic --noinput

cp "${APP_DIR}/deploy/nginx_vps.conf" /etc/nginx/sites-available/familymiro.conf
ln -sfn /etc/nginx/sites-available/familymiro.conf /etc/nginx/sites-enabled/familymiro.conf
nginx -t
systemctl reload nginx

cp "${APP_DIR}/deploy/familymiro-web.service" /etc/systemd/system/familymiro-web.service
cp "${APP_DIR}/deploy/familymiro-bot.service" /etc/systemd/system/familymiro-bot.service
systemctl daemon-reload
systemctl enable --now familymiro-web familymiro-bot
systemctl restart familymiro-web familymiro-bot
systemctl status familymiro-web familymiro-bot --no-pager
