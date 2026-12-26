# Overlay Platform — Modular Self-Hosted VPN / Mesh / Encryption / Storage

A single install flow that lets you pick, toggle, and operate self-hosted
decentralized services on any Linux distro. Control via CLI, optional web GUI,
or a BYOK AI API agent.

## What it is

`overlay-platform` is an orchestration layer, not a replacement for upstream
projects. It combines proven open-source components into **strategy overlays**
you can enable or disable with one command:

    overlay init --strategy sovereign-cloud
    overlay enable headscale
    overlay apply
    overlay ai-task "Back up Nextcloud to the S3 bucket"

## Strategies

| Rank | Strategy | Best For | Core Components | UI |
|------|----------|----------|-----------------|----|
| 1 | Sovereign Personal Cloud | Replace Google Drive/Dropbox/Photos | Nextcloud, Syncthing, Cryptomator, Headscale | Web + mobile apps |
| 2 | Lightweight Homelab | Raspberry Pi / low-resource | wg-easy, Hoodik, restic, age | Web + CLI |
| 3 | Decentralized Mesh Network | P2P purists, off-grid | EasyTier, IPFS (kubo), Storj, age/Zcrypt | CLI + IPFS Desktop |
| 4 | Enterprise Zero Trust | Small orgs, SSO, ACLs | NetBird, Vaulthalla, Kopia, OIDC | Web UI + CLI |
| 5 | Air-Gapped / Privacy Extreme | Maximum privacy, no central server | p2pvpn, Tahoe-LAFS, Cryptomator, age | CLI only |

## Quick start

```bash
# 1. Download the latest release from GitHub Releases
tar -xzf overlay-install-*.tar.gz
cd overlay-install-*

# 2. Install (universal Linux, requires Docker)
sudo ./install.sh

# 3. Initialize and pick a strategy
overlay init --strategy sovereign-cloud

# 4. Toggle services as you like
overlay enable syncthing
overlay disable headscale

# 5. Apply
overlay apply

# 6. Ask the AI agent (set OVERLAY_AI_API_KEY first)
overlay ai-task "Check why Nextcloud is returning 502 and suggest a fix"
```

## Web GUI

Launch a browser-based control panel:

```bash
overlay enable web-gui
overlay apply
overlay serve --port 8080
# visit http://localhost:8080
```

The web GUI lets you toggle strategies and services, run AI tasks, view logs, and run AI-generated interfaces — all without the terminal.

## AI-Generated GUIs

The BYOK AI agent can design full graphical interfaces from plain English:

```bash
overlay ai-gui "Create a form to back up Nextcloud to an S3 bucket daily" --name backup-nextcloud
```

This writes `ai-gui/generated/backup-nextcloud.json`, which the web GUI renders as an interactive form. Fill in values and run — the frontend interpolates them into CLI commands.

## Optional Hermes Sidecar

Hermes (Nous Research agent) is an **optional, non-blocking** sidecar. Overlay works without it.

```bash
overlay enable hermes
overlay apply
overlay hermes status
overlay hermes chat "hello"
```

Hermes config lives in `~/.overlay/hermes/` (separate from overlay config). Upgrade Hermes independently with `docker pull` or `pip install --upgrade` — no overlay reinstall required.

## AI BYOK hook

Bring your own API key (OpenAI, NVIDIA NIM, Together, local vLLM, Ollama).
Store it in `~/.overlay/ai.env`:

    OVERLAY_AI_API_KEY=sk-...
    OVERLAY_AI_BASE_URL=https://api.openai.com/v1

Then:

    overlay ai-task "Enable Headscale and generate a peer QR code for my laptop"

Default mode is propose-then-approve. Use `--auto-apply` only after you trust
the agent's proposals.

## Third-party licenses

Upstream projects retain their original licenses. See `THIRD_PARTY_NOTICES.txt`
and the `licenses/` folder. Notable: Hoodik is CC BY-NC 4.0 (non-commercial);
NetBird signal/relay and Vaulthalla are AGPLv3; Nextcloud is AGPLv3.

## Contributing

PRs welcome. Add new strategy overlays as `docker-compose.overlay.<name>.yml`,
register them in `cli/overlay.py`, and update this README.
