#!/usr/bin/env bash
# =============================================================================
# overlay-install.sh — Universal Linux installer for the overlay platform
# =============================================================================
# Detects distro, installs Docker + Docker Compose if missing, extracts the
# overlay engine, runs `overlay init`, and applies the selected strategy.
#
# Usage:
#   curl -fsSL https://example.com/overlay-install.sh | bash
#   sudo ./overlay-install.sh --strategy sovereign-cloud
# =============================================================================
set -euo pipefail

STRATEGY="${1:-sovereign-cloud}"
INSTALL_DIR="/opt/overlay-platform"
ENABLE_WEBGUI="${ENABLE_WEBGUI:-true}"
ENABLE_HERMES="${ENABLE_HERMES:-false}"

echo "[overlay] Detecting distribution..."
if [ -f /etc/os-release ]; then
  . /etc/os-release
  DISTRO="$ID"
else
  echo "[overlay] Cannot detect distro"; exit 1
fi

echo "[overlay] Distro: $DISTRO ($VERSION_ID)"

# --- Install Docker + Compose if missing ---
if ! command -v docker >/dev/null 2>&1; then
  echo "[overlay] Installing Docker..."
  case "$DISTRO" in
    ubuntu|debian)
      apt-get update -y
      apt-get install -y ca-certificates curl gnupg lsb-release
      install -m 0755 -d /etc/apt/keyrings
      curl -fsSL https://download.docker.com/linux/$ID/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
      echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/$ID .$(. /etc/os-release && echo "$VERSION_CODENAME") stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null
      apt-get update -y
      apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
      ;;
    rhel|centos|almalinux|rocky|fedora)
      dnf install -y yum-utils || yum install -y yum-utils
      yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
      dnf install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
      systemctl enable --now docker
      ;;
    arch)
      pacman -Sy --noconfirm docker docker-compose
      ;;
    alpine)
      apk add docker docker-compose
      rc-update add docker default
      service docker start
      ;;
    *)
      echo "[overlay] Unsupported distro for auto Docker install: $DISTRO"; exit 1
      ;;
  esac
  systemctl enable --now docker 2>/dev/null || true
  usermod -aG docker "$USER" 2>/dev/null || true
fi

# --- Install Python + pip for overlay CLI & web GUI ---
if ! command -v python3 >/dev/null 2>&1; then
  echo "[overlay] Installing Python..."
  case "$DISTRO" in
    ubuntu|debian) apt-get update -y && apt-get install -y python3 python3-pip python3-venv ;;
    rhel|centos|almalinux|rocky|fedora) dnf install -y python3 python3-pip ;;
    arch) pacman -Sy --noconfirm python python-pip ;;
    alpine) apk add python3 py3-pip ;;
  esac
fi

# Python deps for overlay CLI (pyyaml) and web GUI
python3 -m pip install --quiet --upgrade pip 2>/dev/null || true
python3 -m pip install --quiet pyyaml 2>/dev/null || true
if [ "$ENABLE_WEBGUI" = "true" ]; then
  python3 -m pip install --quiet -r web-gui/requirements.txt 2>/dev/null || true
fi

# --- Extract overlay files ---
echo "[overlay] Installing to $INSTALL_DIR"
mkdir -p "$INSTALL_DIR"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp -r "$SCRIPT_DIR/." "$INSTALL_DIR/"
chmod +x "$INSTALL_DIR/install.sh" "$INSTALL_DIR/cli/overlay.py"

# --- Optional Hermes sidecar setup ---
if [ "$ENABLE_HERMES" = "true" ]; then
  mkdir -p "$HOME/.overlay/hermes"
  echo "[overlay] Hermes sidecar enabled. Config dir: $HOME/.overlay/hermes"
  echo "  Upgrade later with: docker pull nousresearch/hermes-agent:latest"
fi

# --- Symlink CLI ---
ln -sf "$INSTALL_DIR/cli/overlay.py" /usr/local/bin/overlay 2>/dev/null || true

# --- Initialize & apply ---
cd "$INSTALL_DIR"
if [ ! -f .env ]; then
  cp config/overlay.conf.example .env
  sed -i "s/^OVERLAY_STRATEGY=.*/OVERLAY_STRATEGY=$STRATEGY/" .env
fi

echo "[overlay] Running overlay init..."
python3 cli/overlay.py init --strategy "$STRATEGY" || true

echo "[overlay] Running overlay apply..."
python3 cli/overlay.py apply || true

echo ""
echo "[overlay] Install complete."
echo "  CLI:    overlay"
echo "  Config: $INSTALL_DIR/.env"
echo "  Logs:   overlay logs <service>"
echo "  AI:     overlay ai-task '<instruction>'  (set OVERLAY_AI_API_KEY first)"
echo ""
echo "Next: visit the service web UIs (see README.md) or run 'overlay status'."
