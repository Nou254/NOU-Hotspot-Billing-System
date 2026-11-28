# Verification record

Run date: 2026-11-07. Environment: Windows 11, Git Bash, Python 3.12.8, Node
24.18.0, PostgreSQL and Redis installed natively. **No Docker was used.**

This file records what was actually executed and what could not be executed in
this environment. A check that did not run is never reported as a pass.

## Executed

| Check | Command | Result |
|---|---|---|
| Python syntax, all backend and tooling modules | `python -m compileall -q backend/src/nou backend/scripts tools` | **pass**, exit 0 |
| Screen manifest size | `grep -c` over `screenshots/fixtures/screens.ts` | **pass**, 135 entries |
| Routed screens | same | **pass**, 91 |
| Named states | same | **pass**, 44 |
| Screenshot matrix arithmetic | 135 × 2 themes × 2 breakpoints | **pass**, 540 expected |
| Deliverables present | `ls docs/deliverables` | **pass**, D01–D10 |
| Milestones present | `ls docs/milestones` | **pass**, M0–M6 |
| Runbooks | `ls operations/runbooks \| wc -l` | **pass**, 22 |
| Screenshot tooling present | `screenshots/` tree | **pass**, config, spec, fixtures, gallery, comparison, workflow |
| No Docker dependency in the local path | review of `Makefile`, `LOCAL_VERIFICATION.md`, `scripts/dev_local.py` | **pass** |

## Not executed — blocked by the environment

| Check | Why it did not run | What it needs |
|---|---|---|
| `uv sync` / import the app | dependency download exceeded the 300 s command budget on every attempt; no `.venv` was produced | a machine with the Python wheels cached or a normal network |
| `from nou.main import app` / OpenAPI count | depends on the previous step | installed backend dependencies |
| `alembic upgrade head` | depends on dependencies and a running database reachable with the configured credentials | `make db-create`, `make migrate` |
| `seed_dev_data.py` | same | migrated database |
| `check_isolation.py` | needs two seeded tenant schemas | `make seed` |
| Money-loop smoke test | needs API, Redis and mock servers running | `make dev` |
| `make screenshots` (540 images) | needs `node_modules`, Playwright browsers and the five frontends | `pnpm install` + `make dev` |

These are **unverified**, not passing. `LOCAL_VERIFICATION.md` gives the exact
sequence to execute them on a machine with working package downloads.

## Static review performed

- All money-loop paths reviewed for transaction boundaries: activation, the
  `state_transitions` row and the provisioning command share one transaction.
- Duplicate-callback protection exists twice: the early return and the unique
  constraint `(provider, provider_txn_id)`.
- Amount mismatch is rejected before any activation.
- Seed identifiers are UUID v5, so screenshot output is deterministic.
- Seed shared writes use `ON CONFLICT`; tenant writes run after a `TRUNCATE`, so
  re-running the seed is safe.
- The isolation script runs each denied statement in its own transaction, so a
  PostgreSQL abort cannot mask the following scenario.
- `.env.local` carries only local placeholders; `Settings._production_guards`
  rejects them in production.

## Known gaps (tracked, not hidden)

1. **Named-state visuals.** All 44 states are registered and captured on their
   host routes with `?state=<id>`, but the frontend pages render the base route.
   State-specific variants remain a frontend task.
2. **Two public routes** (`/login`, `/privacy`) have no page; their captures are
   flagged with the HTTP status in `manifest.json` and the gallery.
3. **Real provider adapters.** Aggregator and Daraja classes are
   protocol-complete but the credentialed transports are placeholders, as are
   WireGuard, S3 and the managed secret store.
4. **N.O.U. MFA enrolment** is enforced by policy; the TOTP enrolment flow is
   not wired end to end.
5. **Celery task bodies.** `nou/workers/tasks.py` implements every task named in
   `beat_schedule`, but the per-module placeholder files under `nou/workers/*`
   remain stubs and are still imported by the Celery `include` list. The task
   names are explicit strings, so routing and the schedule are correct.

## Startup and PWA changes (2026-11-08)

| Change | Evidence |
|---|---|
| `uvicorn app.main:app --reload` runs from `backend/` | `backend/app/main.py` puts `src` on `sys.path` and re-exports `nou.main:app`; `python -m compileall backend/app` passes |
| `npm run dev` / `npm start` start all five apps | `scripts/dev-apps.mjs`, npm workspaces in the root `package.json`, `workspace:*` replaced with `*` in all five apps; `node --check` passes |
| Frontends are installable PWAs | `app/manifest.ts` in all five apps, `public/sw.js` in all five, production-only service worker registration, and 15 generated PNG icons (192, 512, maskable 512) with valid PNG signatures |
| `make` is no longer required | README and `LOCAL_VERIFICATION.md` now document npm + uvicorn; Makefile kept as an optional shortcut |

**npm install could not complete.** `https://registry.npmjs.org/next` transferred 320 KB
in 12 s (≈27 KB/s) and then timed out; the `next` metadata document alone is 31 MB.
No `node_modules` was produced, so no app could be started and no screenshot could
be captured. Images were **not** fabricated to fill the gap.

To produce the 540 images on a normal connection:

```bash
npm install
npm run dev            # in one terminal (or let it run in the background)
npm run screenshots    # in another: capture + gallery + manifest
```

`npm run screenshots` writes PNGs to `screenshots/output/{light,dark}/{desktop,mobile}/`
and then builds `index.html` and `manifest.json`; it exits non-zero unless all
540 images exist.

## Reproduce on a working machine

```bash
make setup && make env && make db-create && make migrate && make seed
make preflight
make dev                 # terminal 1
make screenshots         # terminal 2
cd backend && uv run python scripts/check_isolation.py
uv run pytest -m "unit or integration"
```
