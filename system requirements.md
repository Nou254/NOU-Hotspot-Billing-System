# Development Requirements — Stack, Database, Infrastructure, Rules

This is the technical specification for building the system. Concrete versions, concrete sizing, concrete rules. Everything here is a decision, not an option — alternatives are noted only where the choice depends on a fact not yet known.

---

## 1. Runtime and Language Requirements

### 1.1 Backend

| Component | Version | Rationale |
|---|---|---|
| **Python** | 3.12.x | Pinned minor. 3.12 has performance improvements over 3.11 and is stable. |
| **FastAPI** | 0.115.x | Pinned minor. Async-native, OpenAPI generation built in. |
| **Pydantic** | 2.x | Model validation, used by FastAPI automatically. |
| **SQLAlchemy** | 2.0.x | Async ORM. Use `async_sessionmaker`, not legacy `sessionmaker`. |
| **Alembic** | 1.13.x | Schema migrations. Extended for per-tenant schema migrations (see §2.6). |
| **Uvicorn** | 0.32.x | ASGI server. Run behind Gunicorn for multi-worker. |
| **Gunicorn** | 23.x | Process manager. `--worker-class uvicorn.workers.UvicornWorker`. |
| **Celery** | 5.4.x | Task queue. Redis broker and result backend. |
| **Redis-py** | 5.x | Redis client, async. |
| **asyncpg** | 0.30.x | PostgreSQL driver, async-native. Faster than psycopg for async workloads. |
| **httpx** | 0.27.x | HTTP client for external calls (payment providers, notification providers). |
| **cryptography** | 43.x | For HMAC, encryption at rest, token signing. |
| **pytest** | 8.x | Test framework. |
| **pytest-asyncio** | 0.24.x | Async test support. |
| **ruff** | 0.7.x | Linter and formatter. Replaces flake8, isort, black. |
| **mypy** | 1.13.x | Static type checking. Strict mode. |

**Async everywhere.** Every I/O operation — database, Redis, HTTP, file — must be `async`. Synchronous code in the request path is a defect, not a preference.

**Type hints mandatory.** `mypy --strict` in CI. No `Any` in application code except at explicit boundaries (JSON payloads from external providers, before validation).

### 1.2 Frontend

| Component | Version | Rationale |
|---|---|---|
| **Node.js** | 22.x LTS | Long-term support, matches Next.js requirement. |
| **React** | 18.3.x | Concurrent features, Suspense. |
| **Next.js** | 14.2.x | App Router for ISP admin and superadmin. Server components where appropriate. |
| **TypeScript** | 5.6.x | Strict mode. |
| **Tailwind CSS** | 3.4.x | Utility-first, no runtime CSS-in-JS overhead. |
| **TanStack Query** | 5.x | Server state management. Replaces Redux for data fetching. |
| **React Hook Form** | 7.x | Form state. |
| **Zod** | 3.23.x | Client-side schema validation, mirrors Pydantic schemas. |
| **Playwright** | 1.48.x | End-to-end tests. |
| **Vitest** | 2.1.x | Unit tests. |
| **ESLint** | 9.x | Linting. |
| **Prettier** | 3.3.x | Formatting. |

**Two separate frontend applications:**
- **Customer application** (`portal/`) — captive portal + customer portal. Next.js static export for captive portal (must load with no backend reachable), Next.js SSR for customer portal.
- **Admin application** (`admin/`) — ISP admin + superadmin. Next.js SSR, deployed separately, different auth model.

