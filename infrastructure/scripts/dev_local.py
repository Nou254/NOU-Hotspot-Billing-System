"""Run the whole product locally without Docker.

Starts the API and the five Next.js apps, prefixing every log line with the
process name. Ctrl+C stops everything.

    python infrastructure/scripts/dev_local.py             # api + frontends
    python infrastructure/scripts/dev_local.py --full      # adds Celery worker and beat
    python infrastructure/scripts/dev_local.py --only api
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
COLOURS = ("\\033[36m", "\\033[35m", "\\033[33m", "\\033[32m", "\\033[34m", "\\033[91m", "\\033[96m")


@dataclass(frozen=True)
class Service:
    name: str
    command: list[str]
    cwd: Path


def load_env() -> None:
    """Load the repository-root .env into the child environment."""
    env_file = ROOT / ".env"
    if not env_file.exists():
        print("warning: .env is missing; copy .env.example to .env")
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
        Service("api", [*py, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8001", "--reload"], BACKEND),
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
                    [manager, "--dir", str(ROOT / "frontend" / "apps" / app), "run", "dev"],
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
        items = [item for item in items if item.name in only]
    return items


def init_superadmin() -> None:
    """Seed the N.O.U. platform superadmin account (local dev only).

    Writes a PBKDF2-hashed password directly into ``public.nou_staff`` so that
    ``POST /v1/auth/nou/login`` works out of the box. The plaintext is only
    visible in the calling process environment, never in the database.
    """
    import os
    import sys

    from sqlalchemy import text

    sys.path.insert(0, str(ROOT / "backend" / "src"))
    from nou.config import get_settings
    from nou.core.database import get_engine, get_session_factory
    from nou.core.security.passwords import hash_password

    settings = get_settings()
    if settings.environment is not get_settings().__class__.LOCAL:
        print("superadmin bootstrap: skipped outside LOCAL environment")
        return

    if os.environ.get("NOU_BILLER_SUPERADMIN") != "1":
        return

    email = os.environ.get("NOU_BILLER_SUPERADMIN_EMAIL", "admin@nouhb.ke")
    password = os.environ.get("NOU_BILLER_SUPERADMIN_PASSWORD", "Demo1234!")
    role = os.environ.get("NOU_BILLER_SUPERADMIN_ROLE", "nou_superadmin")

    engine = get_engine()
    factory = get_session_factory()
    with engine.connect() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM public.nou_staff WHERE lower(email) = lower(:email)"),
            {"email": email},
        ).first()
        if exists is not None:
            print(f"superadmin already present: {email}")
            return
        conn.execute(
            text(
                """
                INSERT INTO public.nou_staff (
                    id, email, name, role, password_hash, mfa_secret_enc,
                    mfa_enrolled, is_active, last_login_at
                ) VALUES (
                    :id, :email, :name, :role, :password_hash, NULL, false,
                    true, NULL
                )
                """
            ),
            {
                "id": os.urandom(16).hex(),
                "email": email,
                "name": "Platform Admin",
                "role": role,
                "password_hash": hash_password(password),
            },
        )
        conn.commit()
    print(f"seeded N.O.U. superadmin {email} (role={role})")


def stream(process: subprocess.Popen[str], name: str, colour: str) -> None:
    assert process.stdout is not None
    for line in process.stdout:
        sys.stdout.write(f"{colour}[{name:<10}]\\033[0m {line}")
        sys.stdout.flush()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="also run Celery worker and beat")
    parser.add_argument("--only", default="", help="comma-separated: api,frontends")
    parser.add_argument(
        "--init-superadmin",
        action="store_true",
        help="seed the N.O.U. superadmin account in public.nou_staff then exit",
    )
    args = parser.parse_args()

    only: set[str] = set()
    if args.only:
        only = {part.strip() for part in args.only.split(",") if part.strip()}
        if "frontends" in only:
            only |= {"captive", "customer", "isp-admin", "superadmin", "public"}

    if args.init_superadmin:
        init_superadmin()
        return 0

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

    print(f"\n  API      http://localhost:8001/v1/docs")
    print(f"  portal   http://localhost:3001")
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
