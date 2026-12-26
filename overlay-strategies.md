# Modular Self-Hosted Overlay Platform — Strategies, Workflows, AI Hook & Rankings

**Purpose:** A single, modular install flow that lets you pick and toggle self-hosted / decentralized / VPN / mesh / encryption / storage layers, overlay them on any Linux distro, and operate them via CLI, GUI, or a BYOK AI API agent.

**Source projects:** All components are open source and linked below. Third-party credits and licenses live in `THIRD_PARTY_NOTICES.txt` and the `licenses/` folder.

---

## 1. Architecture Overview

The platform is built as **overlays** on top of a minimal base:

```
host OS (any Linux)
  └─ overlay-engine (CLI + TUI + optional Web GUI)
       ├─ base layer: Docker + Docker Compose + overlay-network
       ├─ strategy overlay: selected combo of services
       ├─ toggle layer: enable/disable any service at runtime
       ├─ AI hook: BYOK API (OpenAI-compatible) + CLI agent
       └─ update/maintain agent: pull + rebuild + restart
```

Each strategy is a `docker-compose.overlay.<name>.yml` that extends `docker-compose.base.yml`. The overlay engine merges them, renders `.env`, and brings up only the services you toggled on.

---

## 2. Strategies (Ranked Overall)

Five reference strategies pair the projects from the GitHub survey. Rank **1 = most usable / user-friendly** for the stated audience.

| Rank | Strategy | Best For | Core Components | Difficulty | Primary UI | AI-Ready |
|------|----------|----------|-----------------|------------|------------|----------|
| **1** | **Sovereign Personal Cloud** | Individuals/families replacing Google Drive/Dropbox/Photos | Nextcloud, Syncthing, Cryptomator, Headscale (Tailscale clients) | Medium | Web GUI + Desktop/Mobile apps | Yes |
| **2** | **Lightweight Homelab** | Raspberry Pi / low-resource home server | wg-easy, Hoodik, restic, age | Easy | Web GUI + CLI | Yes |
| **3** | **Decentralized Mesh Network** | P2P purists, off-grid, no central servers | EasyTier, IPFS (kubo), Storj, age/Zcrypt | Medium/Hard | CLI + IPFS Desktop GUI | Yes |
| **4** | **Enterprise Zero Trust** | Small orgs needing SSO, ACLs, audit logs | NetBird, Vaulthalla, Kopia, OIDC (Dex/Keycloak) | Hard | Web UI + CLI | Yes |
| **5** | **Air-Gapped / Privacy Extreme** | Maximum privacy, no coordination server whatsoever | p2pvpn, Tahoe-LAFS, Cryptomator, age | Hard | CLI only | Partial |

### Strategy 1 — Sovereign Personal Cloud (Rank 1)
- **Nextcloud:** files, photos, calendars, contacts, federation. Web GUI + official clients.
- **Syncthing:** P2P folder sync between your own devices, no server to maintain.
- **Cryptomator:** client-side encryption vaults for anything synced to Nextcloud or external cloud.
- **Headscale:** self-hosted Tailscale control plane; use official Tailscale apps (GUI) on all devices.
- **Usability:** High. Nextcloud and Tailscale clients are polished; Syncthing "set and forget."
- **Setup:** Docker Compose, reverse proxy (Traefik/Nginx), Let's Encrypt.

### Strategy 2 — Lightweight Homelab (Rank 2)
- **wg-easy:** dead-simple WireGuard server with browser dashboard.
- **Hoodik:** lightweight E2E encrypted storage, one Docker container, SQLite/Postgres, Vue 3 web UI.
- **restic:** encrypted, deduplicated backups to any backend.
- **age:** simple file encryption for secrets and small archives.
- **Usability:** High for a homelab. Single-digit services, web dashboards, low RAM.
- **Setup:** One Docker host, port forward WireGuard UDP.

