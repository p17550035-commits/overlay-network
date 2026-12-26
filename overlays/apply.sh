#!/usr/bin/env bash
# overlays/apply.sh — render .env toggles into active compose and restart
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [ ! -f .env ]; then
  echo "No .env found. Run: overlay init --strategy <name>"
  exit 1
fi

# Build the compose command with only enabled profiles.
# Simplest robust approach: pass ALL compose files; Docker Compose honors
# `profiles` only when explicitly enabled, so we filter by env flags.
ENABLED_PROFILES=""
while IFS='=' read -r key val; do
  [ "$val" = "true" ] || continue
  # strip ENABLE_ prefix, lower-case, replace _ with -
  name="$(echo "${key#ENABLE_}" | tr 'A-Z_' 'a-z-')"
  ENABLED_PROFILES="$ENABLED_PROFILES --profile $name"
done < <(grep '^ENABLE_' .env || true)

echo "Enabled profiles: ${ENABLED_PROFILES:-none}"

docker compose \
  -f docker-compose.base.yml \
  -f docker-compose.overlay.sovereign-cloud.yml \
  -f docker-compose.overlay.lightweight.yml \
  -f docker-compose.overlay.mesh-network.yml \
  -f docker-compose.overlay.zero-trust.yml \
  -f docker-compose.overlay.airgapped.yml \
  $ENABLED_PROFILES \
  up -d

echo "Apply complete. Run: overlay status"
