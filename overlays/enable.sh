#!/usr/bin/env bash
# overlays/enable.sh — toggle a service ON in .env and re-apply
set -euo pipefail
TARGET="${1:?usage: enable.sh <service>}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
KEY="ENABLE_$(echo "$TARGET" | tr 'a-z-' 'A-Z_')"

if [ ! -f "$ROOT/.env" ]; then
  echo "No .env found. Run: overlay init --strategy <name>"
  exit 1
fi

if grep -q "^$KEY=" "$ROOT/.env"; then
  sed -i "s/^$KEY=.*/$KEY=true/" "$ROOT/.env"
else
  echo "$KEY=true" >> "$ROOT/.env"
fi

echo "Enabled $TARGET. Run: overlay apply"
exit 0