### Strategy 3 — Decentralized Mesh Network (Rank 3)
- **EasyTier:** decentralized mesh VPN, Rust, one-command mesh, WireGuard support.
- **IPFS (kubo):** content-addressed storage, run your own node, pin what matters.
- **Storj:** decentralized S3-compatible object storage (run a storage node or use uplink).
- **age / Zcrypt:** chunked + encrypted storage stashed in Git/GitLab/Telegram repos.
- **Usability:** Medium. EasyTier is CLI; IPFS Desktop helps; Storj needs networking know-how.
- **Setup:** Multiple nodes, NAT traversal, content addressing.

### Strategy 4 — Enterprise Zero Trust (Rank 4)
- **NetBird:** WireGuard mesh with SSO, ACLs, self-hostable control plane, web admin UI.
- **Vaulthalla:** sovereignty-first encrypted storage, TPM2-sealed keys, FUSE3 mount, S3 gateway, `vh` CLI.
- **Kopia:** encrypted deduplicated backups with GUI + CLI.
- **OIDC:** Dex or Keycloak for SSO/MFA fronting NetBird.
- **Usability:** Medium-Hard. Many moving parts, but NetBird's UI is genuinely polished.
- **Setup:** Dedicated control-plane server, SSO provider, PostgreSQL for NetBird.

### Strategy 5 — Air-Gapped / Privacy Extreme (Rank 5)
- **p2pvpn:** fully decentralized mesh VPN, no coordination server, DHT discovery, signed policy.
- **Tahoe-LAFS:** decentralized secure filesystem, erasure coding across malicious-tolerant servers.
- **Cryptomator:** local encryption before anything touches Tahoe-LAFS.
- **age:** offline file encryption.
- **Usability:** Low. CLI-heavy, no central coordination means you manage keys and topology manually.
- **Setup:** Manual node bootstrapping, DHT, manual key ceremonies.

---

## 3. Modular Overlay Design

### 3.1 Toggle model

Each service gets a boolean in `.env`:

```bash
ENABLE_NEXTCLOUD=true
ENABLE_SYNCTHING=false
ENABLE_WG_EASY=true
ENABLE_HOODIK=false
...
```

The overlay engine reads `.env`, injects the flags into the compose files via `profiles` or conditional service inclusion, and runs only what's enabled.

### 3.2 Overlay stack layout

```
overlay-platform/
├─ docker-compose.base.yml          # network, traefik, auth, monitoring stubs
├─ docker-compose.overlay.sovereign-cloud.yml
├─ docker-compose.overlay.lightweight.yml
├─ docker-compose.overlay.mesh-network.yml
├─ docker-compose.overlay.zero-trust.yml
├─ docker-compose.overlay.airgapped.yml
├─ .env.example
├─ overlays/
│  ├─ enable.sh   # toggles a service on
│  ├─ disable.sh  # toggles a service off
│  ├─ status.sh   # shows enabled/disabled + health
│  └─ apply.sh    # re-renders compose and restarts changed services
├─ cli/
│  └─ overlay.py   # Python CLI: enable, disable, status, apply, update, ai-task
├─ ai-hook/
│  └─ ai_interface.py  # BYOK OpenAI-compatible agent wrapper
├─ licenses/              # third-party license copies
├─ THIRD_PARTY_NOTICES.txt
├─ README.md
└─ .github/
   ├─ workflows/
   │  ├─ build-and-test.yml
   │  └─ release-artifact.yml
   └─ ISSUE_TEMPLATE/
```

### 3.3 Base compose (`docker-compose.base.yml`)

Creates the shared Docker network, Traefik ingress, and an auth middleware stub that every overlay can attach to.

---

## 4. AI BYOK Hook & CLI

### 4.1 CLI capabilities (`cli/overlay.py`)

```
overlay enable <service|strategy>
overlay disable <service>
overlay status
overlay apply
overlay update [all|<service>]
overlay logs <service>
overlay shell <service>
overlay ai-task "<natural language instruction>"
overlay doctor            # self-diagnose configs, certs, ports
overlay backup            # run restic/kopia for enabled storage
overlay export-config     # tarball .env + compose for migration
```

### 4.2 AI hook design (`ai-hook/ai_interface.py`)

