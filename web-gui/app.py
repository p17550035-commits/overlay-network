#!/usr/bin/env python3
"""
web-gui/app.py — FastAPI backend for the overlay platform web GUI.

Endpoints:
  GET    /api/status          — enabled/disabled services + strategies
  POST   /api/enable          — {target}
  POST   /api/disable         — {target}
  POST   /api/apply           — apply enabled compose
  GET    /api/logs?service=X  — recent logs for a service
  POST   /api/ai-task         — {instruction, auto_apply}
  GET    /api/ai-gui          — list generated AI GUI specs
  POST   /api/ai-gui/run      — run an AI-generated GUI form (interpolate CLI)
  GET    /api/hermes/status   — proxy to Hermes if enabled
  POST   /api/hermes/chat     — proxy to Hermes if enabled

The backend shells out to the `overlay` CLI. It does not import the CLI
directly so the GUI can run independently of the CLI's Python deps.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT / ".env"
AI_GUI_DIR = ROOT / "ai-gui" / "generated"
AI_GUI_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Overlay Platform Web GUI")

# ---------------------------------------------------------------------------
# models
# ---------------------------------------------------------------------------

class Toggle(BaseModel):
    target: str

class AITask(BaseModel):
    instruction: str
    auto_apply: bool = False

class AGuiRun(BaseModel):
    spec: str          # filename stem, e.g. "backup-nextcloud"
    values: dict[str, Any]


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def load_env() -> dict[str, str]:
    env: dict[str, str] = {}
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()
    return env


def save_env(env: dict[str, str]) -> None:
    lines = [f"{k}={v}" for k, v in env.items()]
    ENV_FILE.write_text("\n".join(lines) + "\n")


SERVICE_PROFILES = {
    "nextcloud": ["nextcloud", "db"],
    "syncthing": ["syncthing"],
    "headscale": ["headscale"],
    "wg-easy": ["wg-easy"],
    "hoodik": ["hoodik"],
    "restic-backup": ["restic-backup"],
    "easytier": ["easytier"],
    "ipfs": ["ipfs"],
    "storj-uplink": ["storj-uplink"],
    "netbird": ["netbird"],
    "vaulthalla": ["vaulthalla", "vt-db"],
    "kopia": ["kopia"],
    "p2pvpn": ["p2pvpn"],
    "tahoe": ["tahoe"],
    "web-gui": ["web-gui"],
    "hermes": ["hermes"],
}

STRATEGIES = {
    "sovereign-cloud": ["nextcloud", "syncthing", "headscale"],
    "lightweight": ["wg-easy", "hoodik", "restic-backup"],
    "mesh-network": ["easytier", "ipfs", "storj-uplink"],
    "zero-trust": ["netbird", "vaulthalla", "kopia"],
    "airgapped": ["p2pvpn", "tahoe"],
}


def cli(args: list[str]) -> tuple[int, str, str]:
    """Run the overlay CLI and return (rc, stdout, stderr)."""
    cli_path = ROOT / "cli" / "overlay.py"
    cmd = [sys.executable if hasattr(sys, 'executable') else "python3", str(cli_path)] + args
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return proc.returncode, proc.stdout, proc.stderr


import sys  # noqa: E402


# ---------------------------------------------------------------------------
# routes
# ---------------------------------------------------------------------------

@app.get("/api/status")
def api_status():
    env = load_env()
    services = []
    for profile in sorted(SERVICE_PROFILES):
        services.append({
            "name": profile,
            "enabled": env.get(f"ENABLE_{profile.upper().replace('-', '_')}", "false") == "true",
            "profiles": SERVICE_PROFILES[profile],
        })
    strategies = []
    for name, members in STRATEGIES.items():
        strategies.append({
            "name": name,
            "enabled": all(
                env.get(f"ENABLE_{m.upper().replace('-', '_')}", "false") == "true"
                for m in members
            ),
            "members": members,
        })
    return {"services": services, "strategies": strategies}


@app.post("/api/enable")
def api_enable(t: Toggle):
    env = load_env()
    key = f"ENABLE_{t.target.upper().replace('-', '_')}"
    if t.target not in SERVICE_PROFILES:
        raise HTTPException(status_code=400, detail=f"Unknown target: {t.target}")
    env[key] = "true"
    save_env(env)
    return {"ok": True, "target": t.target, "enabled": True}


@app.post("/api/disable")
def api_disable(t: Toggle):
    env = load_env()
    key = f"ENABLE_{t.target.upper().replace('-', '_')}"
    env[key] = "false"
    save_env(env)
    return {"ok": True, "target": t.target, "enabled": False}


@app.post("/api/apply")
def api_apply():
    rc, out, err = cli(["apply"])
    if rc != 0:
        raise HTTPException(status_code=500, detail=err or out)
    return {"ok": True, "output": out}


@app.get("/api/logs")
def api_logs(service: str):
    rc, out, err = cli(["logs", "--tail", "100", service])
    if rc != 0:
        raise HTTPException(status_code=500, detail=err or out)
    return {"service": service, "logs": out}


@app.post("/api/ai-task")
def api_ai_task(t: AITask):
    rc, out, err = cli(["ai-task", t.instruction] + (["--auto-apply"] if t.auto_apply else []))
    if rc != 0:
        raise HTTPException(status_code=500, detail=err or out)
    return {"response": out}


@app.get("/api/ai-gui")
def api_ai_gui_list():
    specs = []
    if AI_GUI_DIR.exists():
        for f in sorted(AI_GUI_DIR.glob("*.json")):
            specs.append({"name": f.stem, "file": f.name})
    return {"specs": specs}


@app.post("/api/ai-gui/run")
def api_ai_gui_run(r: AGuiRun):
    spec_file = AI_GUI_DIR / f"{r.spec}.json"
    if not spec_file.exists():
        # try with .json appended
        spec_file = AI_GUI_DIR / f"{r.spec}.json"
    if not spec_file.exists():
        raise HTTPException(status_code=404, detail=f"AI GUI spec not found: {r.spec}")
    spec = json.loads(spec_file.read_text())
    cli_cmd = spec.get("cli_command", "")
    # Interpolate {{field}} placeholders
    for k, v in r.values.items():
        cli_cmd = cli_cmd.replace(f"{{{{{k}}}}}", str(v))
    # Split and run
    import shlex
    args = shlex.split(cli_cmd)
    rc, out, err = cli(args)
    if rc != 0:
        raise HTTPException(status_code=500, detail=err or out)
    return {"ok": True, "spec": spec, "command": cli_cmd, "output": out}


# --- Hermes proxy ---

@app.get("/api/hermes/status")
def api_hermes_status():
    env = load_env()
    if env.get("ENABLE_HERMES", "false") != "true":
        return {"enabled": False, "reachable": False}
    import socket
    s = socket.socket()
    s.settimeout(1)
    try:
        s.connect(("127.0.0.1", 8765))
        return {"enabled": True, "reachable": True}
    except Exception:
        return {"enabled": True, "reachable": False}
    finally:
        s.close()


@app.post("/api/hermes/chat")
def api_hermes_chat(t: Toggle):
    # reuse target field as message
    import urllib.request, urllib.parse
    data = urllib.parse.urlencode({"message": t.target}).encode()
    try:
        req = urllib.request.Request("http://127.0.0.1:8765/chat", data=data, method="POST")
        with urllib.request.urlopen(req, timeout=10) as r:
            return JSONResponse(content={"response": r.read().decode()})
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


# ---------------------------------------------------------------------------
# static frontend
# ---------------------------------------------------------------------------

@app.get("/", response_class=HTMLResponse)
def root():
    return FileResponse(ROOT / "web-gui" / "static" / "index.html")

app.mount("/static", StaticFiles(directory=ROOT / "web-gui" / "static"), name="static")
