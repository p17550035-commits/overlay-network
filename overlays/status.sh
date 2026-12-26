#!/usr/bin/env bash
# overlays/status.sh — show enabled/disabled services and container health
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "=== Overlay status ==="
if [ -f "$ROOT/.env" ]; then
  grep '^ENABLE_' "$ROOT/.env" | sort
else
  echo "No .env found."
fi

echo ""
echo "=== Running containers ==="
cd "$ROOT"
docker compose \
  -f docker-compose.base.yml \
  -f docker-compose.overlay.sovereign-cloud.yml \
  -f docker-compose.overlay.lightweight.yml \
  -f docker-compose.overlay.mesh-network.yml \
  -f docker-compose.overlay.zero-trust.yml \
  -f docker-compose.overlay.airgapped.yml \
  ps 2>/dev/null || echo "(compose not yet applied)"

exit 0