- **BYOK:** User supplies their own API key (OpenAI-compatible endpoint: OpenAI, NVIDIA NIM, Together, local vLLM, Ollama). Key stored in `~/.overlay/ai.env`, never uploaded.
- **System prompt:** The AI is given the inventory of enabled services, their compose definitions, `.env`, and health status. It can:
  - Read current state (`docker compose ps`, logs, `.env`)
  - Propose config edits (write to files, request apply)
  - Execute maintenance: restart, update images, rotate certs, run backups
  - Generate new overlay snippets
- **Safety:** AI actions are **propose-then-approve** by default. `overlay ai-task --auto-apply` opts into autonomous execution.

### 4.3 Example AI interactions

- "Enable Headscale and add a DNS entry for `nas.home.arpa`."
- "Why is Nextcloud returning 502? Check logs and suggest a fix."
- "Rotate the WireGuard peer configs and regenerate the QR codes."
- "Back up `/mnt/data` to the S3 bucket using restic, then verify."

---

## 5. GitHub Actions Workflows

The repo is self-building: push code, GitHub builds/tested the overlays, produces install artifacts, and publishes them as a GitHub Release.

### 5.1 `.github/workflows/build-and-test.yml`

Runs on every push/PR. Lints Dockerfiles and compose files, validates config, builds images, and archives the overlay engine + configs as an artifact.

### 5.2 `.github/workflows/release-artifact.yml`

Runs when a GitHub Release is published (or manually). Builds all five strategy overlays, packages them into versioned tarballs + a universal Linux install script, and uploads them to the release for download.

Both YAMLs are included below as copy-paste-ready files. They embed `README.md`-style documentation inside the workflow comments and credit each upstream project.

---

## 6. Universal Linux Install Flow

The artifact published to GitHub contains:

```
overlay-install-v0.1.0.tar.gz
├─ install.sh                 # universal bash installer (curl | bash friendly)
├─ overlay-engine/            # CLI + TUI + Python deps
├─ ai-hook/                   # BYOK AI interface
├─ compose/                   # base + 5 strategy overlays
├─ .env.example
├─ licenses/                  # third-party license copies
└─ README.md                  # plain-language getting started
```

Install on any Linux with Docker:

```bash
curl -fsSL https://github.com/<you>/overlay-platform/releases/latest/download/install.sh | bash
# or
wget -qO- ... | sh
```

The installer:
1. Detects distro (Debian/Ubuntu/RHEL/Fedora/Arch/Alpine).
2. Installs Docker + Docker Compose if missing.
3. Clones/extracts the overlay repo.
4. Runs `overlay init` to create `.env` and pick a strategy.
5. Runs `overlay apply` to bring up selected services.
6. Prints URLs, QR codes for Tailscale/WireGuard peers, and AI hook setup instructions.

---

## 7. Third-Party Credits & Licenses

All upstream projects retain their original licenses. This overlay platform does **not** relicense them; it orchestrates them. See `THIRD_PARTY_NOTICES.txt` and `licenses/`.

| Project | Upstream Repo | License | Used In Strategy |
|---------|---------------|---------|------------------|
| Nextcloud | github.com/nextcloud/server | AGPLv3 | 1 |
| Syncthing | github.com/syncthing/syncthing | MPL-2.0 | 1 |
| Cryptomator | github.com/cryptomator/cryptomator | GPLv3 / AGPL | 1,5 |
| Headscale | github.com/juanfont/headscale | BSD-3-Clause | 1 |
| wg-easy | github.com/wg-easy/wg-easy | MPL-2.0 | 2 |
| Hoodik | github.com/hudikhq/hoodik | CC BY-NC 4.0 | 2 |
| restic | github.com/restic/restic | BSD-2-Clause | 2 |
| age | github.com/FiloSottile/age | BSD-3-Clause | 2,3,5 |
| EasyTier | github.com/EasyTier/EasyTier | GPLv3 | 3 |
| IPFS (kubo) | github.com/ipfs/kubo | MIT/Apache | 3 |
| Storj | github.com/storj/storj | AGPLv3 | 3 |
| Zcrypt | github.com/Wosmos/zcrypt | MIT | 3 |
| NetBird | github.com/netbirdio/netbird | BSD-3 / AGPLv3 | 4 |
| Vaulthalla | github.com/valkyrianlabs/vaulthalla-server | AGPLv3 | 4 |
| Kopia | github.com/kopia/kopia | AGPLv3 | 4 |
| p2pvpn | github.com/Auchrio/p2pvpn | See repo | 5 |
| Tahoe-LAFS | github.com/tahoe-lafs/tahoe-lafs | See repo | 5 |

