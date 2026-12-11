#!/usr/bin/env bash
# Serve o build do frontend (vite preview = servidor estático simples).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT/frontend"
exec npx vite preview --host 0.0.0.0 --port "${FRONTEND_PORT:-5173}"
