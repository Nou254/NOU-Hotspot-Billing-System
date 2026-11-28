# Local verification without Docker

Everything in this document runs on one Windows, macOS or Linux machine with
PostgreSQL and Redis installed as native services. No Docker, Kubernetes or
cloud account is used. The mock adapters are the default; real providers are
opt-in through `USE_REAL_ADAPTERS=true` and are never required to see the
product work end to end.

## 1. Prerequisites

| Component | Version | Check |
|---|---|---|
| Python | 3.12.x | `python --version` |
| Node.js | 22.x+ (24 works) | `node --version` |
| npm | 10+ | `npm --version` |
| PostgreSQL | 15+ | `psql --version` |
| Redis | 7+ | `redis-server --version` |
| uv | 0.4+ | `uv --version` |

Start PostgreSQL and Redis as services:

```bash
# Windows (PowerShell, once)
Get-Service postgresql* | Start-Service
redis-server --port 6379

# macOS
brew services start postgresql@16
brew services start redis

# Linux
sudo systemctl start postgresql redis
```

## 2. One-time setup

```bash
cd backend && uv sync && cd ..     # backend dependencies
npm install                        # frontend workspaces (npm, not pnpm)
cp .env.local.example .env.local   # edit if your Postgres credentials differ
make db-create                     # createdb + roles and extensions
make migrate                       # shared migration, then every tenant schema
make seed                          # SafariNet ISP + Mwangaza Fibre demo data
```

`make db-create` is idempotent. If your PostgreSQL superuser is not `postgres`,
set `PGUSER` first, and make sure the connection string in `.env.local` matches.

## 3. Run it

Backend, from `backend/`:

```bash
uv run uvicorn app.main:app --reload      # http://localhost:8000/v1/docs
# or, with the venv active: uvicorn app.main:app --reload
```

Frontend, from the repository root:

```bash
npm run dev          # all five apps: 3001, 3002, 3003, 3004, 3005
npm run dev -- captive          # one app by name
npm run dev -- 3001             # or by port
npm start            # production servers, after `npm run build`
```

Mock providers, one per terminal:

```bash
python tools/mocks/payment_server.py   # :9001 payments
python tools/mocks/sms_server.py       # :9002 SMS inbox
python tools/mocks/router_server.py    # :9003 router agent
```

Optional background jobs, from `backend/`:

```bash
uv run celery -A nou.core.celery_app.celery_app worker -Q payments,provisioning,billing,notifications,reports,cleanup -l info
uv run celery -A nou.core.celery_app.celery_app beat -l info
```

`make dev` and `make dev-full` remain as optional shortcuts; they run the same
commands. Nothing requires `make`.

| Surface | URL |
|---|---|
| API docs | http://localhost:8000/v1/docs |
| Captive portal | http://localhost:3001/?tenant=safarinet |
| Customer portal | http://localhost:3002/?tenant=safarinet |
| ISP admin | http://localhost:3003/?tenant=safarinet |
| Superadmin | http://localhost:3004 |
| Marketing site | http://localhost:3005/?tenant=safarinet |
| Mock payments | http://localhost:9001 |
| Mock SMS inbox | http://localhost:9002 |
| Mock router | http://localhost:9003 |

Every request carries the tenant as `?tenant=safarinet`, `X-Tenant-Slug:
safarinet`, or the subdomain when you map one in your hosts file.

## 4. Demo accounts

| Role | Email | Password |
|---|---|---|
| ISP owner | `admin@safarinet.co.ke` | `Demo1234!` |
| ISP admin | `ops@safarinet.co.ke` | `Demo1234!` |
| N.O.U. superadmin | `admin@nouhb.ke` | `Demo1234!` |

Subscribers are seeded with numbers `+254712345001`–`+254712345005` in states
active, grace, suspended, pending and ended. Portal sign-in is by OTP; in local
mode the code is mirrored to http://localhost:9002.

## 5. The eight-step money loop

1. **Signup** — `POST /v1/public/signup` creates a tenant, its schema and the
   owner user, and runs the tenant migrations before returning.
2. **Router enrollment** — `POST /v1/isp/routers` (or the onboarding screen)
   issues a one-time token; the mock agent at :9003 accepts commands.
3. **Payment channel** — the seeded M-Pesa Paybill is verified; an unverified
   channel is rejected with `PAYMENT_CHANNEL_UNVERIFIED`.
4. **Package** — three packages with immutable versions; a subscription pins a
   version so a later price change cannot rewrite history.
5. **Captive portal** — `GET /v1/captive/config?tenant=safarinet` returns
   branding, packages and channels.
6. **Mock payment** — `POST /v1/captive/payment/initiate` returns a
   `provider_txn_id` and opens a `pending` transaction.
7. **Callback** — the mock dashboard's **Pay** button posts the provider
   callback; `POST /v1/webhooks/payment/callback` verifies the amount, marks the
   payment `succeeded`, activates the subscription and queues provisioning in
   one transaction.
8. **Provisioning → Connected** — the command is dispatched through the mock
   adapter, the router dashboard shows `activate`, and the portal status moves
   to `active`.

Drive the whole loop from the command line:

```bash
curl -s "http://localhost:8000/v1/captive/config?tenant=safarinet" | jq '.packages[0]'

curl -s -X POST "http://localhost:8000/v1/captive/payment/initiate?tenant=safarinet" \
  -H 'content-type: application/json' \
  -d '{"msisdn":"+254712345004","package_version_id":"<version_id>"}' | jq

curl -s -X POST "http://localhost:9001/api/simulate/<provider_txn_id>?tenant=safarinet" | jq
```

## 6. Time travel

```bash
make time-travel days=7 tenant=safarinet
```

This shifts the tenant's own timestamps back seven days and runs the lifecycle
scan: active → grace, grace → suspended, suspended → ended. Rewind with a
negative number. The system clock is never changed.

## 7. Screenshots

```bash
make dev            # in one terminal
make screenshots    # in another
```

All D02 screens are captured twice per theme (light/dark) at 1440×900 and
390×844, written to `screenshots/output/`, with `index.html` and
`manifest.json` generated alongside them. See `screenshots/README.md`.

## 8. Tests and checks

```bash
make test-unit
make test-integration     # needs PostgreSQL and Redis
make lint
make typecheck
```

## 9. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `connection refused :5432` | PostgreSQL not running | start the service |
| `password authentication failed` | role/database not created | `make db-create` |
| `Tenant not specified` | missing tenant selector | add `?tenant=safarinet` |
| `PAYMENT_CHANNEL_UNVERIFIED` | channel not verified in seed | `make reset-db` |
| `429 RATE_LIMITED` while developing | Redis bucket from earlier run | set `RATE_LIMIT_ENABLED=false` |
| Ports 3001–3005 in use | another dev server | stop it or change the app's `-p` flag |
| `alembic_version` missing | tenant schema never migrated | `make migrate` |

## 10. What is deliberately mocked

Payments, SMS/email and router transport are adapter interfaces with real
implementations in `backend/src/nou/adapters/`. The mock implementations are the
default in local mode, and the app refuses to start in production with a mock
adapter selected. WireGuard, S3 and the managed secret store are interface-only
until the corresponding runbook is executed.
