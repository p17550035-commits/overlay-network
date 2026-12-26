#!/usr/bin/env python3
"""
ai-hook/ai_interface.py — BYOK AI agent for the overlay platform.

Design goals:
  * User brings their own key (BYOK): OpenAI-compatible endpoint
    (OpenAI, NVIDIA NIM, Together.ai, local vLLM, Ollama, etc.).
  * Key never leaves the host; stored in ~/.overlay/ai.env.
  * AI can READ state, PROPOSE changes, and (optionally) APPLY them.
  * Default mode is propose-then-approve; --auto-apply opts into autonomy.

Usage:
    export OVERLAY_AI_API_KEY="sk-..."
    export OVERLAY_AI_BASE_URL="https://api.openai.com/v1"   # or your NIM/vLLM endpoint
    python ai-hook/ai_interface.py "Why is Nextcloud returning 502?"
    python ai-hook/ai_interface.py "Enable Headscale and add DNS for nas.home.arpa" --apply
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

try:
    import requests
except ImportError:  # pragma: no cover - requests is optional at import time
    requests = None

ROOT = Path(__file__).resolve().parents[1]
AI_ENV = Path.home() / ".overlay" / "ai.env"

SYSTEM_PROMPT = """You are an autonomous operations agent for the "overlay platform",
a modular self-hosted stack of open-source services (VPN, mesh, encrypted
storage, backups). You have read access to:
  - docker-compose.base.yml and docker-compose.overlay.*.yml
  - .env (enabled/disabled flags)
  - docker compose ps / logs output (provided by the user each turn)

You may:
  1. Inspect and explain the current state.
  2. Propose edits to .env (enable/disable services) and compose files.
  3. Propose maintenance: image pulls, restarts, cert rotation, backups.
  4. Generate new overlay snippets.

Safety rules:
  - NEVER execute destructive commands without explicit user approval.
  - Default mode: propose a diff and ask the user to run `overlay apply`.
  - Only execute if the user passed --auto-apply AND confirmed.
  - Respect third-party licenses (see licenses/ and THIRD_PARTY_NOTICES.txt).
  - Do not reveal or log the user's API key.
"""


def load_ai_config() -> dict[str, str]:
    cfg: dict[str, str] = {}
    if AI_ENV.exists():
        for line in AI_ENV.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            cfg[k.strip()] = v.strip()
    # Environment overrides
    cfg["OVERLAY_AI_API_KEY"] = os.environ.get("OVERLAY_AI_API_KEY", cfg.get("OVERLAY_AI_API_KEY", ""))
    cfg["OVERLAY_AI_BASE_URL"] = os.environ.get("OVERLAY_AI_BASE_URL", cfg.get("OVERLAY_AI_BASE_URL", "https://api.openai.com/v1"))
    return cfg


def gather_context() -> str:
    """Build a compact context block for the AI."""
    parts: list[str] = []
    env_file = ROOT / ".env"
    if env_file.exists():
        parts.append(f"## .env\n{env_file.read_text()}")
    for f in ["docker-compose.base.yml"] + sorted(ROOT.glob("docker-compose.overlay.*.yml")):
        parts.append(f"## {f.name}\n{f.read_text()[:4000]}")
    return "\n\n".join(parts)


def ask_ai(instruction: str, context: str, cfg: dict[str, str]) -> str:
    if not cfg.get("OVERLAY_AI_API_KEY"):
        return "ERROR: No OVERLAY_AI_API_KEY set. Create ~/.overlay/ai.env or export it."
    if requests is None:
        return "ERROR: 'requests' package not installed. pip install requests"

    base_url = cfg["OVERLAY_AI_BASE_URL"].rstrip("/")
    url = f"{base_url}/chat/completions"
    headers = {
        "Authorization": f"Bearer {cfg['OVERLAY_AI_API_KEY']}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": os.environ.get("OVERLAY_AI_MODEL", "gpt-4o-mini"),
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"### Context:\n{context}\n\n### Instruction:\n{instruction}"},
        ],
        "temperature": 0.2,
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]
    except Exception as exc:  # pragma: no cover - network
        return f"ERROR: AI request failed: {exc}"


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: ai_interface.py <instruction> [--apply]")
        return 1

    instruction = sys.argv[1]
    auto_apply = "--apply" in sys.argv

    cfg = load_ai_config()
    context = gather_context()
    answer = ask_ai(instruction, context, cfg)

    print("\n=== AI AGENT RESPONSE ===\n")
    print(answer)
    print("\n=== END ===\n")

    if auto_apply:
        print("[--apply] Autonomous execution is not yet wired in this skeleton.")
        print("Review the response above, then run the suggested commands manually.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
