#!/usr/bin/env bash
# Manual deployment using the same /opt/codehog layout as CI.
set -euo pipefail

SERVER="${CODEHOG_DEPLOY_SERVER:?Set CODEHOG_DEPLOY_SERVER, for example user@server}"
cd "$(dirname "$0")/.."

rsync -az --no-owner --no-group --delete \
  --exclude .git --exclude .venv --exclude .env --exclude 'data/*.db' \
  --exclude '__pycache__' --exclude .DS_Store \
  ./ "$SERVER:/opt/codehog/"
ssh "$SERVER" 'set -e; cd /opt/codehog; .venv/bin/python -m pip install -r requirements.txt; sudo chown -R www-data:www-data data; sudo chmod 750 data; sudo chown root:www-data .env; sudo chmod 640 .env; sudo systemctl restart codehog; sleep 3; curl --fail --silent http://127.0.0.1:8791/codehog/health'
