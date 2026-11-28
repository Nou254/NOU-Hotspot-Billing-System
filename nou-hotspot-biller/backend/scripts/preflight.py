"""Check the machine before ``make dev``.

Reports what is installed, what is listening and what is missing. Exits non-zero
only when something required is absent, so it is safe to call from the Makefile.
"""

from __future__ import annotations

import shutil
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REQUIRED_PORTS = {5432: "PostgreSQL", 6379: "Redis"}
OPTIONAL_PORTS = {8000: "API", 9001: "mock payment", 9002: "mock SMS", 9003: "mock router"}
FRONTEND_PORTS = {3001: "captive", 3002: "customer", 3003: "isp-admin", 3004: "superadmin", 3005: "public"}


def port_open(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.4)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def command_version(command: list[str]) -> str | None:
    try:
        output = subprocess.run(
            command, capture_output=True, text=True, timeout=10, check=False
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if output.returncode != 0:
        return None
    return (output.stdout or output.stderr).strip().splitlines()[0]


def main() -> int:
    problems: list[str] = []
    print("N.O.U. Hotspot Biller — local preflight\n")

    python = command_version([sys.executable, "--version"])
    print(f"  python      {python or 'missing'}")
    node = command_version(["node", "--version"])
    print(f"  node        {node or 'missing (screenshots need Node 18+)'}")
    if node is None:
        problems.append("Node.js is required for the frontends and screenshots")

    for port, name in REQUIRED_PORTS.items():
        state = "listening" if port_open(port) else "DOWN"
        print(f"  {name:<11} :{port} {state}")
        if not port_open(port):
            problems.append(f"{name} is not listening on {port}")

    print()
    for port, name in {**OPTIONAL_PORTS, **FRONTEND_PORTS}.items():
        print(f"  {name:<11} :{port} {'up' if port_open(port) else 'not running'}")

    env_file = ROOT / ".env.local"
    if not env_file.exists():
        problems.append(".env.local is missing (make env)")
    print(f"\n  .env.local  {'present' if env_file.exists() else 'MISSING'}")

    venv = ROOT / "backend" / ".venv"
    print(f"  backend venv {'present' if venv.exists() else 'MISSING (make setup)'}")

    if problems:
        print("\nBlocking issues:")
        for problem in problems:
            print(f"  ✗ {problem}")
        return 1
    print("\nReady. Run: make dev")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
