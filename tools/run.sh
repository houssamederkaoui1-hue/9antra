#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
exec python -m uvicorn nineantra.api:create_app --factory --host 127.0.0.1 --port "${PORT:-8765}"
