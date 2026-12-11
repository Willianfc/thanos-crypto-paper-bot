#!/usr/bin/env bash
# Backup consistente do SQLite (API .backup — seguro com WAL ativo).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
set -a; source "$ROOT/.env"; set +a
DB="${DATABASE_URL#sqlite:///}"
DB="${DB:-$ROOT/backend/thanos_crypto.db}"
DEST="$ROOT/backups"
mkdir -p "$DEST"
OUT="$DEST/thanos_$(date +%Y%m%d_%H%M%S).db"
sqlite3 "$ROOT/backend/${DB#./}" ".backup '$OUT'"
echo "backup: $OUT"
# retenção: mantém os últimos 30
ls -t "$DEST"/thanos_*.db 2>/dev/null | tail -n +31 | xargs -r rm -f
