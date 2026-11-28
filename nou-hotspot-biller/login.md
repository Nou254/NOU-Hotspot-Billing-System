# Local sign-in and run guide

The database has been migrated and seeded. This file is the record of the demo
credentials, how to start the API and the frontends, and how to repeat the
database setup.

## Credentials

All demo accounts use the password `Demo1234!`.

| Audience                  | Where to sign in            | Workspace    | Email                   | Role             |
| ------------------------- | --------------------------- | ------------ | ----------------------- | ---------------- |
| ISP owner                 | http://localhost:3003/login | `safarinet`  | `admin@safarinet.co.ke` | `isp_owner`      |
| ISP admin                 | http://localhost:3003/login | `safarinet`  | `ops@safarinet.co.ke`   | `isp_admin`      |
| ISP owner (second tenant) | http://localhost:3003/login | `mwangaza`   | `admin@mwangaza.co.ke`  | `isp_owner`      |
| N.O.U. platform admin     | http://localhost:3004/login | not required | `admin@nouhb.ke`        | `nou_superadmin` |
| N.O.U. support            | http://localhost:3004/login | not required | `support@nouhb.ke`      | `nou_support`    |

The workspace is sent as `?tenant=<slug>` (or an `X-Tenant-Slug` header). The
login form defaults to `safarinet`; change the Workspace field to `mwangaza` to
sign in as the second tenant.

## What is already running

- PostgreSQL 18 on `127.0.0.1:5432`, database `nou_biller`, user `postgres`
  (password in `.env`).
- Redis on `127.0.0.1:6379` (sessions, rate limits, Celery broker).
- The shared schema plus one schema per demo tenant, seeded with packages,
  subscribers and billing history.

## Start the backend

From the repository root, in Git Bash:

```bash
cd backend
../.venv/Scripts/uvicorn.exe nou.main:app --host 127.0.0.1 --port 8000 --reload
```

Check it:

- liveness: http://127.0.0.1:8000/healthz
- API docs: http://127.0.0.1:8000/v1/docs

## Start the frontends

From the repository root:

```bash
npm run dev
```

That starts all five apps. To start one app only:

```bash
npm run dev --workspace apps/isp-admin
npm run dev --workspace apps/superadmin
```

| App        | URL                   | Purpose                    |
| ---------- | --------------------- | -------------------------- |
| captive    | http://localhost:3001 | hotspot portal             |
| customer   | http://localhost:3002 | subscriber self-service    |
| isp-admin  | http://localhost:3003 | ISP staff console          |
| superadmin | http://localhost:3004 | N.O.U. platform console    |
| public     | http://localhost:3005 | marketing site and sign-up |

Each app reads `NEXT_PUBLIC_API_URL` from its own `.env.local`, already set to
`http://localhost:8000`. The API allows all five origins (`ALLOWED_ORIGINS` in
`.env`).

## Checking the API directly

```bash
# ISP staff (tenant owner)
curl -X POST "http://127.0.0.1:8000/v1/auth/login?tenant=safarinet" \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@safarinet.co.ke","password":"Demo1234!"}'

# N.O.U. platform admin
curl -X POST "http://127.0.0.1:8000/v1/auth/nou/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@nouhb.ke","password":"Demo1234!"}'
```

Both return `access_token`, `expires_at` and `role`, and set the `nou_session`
cookie.

## Re-running the database setup

The setup below is already applied. Run it again only when you want a clean
database.

```bash
# shared schema (public/platform)
cd backend
../.venv/Scripts/alembic.exe upgrade head

# one tenant schema per tenant row
cd ..
./.venv/Scripts/python.exe backend/scripts/migrate_tenants.py

# demo tenants, users, packages, subscribers and billing history
./.venv/Scripts/python.exe backend/scripts/seed_dev_data.py --reset
```

`--reset` drops and rebuilds the tenant schemas; the shared tables are upserted.

## Local configuration notes

- `.env` at the repository root is the file the backend reads. It points
  `DATABASE_URL` and the Redis/Celery URLs at `127.0.0.1`, uses the mock payment
  and notification adapters, and signs local JWTs with HS256
  (`JWT_ALGORITHM=HS256`) so no key files are required.
- `backend/.env.local` carries the same local values for tools started inside
  `backend/`.
- Frontend env files: `apps/*/.env.local`.
