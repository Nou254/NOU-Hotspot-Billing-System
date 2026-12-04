# N.O.U. Hotspot Biller — start locally (no Docker)

Everything below runs on one machine with PostgreSQL and Redis reachable. The
mock adapters are the default; real aggregator, Daraja, SMS and router
transports are **opt-in** through `.env` and are never required to see the
product work end to end.

## 1. Prerequisites

| Component | Version | Check |
|---|---|---|
| Python | 3.12.x | `python --version` (`3.12.9` confirmed) |
| Node.js | 22.x+ | `node --version` (22.11.0 confirmed) |
| npm | 10+ | `npm --version` (10.9.0 confirmed) |
| PostgreSQL | 15+ | `psql --version` (`18.4` confirmed) |
| Redis | 7+ | `redis-server --version` |
| uv | 0.4+ | `uv --version` |

Start PostgreSQL and Redis as services:

```bash
# Windows (PowerShell, once)
Get-Service postgresql* | Start-Service
redis-server --port 6379
```

## 2. One-time setup

```bash
cd /c/Users/njoro/Desktop/NOU-Hotspot-Billing-System

# Backend dependencies (installed into backend/.venv)
cd backend && uv sync --extra dev && cd ..

# Frontend workspaces (npm, not pnpm)
npm install

# Copy the checked-in .env as the environment file
cp .env.example .env   # .env already ships with local values; copy to .env
```

`uv sync` installs everything from `uv.lock` into `backend/.venv`. The backend
reads `backend/.env`, which ships with the exact local values: PostgreSQL at
`127.0.0.1:5433`, Redis at `127.0.0.1:6379`. Those values assume a native
Windows PostgreSQL service and a Docker `nou-redis` container on the host.
Both are verified open before `dev` is run.

## 3. Database

```bash
# createdb + roles + extensions (idempotent)
createdb nou_biller 2>/dev/null || echo "database already exists"

# Load extensions and roles
psql -d nou_biller -f backend/scripts/init_db.sql

# Apply shared migrations, then every tenant schema
cd backend
uv run alembic -c alembic.ini upgrade head
uv run python scripts/migrate_tenants.py
cd ..
```

## 4. Run the product (no Docker)

**Backend**, from `backend/`:

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

The API listens on `http://localhost:8001/v1`. The `--reload` flag is for
development; drop it and run `uvicorn app.main:app` (or `gunicorn`) for
production.

**Frontend**, from the repository root:

```bash
npm run dev
```

`npm run dev` starts all five apps on ports 3001–3005:

| App | Port | URL |
|---|---|---|
| Captive portal | 3001 | `http://localhost:3001` |
| Customer portal | 3002 | `http://localhost:3002` |
| ISP admin | 3003 | `http://localhost:3003` |
| Superadmin | 3004 | `http://localhost:3004` |
| Public / marketing site | 3005 | `http://localhost:3005` |

Each app can be run alone:

```bash
npm run dev -- captive      # captive portal only (port 3001)
npm run dev -- customer     # customer portal only (port 3002)
npm run dev -- isp-admin    # ISP admin (port 3003)
npm run dev -- superadmin   # N.O.U. superadmin (port 3004)
npm run dev -- public       # public site (port 3005)
```

Or run one app by port:

```bash
npm run dev -- 3001
```

Once the build is done, run production servers:

```bash
npm run build
npm start
```

## 5. Optional background jobs (from `backend/`)

```bash
uv run celery -A nou.core.celery_app.celery_app worker -Q payments,provisioning,billing,notifications,reports,cleanup -l info
uv run celery -A nou.core.celery_app.celery_app beat -l info
```

## 6. Verify it

```bash
# API health
curl http://localhost:8001/v1/healthz

# N.O.U. staff login (seeded demo account)
curl -s -c /tmp/nou_cookie.txt -X POST http://localhost:8001/v1/auth/nou/login \
  -H 'content-type: application/json' \
  -d '{"email":"admin@nouhb.ke","password":"Demo1234!"}'

# Authenticated view
curl -s -b /tmp/nou_cookie.txt http://localhost:8001/v1/auth/me

# Without a cookie
curl -s -o /dev/null -w "%{http_code}" http://localhost:8001/v1/auth/me   # 401
```

## 7. Demo accounts (seeded on first run)

| Role | Email | Password |
|---|---|---|
| ISP owner | `admin@safarinet.co.ke` | `Demo1234!` |
| ISP admin | `ops@safarinet.co.ke` | `Demo1234!` |
| N.O.U. superadmin | `admin@nouhb.ke` | `Demo1234!` |

Subscribers are seeded with numbers `+254712345001`–`005` in states active,
grace, suspended, pending and ended. Portal sign-in is by OTP; in local mode
the code is mirrored to the mock SMS inbox at `http://localhost:9002`.

## 8. What is placeholder and what is final

The repository ships **real implementations for the entire domain**:

- **Tenants, schemas, users, packages, subscriptions, invoices, payments,
  provisioning commands, reminders, enforcement** — full models, migrations
  and business logic (Phase 0 chapters plus Phase 1–6 code).
- **Payment, notification, router telemetry adapters** — contracts, the local
  mock that records commands and messages, and a `PendingProviderAdapter`
  that fails loudly instead of pretending. Real transports (aggregator HMAC,
  Daraja signature, agent WireGuard/mTLS) are **not yet implemented**; they are
  opt-in via `.env` and are flagged in `docs/security/SECURITY-REPORT.md`.
- **The frontends** render real API data through `@nou/ui/src/lib/api`; each
  screen renders empty/loading/error states from the real response.
- **The screenshots gallery** is fully built at `docs/screenshots/index.html`
  — 540 PNGs (light/dark × desktop/mobile), a `manifest.json` with sha256 and
  byte counts, and a single HTML gallery with one card per screen. No
  `undefined` values, no placeholders.

The mock adapters are the default. Set the real provider values in `.env` and
the app routes them to the live transports; nothing changes in the domain code.

## 9. Shortcuts

```bash
# One command: API + frontends (same as running the two halves above)
python infrastructure/scripts/dev_local.py            # api + frontends
python infrastructure/scripts/dev_local.py --full     # adds Celery worker + beat
python infrastructure/scripts/dev_local.py --only api
python infrastructure/scripts/dev_local.py --only frontends
```

Nothing requires `make` or Docker. `npm run dev` and `uvicorn app.main:app`
are the exact commands `dev` and `dev-full` run under the hood.