**Why separate applications:** the captive portal must load with zero internet available (that's the whole point of a captive portal). The customer portal must load over mobile data with normal session semantics. The admin application has different auth requirements and different build cadence. Three deployment targets, not one.

### 1.3 The Router Agent

**Language:** RouterOS scripting for the agent itself (it must run on the router). A minimal Python companion script may run on a small local device for diagnostics — but the agent proper is RouterOS script.

**Why not a compiled binary:** routers have limited storage, no package manager, and no way to run arbitrary executables on most MikroTik hardware. The agent must be a scheduled script that polls the platform, executes commands via the RouterOS API from inside the router, and reports results. This is a constraint of the platform, not a preference.

---

## 2. Database Requirements

### 2.1 PostgreSQL

| Item | Requirement |
|---|---|
| **Version** | 16.x |
| **Extensions** | `pg_stat_statements`, `pgcrypto`, `uuid-ossp` (or `gen_random_uuid()` from 13+), `pg_trgm` (search), `btree_gin` (composite indexes) |
| **Encoding** | UTF-8 |
| **Collation** | `en_US.UTF-8` (or `C` for identifier columns if using pure ASCII) |
| **Time zone** | Database stored in UTC. Application converts to `Africa/Nairobi` for display. |
| **Connection pool** | PgBouncer in transaction mode. Application connects through PgBouncer, not directly to Postgres. |
| **Max connections** | Postgres `max_connections=200`. PgBouncer `default_pool_size=20` per application instance. |

### 2.2 Tenant Isolation Strategy

**Schema-per-tenant.** Not `tenant_id` columns. Not row-level security. Separate schemas.

**Why:** the strongest isolation available in PostgreSQL. A query issued in the context of Tenant A cannot reach Tenant B's tables because the database session has `search_path` set to Tenant A's schema and no permission on Tenant B's. A code bug that forgets a `WHERE tenant_id` clause becomes a bug that returns Tenant A's rows — not Tenant B's. The failure mode is safe.

**Schema naming:** `tenant_{uuid_without_hyphens}`. Never tenant name (names change), never sequential integers (guessable).

**Shared schemas:**
- `public` — tenant metadata, plan catalog, N.O.U. superadmin entities, the tenant registry
- `platform` — platform fee entries, platform invoices, platform invoice payments (N.O.U.'s revenue — not tenant-scoped)

**Tenant schemas contain:** subscribers, packages, package versions, subscriber subscriptions, subscriber payments, routers, router sites, sessions, commands, notifications, audit logs scoped to that tenant.

**The three integrity constraints (§2.7)** are enforced as:
- Package version immutability: `CHECK (locked_at IS NULL OR edited = false)` with a trigger preventing UPDATE on locked rows
- Plan version immutability: same pattern, in `public`
- Financial ledger separation: no foreign key from `platform.fee_entries` to any tenant's `subscriber_payments`. Structurally impossible to join.

### 2.3 Required PostgreSQL Configuration

```
shared_buffers = 25% of RAM
effective_cache_size = 75% of RAM
work_mem = 16MB (default; tune per-query)
maintenance_work_mem = 1GB
max_wal_size = 4GB
min_wal_size = 1GB
checkpoint_completion_target = 0.9
wal_level = replica
max_wal_senders = 10
wal_compression = on
log_min_duration_statement = 500ms
log_checkpoints = on
log_lock_waits = on
log_temp_files = 0
statement_timeout = 30s (per session, overridden per query type)
idle_in_transaction_session_timeout = 60s
```

### 2.4 Sizing at Phase 1

| Environment | Instance | Storage | Justification |
|---|---|---|---|
| **Development** | 2 vCPU, 4GB RAM | 20GB SSD | Local docker-compose or small cloud instance |
| **Staging** | 4 vCPU, 16GB RAM | 100GB SSD | Production-scale data, non-prod access |
| **Production (Phase 1)** | 4 vCPU, 16GB RAM | 200GB SSD | 100 tenants, 50,000 subscribers, 7-year retention |
| **Production (Phase 2 projection)** | 8 vCPU, 32GB RAM | 500GB SSD | 250 tenants, 150,000 subscribers |

**Read replica** required in production from day one. All reporting and reconciliation queries hit the replica. Only transactional writes and immediately-consistent reads hit primary.

### 2.5 Backup Requirements

| Layer | Frequency | Retention | Storage |
|---|---|---|---|
| **Continuous WAL archiving** | Continuous | 7 days | Object storage |
| **Base backup (full)** | Daily | 30 days | Object storage |
| **Weekly archive** | Weekly | 1 year | Cold object storage |
| **Per-tenant logical export** | Weekly | 90 days | Object storage (for tenant offboarding) |

**Restore must be tested monthly.** A backup that has never been restored is not a backup. The restoration drill is a scheduled task, not an emergency procedure.

### 2.6 Migration Strategy

**Per-tenant migrations** are the operational cost of schema-per-tenant. The strategy:

1. Migrations live in `alembic/versions/`.
2. Each migration declares `target: shared | tenant | both`.
3. `alembic upgrade head` runs shared migrations against `public` and `platform`.
4. A migration runner iterates all tenant schemas and applies tenant migrations in a bounded loop.
5. Migration state per tenant is tracked in a `public.tenant_migrations` table (`tenant_id`, `migration_id`, `applied_at`, `status`).
6. A migration that fails on any tenant halts the loop and alerts. The migration is never partially applied across tenants — it either completes everywhere or rolls back everywhere.

**Migration rules:**
- Every migration must be reversible (`downgrade()` implemented).
- Every migration must be idempotent (safe to re-run).
- No migration may modify data without a preceding backup.
- Column drops use a two-step process: deprecate (stop using) in one release, drop in the next.
- New columns are nullable or have defaults — never a NOT NULL column without a default on a large table.

### 2.7 The Three Mandatory Integrity Locks

These are non-negotiable. Each is enforced at the database layer, not the application layer.

**Lock 1 — Package version immutability:**
```sql
ALTER TABLE tenant_x.package_versions
  ADD COLUMN locked_at TIMESTAMPTZ;
-- Set on first purchase reference (via trigger or application)
CREATE OR REPLACE FUNCTION prevent_locked_package_edit()
RETURNS TRIGGER AS $$
BEGIN
  IF OLD.locked_at IS NOT NULL AND NEW.* IS DISTINCT FROM OLD.* THEN
    RAISE EXCEPTION 'package version % is locked', OLD.id;
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;
```

**Lock 2 — Plan version immutability:** same pattern in `public.platform_plan_versions`.

**Lock 3 — Financial separation:** no foreign key from `platform.fee_entries` to any `tenant_x.subscriber_payments`. Enforced by convention (no cross-schema FK) and by a check in the migration linter.

---

## 3. Cache and Queue

### 3.1 Redis

| Item | Requirement |
|---|---|
| **Version** | 7.2.x |
| **Deployment** | Managed (AWS ElastiCache, DigitalOcean Managed Redis) or self-hosted with Sentinel for HA |
| **Memory** | 2GB at Phase 1, 4GB at Phase 2 |
| **Eviction policy** | `noeviction` for job queues and critical caches; separate Redis instance or database index for evictable caches |
| **Persistence** | AOF `everysec` + RDB every 15 minutes. Redis is not the source of truth for anything — if it dies, nothing is lost permanently. But it should be recoverable. |

**Redis is used for:**
- Celery broker and result backend
- Session store (short-lived, evictable)
- Rate limiting counters (short-lived, evictable)
- Idempotency key store (60-second windows — short-lived but must not be evicted early; use `noeviction` on this keyspace)
- Cache for reference data (plan catalog, tenant config — evictable)

**Redis is never used for:** command queue (that's PostgreSQL), financial records, tenant data, session state that must survive restart.

### 3.2 Celery Workers

**Queues and worker pools:**

| Queue | Purpose | Worker concurrency | Priority |
|---|---|---|---|
| `billing` | Monthly invoice generation, snapshot calculation | 2 | High |
| `payments` | Callback processing, verification, reconciliation | 4 | Critical |
| `provisioning` | Command dispatch, retry | 4 | High |
| `notifications` | SMS, email | 8 | Medium |
| `reports` | Scheduled report generation | 2 | Low |
| `cleanup` | Data retention, expired token cleanup | 1 | Low |

**Rules:**
- Every task must be idempotent.
- Every task must have a timeout. No unbounded tasks.
- Every task must have a retry policy defined at declaration, not at runtime.
- Long-running tasks (> 5 minutes) must check for cancellation between batches.
- Critical queue (`payments`) must never be blocked by low-priority work — separate worker pools, separate Redis broker priorities.

---

## 4. Object Storage

**Purpose:** backups, exports, invoice PDFs, tenant logos, report files.

**Provider:** S3-compatible (AWS S3, DigitalOcean Spaces, Cloudflare R2). Must support server-side encryption.

**Bucket structure:**
```
{env}-backups/{date}/{backup_type}/
{env}-tenant-exports/{tenant_id}/{export_id}/
{env}-invoices/{tenant_id}/{invoice_id}.pdf
{env}-assets/{tenant_id}/logos/
{env}-reports/{tenant_id}/{report_id}.csv
```

**Rules:**
- Every object has a lifecycle policy.
- Every object is encrypted at rest with tenant-scoped keys where the object contains tenant data.
- Every signed URL has a 15-minute expiry.
- No public bucket. Ever. Access only via signed URL or authenticated API.

---

## 5. Infrastructure Topology

### 5.1 Environments

| Environment | Purpose | Access | Data | Availability |
|---|---|---|---|---|
| **Local** | Development on developer machine | Developer | Synthetic | N/A |
| **Dev** | Shared dev environment | Engineering | Synthetic | Best effort |
| **Staging** | Pre-production, full integration | Engineering + QA | Production-anonymized | 99% |
| **Production** | Live | Engineering + operations + N.O.U. staff | Live | 99.5% |

**Data flow:** Local → Dev → Staging → Production. Data does not flow backward. Production data does not enter Dev. Staging gets anonymized production snapshots for realistic testing.

### 5.2 Compute

**Container orchestration:** Kubernetes (managed — EKS, DOKS, or GKE) or Docker Swarm if the team is small and K8s overhead is unjustified. **Recommendation for Phase 1: managed Kubernetes.** The operational cost of a small K8s cluster is now lower than the operational cost of managing EC2 instances with Ansible.

**Phase 1 production cluster (Kenya or nearest region):**

| Component | Replicas | Resource per replica |
|---|---|---|
| API server (FastAPI) | 3 | 2 vCPU, 4GB RAM |
| Celery worker — payments | 2 | 2 vCPU, 4GB RAM |
| Celery worker — provisioning | 2 | 2 vCPU, 4GB RAM |
| Celery worker — notifications | 2 | 1 vCPU, 2GB RAM |
| Celery worker — billing | 1 | 1 vCPU, 2GB RAM |
| Celery worker — reports, cleanup | 1 | 1 vCPU, 2GB RAM |
| Celery beat (scheduler) | 1 (singleton) | 0.5 vCPU, 1GB RAM |
| Admin frontend | 2 | 1 vCPU, 2GB RAM |
| Customer portal | 2 | 1 vCPU, 2GB RAM |
| Captive portal (static) | CDN-served | N/A |
| PgBouncer | 2 | 1 vCPU, 2GB RAM |
| Redis | Managed | N/A |
| PostgreSQL | Managed | See §2.4 |

**Region selection:** closest region to Kenya that has the required managed services. Candidate: `af-south-1` (Cape Town) for AWS, or DigitalOcean's `Amsterdam` / `Frankfurt` if latency is acceptable. **Measure latency to Nairobi first** — if a managed Postgres in Cape Town has 80ms+ RTT to Nairobi, use a local region or a hybrid architecture.

### 5.3 Networking

**Load balancer** — managed (ALB, DO Load Balancer). Terminates TLS, routes to API and frontends.

**TLS certificates** — Let's Encrypt via cert-manager or managed. TLS 1.3 minimum. TLS 1.2 accepted only for legacy clients, with HSTS.

**DNS** — Route53, Cloudflare, or equivalent. Two record types:
- `app.nou.ke` — admin application
- `<tenant>.nou.ke` — customer portal (per-tenant subdomain)
- `portal.<custom-domain>` — custom domain for tenants on Premium plan (Phase 2)
- `api.nou.ke` — API gateway

**WireGuard** — the platform runs its own WireGuard concentrator for router tunnels. This is a small always-on service, separately deployed from the main API. It uses a dedicated port (51820/udp) and its own IP allocation (`10.66.0.0/16` per the enrollment architecture).

**DDoS protection** — provider-level (Cloudflare, AWS Shield Standard). Application-level rate limiting in FastAPI.

**WAF** — managed WAF (AWS WAF, Cloudflare WAF) in front of all endpoints. Blocks by OWASP top 10 baseline, plus tenant-specific rules as they emerge.

### 5.4 Secrets Management

**Provider:** AWS Secrets Manager, HashiCorp Vault, or cloud-equivalent.

**What lives in the secret store:**
- Database passwords (Postgres, PgBouncer)
- Redis password (if enabled)
- JWT signing keys
- HMAC keys for enrollment tokens
- Encryption keys for `provider_credentials` table
- Payment provider API keys (per tenant and platform-level)
- SMS provider credentials
- WireGuard private keys (router-bound, generated per router)
- S3 access keys

**What does not live in the secret store:** anything that can be derived from something else, and anything that isn't a secret. Configuration is environment variables; secrets are secrets.

**Rotation:** database passwords quarterly, JWT keys annually or on suspected compromise, provider API keys per the provider's rotation policy, WireGuard keys per router on compromise.

### 5.5 CDN

**Purpose:** static assets for captive portal and customer portal, invoice PDFs, tenant logos, documentation.

**Provider:** Cloudflare (free tier sufficient for Phase 1), or CloudFront if AWS-native.

**Why the captive portal specifically needs a CDN:** a subscriber's browser is trying to reach a URL when the router intercepts it. The router can only intercept if the response comes from the network, not from a CDN cache that has stored the portal asset against a URL the router doesn't intercept. **The captive portal HTML must be served from the router's walled garden, not from CDN.** Static assets (CSS, JS, images) can be CDN-served after the initial HTML is loaded. This is a specific implementation detail — the CDN cannot front the captive portal's first byte.

---

## 6. Observability

### 6.1 Logging

**Structured JSON logs.** Every log entry contains: `timestamp`, `level`, `service`, `trace_id`, `span_id`, `tenant_id` (when applicable), `user_id` (when applicable), `request_id`, `message`, `extra` (structured context).

**Destinations:**
- Development: stdout
- Staging and production: Loki, CloudWatch Logs, or Datadog Logs (pick one; all work)
- Retention: 90 days hot, 1 year cold
- Aggregation: searchable by trace_id, tenant_id, time range

**What must never be logged:** passwords, tokens, API keys, card numbers, full PII (mask phone to last 4 digits in logs), WireGuard private keys, session IDs in plaintext.

### 6.2 Metrics

**Prometheus** (or cloud-equivalent like Datadog, New Relic).

**Required metric families:**

| Family | Examples |
|---|---|
| Request | `http_requests_total`, `http_request_duration_seconds`, `http_requests_in_flight` |
| Database | `db_pool_size`, `db_query_duration_seconds`, `db_connections_active`, `db_transaction_rollbacks_total` |
| Redis | `redis_ops_total`, `redis_memory_bytes`, `redis_evicted_keys_total` |
| Queue | `celery_tasks_in_flight`, `celery_task_duration_seconds`, `celery_queue_length`, `celery_task_failures_total` |
| Business — payment | `payment_initiated_total`, `payment_verified_total`, `payment_failed_total`, `payment_verification_latency_seconds` |
| Business — provisioning | `provisioning_commands_queued`, `provisioning_commands_succeeded`, `provisioning_commands_failed`, `provisioning_latency_seconds` |
| Business — subscription | `subscribers_active_total`, `subscribers_grace_total`, `subscribers_suspended_total`, `renewals_auto_total`, `renewals_manual_total` |
| Business — revenue | `platform_fee_entries_created_total`, `platform_invoices_issued_total`, `platform_invoice_payments_total` |

**Metric retention:** 13 months at 15-second resolution, aggregated to 5-minute after 30 days.

### 6.3 Tracing

**OpenTelemetry.** Traces span: HTTP request → application → database → external API → queue publish → worker pickup → worker execution → external call. Every payment transaction and every provisioning command must be traceable end-to-end.

**Sample rate:** 10% of successful requests, 100% of errors, 100% of payment and provisioning flows. The last two are the ones you'll want when something goes wrong.

### 6.4 Alerting

**PagerDuty, Opsgenie, or self-hosted Grafana OnCall.**

| Severity | Condition | Response | Escalation |
|---|---|---|---|
| **P1 Critical** | Payment flow broken, provisioning dead, database down | 15 minutes | Page on-call, then engineering lead, then CTO |
| **P2 High** | API error rate > 1%, database replica lag > 30s, queue backlog > 1000 | 1 hour | Page on-call |
| **P3 Medium** | API p95 > 500ms sustained, Redis memory > 80%, disk > 80% | 4 hours | Notify on-call, no page |
| **P4 Low** | Certificate expiring in 14 days, backup failed once, single task failure | Next business day | Ticket |

**Alert fatigue is a failure mode.** Every alert must be actionable. An alert without a runbook is a defect. Review alerts monthly and remove any that fired but didn't warrant action.

---

## 7. CI/CD

### 7.1 Version Control

**GitHub** (or GitLab).

**Branching:** trunk-based with short-lived feature branches. `main` is always deployable.

**Branches:**
- `main` — production-ready, protected, no direct pushes
- `feature/{ticket-id}-{short-description}` — feature work
- `fix/{ticket-id}-{short-description}` — bug fixes
- `hotfix/{ticket-id}` — production emergencies

**Merging:** squash-merge to `main`. Every merge to `main` is a candidate release.

### 7.2 Pipeline

**On every push to a feature branch:**
- Lint (ruff, ESLint)
- Type check (mypy, tsc)
- Unit tests
- Build (backend container, frontend bundles)
- Security scan (Snyk, Dependabot)
- Secret scan (git-secrets, TruffleHog)

**On merge to `main`:**
- Everything above
- Integration tests
- Deploy to Dev automatically
- Deploy to Staging automatically
- Run smoke tests against Staging
- Manual approval → Deploy to Production

**On every deploy to Production:**
- Automated backup before deploy
- Blue-green deployment (or rolling with health checks)
- Automated smoke tests post-deploy
- Rollback on smoke test failure

**Rules:**
- Every PR requires at least one approving review.
- Every PR requires passing CI.
- Every PR must reference a ticket.
- Database migrations run automatically as part of deploy, with rollback tested.
- Feature flags gate risky changes; a merge is not a release unless the flag is on.

### 7.3 Release Cadence

**Phase 1 build:** deploy to Production weekly, on Tuesdays. Wednesday–Monday is available for hotfixes if something goes wrong.

**Phase 1 steady state:** deploy on demand, minimum once per week.

**No Friday deployments.** Ever. This is not negotiable.

---

## 8. Development Rules

### 8.1 Code Standards

**Python:**
- PEP 8 with 100-character line length.
- All public functions and classes have type hints and docstrings.
- All new code is `async` where I/O is involved.
- No `print()` in application code. Use `logging`.
- No bare `except:` clauses.
- No mutable default arguments.
- No `eval()` or `exec()`.
- Dependency versions pinned in `pyproject.toml`; lockfile in `uv.lock` (use `uv` not `pip`).

**TypeScript/React:**
- Strict mode in `tsconfig.json`.
- No `any`. Use `unknown` at boundaries and narrow.
- Functional components only. No class components.
- Hooks rules enforced by ESLint.
- One component per file, named export.
- No `console.log()` in committed code.

### 8.2 Testing

**Test pyramid:**
- Unit tests: 70% of test count. Fast, no I/O.
- Integration tests: 25% of test count. Real database (Postgres in Docker), real Redis. Mocked external providers.
- End-to-end tests: 5% of test count. Playwright against a fully deployed environment.

**Coverage requirements:**
- Backend: 80% line coverage minimum per module. Financial and provisioning modules: 95%.
- Frontend: 70% line coverage minimum. Critical flows (checkout, renewal): 90%.
- Coverage is a floor, not a goal. A module with 100% coverage and bad tests is worse than a module with 70% coverage and good tests.

**Required test scenarios** (these are not optional):
- Payment: callback arrives 3 times, only one ledger entry created.
- Payment: callback arrives before initiation record exists, rejected.
- Payment: initiation called twice within 60 seconds, second call returns existing transaction.
- Provisioning: command dispatched twice to same router, only one execution.
- Provisioning: command fails, retries 5 times, dead-letters, subscriber enters `active_but_unservable`.
- Package: version edited after purchase, database trigger rejects.
- Subscription: calendar-month anchor preserved across February.
- Tenant enforcement: Day 31 fires, existing subscriber renewal is honoured.
- Financial: platform invoice reconstructable from snapshots alone, no subscriber payment read.

**Mock adapters:** payment and provisioning adapters have mock implementations used by integration and end-to-end tests. The mocks simulate all the failure modes (timeout, duplicate callback, partial success) so tests can exercise them without touching real providers.

### 8.3 API Standards

- REST with resource-oriented URLs.
- Version in URL: `/v1/`.
- JSON request and response bodies. `snake_case` in JSON.
- HTTP status codes used correctly. 400 for validation, 401 for unauthenticated, 403 for unauthorized, 404 for not found, 409 for conflict, 422 for unprocessable, 429 for rate limit, 500 for server error.
- Error responses follow RFC 7807 (Problem Details).
- Every endpoint documented in OpenAPI (generated by FastAPI).
- Every endpoint has integration tests.
- Pagination via cursor, not offset (except where offset is more appropriate — small bounded lists).
- Filtering, sorting, and field selection via query parameters, not custom body.

### 8.4 Database Rules

- No raw SQL in application code except where an ORM query cannot express the operation efficiently. Documented, reviewed, tested.
- Every query that touches a tenant schema must run within a session whose `search_path` is set to that tenant schema. This is enforced by the session factory, not by application code remembering to do it.
- No N+1 queries. Eager loading by default; lazy loading is a defect.
- Every table has: `id` (UUID v7), `created_at`, `updated_at`. Financial tables also have: `created_by`, `immutable` flag if applicable.
- Soft deletes only for entities where historical reference must survive. Hard deletes for expired tokens, completed jobs, processed callbacks after retention period.
- Foreign keys required everywhere the relationship is real. No "we'll enforce in application" for referential integrity.

### 8.5 Security Rules

- No secrets in code, ever. Secret store or environment variable only.
- No `eval`, `exec`, or dynamic code execution.
- Every query that reads user input uses parameterized SQL (via ORM or explicit parameters).
- Every API endpoint authenticates unless explicitly public.
- Every tenant-scoped endpoint validates tenant context against the authenticated user's tenant.
- Every callback endpoint verifies authenticity before doing anything else.
- Every admin action writes an audit log entry.
- Passwords hashed with bcrypt (cost factor 12) or Argon2id.
- Session tokens are JWT with short expiry (8 hours admin, 30 days subscriber) and refresh rotation.

### 8.6 The Rules That Are Not Negotiable

These are the rules that, if violated, mean the system is wrong at a fundamental level. They should be in the team's onboarding document, in the code review checklist, and in the build's pre-deploy verification.

**Rule 1 — The financial separation is absolute.**
No code path may join `platform.fee_entries` or `platform.invoices` to any tenant's `subscriber_payments`. A reviewer who sees such a join rejects the PR without discussion.

**Rule 2 — Enforcement cannot touch subscriber entitlements.**
Any code that transitions a tenant to `provisioning_blocked` or `suspended` must not modify any subscriber's subscription state. The two state machines are independent. A bug in one does not affect the other.

**Rule 3 — Package versions lock at first purchase.**
Once `locked_at` is set on a `package_versions` row, the row is immutable at the database level. No application code may edit it. No exception.

**Rule 4 — Callback does not equal payment.**
A payment enters `verified` only after provider evidence confirms it. A callback enters `verification_pending`, never `verified` directly. No exception.

**Rule 5 — Tenant isolation is enforced at the database, not the application.**
Every query that reads tenant data runs in a session whose search_path is the tenant's schema. Application code cannot query across tenants even if it tries.

**Rule 6 — Idempotency is structural, not best-effort.**
Payment callbacks are idempotent on `(tenant_id, provider, provider_txn_id)`. Payment initiations are idempotent on `(tenant_id, subscriber_id, package_version_id, phone, floor_to_60s(now))`. Provisioning commands are idempotent on `command_id`. These are database constraints, not application checks.

**Rule 7 — Currency is KES only.**
There is no currency column anywhere in the database. Amounts are stored as `BIGINT` minor units. Formatting happens at the presentation layer only. No exceptions.

**Rule 8 — No subscriber funds held by N.O.U.**
No table, no ledger, no code path represents subscriber money as N.O.U. assets. This is the legal posture. Violating it changes what N.O.U. is as a company.

**Rule 9 — Audit everything that matters.**
Every admin action, every financial event, every state transition, every credential rotation, every impersonation. Not for compliance theater — for investigation. When something goes wrong at 2 a.m., the audit log is the only record of what happened.

**Rule 10 — If a rule needs an exception, the rule is wrong.**
Exceptions are how architectures rot. If a legitimate case requires violating one of these rules, the rule is renegotiated with the whole team, documented, and versioned. Not excepted quietly.

---

## 9. Team and Process Requirements

### 9.1 Minimum Team for Phase 1

| Role | FTE | Responsibility |
|---|---|---|
| **Technical Lead / Architect** | 1 | Architecture decisions, code review authority, escalation |
| **Backend Engineer** | 2 | FastAPI services, Celery workers, database, integrations |
| **Frontend Engineer** | 1–2 | Two Next.js applications, design system, captive portal performance |
| **DevOps / Platform Engineer** | 1 | Infrastructure, CI/CD, observability, security, deployments |
| **Product Manager** | 1 | Requirements, priorities, customer conversations |
| **Designer** | 0.5 | UX for captive portal, customer portal, admin |
| **QA Engineer** | 1 | Test plans, end-to-end testing, release verification |

**Minimum viable team: 7–8 people.** Smaller teams work but take longer and skip testing, which is exactly what a financial system cannot afford to skip.

### 9.2 Communication and Ceremony

- **Daily standup:** 15 minutes, per squad.
- **Weekly architecture review:** 1 hour, technical lead and any engineer with architecture proposals.
- **Weekly demo:** what shipped, what's blocked.
- **Sprint length:** 2 weeks. Longer sprints hide drift.
- **Retro:** every sprint.
- **Documentation:** living documents in the repository, not in a wiki that drifts. ADRs (Architecture Decision Records) for every significant decision.

### 9.3 Definition of Done for Any Ticket

A ticket is done when:
- Code is merged to `main` with passing CI.
- Tests are written and passing.
- Type hints are complete; no `Any` introduced.
- Documentation is updated (API contracts, ADRs, runbooks).
- Deployed to Staging and verified.
- Product owner has reviewed and accepted.
- Monitoring and alerts cover the new code path.

**"It works on my machine" is not done.** "It works in Staging with tests and monitoring" is done.

---

## 10. The Documented Development Rules

These are the artefacts that this specification produces. They are owned by N.O.U. and are the reference for engineering decisions.

| Document | Purpose |
|---|---|
| **Technical Stack Specification** | This document. The authoritative list of versions, tools, and choices. |
| **Database Standards** | The schema-per-tenant strategy, migration rules, the three integrity locks. |
| **API Standards** | REST conventions, error format, versioning, contract testing. |
| **Code Style Guide** | Python and TypeScript conventions, linting configuration, review checklist. |
| **Testing Standards** | Coverage requirements, required test scenarios, mock adapter usage. |
| **Infrastructure Architecture** | Compute topology, networking, sizing, environments, secrets. |
| **Deployment Runbook** | How to deploy, how to rollback, how to verify post-deploy. |
| **Observability Runbook** | What is monitored, what alerts mean, how to investigate. |
| **Security Standards** | Secrets, encryption, authentication, authorization, audit. |
| **On-Call Runbook** | Escalation, incident response, communications. |

Each of these is a Gate 2 or Gate 3 deliverable in the documentation plan. This specification is the input to all of them — they elaborate specific parts of what is stated here.

---

## 11. What This Specification Does Not Cover

For clarity, three things this document does not do, and where they live instead:

**Architecture patterns** — the five subsystems, the four state machines, the two ledgers. These are in the Architecture Document (Gate 0) and the technical specifications per subsystem (Gate 2).

**Product requirements** — what the system does for users. These are in the Product Scope and the functional requirements. This document is about how it is built, not what it does.

**Commercial and legal requirements** — pricing, terms of service, regulatory posture. These are in the commercial and legal documents (Gate 5). This document assumes their constraints (single currency, non-custody, no tax computation) but does not restate them.

---

## What This Means for the Build

The technical foundation is now fully specified. Every version, every tool, every standard, and every rule is a decision, not an option. An engineering team can start work against this document without further clarification on the stack, the database, the infrastructure, or the development rules.

The remaining work to start building:

1. **Confirm the region and managed services** — measure latency to Nairobi, choose between AWS af-south-1, DigitalOcean, or a local provider. This is a one-week exercise.

2. **Set up the initial repository structure** — backend, two frontends, infrastructure-as-code, CI/CD pipeline skeleton. This is a one-week exercise.

3. **Provision the three environments** (Dev, Staging, Production) with the topology in §5. This is two weeks, mostly waiting for managed services to provision.

4. **Write the first ADR** — the schema-per-tenant decision, with the reasoning from §2.2 documented for the team.

5. **Then begin Chapter 3 (Five Subsystems)** — the architecture elaboration, now with a technical foundation that it can rely on.

The technical requirements are settled. The next conversation is either confirming the choices in §1 and §2 (do you want a different cloud provider, a different database strategy, different frontend framework?) or moving to Chapter 3 to describe what gets built on this foundation.

**The question for you:** is this the technical foundation you want, or are there choices in §1–§5 you want to adjust before we lock the development requirements and proceed to the subsystem chapters?