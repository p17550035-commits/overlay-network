# Hermes + Overlay Platform Integration
#
# Hermes is integrated as an OPTIONAL sidecar. The overlay platform does NOT
# depend on Hermes. If Hermes is absent or stopped, overlay continues to work
# normally via CLI and web GUI.
#
# ## Architecture
#
#   overlay (CLI + web GUI + AI hook)
#         |
#         |-- optional proxy: /api/hermes/*  -->  Hermes API (localhost:8765)
#         |
#         |-- overlay CLI: `overlay hermes status | upgrade | enable | disable | chat`
#
# Hermes runs in its own container (or as a pip-installed process) with its own
# config directory at ~/.overlay/hermes/. Overlay config lives in ./ .env and
# docker-compose.*.yml. The two are decoupled.
#
# ## Upgrade path (no overlay reinstall)
#
#   1. Docker: `docker pull nousresearch/hermes-agent:latest`
#   2. Restart:  `docker compose -f docker-compose.overlay.hermes.yml up -d hermes`
#   3. Or pip:   `pip install --upgrade hermes-agent`
#
# Overlay config and data are untouched. You can upgrade Hermes independently
# of the overlay platform, and vice versa.
#
# ## Enable / disable
#
#   overlay enable hermes     # sets ENABLE_HERMES=true in .env
#   overlay apply             # starts the Hermes sidecar
#   overlay hermes status     # checks if Hermes is reachable on :8765
#   overlay hermes chat "hi"  # send a message to Hermes
#
#   overlay disable hermes    # sets ENABLE_HERMES=false
#   overlay apply             # stops the Hermes sidecar
#
# ## Web GUI integration
#
# When ENABLE_HERMES=true, the overlay web GUI exposes:
#   GET  /api/hermes/status   — is Hermes reachable?
#   POST /api/hermes/chat     — send a message to Hermes
#
# If Hermes is not enabled, these endpoints return disabled/reachable:false.
#
# ## Security
#
# Hermes binds to 127.0.0.1:8765 inside the container, mapped to host port 8765.
# The overlay web GUI proxies to it. No external exposure unless you explicitly
# publish the port or configure a reverse proxy.
