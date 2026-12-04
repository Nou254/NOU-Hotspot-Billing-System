# Security scan — 2026-12-01

Scope: the repository — FastAPI backend, Celery tasks, adapters, all five
Next.js applications, infrastructure manifests and dependency lockfiles.

## Checks run

| Check | Command | Result |
|---|---|---|
| Python static security rules | `ruff check --select S src/nou` | **Pass** — 0 findings |
| Python dependency audit | `pip-audit` | **Pass** — 0 known vulnerabilities |
| Frontend production dependency audit | `npm audit --omit=dev --audit-level=high` | **Pass** — 0 vulnerabilities |
| Backend tests | `pytest -q` | **38 passed, 15 skipped** (e2e needs `NOU_E2E_BASE_URL`) |
| Deployed e2e (API, via ngrok) | `NOU_E2E_BASE_URL=... pytest tests/e2e/test_{security,lifecycle,money_loop}.py` | **10 passed** |
| Deployed e2e (public web) | `NOU_E2E_WEB_URL=... pytest tests/e2e/test_accessibility.py` | **3 passed** |
| Rate-limiter Redis outage | `NOU_RUN_INTEGRATION=1 pytest tests/integration/test_rate_limit_fallback.py` | **2 passed** |
| Frontend typechecks | `tsc --noEmit` for all five apps and `packages/ui` | **Pass** |
| OpenAPI contract | import `nou.main` and build schema | **Pass** — 132 paths |
| Secrets / private-key scan | ripgrep for AWS keys, live Stripe keys, PEM private keys | **Pass** — no matches |
| Tracked environment files | `git ls-files` + `git check-ignore` | **Pass** — only examples are tracked |

## Findings fixed in this pass

### 1. Authentication bypass with an arbitrary `X-API-Key`

`AuthenticationMiddleware` previously skipped authentication whenever the
header was present. Any caller could attach a dummy key and reach routes that
did not independently require an API-key dependency (including webhook routes
that read API-key scopes).

Fix: the header is now resolved through `_principal_from_api_key`; a missing,
forged, expired or revoked key produces `401 UNAUTHENTICATED` before the route
runs. Public paths still bypass session auth when no API key is supplied, and
webhook API keys are now actually verified.

### 2. Session cookie had no explicit expiry on deletion

Login cookies used a local helper per route, and logout used `delete_cookie`
without the cookie's domain/path. A stale cookie could be left behind for a
different host.

Fix: `api/cookies.py` is the single policy. Session cookies are `HttpOnly`,
`SameSite=Lax`, `Secure` in production, scoped to the configured domain/path,
and carry both `Max-Age` and `Expires`. Logout writes an empty cookie with
`Max-Age=0` and `Expires=Thu, 01 Jan 1970`, using the same domain/path.

### 3. Rate limiter trusted spoofed `X-Forwarded-For` and failed open

The limiter used the left-most `X-Forwarded-For` value, which is
client-controlled, and allowed all traffic during a Redis outage.

Fix: `client_ip` only reads `X-Forwarded-For` when `TRUSTED_PROXY_HOPS` is
configured, counting from the right-most proxy append. If Redis is unavailable,
a per-process bounded limiter enforces the same bucket capacities and returns
`429` with `Retry-After`.

### 4. API documentation and metrics exposed in production

`/v1/docs`, `/v1/openapi.json` and `/metrics` were reachable on every
deployment.

Fix: docs/OpenAPI are disabled when `ENVIRONMENT=production`. `/metrics`
requires `METRICS_TOKEN` in production and fails closed when the token is not
configured.

### 5. Unbounded request bodies and slow requests

There was no request size cap or server-side timeout.

Fix: `RequestBodyLimitMiddleware` reads in bounded chunks and returns
`413 PAYLOAD_TOO_LARGE` at `MAX_REQUEST_BODY_BYTES` (5 MiB default);
`RequestTimeoutMiddleware` cancels handlers after `REQUEST_TIMEOUT_SECONDS`
(30 s default). Both return problem+json responses.

### 6. Missing browser-write and response-header hardening

Fix: `CSRFOriginMiddleware` rejects unsafe cross-origin browser writes while
leaving server-to-server clients and same-origin writes alone. All responses
now carry `X-Content-Type-Options`, `X-Frame-Options: DENY`,
`Referrer-Policy`, a restrictive CSP, COOP/COEP/CORP, permissions policy and
`Cache-Control: no-store`. Server-generated 5xx `HTTPException` details are
replaced with a generic message; the request id remains the log correlation
key.

### 7. Runtime bug found by the audit

`core/database.py` used `uuid.UUID` without importing `uuid`, and defined
`coerce_binds` twice. The missing import would raise `NameError` on tenant and
platform session paths. Both are fixed; the module compiles and the session
helpers pass the test suite.

### 8. Vulnerable dependencies upgraded

