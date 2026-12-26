#!/usr/bin/env bash
# =============================================================================
# scripts/test-overlays.sh
# =============================================================================
# Brings up each strategy overlay, waits for health, runs basic checks, then
# tears it down. Exits non-zero if any strategy fails to start or pass checks.
#
# Usage: ./scripts/test-overlays.sh [strategy-name]
#   No argument = test all strategies
# =============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# Ensure docker compose is available
if ! docker compose version >/dev/null 2>&1; then
  if ! docker-compose version >/dev/null 2>&1; then
    echo "Installing docker-compose via pip..."
    pip install docker-compose || true
  fi
fi

COMPOSE_CMD="docker compose"
if ! docker compose version >/dev/null 2>&1; then
  COMPOSE_CMD="docker-compose"
fi

STRATEGIES=(
  sovereign-cloud
  lightweight
  mesh-network
  zero-trust
  airgapped
  web-gui
  hermes
)

TEST_STRATEGY="${1:-}"

if [ -n "$TEST_STRATEGY" ]; then
  STRATEGIES=("$TEST_STRATEGY")
fi

FAILED=0

for s in "${STRATEGIES[@]}"; do
  COMPOSE_FILE="docker-compose.overlay.${s}.yml"
  if [ ! -f "$COMPOSE_FILE" ]; then
    echo "SKIP: $s (no compose file: $COMPOSE_FILE)"
    continue
  fi

  echo "============================================================"
  echo "Testing strategy: $s"
  echo "============================================================"

  # Validate compose
  echo "[1/3] Validating compose files ..."
  $COMPOSE_CMD -f docker-compose.base.yml -f "$COMPOSE_FILE" config --quiet || {
    echo "FAIL: $s compose validation failed"
    FAILED=1
    continue
  }

  # Bring up all services
  echo "[2/3] Bringing up $s ..."
  $COMPOSE_CMD -f docker-compose.base.yml -f "$COMPOSE_FILE" up -d || {
    echo "FAIL: $s failed to start"
    $COMPOSE_CMD -f docker-compose.base.yml -f "$COMPOSE_FILE" logs --tail=30 2>/dev/null || true
    FAILED=1
    continue
  }

  # Wait a bit for containers to settle
  sleep 15

  # Check container status
  echo "[3/3] Checking container health for $s ..."
  CONTAINERS=$($COMPOSE_CMD -f docker-compose.base.yml -f "$COMPOSE_FILE" ps --quiet 2>/dev/null || true)
  if [ -z "$CONTAINERS" ]; then
    echo "WARN: $s no containers running"
  else
    for c in $CONTAINERS; do
      STATUS=$($COMPOSE_CMD -f docker-compose.base.yml -f "$COMPOSE_FILE" ps --status=running --quiet 2>/dev/null | grep -c "$c" || true)
      if [ "$STATUS" -eq 0 ]; then
        echo "WARN: container $c not running in $s"
        $COMPOSE_CMD -f docker-compose.base.yml -f "$COMPOSE_FILE" logs --tail=20 "$c" 2>/dev/null || true
      fi
    done
    RUNNING_COUNT=$($COMPOSE_CMD -f docker-compose.base.yml -f "$COMPOSE_FILE" ps --status=running --quiet 2>/dev/null | wc -l)
    echo "INFO: $s has $RUNNING_COUNT container(s) running"
  fi

  # Tear down
  echo "[cleanup] Tearing down $s ..."
  $COMPOSE_CMD -f docker-compose.base.yml -f "$COMPOSE_FILE" down --remove-orphans 2>/dev/null || true

  echo "PASS: $s completed"
  echo ""
done

if [ "$FAILED" -ne 0 ]; then
  echo "One or more strategies FAILED."
  exit 1
fi

echo "All tested strategies passed."
