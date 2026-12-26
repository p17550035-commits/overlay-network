#!/usr/bin/env bash
# overlays/disable.sh — toggle a service OFF in .env and re-apply
set -euo pipefail
TARGET="${1:?usage: disable.sh <service>}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
KEY="ENABLE_$(echo "$TARGET" | tr 'a-z-' 'A-Z_')"

if [ ! -f "$ROOT/.env" ]; then
  echo "No .env found. Run: overlay init --strategy <name>"
  exit 1
fi

if grep -q "^$KEY=" "$ROOT/.env"; then
  sed -i "s/^$KEY=.*/$KEY=false/" "$ROOT/.env"
else
  echo "$KEY=false" >> "$ROOT/.env"
fi

echo "Disabled $TARGET. Run: overlay apply to stop it."
exit 0
