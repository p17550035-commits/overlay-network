#!/usr/bin/env python3
"""
overlay — Modular self-hosted overlay platform CLI.

Usage:
    overlay enable <service|strategy>
    overlay disable <service>
    overlay status
    overlay apply [--dry-run]
    overlay update [all|<service>]
    overlay logs <service>
    overlay shell <service>
    overlay doctor
    overlay backup
    overlay ai-task "<instruction>" [--auto-apply]
    overlay ai-gui "<instruction>" [--name <stem>]
    overlay hermes <status|upgrade|enable|disable|chat [msg]>
    overlay serve [--host <h>] [--port <p>]
    overlay init [--strategy <name>]

This orchestrates docker-compose overlays for self-hosted VPN / mesh /
encryption / storage workloads. It is modular: the CLI, web GUI, AI hook,
and Hermes sidecar are all optional layers. The core overlay works without
any of them.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT / ".env"
ENV_EXAMPLE = ROOT / "config" / "overlay.conf.example"
AI_GUI_DIR = ROOT / "ai-gui" / "generated"
AI_GUI_DIR.mkdir(parents=True, exist_ok=True)

SERVICES = {
    # strategy -> list of compose profiles
    "sovereign-cloud": ["nextcloud", "syncthing", "headscale"],
    "lightweight": ["wg-easy", "hoodik", "restic-backup"],
    "mesh-network": ["easytier", "ipfs", "storj-uplink"],
    "zero-trust": ["netbird", "vaulthalla", "kopia"],
    "airgapped": ["p2pvpn", "tahoe"],
    "web-gui": ["web-gui"],
    "hermes": ["hermes"],
}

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


def compose_files() -> list[str]:
    base = ["docker-compose.base.yml"]
    overlays = [
        "docker-compose.overlay.sovereign-cloud.yml",
        "docker-compose.overlay.lightweight.yml",
        "docker-compose.overlay.mesh-network.yml",
        "docker-compose.overlay.zero-trust.yml",
        "docker-compose.overlay.airgapped.yml",
        "docker-compose.overlay.web-gui.yml",
        "docker-compose.overlay.hermes.yml",
    ]
    return base + [f for f in overlays if (ROOT / f).exists()]


def run(cmd: list[str], dry_run: bool = False) -> int:
    print("+", " ".join(cmd))
    if dry_run:
        return 0
    return subprocess.call(cmd, cwd=ROOT)


# ---------------------------------------------------------------------------
# commands
# ---------------------------------------------------------------------------

def cmd_init(args: argparse.Namespace) -> int:
    env = load_env()
    if args.strategy:
        env["OVERLAY_STRATEGY"] = args.strategy
    # default all services off
    for profile in SERVICE_PROFILES:
        env[f"ENABLE_{profile.upper().replace('-', '_')}"] = "false"
    if args.strategy and args.strategy in SERVICES:
        for p in SERVICES[args.strategy]:
            env[f"ENABLE_{p.upper().replace('-', '_')}"] = "true"
    save_env(env)
    print(f"Initialized .env (strategy={args.strategy or 'none'})")
    return 0


def cmd_enable(args: argparse.Namespace) -> int:
    env = load_env()
    target = args.target
    key = f"ENABLE_{target.upper().replace('-', '_')}"
    if target in SERVICE_PROFILES:
        env[key] = "true"
        save_env(env)
        print(f"Enabled {target}. Run 'overlay apply' to start.")
    else:
        print(f"Unknown service/profile: {target}")
        print("Known:", ", ".join(sorted(SERVICE_PROFILES)))
        return 1
    return 0


def cmd_disable(args: argparse.Namespace) -> int:
    env = load_env()
    key = f"ENABLE_{args.target.upper().replace('-', '_')}"
    env[key] = "false"
    save_env(env)
    print(f"Disabled {args.target}. Run 'overlay apply' to stop.")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    env = load_env()
    print("Overlay status:")
    for profile in sorted(SERVICE_PROFILES):
        flag = env.get(f"ENABLE_{profile.upper().replace('-', '_')}", "false")
        print(f"  {profile:20s} -> {flag}")
    return 0


def cmd_apply(args: argparse.Namespace) -> int:
    files = compose_files()
    cmd = ["docker", "compose"] + [f"-f {f}" for f in files] + ["up", "-d"]
    if args.dry_run:
        print("[dry-run] would run:", " ".join(cmd))
        return 0
    return run(cmd, dry_run=False)


def cmd_update(args: argparse.Namespace) -> int:
    target = args.target
    if target == "all":
        return run(["docker", "compose"] + [f"-f {f}" for f in compose_files()] + ["pull"])
    if target in SERVICE_PROFILES:
        return run(["docker", "compose"] + [f"-f {f}" for f in compose_files()] + ["pull", target])
    print(f"Unknown service: {target}")
    return 1


def cmd_logs(args: argparse.Namespace) -> int:
    return run(["docker", "compose"] + [f"-f {f}" for f in compose_files()] + ["logs", "-f", args.service])


def cmd_shell(args: argparse.Namespace) -> int:
    return run(["docker", "compose"] + [f"-f {f}" for f in compose_files()] + ["exec", args.service, "sh"])


def cmd_doctor(args: argparse.Namespace) -> int:
    print("Overlay doctor:")
    for f in compose_files():
        p = ROOT / f
        if p.exists():
            print(f"  {f}: present")
        else:
            print(f"  {f}: MISSING")
    if not ENV_FILE.exists():
        print("  .env: MISSING (run 'overlay init')")
    else:
        print("  .env: present")
    # Hermes check
    hermes_env = Path.home() / ".overlay" / "hermes" / "config.yaml"
    print(f"  hermes config: {'present' if hermes_env.exists() else 'not configured (optional)'}")
    return 0


def cmd_backup(args: argparse.Namespace) -> int:
    # Placeholder: call restic or kopia depending on enabled profiles
    print("Backup not yet wired. Enable restic-backup or kopia and run manually via 'overlay shell <service>'.")
    return 0


def cmd_ai_task(args: argparse.Namespace) -> int:
    sys.path.insert(0, str(ROOT / "ai-hook"))
    try:
        from ai_interface import main as ai_main
    except ImportError:
        print("AI hook not available. Ensure ai-hook/ai_interface.py exists.")
        return 1
    # Rebuild argv for ai_interface
    sys.argv = ["ai_interface.py", args.instruction] + (["--apply"] if args.auto_apply else [])
    return ai_main()


# --- Hermes subcommands ---

def cmd_hermes(args: argparse.Namespace) -> int:
    sub = args.hermes_cmd
    hermes_dir = Path.home() / ".overlay" / "hermes"
    hermes_dir.mkdir(parents=True, exist_ok=True)

    if sub == "status":
        import socket
        s = socket.socket()
        s.settimeout(1)
        try:
            s.connect(("127.0.0.1", 8765))
            print("Hermes: reachable on 127.0.0.1:8765")
        except Exception:
            print("Hermes: not reachable (optional sidecar not running)")
        finally:
            s.close()
        return 0

    if sub == "upgrade":
        print("Hermes upgrade (manual):")
        print("  docker:   docker pull nousresearch/hermes-agent:latest && docker compose -f docker-compose.overlay.hermes.yml up -d hermes")
        print("  pip:      pip install --upgrade hermes-agent")
        print("  Config:   ~/.overlay/hermes/ (unchanged by upgrade)")
        return 0

    if sub == "enable":
        env = load_env()
        env["ENABLE_HERMES"] = "true"
        save_env(env)
        print("Hermes enabled. Run 'overlay apply' to start the sidecar.")
        return 0

    if sub == "disable":
        env = load_env()
        env["ENABLE_HERMES"] = "false"
        save_env(env)
        print("Hermes disabled. Overlay continues to work without it.")
        return 0

    if sub == "chat":
        msg = args.message or input("Hermes message: ")
        import urllib.request, urllib.parse
        data = urllib.parse.urlencode({"message": msg}).encode()
        try:
            req = urllib.request.Request("http://127.0.0.1:8765/chat", data=data, method="POST")
            with urllib.request.urlopen(req, timeout=10) as r:
                print(r.read().decode())
        except Exception as e:
            print(f"Could not reach Hermes: {e}")
            print("Start it with: overlay enable hermes && overlay apply")
        return 0

    print(f"Unknown hermes subcommand: {sub}")
    print("Known: status, upgrade, enable, disable, chat")
    return 1


# --- Web GUI server ---

def cmd_serve(args: argparse.Namespace) -> int:
    """Launch the FastAPI web GUI."""
    try:
        import uvicorn
    except ImportError:
        print("uvicorn not installed. pip install fastapi uvicorn python-multipart")
        return 1
    sys.path.insert(0, str(ROOT / "web-gui"))
    from app import app
    uvicorn.run(app, host=args.host, port=args.port, log_level="info")
    return 0


# --- AI-generated GUI ---

def cmd_ai_gui(args: argparse.Namespace) -> int:
    """Generate a GUI form spec from natural language using the AI hook."""
    sys.path.insert(0, str(ROOT / "ai-hook"))
    from ai_interface import gather_context, ask_ai, load_ai_config
    instruction = args.instruction
    cfg = load_ai_config()
    context = gather_context()
    spec_prompt = f"""