| Package | Before | After | Relevant advisories |
|---|---|---|---|
| `fastapi` | 0.115.0 | 0.165.0 | enables Starlette 1.x |
| `starlette` | 0.38.6 | 1.10.0 | PYSEC-2026-161/1941/1943/2280/2281/248/249 |
| `opentelemetry-api/sdk/exporter` | 1.27.0 | 1.45.2 | GHSA-xcq7-p3pf-p88h, GHSA-mf5v-w3w3-f6cg |
| `opentelemetry-instrumentation-*` | 0.48b0 | 0.66b2 | version alignment |
| `protobuf` | 4.25.9 | 7.36.2 (lock) | PYSEC-2026-1805 |
| `pytest` | 8.3.3 | 9.0.3 | PYSEC-2026-1845 |
| `pytest-asyncio` | 0.24.0 | 1.5.0 | pytest 9 support |

`uv.lock` was regenerated and `npm audit fix` removed the critical
`cross-spawn` advisory.

### 9. OTP rate-limit bucket never matched the real route

The middleware keyed the OTP bucket on a path ending `/auth/otp/request`, but
the mounted route is `/v1/auth/customer/otp/request`. The bucket therefore never
applied and OTP requests were limited only by the much larger per-IP bucket.

Fix: match `/otp/request`. The Redis-outage integration test now exercises this
bucket and would fail on the old path.

### 10. Checkout failed for a new subscriber

`payments._subscriber` inserted a subscriber without `marketing_opt_in`, which
is `NOT NULL` with a Python-side (not server-side) default, so the first
checkout for an unknown number returned `500 INTERNAL_ERROR`.

Fix: the insert sets `marketing_opt_in = false`. The money-loop e2e test now
covers this path.

### 11. Activation command carried a UUID as `msisdn`

`activate_subscription` built the router `ACTIVATE` payload with
`"msisdn": subscription["subscriber_id"]`, a `UUID`. Serializing the command
raised `TypeError` after a successful payment callback and rolled the whole
verify-and-activate transaction back.

Fix: the subscriber's `msisdn` is loaded and sent. The money-loop e2e test now
runs checkout → callback → activation through the real middleware stack.

### 12. False Redis outages from a 2 s connect timeout

The async Redis client used `socket_connect_timeout=2`; Docker Desktop's port
proxy on Windows routinely takes ~2 s to accept the connection, so the app
silently used the rate-limit fallback and reported unhealthy Redis checks.

Fix: 5 s connect timeout. Under ngrok, `/v1/public/plans` now returns
`X-RateLimit-*` headers from the shared store instead of the fallback.

## Positive controls confirmed

- Production refuses mock payment/notification adapters, the environment
  secrets backend, placeholder secrets and non-HTTPS public origins.
- API keys are stored as SHA-256 hashes, scoped, revocable, and verified per
  request.
- Payment callbacks are signature/timestamp checked; a callback alone is not a
  payment.
- Tenant sessions set `search_path` and the tenant database role per
  transaction; platform sessions cannot read tenant schemas.
- ISP and superadmin routers are mounted behind role dependencies; customer
  endpoints derive the subscriber from signed claims, never request input.
- Webhooks and router-agent sync verify HMAC-SHA256 over the raw body.

## Edge DDoS protection

The application limiter runs after TLS and request buffering, so it cannot stop
a connection flood or a slowloris client. `infrastructure/kubernetes/base/
ingress.yaml` now adds that layer at the nginx ingress:

- `limit-connections: 20` concurrent connections per client IP,
- `limit-rps: 10` with a 3x burst, returning `429`,
- `proxy-body-size: 5m` matching the application body limit,
- 5 s connect / 30 s read and send timeouts,
- forwarded-header handling so the API's `TRUSTED_PROXY_HOPS=1` reads the
  peer address the ingress appended rather than a client-supplied value.

A volumetric L3/L4 flood still has to be absorbed by the network provider (or a
Cloudflare proxy in front of the ingress); no in-cluster control can do that.

## Verified end to end through ngrok

The API was run locally against the disposable Postgres/Redis stack, migrated,
seeded with the demo tenant and exposed on
`https://sculpture-outburst-smartness.ngrok-free.dev`.

- `10 passed`: headers, request id, anonymous `401`, unknown tenant,
  unauthenticated subscription, plan catalogue, unknown package (`409`), a
  health response that leaks no configuration, and the full money loop
  (checkout → mock provider callback → subscription active).
- `3 passed`: public web accessibility smoke checks (`/`, `/signup`).
- Redis was stopped while the tunnel was live: the first request was served by
  the route (which itself needs Redis and returned `500`), the second was
  refused by the local fallback with `429` and `Retry-After: 53`, and the
  shared limiter resumed once Redis restarted.

## Remaining limitations

- E2E runs require a reachable environment: `NOU_E2E_BASE_URL` for the API and
  `NOU_E2E_WEB_URL` for the public site. They are not part of the default
  `pytest` run.
- With Redis down, endpoints that need it (OTP request, sessions, idempotency)
  still fail; only the limiter degrades to the local fallback. A `503` for those
  routes would be more accurate than `500`.
- `ruff check` over the whole tree still reports pre-existing style findings
  outside the security rules; `ruff --select S` and all edited files pass.