> **CC BY-NC 4.0 note (Hoodik):** Non-commercial only. If you need commercial use, substitute another E2E storage layer (e.g., Ente self-hosted or Vaulthalla).

---

## 8. Overall Usability & User-Friendliness Ranking

| Rank | Strategy | Setup Effort | Daily Use | GUI Quality | AI Maintainability | Recommendation |
|------|----------|--------------|-----------|-------------|-------------------|----------------|
| 1 | Sovereign Personal Cloud | Medium | Very High | Excellent (Nextcloud + Tailscale apps) | High | Best for most people replacing Big Tech |
| 2 | Lightweight Homelab | Easy | High | Good (wg-easy + Hoodik web UI) | High | Best for Raspberry Pi / low-resource |
| 3 | Decentralized Mesh Network | Medium | Medium | Mixed (CLI + IPFS Desktop) | Medium | Best for P2P enthusiasts |
| 4 | Enterprise Zero Trust | Hard | High | Excellent (NetBird web UI) | High | Best for small orgs with SSO needs |
| 5 | Air-Gapped / Privacy Extreme | Hard | Low | None (CLI only) | Low/Medium | Best for threat-model-driven users |

---

## 9. How to Create the GitHub Repo & Run the Workflows

1. **Create repo** on GitHub: `overlay-platform` (public, initialize with README).
2. **Add files** from this doc: compose files, `cli/`, `ai-hook/`, `.github/workflows/`, `licenses/`, `THIRD_PARTY_NOTICES.txt`, `README.md`.
3. **Enable Actions** in the repo Settings.
4. **Push** a tag or create a Release → `release-artifact.yml` builds and attaches install artifacts.
5. **Download** the latest `overlay-install-<version>.tar.gz` from the Releases page.
6. **Install** on any Linux: `tar -xzf overlay-install-*.tar.gz && sudo ./install.sh`
7. **Configure:** `overlay init` → pick strategy → `overlay apply`.
8. **AI:** Set `OVERLAY_AI_API_KEY` and `OVERLAY_AI_BASE_URL` in `~/.overlay/ai.env`, then `overlay ai-task "..."`.

---

## 10. README.md (Embedded in Workflows / Repo)

> See `README.md` in the repo root for the human-readable getting-started guide. The GitHub Actions workflows below contain inline documentation explaining each step, what is being built, and attribution to upstream projects.

---

*End of strategy document. See accompanying `.github/workflows/*.yml`, `docker-compose.*.yml`, `cli/overlay.py`, `ai-hook/ai_interface.py`, `THIRD_PARTY_NOTICES.txt`, and `README.md` files in this repository package.*

---

## 11. Web GUI (Control Layer)

A FastAPI-backed web GUI wraps the `overlay` CLI so you can manage strategies and services from a browser instead of the terminal.

- **File:** `web-gui/app.py` (backend) + `web-gui/static/index.html` (frontend)
- **Compose:** `docker-compose.overlay.web-gui.yml` (optional, profile `web-gui`)
- **Enable:** `overlay enable web-gui && overlay apply`
- **URL:** `http://<host>:8080/`

### What the web GUI does

| Tab | Action |
|-----|--------|
| Strategies | Enable/disable entire strategy packs (one click) |
| Services | Toggle individual services ON/OFF, then Apply |
| AI Agent | Send natural-language instructions to your BYOK AI agent |
| AI-Generated Interfaces | List and run AI-designed GUI form specs |
| Logs | Tail recent logs for any service |