You are an AI assistant for the overlay platform. Given this instruction, produce a JSON GUI form specification.

Instruction: {instruction}

Context (current compose/services):
{context}

Output ONLY valid JSON with this schema:
{{
  "title": "string",
  "description": "string",
  "fields": [
    {{"name": "string", "type": "text|select|boolean|number", "label": "string", "options": ["..."] (for select), "default": "..."}}
  ],
  "cli_command": "overlay <command> {{field1}} {{field2}}",
  "description": "human-readable explanation"
}}

The cli_command uses Jinja-style {{field_name}} placeholders that the frontend will interpolate.
"""
    answer = ask_ai(spec_prompt, context, cfg)
    m = re.search(r"\{.*\}", answer, re.DOTALL)
    if m:
        spec = json.loads(m.group(0))
        out = AI_GUI_DIR / f"{args.name or 'generated'}.json"
        out.write_text(json.dumps(spec, indent=2))
        print(f"AI-generated GUI spec saved to {out}")
        print(json.dumps(spec, indent=2))
    else:
        print("AI did not return valid JSON. Raw response:")
        print(answer)
    return 0


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="overlay", description="Modular self-hosted overlay platform")
    sub = p.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Initialize .env and pick a strategy")
    p_init.add_argument("--strategy", choices=sorted(SERVICES), help="Strategy to pre-enable")
    p_init.set_defaults(func=cmd_init)

    p_en = sub.add_parser("enable", help="Enable a service/profile/overlay")
    p_en.add_argument("target", help="e.g. nextcloud, wg-easy, hermes, web-gui")
    p_en.set_defaults(func=cmd_enable)

    p_dis = sub.add_parser("disable", help="Disable a service/profile/overlay")
    p_dis.add_argument("target")
    p_dis.set_defaults(func=cmd_disable)

    sub.add_parser("status", help="Show enabled/disabled services").set_defaults(func=cmd_status)

    p_ap = sub.add_parser("apply", help="Apply (start) enabled services")
    p_ap.add_argument("--dry-run", action="store_true")
    p_ap.set_defaults(func=cmd_apply)

    p_up = sub.add_parser("update", help="Pull/update images")
    p_up.add_argument("target", nargs="?", default="all")
    p_up.set_defaults(func=cmd_update)

    p_log = sub.add_parser("logs", help="Show recent logs for a service")
    p_log.add_argument("service")
    p_log.set_defaults(func=cmd_logs)

    p_sh = sub.add_parser("shell", help="Open a shell in a service container")
    p_sh.add_argument("service")
    p_sh.set_defaults(func=cmd_shell)

    sub.add_parser("doctor", help="Self-diagnose configs and files").set_defaults(func=cmd_doctor)
    sub.add_parser("backup", help="Run enabled backups").set_defaults(func=cmd_backup)

    p_ai = sub.add_parser("ai-task", help="Send an instruction to the BYOK AI agent")
    p_ai.add_argument("instruction")
    p_ai.add_argument("--auto-apply", action="store_true")
    p_ai.set_defaults(func=cmd_ai_task)

    p_aigui = sub.add_parser("ai-gui", help="Generate an AI-designed GUI form spec from natural language")
    p_aigui.add_argument("instruction")
    p_aigui.add_argument("--name", default="generated", help="Output filename stem")
    p_aigui.set_defaults(func=cmd_ai_gui)

    p_hermes = sub.add_parser("hermes", help="Manage optional Hermes sidecar")
    hsub = p_hermes.add_subparsers(dest="hermes_cmd", required=True)
    hsub.add_parser("status", help="Check if Hermes is reachable").set_defaults(func=cmd_hermes)
    hsub.add_parser("upgrade", help="Show Hermes upgrade instructions").set_defaults(func=cmd_hermes)
    hsub.add_parser("enable", help="Enable Hermes sidecar").set_defaults(func=cmd_hermes)
    hsub.add_parser("disable", help="Disable Hermes sidecar").set_defaults(func=cmd_hermes)
    p_hchat = hsub.add_parser("chat", help="Send a message to Hermes")
    p_hchat.add_argument("message", nargs="?")
    p_hchat.set_defaults(func=cmd_hermes)

    p_serve = sub.add_parser("serve", help="Launch the web GUI server")
    p_serve.add_argument("--host", default="0.0.0.0")
    p_serve.add_argument("--port", type=int, default=8080)
    p_serve.set_defaults(func=cmd_serve)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
