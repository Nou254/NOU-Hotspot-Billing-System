# NOU Hotspot Biller

Multi-tenant ISP billing SaaS for recurring hotspot subscriptions, built and operated by
**N.O.U. Digital Systems** (Nairobi, Kenya).

> **Status: implemented through Phase 6, with tracked exceptions.** The data model, tenant
> migrations, money loop, lifecycle, reconciliation, API routers and Celery task bodies are
> in place. Real provider transports (aggregator, Daraja, WireGuard, S3, managed secrets) are
> still interface-only, and the named-state visual variants in the frontends are outstanding.
> `VERIFICATION.md` records exactly what was executed and what was not.
>
> **Local development needs no Docker.** See [`LOCAL_VERIFICATION.md`](LOCAL_VERIFICATION.md).

---

## What the platform is

NOU Hotspot Biller lets an independent ISP run its subscriber business from one console:
packages and versions, subscribers and subscriptions, M-Pesa and card collection, MikroTik
hotspot provisioning, reminders and dunning, reporting, and the ISP's own platform billing
with N.O.U.

Three properties define the architecture:

1. **Non-custodial.** Subscriber payments settle directly to the ISP's merchant account.
   N.O.U. never holds, pools, or distributes subscriber money.
2. **Two ledgers, structurally separate.** Subscriber collections (Ledger 1) and N.O.U.
   platform revenue (Ledger 2) have no foreign key, view, or transaction between them.
3. **Schema-per-tenant isolation.** Every tenant owns a PostgreSQL schema. The session
   factory sets `search_path` and role per transaction; application code cannot cross
   tenants even if it forgets a filter.

The full behaviour is specified in the Phase 0 chapters. This repository is the contract's
expression in code.

## Applications

| Application | Host | Purpose |
|---|---|---|
| Captive portal | `<tenant>.nouhb.ke/portal` | Six routes; gets a device online. No JS theme, < 75KB. |
| Customer portal | `<tenant>.nouhb.ke` | OTP-authenticated account, renewal, mandates, receipts. |
| ISP admin | `admin.<tenant>.nouhb.ke` | The ISP's operational console. |
| N.O.U. superadmin | `admin.nouhb.ke` | Tenants, plans, invoices, enforcement, infrastructure. |
| API | `app.nouhb.ke` | FastAPI, `/v1`, session + API-key surfaces. |

## Stack

| Layer | Choice |
|---|---|
| Backend | Python 3.12, FastAPI 0.115, Pydantic 2, SQLAlchemy 2.0 (async), Alembic 1.13, Celery 5.4, Redis 7.2, PostgreSQL 16 |
| Frontend | React 18.3, Next.js 14.2, TypeScript 5.6 (strict), Tailwind CSS 3.4, TanStack Query 5, React Hook Form 7, Zod 3.23 |
| Router | MikroTik RouterOS 7.x (6.49 SSTP fallback), WireGuard tunnels, RouterOS agent |
| Payments | Aggregator-first (direct settlement), central Daraja / ISP Daraja as alternatives |
| Observability | Structured JSON logs, Prometheus metrics, OpenTelemetry traces |

Exact versions and the non-negotiable development rules are in
[`docs/chapters/`](docs/chapters/) and the Phase 0 development requirements.

## Repository layout

```
nou-hotspot-biller/
├── apps/                  # public, captive, customer, isp-admin, superadmin (Next.js)
├── packages/ui/           # the shared design system: tokens, components, hooks
├── backend/               # FastAPI app, state machines, adapters, workers, tests
│   └── src/nou/
│       ├── core/          # database, tenant session, Redis, Celery, security, audit
│       ├── models/        # SQLAlchemy models (shared + tenant template)
│       ├── schemas/       # Pydantic request/response models
│       ├── state_machines/# the four independent machines
│       ├── services/      # business logic per subsystem (Phase 1)
│       ├── adapters/      # payment, provisioning, notification, router (protocol + mock)
│       ├── api/           # /v1 routes, middleware, dependencies
│       └── workers/       # Celery tasks, six queues
├── docs/                  # chapters, design system, frontend rules, screens, ADRs
├── infrastructure/        # Terraform, Kubernetes, WireGuard, scripts
├── operations/            # runbooks, dashboards, alerts, status page
├── docs-public/           # the ISP developer portal
└── legal/                 # ToS, privacy, DPA, SLA, subscriber terms (counsel drafts)
```

## Getting started

Prerequisites: Python 3.12, Node 22+, npm 10+, PostgreSQL 15+, Redis 7.
Docker and `make` are not required.

**Backend** — from `backend/`:

```bash
uv sync                              # or: pip install -e .
uv run alembic upgrade head          # shared schema
uv run python scripts/migrate_tenants.py   # every tenant schema
uv run python scripts/seed_dev_data.py --reset
uvicorn app.main:app --reload        # http://localhost:8000/v1/docs
```