The web GUI shells out to the `overlay` CLI — it does not import it directly — so the GUI can run independently and the CLI works without the GUI.

---

## 12. AI-Generated GUIs

The BYOK AI agent can design **full graphical interfaces** from plain English. The AI outputs a JSON form spec; the web GUI renders it as an interactive form that submits back to the CLI.

### Workflow

```bash
# 1. Ask the AI to design a GUI form
overlay ai-gui "Create a form to back up Nextcloud to an S3 bucket daily with age encryption" --name backup-nextcloud

# 2. The AI writes ai-gui/generated/backup-nextcloud.json:
#    {
#      "title": "Backup Nextcloud",
#      "fields": [
#        {"name": "source", "type": "text", "label": "Source path", "default": "/var/www/html"},
#        {"name": "bucket", "type": "text", "label": "S3 bucket"},
#        {"name": "schedule", "type": "select", "label": "Schedule", "options": ["hourly","daily","weekly"], "default": "daily"},
#        {"name": "encrypt", "type": "boolean", "label": "Encrypt with age"}
#      ],
#      "cli_command": "overlay backup --source {{source}} --bucket {{bucket}} --schedule {{schedule}} --encrypt {{encrypt}}"
#    }

# 3. Open the web GUI → AI-Generated Interfaces → fill in the form → Run
#    The frontend interpolates {{field}} values and calls the CLI.
```

The AI can generate GUIs for:
- Creating/modifying overlay strategies
- Adding or removing services
- Running backups, updates, cert rotation
- Generating new `docker-compose.overlay.*.yml` snippets
- Any `overlay` CLI command with parameters

---

## 13. Optional Hermes Sidecar (Modular, Non-Blocking)

Hermes (Nous Research agent) is integrated as an **optional sidecar**. The overlay platform does **not** depend on Hermes.

### Design principles

| Principle | How it's met |
|-----------|--------------|
| Optional | `ENABLE_HERMES=false` by default; overlay works without it |
| Separate config | Hermes config at `~/.overlay/hermes/`; overlay config at `./.env` |
| Independent upgrade | `docker pull` / `pip install --upgrade` Hermes — no overlay reinstall |
| No breakage | If Hermes is absent, `/api/hermes/*` returns `disabled/reachable:false` |

### Commands

```bash
overlay enable hermes      # opt-in
overlay apply              # start Hermes sidecar
overlay hermes status      # check reachability on :8765
overlay hermes chat "hi"   # send message to Hermes
overlay hermes upgrade     # shows upgrade instructions (docker pull / pip)
overlay disable hermes     # opt-out; overlay keeps working
```

### Web GUI proxy

When `ENABLE_HERMES=true`, the overlay web GUI exposes:
- `GET  /api/hermes/status` — is Hermes reachable?
- `POST /api/hermes/chat` — send a message to Hermes

See `hermes/integration.md` for full details.

---

## 14. Updated Overall Usability Ranking

| Rank | Strategy / Layer | Setup Effort | Daily Use | GUI Quality | AI Maintainability | Hermes Dependent? |
|------|-----------------|--------------|-----------|-------------|-------------------|-------------------|
| 1 | Sovereign Personal Cloud | Medium | Very High | Excellent | High | No |
| 2 | Lightweight Homelab | Easy | High | Good | High | No |
| 3 | Decentralized Mesh Network | Medium | Medium | Mixed | Medium | No |
| 4 | Enterprise Zero Trust | Hard | High | Excellent | High | No |
| 5 | Air-Gapped / Privacy Extreme | Hard | Low | None | Low/Medium | No |
| — | Web GUI control layer | Easy | High | Good (FastAPI + vanilla JS) | High | Optional |
| — | AI-generated GUIs | Medium (AI config) | High | AI-designed forms | Very High | Optional |
| — | Hermes sidecar | Easy (opt-in) | N/A | Hermes webapp | High | N/A (optional) |

All workload strategies are **Hermes-independent**. Hermes is purely an optional add-on for users who want the Nous agent alongside their overlay stack.

