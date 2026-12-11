#!/usr/bin/env bash
# Sobe a API + motor de trading (instância única via flock).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT/backend"
set -a; source ../.env; set +a

exec 9>"${ROOT}/.thanos.lock"
flock -n 9 || { echo "outra instância do motor já está rodando"; exit 1; }

exec .venv/bin/uvicorn app.main:app --host "${API_HOST:-0.0.0.0}" --port "${API_PORT:-8000}"
