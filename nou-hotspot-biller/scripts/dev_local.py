"""Run the whole product locally without Docker.

Starts the API, the three mock provider dashboards, and the five Next.js apps,
prefixing every log line with the process name. Ctrl+C stops everything.

    python scripts/dev_local.py              # api + mocks + frontends
    python scripts/dev_local.py --full       # adds Celery worker and beat
    python scripts/dev_local.py --only api,mocks
"""

from __future__ import annotations

import argparse
import os
import shutil
import signal
import subprocess
import sys
import threading
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
PYTHON = BACKEND / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
COLOURS = ("\033[36m", "\033[35m", "\033[33m", "\033[32m", "\033[34m", "\033[91m", "\033[96m")


@dataclass(frozen=True)
class Service:
    name: str
    command: list[str]
    cwd: Path


def load_env() -> None:
    """Load .env.local into the child environment without extra dependencies."""
    env_file = ROOT / ".env.local"
    if not env_file.exists():
        print("warning: .env.local is missing; copy .env.local.example")
        return
    for raw in env_file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def python_cmd() -> list[str]:
    if PYTHON.exists():
        return [str(PYTHON)]
    return ["uv", "run", "--project", str(BACKEND), "python"]


def package_manager() -> str | None:
    for candidate in ("npm", "pnpm"):
        if shutil.which(candidate):
            return candidate
    return None


def services(full: bool, only: set[str]) -> list[Service]:
    py = python_cmd()
    items: list[Service] = [
        Service("api", [*py, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000", "--reload"], BACKEND),
        Service("pay-mock", [*py, "tools/mocks/payment_server.py"], ROOT),
        Service("sms-mock", [*py, "tools/mocks/sms_server.py"], ROOT),
        Service("router-mock", [*py, "tools/mocks/router_server.py"], ROOT),
    ]
    manager = package_manager()
    if manager:
        for app, port in (
            ("captive", 3001),
            ("customer", 3002),
            ("isp-admin", 3003),
            ("superadmin", 3004),
            ("public", 3005),
        ):
            items.append(
                Service(
                    app,
                    [manager, "--dir", str(ROOT / "apps" / app), "run", "dev"],
                    ROOT,
                )
            )
    else:
        print("warning: npm is not on PATH; frontends will not start")

    if full:
        items += [
            Service("worker", [*py, "-m", "celery", "-A", "nou.core.celery_app.celery_app", "worker",
                               "-Q", "payments,provisioning,billing,notifications,reports,cleanup",
                               "-l", "info"], BACKEND),
            Service("beat", [*py, "-m", "celery", "-A", "nou.core.celery_app.celery_app",
                             "beat", "-l", "info"], BACKEND),
        ]

    if only:
        items = [item for item in items if item.name in only or ("mocks" in only and "mock" in item.name)]
    return items


def stream(process: subprocess.Popen[str], name: str, colour: str) -> None:
    assert process.stdout is not None
    for line in process.stdout:
        sys.stdout.write(f"{colour}[{name:<10}]\033[0m {line}")
        sys.stdout.flush()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="also run Celery worker and beat")
    parser.add_argument("--only", default="", help="comma-separated: api,mocks,frontends")
    args = parser.parse_args()

    only: set[str] = set()
    if args.only:
        only = {part.strip() for part in args.only.split(",") if part.strip()}
        if "frontends" in only:
            only |= {"captive", "customer", "isp-admin", "superadmin", "public"}

    load_env()
    started: list[tuple[Service, subprocess.Popen[str]]] = []
    for index, service in enumerate(services(args.full, only)):
        environment = dict(os.environ)
        environment["PYTHONUNBUFFERED"] = "1"
        try:
            process = subprocess.Popen(
                service.command,
                cwd=service.cwd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                env=environment,
            )
        except FileNotFoundError:
            print(f"[{service.name}] command not found: {service.command[0]}")
            continue
        started.append((service, process))
        threading.Thread(
            target=stream,
            args=(process, service.name, COLOURS[index % len(COLOURS)]),
            daemon=True,
        ).start()

    if not started:
        print("nothing started")
        return 1

    print(f"\n  API      http://localhost:8000/v1/docs")
    print(f"  portal   http://localhost:3001/?tenant=safarinet")
    print(f"  mocks    http://localhost:9001  http://localhost:9002  http://localhost:9003")
    print("  Ctrl+C to stop\n")

    stopping = False

    def stop(*_: object) -> None:
        nonlocal stopping
        if stopping:
            return
        stopping = True
        for _service, process in started:
            if process.poll() is None:
                process.terminate()

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)

    try:
        for _service, process in started:
            process.wait()
    finally:
        stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
