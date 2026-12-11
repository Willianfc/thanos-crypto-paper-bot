#!/usr/bin/env bash
# THANOS CRYPTO — instalação do zero (Ubuntu/Debian, sem Docker)
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "== dependências de sistema =="
sudo apt-get update -qq
sudo apt-get install -y -qq python3.12 python3.12-venv python3-pip nodejs npm sqlite3

echo "== backend =="
cd backend
python3.12 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt
cd ..

[ -f .env ] || cp .env.example .env
echo "== migrações =="
cd backend
DATABASE_URL="$(grep -E '^DATABASE_URL=' ../.env | cut -d= -f2-)" .venv/bin/alembic upgrade head
cd ..

echo "== frontend =="
cd frontend
npm ci || npm install
npm run build
cd ..

echo "Instalação concluída. Edite .env se necessário e use scripts/start_*.sh"