**Frontend** — from the repository root:

```bash
npm install
npm run dev                          # all five apps, hot reload
npm start                            # after `npm run build`, production servers
```

`npm run dev` starts captive :3001, customer :3002, ISP admin :3003,
superadmin :3004 and public :3005 through npm workspaces. To run one app:
`npm run dev -- captive` (or `npm run dev -- 3001`). Each app also starts on its
own with `npm run dev` / `npm start` from its directory. The frontends are
installable PWAs: `manifest.webmanifest`, app icons and an app-shell service
worker are served by every app, and the service worker registers on a
production build.

**Mock providers** — each in its own terminal:

```bash
python tools/mocks/payment_server.py   # :9001
python tools/mocks/sms_server.py       # :9002
python tools/mocks/router_server.py    # :9003
```

Demo accounts: `admin@safarinet.co.ke`, `ops@safarinet.co.ke` and the N.O.U.
`admin@nouhb.ke`, all with `Demo1234!`. Tenant selection is `?tenant=safarinet`,
`X-Tenant-Slug: safarinet`, or the subdomain.

Mock providers: payments on **9001**, SMS inbox on **9002**, router agent on
**9003**. Screenshots: `npm run screenshots` (540 PNGs across two themes and two
breakpoints, written to `screenshots/output/`). Time travel:
`make time-travel days=7 tenant=safarinet`.

Local endpoints:

| Service | URL |
|---|---|
| API + OpenAPI | http://localhost:8000/v1/docs |
| Public site and staff auth (P1–P7) | http://localhost:3005 |
| Captive portal | http://localhost:3001 |
| Customer portal | http://localhost:3002 |
| ISP admin | http://localhost:3003 |
| Superadmin | http://localhost:3004 |
| Mock payment provider | http://localhost:9100 |
| Mock SMS provider | http://localhost:9101 |

For local subdomain testing, add to `/etc/hosts`:

```
127.0.0.1 demo.nouhb.ke admin.demo.nouhb.ke admin.nouhb.ke app.nouhb.ke
```

The first tenant created by `make seed` uses the subdomain `demo`.

## Checks

```bash
make lint          # ruff + ESLint
make typecheck     # mypy --strict + tsc --noEmit
make test          # backend unit + integration, frontend unit
make test-e2e      # Playwright
make ci            # everything CI runs, locally
```

Coverage floors: backend 80% per module, 95% for financial and provisioning modules;
frontend 70%, 90% for checkout and renewal. The floors are enforced in CI.

The frontend gates are non-negotiable: token linter (no raw hex), computed contrast in both
themes, axe-core, visual regression, bundle size (captive < 75KB), screen inventory, and the
`data-theme` assertion (never `system`, never null).

## Where the specification lives

| Topic | Location |
|---|---|
| Product, actors, subsystems | `docs/chapters/01`–`03` |
| Tenant isolation, four layers | `docs/chapters/04`, ADR 0001 |
| State machines | `docs/chapters/05`, `backend/src/nou/state_machines/`, ADR 0003 |
| The two ledgers, pricing, invoicing | `docs/chapters/06`–`08`, ADR 0002 |
| Payments, reconciliation | `docs/chapters/09`–`10`, ADR 0005 |
| Enrollment, provisioning, queue | `docs/chapters/11`–`13`, ADR 0004 |
| Packages, lifecycle, notifications | `docs/chapters/14`–`16` |
| Applications and screen flows | `docs/chapters/17`–`20`, `docs/screens/` |
| Data model and API contracts | `docs/chapters/21`–`22` |
| Security, audit, privacy | `docs/chapters/23` |
| Phase 0, roadmap, testing, operations, legal | `docs/chapters/24`–`28`, `operations/`, `legal/` |
| Design system and rules | `docs/design-system/`, `docs/frontend-rules/` |

## Contribution

- Trunk-based development. `main` is always deployable. Short-lived
  `feature/{ticket}-{description}` branches, squash-merged.
- Every PR: one approval, passing CI, a referenced ticket, tests, complete type hints,
  updated documentation. No `Any` in application code, no `any` in TypeScript, no
  `console.log`, no `print`, no bare `except`.
- The rules that are not negotiable: financial separation, enforcement never touches
  subscriber entitlements, package versions lock at first purchase, a callback is not a
  payment, tenant isolation is enforced by the database, idempotency is structural, KES
  only, no subscriber funds held by N.O.U., audit everything that matters.
- No Friday deployments.

## License

Proprietary. © N.O.U. Digital Systems. All rights reserved. No use, copying, modification,
or distribution without written permission. Third-party dependencies retain their own
licenses (see the SBOM produced by CI).
