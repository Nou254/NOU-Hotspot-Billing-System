You are scaffolding the codebase for a project called "NOU Hotspot Biller" — the
multi-tenant ISP billing SaaS operated by N.O.U. Digital Systems.

The full specification is in the markdown files in this directory. Read ALL of
them before writing a single file. The specification covers:

- 28 chapters (the architecture, the state machines, the two ledgers, the
  payment collection, the reconciliation, the router enrollment, the
  provisioning, the packages, the subscription lifecycle, the notifications,
  the applications, the data model, the API contracts, the security, the
  Phase 0 deliverables, the implementation roadmap, the testing, the
  operations, and the legal)
- The frontend design system (the two themes — Ocean Blue/White and
  Black/Gold — the typography, the components, the layout, the state
  rendering, the tenant branding boundaries, the accessibility)
- The frontend configuration rules (the numbered rules R1.1 through R15.6,
  the CI gates, the prohibitions)
- The screen inventory and flow logic (91 routed screens, 44 named states,
  the flows per application)
- The closed decisions (Position A — the platform's two themes, no tenant
  colour customisation; the pricing (base subscription + overage); the
  non-custody; the two ledgers; the four state machines; the 30-day
  windows; the billing run's schedule; the aggregator-first payments)

The product details:

- The company: N.O.U. Digital Systems
- The product: NOU Hotspot Biller
- The domain: nouhb.ke
- The subdomains: <tenant>.nouhb.ke (customer + captive portals),
  admin.<tenant>.nouhb.ke (ISP admin), admin.nouhb.ke (superadmin),
  app.nouhb.ke (API)
- The four applications: the captive portal, the customer portal, the ISP
  admin, the superadmin
- The themes: light (Ocean Blue #087EAD + White #FFFFFF) and dark
  (Black #101010 + Gold #D6B45C / #E6C66F) — position A, no tenant colour
  selection, only the logo and trading name
- The stack: Python 3.12 + FastAPI + SQLAlchemy 2.0 + Alembic + Celery +
  Redis + PostgreSQL 16; React 18 + Next.js 14 + TypeScript 5.6 + Tailwind
  CSS 3.4; MikroTik RouterOS 7.x primary, 6.49 SSTP fallback

Your task: scaffold the complete monorepo directory structure with all the
configuration files, the package definitions, the environment templates, the
Docker Compose, the CI pipeline skeleton, and the placeholder module structure
— BUT NOT the business logic (that is Phase 1's build, guided by the spec).

Read the specification first. Then produce the directory structure. Every
directory you create must map to a chapter or a section of the specification
— if a directory's purpose is not traceable to the spec, do not create it.

--- THE REQUIRED DIRECTORY STRUCTURE ---

nou-hotspot-biller/
├── README.md
├── .gitignore
├── .editorconfig
├── .env.example
├── docker-compose.yml
├── docker-compose.test.yml
├── Makefile
├── pyproject.toml
├── package.json
├── pnpm-workspace.yaml
├── turbo.json
├── .github/
│   └── workflows/
│       ├── ci-backend.yml
│       ├── ci-frontend.yml
│       ├── ci-security.yml
│       ├── ci-contrast.yml
│       ├── ci-bundle-size.yml
│       └── deploy.yml
├── docs/
│   ├── chapters/
│   │   ├── 01-product-definition.md
│   │   ├── 02-system-context.md
│   │   ├── 03-five-subsystems.md
│   │   ├── 04-tenant-model.md
│   │   ├── 05-state-machines.md
│   │   ├── 06-two-ledgers.md
│   │   ├── 07-pricing.md
│   │   ├── 08-invoicing-enforcement.md
│   │   ├── 09-payment-collection.md
│   │   ├── 10-reconciliation.md
│   │   ├── 11-router-enrollment.md
│   │   ├── 12-provisioning-adapter.md
│   │   ├── 13-command-queue.md
│   │   ├── 14-packages-versioning.md
│   │   ├── 15-subscription-lifecycle.md
│   │   ├── 16-notifications-dunning.md
│   │   ├── 17-captive-portal.md
│   │   ├── 18-customer-portal.md
│   │   ├── 19-isp-admin.md
│   │   ├── 20-superadmin.md
│   │   ├── 21-data-model.md
│   │   ├── 22-api-contracts.md
│   │   ├── 23-security-audit-privacy.md
│   │   ├── 24-phase-0-deliverables.md
│   │   ├── 25-implementation-roadmap.md
│   │   ├── 26-testing-acceptance.md
│   │   ├── 27-operations.md
│   │   └── 28-legal-compliance.md
│   ├── design-system/
│   │   ├── README.md
│   │   ├── themes.md
│   │   ├── typography.md
│   │   ├── components.md
│   │   ├── layout.md
│   │   ├── state-rendering.md
│   │   ├── tenant-branding.md
│   │   ├── accessibility.md
│   │   └── charter.md
│   ├── frontend-rules/
│   │   └── configuration-rules.md
│   ├── screens/
│   │   ├── screen-inventory.md
│   │   └── flow-logic.md
│   ├── decisions/
│   │   ├── decision-register.md
│   │   └── closed-decisions.md
│   └── adr/
│       ├── 0001-schema-per-tenant.md
│       ├── 0002-two-ledgers.md
│       ├── 0003-four-state-machines.md
│       ├── 0004-agent-first-provisioning.md
│       ├── 0005-aggregator-first-payments.md
│       ├── 0006-position-a-themes.md
│       └── 0007-kes-only.md
│
├── backend/
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── alembic.ini
│   ├── src/
│   │   └── nou/
│   │       ├── __init__.py
│   │       ├── main.py                         # the FastAPI app
│   │       ├── config.py                       # the pydantic settings
│   │       ├── dependencies.py                 # the shared DI
│   │       │
│   │       ├── core/                           # the horizontal foundation
│   │       │   ├── __init__.py
│   │       │   ├── database.py                 # the engine, the session factory
│   │       │   ├── tenant_session.py           # the schema-per-tenant session factory
│   │       │   ├── redis.py                    # the Redis client
│   │       │   ├── celery_app.py               # the Celery app + the six queues
│   │       │   ├── security/
│   │       │   │   ├── __init__.py
│   │       │   │   ├── jwt.py
│   │       │   │   ├── mfa.py
│   │       │   │   ├── otp.py
│   │       │   │   ├── api_keys.py
│   │       │   │   ├── mac_cookie.py           # the captive portal's token
│   │       │   │   └── secrets.py              # the KMS / secrets manager
│   │       │   ├── idempotency.py              # the Redis-backed store
│   │       │   ├── audit.py                    # the audit middleware + the four trails
│   │       │   ├── rate_limit.py               # the token bucket
│   │       │   ├── errors.py                   # the RFC 7807 + the error codes
│   │       │   ├── observability/
│   │       │   │   ├── logging.py
│   │       │   │   ├── metrics.py
│   │       │   │   └── tracing.py
│   │       │   └── encryption.py               # the field-level encryption
│   │       │
│   │       ├── models/                         # the SQLAlchemy models (the schema is
│   │       │   │                               #   the tenant-scoped; the shared is here)
│   │       │   ├── __init__.py
│   │       │   ├── shared/                     # the public + platform schemas
│   │       │   │   ├── tenant.py
│   │       │   │   ├── plan.py
│   │       │   │   ├── snapshot.py
│   │       │   │   ├── nou_staff.py
│   │       │   │   ├── enrollment_token.py
│   │       │   │   ├── feature_flag.py
│   │       │   │   ├── global_setting.py
│   │       │   │   ├── impersonation.py
│   │       │   │   ├── audit_log.py
│   │       │   │   ├── billing_period.py
│   │       │   │   ├── command_policy.py
│   │       │   │   ├── notification_template.py
│   │       │   │   ├── webhook_delivery.py
│   │       │   │   ├── platform_fee_entry.py
│   │       │   │   ├── platform_invoice.py
│   │       │   │   ├── platform_invoice_payment.py
│   │       │   │   ├── invoice_dispute.py
│   │       │   │   └── adjustment.py
│   │       │   └── tenant/                     # the per-tenant template
│   │       │       ├── user.py
│   │       │       ├── router.py
│   │       │       ├── site.py
│   │       │       ├── zone.py
│   │       │       ├── session.py
│   │       │       ├── provisioning_command.py
│   │       │       ├── router_health_check.py
│   │       │       ├── package.py
│   │       │       ├── package_version.py
│   │       │       ├── subscriber.py
│   │       │       ├── subscription.py
│   │       │       ├── subscriber_device.py
│   │       │       ├── voucher.py
│   │       │       ├── voucher_batch.py
│   │       │       ├── payment_channel.py
│   │       │       ├── payment_transaction.py
│   │       │       ├── payment_mandate.py
│   │       │       ├── payment_reconciliation.py
│   │       │       ├── settlement_report.py
│   │       │       ├── reconciliation_discrepancy.py
│   │       │       ├── refund_request.py
│   │       │       ├── notification_delivery.py
│   │       │       ├── reminder_delivery_log.py
│   │       │       ├── grace_extension.py
│   │       │       ├── sms_usage.py
│   │       │       ├── sms_budget.py
│   │       │       ├── notification_preference.py
│   │       │       ├── staff_notification_preference.py
│   │       │       ├── campaign.py
│   │       │       ├── campaign_recipient.py
│   │       │       ├── tenant_setting.py
│   │       │       ├── api_key.py
│   │       │       └── state_transition.py
│   │       │
│   │       ├── schemas/                        # the Pydantic request/response
│   │       │   ├── __init__.py
│   │       │   ├── auth.py
│   │       │   ├── tenant.py
│   │       │   ├── router.py
│   │       │   ├── package.py
│   │       │   ├── subscriber.py
│   │       │   ├── subscription.py
│   │       │   ├── payment.py
│   │       │   ├── invoice.py
│   │       │   ├── notification.py
│   │       │   ├── report.py
│   │       │   ├── filing.py
│   │       │   ├── feature_flag.py
│   │       │   ├── settings.py
│   │       │   ├── audit.py
│   │       │   ├── webhook.py
│   │       │   └── common.py                   # pagination, filters, the error envelope
│   │       │
│   │       ├── state_machines/                 # the four state machines
│   │       │   ├── __init__.py
│   │       │   ├── base.py                     # the transition, the guard, the audit
│   │       │   ├── tenant_enforcement.py       # current/provisioning_blocked/suspended
│   │       │   ├── subscription_lifecycle.py   # pending_activation/active/.../ended
│   │       │   ├── payment_lifecycle.py        # initiated/pending/.../provisioned
│   │       │   ├── provisioning_lifecycle.py   # queued/dispatched/.../rejected
│   │       │   └── independent_clocks.py       # the cross-machine rules
│   │       │
│   │       ├── services/                       # the business logic per subsystem
│   │       │   ├── __init__.py
│   │       │   ├── tenant/                     # the tenant + platform management
│   │       │   │   ├── onboarding.py
│   │       │   │   ├── provisioning.py         # the schema-per-tenant creation
│   │       │   │   ├── plan_catalog.py
│   │       │   │   ├── subscriber_snapshot.py
│   │       │   │   ├── billing_run.py
│   │       │   │   ├── enforcement.py
│   │       │   │   ├── invoice.py
│   │       │   │   ├── dispute.py
│   │       │   │   ├── adjustment.py
│   │       │   │   ├── filing.py
│   │       │   │   ├── feature_flag.py
│   │       │   │   └── impersonation.py
│   │       │   ├── network/                    # the network operations
│   │       │   │   ├── router_registry.py
│   │       │   │   ├── enrollment.py
│   │       │   │   ├── tunnel.py
│   │       │   │   ├── agent_protocol.py
│   │       │   │   ├── command_queue.py
│   │       │   │   ├── dispatcher.py
│   │       │   │   ├── retry_scheduler.py
│   │       │   │   ├── expiry_scanner.py
│   │       │   │   ├── site_zone.py
│   │       │   │   └── walled_garden.py
│   │       │   ├── subscriber/                 # the subscriber operations
│   │       │   │   ├── package.py
│   │       │   │   ├── package_version.py
│   │       │   │   ├── subscriber.py
│   │       │   │   ├── subscription.py
│   │       │   │   ├── recurrence.py
│   │       │   │   ├── grace.py
│   │       │   │   ├── auto_renewal.py
│   │       │   │   ├── dunning.py
│   │       │   │   ├── reminder_scheduler.py
│   │       │   │   ├── at_risk.py
│   │       │   │   ├── voucher.py
│   │       │   │   └── eligibility.py          # the per-transaction check
│   │       │   ├── payment/                    # the payment operations
│   │       │   │   ├── orchestrator.py
│   │       │   │   ├── initiation.py
│   │       │   │   ├── callback.py
│   │       │   │   ├── verification.py
│   │       │   │   ├── channel_verification.py
│   │       │   │   ├── reconciliation.py
│   │       │   │   ├── discrepancy.py
│   │       │   │   ├── refund.py
│   │       │   │   └── mandate.py
│   │       │   └── notification/               # the notifications
│   │       │       ├── template.py
│   │       │       ├── renderer.py
│   │       │       ├── dispatcher.py
│   │       │       ├── delivery.py
│   │       │       ├── receipt.py
│   │       │       ├── grace_extension.py
│   │       │       └── campaign.py
│   │       │
│   │       ├── adapters/                       # the external integrations
│   │       │   ├── __init__.py
│   │       │   ├── payment/
│   │       │   │   ├── base.py                 # the PaymentProviderAdapter protocol
│   │       │   │   ├── aggregator.py
│   │       │   │   ├── central_daraja.py
│   │       │   │   ├── isp_daraja.py
│   │       │   │   ├── mock.py
│   │       │   │   └── registry.py
│   │       │   ├── provisioning/
│   │       │   │   ├── base.py                 # the ProvisioningAdapter protocol
│   │       │   │   ├── hotspot_agent.py
│   │       │   │   ├── pppoe_agent.py          # Phase 2 (the stub)
│   │       │   │   ├── radius.py               # Phase 3 (the stub)
│   │       │   │   ├── mock.py
│   │       │   │   └── registry.py
│   │       │   ├── notification/
│   │       │   │   ├── base.py                 # the NotificationProviderAdapter
│   │       │   │   ├── africastalking.py
│   │       │   │   ├── ses.py
│   │       │   │   ├── mock.py
│   │       │   │   └── registry.py
│   │       │   └── router/
│   │       │       ├── base.py
│   │       │       ├── routeros.py             # the RouterOS API over the tunnel
│   │       │       └── mock.py
│   │       │
│   │       ├── api/                            # the API routes
│   │       │   ├── __init__.py
│   │       │   ├── v1/
│   │       │   │   ├── __init__.py
│   │       │   │   ├── router.py               # the v1 router aggregation
│   │       │   │   ├── health.py
│   │       │   │   ├── openapi.py
│   │       │   │   ├── auth/
│   │       │   │   │   ├── staff.py
│   │       │   │   │   ├── subscriber.py       # the OTP
│   │       │   │   │   ├── mfa.py
│   │       │   │   │   └── api_key.py
│   │       │   │   ├── captive/
│   │       │   │   │   ├── config.py
│   │       │   │   │   ├── payment.py
│   │       │   │   │   └── voucher.py
│   │       │   │   ├── customer/
│   │       │   │   │   ├── subscription.py
│   │       │   │   │   ├── renewal.py
│   │       │   │   │   ├── payment_method.py
│   │       │   │   │   ├── payment.py
│   │       │   │   │   ├── mandate.py
│   │       │   │   │   ├── profile.py
│   │       │   │   │   ├── device.py
│   │       │   │   │   ├── notification.py
│   │       │   │   │   └── support.py
│   │       │   │   ├── isp/
│   │       │   │   │   ├── dashboard.py
│   │       │   │   │   ├── router.py
│   │       │   │   │   ├── zone.py
│   │       │   │   │   ├── package.py
│   │       │   │   │   ├── subscriber.py
│   │       │   │   │   ├── at_risk.py
│   │       │   │   │   ├── transaction.py
│   │       │   │   │   ├── refund.py
│   │       │   │   │   ├── voucher.py
│   │       │   │   │   ├── report.py
│   │       │   │   │   ├── template.py
│   │       │   │   │   ├── campaign.py
│   │       │   │   │   ├── sms.py
│   │       │   │   │   ├── staff.py
│   │       │   │   │   ├── settings.py
│   │       │   │   │   └── platform_billing.py
│   │       │   │   ├── superadmin/
│   │       │   │   │   ├── dashboard.py
│   │       │   │   │   ├── tenant.py
│   │       │   │   │   ├── plan.py
│   │       │   │   │   ├── invoice.py
│   │       │   │   │   ├── dispute.py
│   │       │   │   │   ├── adjustment.py
│   │       │   │   │   ├── enforcement.py
│   │       │   │   │   ├── infrastructure.py
│   │       │   │   │   ├── revenue.py
│   │       │   │   │   ├── filing.py
│   │       │   │   │   ├── token.py
│   │       │   │   │   ├── feature_flag.py
│   │       │   │   │   ├── settings.py
│   │       │   │   │   └── audit.py
│   │       │   │   ├── public/
│   │       │   │   │   ├── subscriber.py       # the API key endpoints
│   │       │   │   │   ├── payment.py
│   │       │   │   │   ├── report.py
│   │       │   │   │   └── webhook.py
│   │       │   │   └── webhooks/
│   │       │   │       ├── payment_callback.py
│   │       │   │       ├── notification_receipt.py
│   │       │   │       └── agent_sync.py
│   │       │   ├── middleware/
│   │       │   │   ├── __init__.py
│   │       │   │   ├── auth.py                 # the JWT + the API key
│   │       │   │   ├── tenant.py               # the subdomain resolution
│   │       │   │   ├── rate_limit.py
│   │       │   │   ├── error.py                # the RFC 7807
│   │       │   │   └── request_id.py
│   │       │   └── deps/
│   │       │       ├── __init__.py
│   │       │       ├── auth.py
│   │       │       ├── tenant.py
│   │       │       └── pagination.py
│   │       │
│   │       ├── workers/                        # the Celery tasks
│   │       │   ├── __init__.py
│   │       │   ├── payments/
│   │       │   │   ├── callback_processor.py
│   │       │   │   ├── verification.py
│   │       │   │   └── reconciliation.py
│   │       │   ├── provisioning/
│   │       │   │   ├── dispatcher.py
│   │       │   │   ├── retry_scheduler.py
│   │       │   │   └── expiry_scanner.py
│   │       │   ├── notifications/
│   │       │   │   ├── dispatcher.py
│   │       │   │   ├── reminder_scheduler.py
│   │       │   │   └── receipt_processor.py
│   │       │   ├── billing/
│   │       │   │   ├── snapshot_generator.py
│   │       │   │   └── invoice_generator.py
│   │       │   ├── subscription/
│   │       │   │   ├── timer.py
│   │       │   │   └── dunning.py
│   │       │   ├── reports/
│   │       │   │   └── scheduled_report.py
│   │       │   └── cleanup/
│   │       │       └── retention.py
│   │       │
│   │       └── utils/
│   │           ├── __init__.py
│   │           ├── money.py                    # the KES minor units
│   │           ├── time.py                     # the EAT timezone
│   │           ├── ids.py                      # the UUID v7 + the prefixes
│   │           ├── phone.py                    # the Kenyan phone validation
│   │           └── dates.py                    # the recurrence helpers
│   │
│   ├── alembic/
│   │   ├── env.py
│   │   ├── script.py.mako
│   │   └── versions/
│   │       └── .gitkeep
│   │
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── fixtures/
│   │   │   ├── tenants.py
│   │   │   ├── packages.py
│   │   │   ├── subscribers.py
│   │   │   └── payments.py
│   │   ├── unit/
│   │   │   ├── state_machines/
│   │   │   ├── recurrence/
│   │   │   ├── money/
│   │   │   └── validation/
│   │   ├── integration/
│   │   │   ├── payment/
│   │   │   ├── provisioning/
│   │   │   ├── subscription/
│   │   │   ├── tenant_isolation/
│   │   │   ├── invoice/
│   │   │   ├── enforcement/
│   │   │   └── reconciliation/
│   │   ├── contract/
│   │   │   └── openapi/
│   │   ├── property/
│   │   │   ├── state_machine.py
│   │   │   ├── recurrence.py
│   │   │   └── fee.py
│   │   └── e2e/
│   │       ├── money_loop.py
│   │       ├── lifecycle.py
│   │       ├── security.py
│   │       └── accessibility.py
│   │
│   └── scripts/
│       ├── seed_dev_data.py
│       ├── generate_load_test_data.py
│       ├── migrate_tenants.py
│       └── check_isolation.py
│
├── packages/
│   └── ui/                                     # the shared design system
│       ├── package.json
│       ├── tsconfig.json
│       ├── tailwind.config.ts
│       ├── postcss.config.js
│       ├── vitest.config.ts
│       ├── .storybook/
│       │   ├── main.ts
│       │   └── preview.ts
│       └── src/
│           ├── index.ts
│           ├── tokens/
│           │   ├── palette.css                 # the raw palette (ocean, gold, slate, black, semantic)
│           │   ├── themes.css                  # the light + dark semantic tokens
│           │   ├── typography.css
│           │   ├── spacing.css
│           │   ├── radii.css
│           │   ├── shadows.css
│           │   └── index.css
│           ├── components/
│           │   ├── button/
│           │   │   ├── button.tsx
│           │   │   ├── button.stories.tsx
│           │   │   └── button.test.tsx
│           │   ├── input/
│           │   ├── card/
│           │   ├── table/
│           │   ├── badge/
│           │   ├── alert/
│           │   ├── banner/
│           │   ├── modal/
│           │   ├── drawer/
│           │   ├── toast/
│           │   ├── spinner/
│           │   ├── skeleton/
│           │   ├── progress-bar/
│           │   ├── tabs/
│           │   ├── pagination/
│           │   ├── theme-toggle/
│           │   ├── otp-input/
│           │   ├── phone-input/
│           │   ├── currency-input/
│           │   ├── select/
│           │   ├── checkbox/
│           │   ├── radio/
│           │   ├── toggle/
│           │   ├── date-picker/
│           │   ├── file-upload/
│           │   ├── tooltip/
│           │   ├── avatar/
│           │   ├── dropdown-menu/
│           │   ├── breadcrumbs/
│           │   ├── plan-card/                  # the domain-specific
│           │   ├── payment-status/
│           │   ├── subscription-banner/
│           │   ├── enforcement-banner/
│           │   ├── router-status/
│           │   └── session-timer/
│           ├── hooks/
│           │   ├── use-theme.ts
│           │   ├── use-toast.ts
│           │   ├── use-focus-trap.ts
│           │   └── use-media-query.ts
│           ├── lib/
│           │   ├── cn.ts                       # the className merge
│           │   ├── contrast.ts                 # the contrast's checker (the CI use)
│           │   └── alpha.ts                    # the alpha compositing
│           └── scripts/
│               ├── check-contrast.ts
│               ├── check-tokens.ts             # the no-raw-hex linter
│               └── check-screen-count.ts
│
├── apps/
│   ├── captive/                                # the captive portal
│   │   ├── package.json
│   │   ├── next.config.js
│   │   ├── tailwind.config.ts
│   │   ├── tsconfig.json
│   │   ├── .env.example
│   │   └── src/
│   │       ├── app/
│   │       │   ├── layout.tsx
│   │       │   ├── page.tsx                    # the C1
│   │       │   ├── plans/
│   │       │   │   └── page.tsx                # the C2
│   │       │   ├── checkout/
│   │       │   │   └── [packageId]/
│   │       │   │       └── page.tsx            # the C3
│   │       │   ├── pay/
│   │       │   │   └── [txnId]/
│   │       │   │       └── page.tsx            # the C4
│   │       │   ├── connected/
│   │       │   │   └── [subscriptionId]/
│   │       │   │       └── page.tsx            # the C6
│   │       │   └── redeem/
│   │       │       └── page.tsx                # the C7
│   │       ├── components/                     # the portal-specific
│   │       │   ├── landing.tsx
│   │       │   ├── plan-catalog.tsx
│   │       │   ├── checkout-form.tsx
│   │       │   ├── payment-pending.tsx
│   │       │   ├── connected.tsx
│   │       │   └── service-unavailable.tsx     # the C14 state
│   │       ├── lib/
│   │       │   ├── api.ts
│   │       │   └── mac-cookie.ts
│   │       └── styles/
│   │           └── globals.css
│   │
│   ├── customer/                               # the customer portal
│   │   ├── package.json
│   │   ├── next.config.js
│   │   ├── tailwind.config.ts
│   │   ├── tsconfig.json
│   │   └── src/
│   │       ├── app/
│   │       │   ├── layout.tsx
│   │       │   ├── page.tsx                    # the CP1
│   │       │   ├── auth/
│   │       │   │   ├── otp/page.tsx            # the CP1b
│   │       │   │   └── recovery/page.tsx       # the CP1c
│   │       │   ├── dashboard/page.tsx          # the CP2
│   │       │   ├── subscription/page.tsx       # the CP3
│   │       │   ├── renew/page.tsx              # the CP4
│   │       │   ├── payment-methods/page.tsx    # the CP5
│   │       │   ├── payments/
│   │       │   │   ├── page.tsx                # the CP6
│   │       │   │   └── [paymentId]/page.tsx    # the CP16
│   │       │   ├── profile/
│   │       │   │   ├── page.tsx                # the CP8
│   │       │   │   └── phone-change/page.tsx   # the CP8b
│   │       │   ├── support/page.tsx            # the CP9
│   │       │   ├── devices/page.tsx            # the CP10
│   │       │   ├── cancel/page.tsx             # the CP11
│   │       │   ├── terms/page.tsx              # the CP12
│   │       │   └── notifications/page.tsx      # the CP13
│   │       ├── components/
│   │       │   ├── state-banner.tsx            # the CP2a/CP2b
│   │       │   ├── subscription-card.tsx
│   │       │   ├── quick-links.tsx
│   │       │   ├── usage-bar.tsx
│   │       │   ├── next-steps.tsx
│   │       │   ├── renewal-form.tsx            # the CP4
│   │       │   ├── payment-methods-form.tsx
│   │       │   ├── mandate-panel.tsx
│   │       │   ├── receipt-view.tsx
│   │       │   ├── otp-form.tsx
│   │       │   ├── phone-change-form.tsx
│   │       │   ├── device-list.tsx
│   │       │   ├── cancel-flow.tsx
│   │       │   └── notification-preferences.tsx
│   │       ├── lib/
│   │       │   ├── api.ts
│   │       │   ├── auth.ts
│   │       │   └── theme.ts                    # the localStorage preference
│   │       └── styles/
│   │           └── globals.css
│   │
│   ├── isp-admin/                              # the ISP admin
│   │   ├── package.json
│   │   ├── next.config.js
│   │   ├── tailwind.config.ts
│   │   ├── tsconfig.json
│   │   └── src/
│   │       ├── app/
│   │       │   ├── layout.tsx
│   │       │   ├── (auth)/
│   │       │   │   ├── login/page.tsx          # the P4 (the tenant's subdomain)
│   │       │   │   └── mfa/page.tsx            # the P5
│   │       │   ├── onboarding/page.tsx         # the I2
│   │       │   ├── dashboard/page.tsx          # the I1
│   │       │   ├── routers/
│   │       │   │   ├── page.tsx                # the I3
│   │       │   │   ├── add/page.tsx            # the I4
│   │       │   │   └── [id]/
│   │       │   │       ├── page.tsx            # the I5
│   │       │   │       └── sessions/page.tsx   # the I6
│   │       │   ├── zones/page.tsx              # the I8
│   │       │   ├── packages/
│   │       │   │   ├── page.tsx                # the I9
│   │       │   │   └── [id]/edit/page.tsx      # the I10
│   │       │   ├── vouchers/
│   │       │   │   ├── page.tsx                # the I12
│   │       │   │   ├── generate/page.tsx       # the I13
│   │       │   │   └── [id]/page.tsx           # the I14
│   │       │   ├── subscribers/
│   │       │   │   ├── page.tsx                # the I15
│   │       │   │   ├── [id]/page.tsx           # the I16
│   │       │   │   └── at-risk/page.tsx        # the I43
│   │       │   ├── transactions/
│   │       │   │   ├── page.tsx                # the I19
│   │       │   │   └── [id]/page.tsx           # the I20
│   │       │   ├── refunds/page.tsx            # the I21
│   │       │   ├── billing/
│   │       │   │   ├── invoices/page.tsx       # the I39
│   │       │   │   └── subscription/page.tsx   # the I41
│   │       │   ├── reports/
│   │       │   │   ├── revenue/page.tsx        # the I22
│   │       │   │   ├── usage/page.tsx          # the I23
│   │       │   │   ├── routers/page.tsx        # the I24
│   │       │   │   ├── custom/page.tsx         # the I25
│   │       │   │   └── scheduled/page.tsx      # the I26
│   │       │   ├── notifications/
│   │       │   │   ├── templates/page.tsx      # the I27
│   │       │   │   ├── campaigns/page.tsx      # the I28
│   │       │   │   ├── credits/page.tsx        # the I29
│   │       │   │   └── settings/page.tsx       # the I30
│   │       │   ├── staff/
│   │       │   │   ├── page.tsx                # the I31
│   │       │   │   ├── invite/page.tsx         # the I32
│   │       │   │   └── audit/page.tsx          # the I42
│   │       │   └── settings/
│   │       │       ├── branding/page.tsx       # the I33
│   │       │       ├── payments/page.tsx       # the I34
│   │       │       ├── tax/page.tsx            # the I35
│   │       │       ├── refunds/page.tsx        # the I36
│   │       │       ├── general/page.tsx        # the I37
│   │       │       └── api-keys/page.tsx       # the I38
│   │       ├── components/
│   │       │   ├── app-shell.tsx               # the 250px sidebar + the 70px top nav
│   │       │   ├── sidebar.tsx
│   │       │   ├── top-nav.tsx
│   │       │   ├── enforcement-banner.tsx      # the I1b
│   │       │   ├── dashboard-grid.tsx          # the four-column
│   │       │   ├── setup-checklist.tsx
│   │       │   ├── router-list.tsx
│   │       │   ├── router-detail-tabs.tsx
│   │       │   ├── package-builder.tsx
│   │       │   ├── package-locked-view.tsx     # the I10a
│   │       │   ├── subscriber-list.tsx
│   │       │   ├── subscriber-detail-tabs.tsx
│   │       │   ├── at-risk-queue.tsx
│   │       │   ├── transaction-list.tsx
│   │       │   ├── refund-panel.tsx
│   │       │   ├── platform-invoices.tsx
│   │       │   ├── revenue-report.tsx
│   │       │   ├── usage-report.tsx
│   │       │   ├── staff-list.tsx
│   │       │   ├── audit-log.tsx
│   │       │   └── settings-forms.tsx
│   │       ├── lib/
│   │       │   ├── api.ts
│   │       │   └── theme.ts                    # the server-side preference
│   │       └── styles/
│   │           └── globals.css
│   │
│   └── superadmin/                             # the NOU superadmin
│       ├── package.json
│       ├── next.config.js
│       ├── tailwind.config.ts
│       ├── tsconfig.json
│       └── src/
│           ├── app/
│           │   ├── layout.tsx
│           │   ├── (auth)/
│           │   │   ├── login/page.tsx          # the P4 (admin.nouhb.ke)
│           │   │   └── mfa/page.tsx            # the P5
│           │   ├── dashboard/page.tsx          # the S1
│           │   ├── tenants/
│           │   │   ├── page.tsx                # the S2
│           │   │   ├── onboard/page.tsx        # the S4
│           │   │   └── [id]/
│           │   │       ├── page.tsx            # the S3
│           │   │       └── impersonate/page.tsx # the S5
│           │   ├── plans/
│           │   │   ├── page.tsx                # the S6
│           │   │   └── [id]/versions/[versionId]/edit/page.tsx  # the S7
│           │   ├── invoices/
│           │   │   ├── page.tsx                # the S8
│           │   │   └── [id]/page.tsx           # the S9
│           │   ├── revenue/page.tsx            # the S10
│           │   ├── enforcement/page.tsx        # the S11
│           │   ├── adjustments/page.tsx        # the S24
│           │   ├── infrastructure/
│           │   │   ├── radius/page.tsx         # the S12
│           │   │   ├── agents/page.tsx         # the S13
│           │   │   ├── routers/page.tsx        # the S14
│           │   │   ├── payments/page.tsx       # the S15
│           │   │   └── sms/page.tsx            # the S16
│           │   ├── feature-flags/page.tsx      # the S17
│           │   ├── settings/global/page.tsx    # the S18
│           │   ├── audit/page.tsx              # the S19
│           │   ├── filing/
│           │   │   ├── periods/page.tsx        # the S20
│           │   │   └── periods/[period]/
│           │   │       ├── page.tsx            # the S21
│           │   │       └── close/page.tsx      # the S22
│           │   └── enrollment-tokens/page.tsx  # the S25
│           ├── components/
│           │   ├── app-shell.tsx               # the same 250px + 70px layout
│           │   ├── sidebar.tsx
│           │   ├── top-nav.tsx
│           │   ├── environment-badge.tsx       # the Production/Staging/Dev
│           │   ├── impersonation-banner.tsx
│           │   ├── dashboard-grid.tsx
│           │   ├── tenant-list.tsx
│           │   ├── tenant-detail-tabs.tsx
│           │   ├── plan-catalog.tsx
│           │   ├── plan-version-editor.tsx
│           │   ├── invoice-list.tsx
│           │   ├── invoice-detail.tsx
│           │   ├── dispute-queue.tsx
│           │   ├── enforcement-queue.tsx
│           │   ├── revenue-dashboard.tsx
│           │   ├── infrastructure-panels.tsx
│           │   ├── feature-flags.tsx
│           │   ├── global-settings.tsx
│           │   ├── audit-log.tsx
│           │   ├── filing-report.tsx
│           │   └── enrollment-tokens.tsx
│           ├── lib/
│           │   ├── api.ts
│           │   └── theme.ts
│           └── styles/
│               └── globals.css
│
├── infrastructure/
│   ├── terraform/
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   ├── outputs.tf
│   │   └── environments/
│   │       ├── staging.tfvars
│   │       └── production.tfvars
│   ├── kubernetes/
│   │   ├── base/
│   │   │   ├── api-deployment.yaml
│   │   │   ├── api-service.yaml
│   │   │   ├── worker-deployments.yaml
│   │   │   ├── frontend-deployments.yaml
│   │   │   ├── ingress.yaml
│   │   │   ├── secrets.yaml
│   │   │   └── configmaps.yaml
│   │   └── overlays/
│   │       ├── staging/
│   │       └── production/
│   ├── wireguard/
│   │   ├── docker-compose.yml
│   │   └── config/
│   │       └── wg0.conf.template
│   └── scripts/
│       ├── setup-dev.sh
│       ├── deploy.sh
│       ├── rollback.sh
│       └── backup.sh
│
├── operations/
│   ├── runbooks/
│   │   ├── 01-payment-callbacks-missing.md
│   │   ├── 02-payments-failing.md
│   │   ├── 03-reconciliation-spike.md
│   │   ├── 04-duplicate-payments.md
│   │   ├── 05-command-queue-backlog.md
│   │   ├── 06-router-offline.md
│   │   ├── 07-provisioning-failures.md
│   │   ├── 08-subscription-timer-stalled.md
│   │   ├── 09-reminders-not-sending.md
│   │   ├── 10-grace-extension-anomaly.md
│   │   ├── 11-database-down.md
│   │   ├── 12-redis-down.md
│   │   ├── 13-api-down.md
│   │   ├── 14-deployment-failed.md
│   │   ├── 15-cross-tenant-access-suspected.md
│   │   ├── 16-credential-compromised.md
│   │   ├── 17-ddos.md
│   │   ├── 18-data-breach-suspected.md
│   │   ├── 19-billing-run-failed.md
│   │   ├── 20-enforcement-firing-incorrectly.md
│   │   ├── 21-month-end-close-blocked.md
│   │   └── 22-sms-provider-down.md
│   ├── dashboards/
│   │   ├── executive.json
│   │   ├── operations.json
│   │   ├── business.json
│   │   └── security.json
│   ├── alerts/
│   │   ├── p1.yaml
│   │   ├── p2.yaml
│   │   ├── p3.yaml
│   │   └── p4.yaml
│   └── status-page/
│       └── config.yml
│
├── docs-public/                                # the developer portal
│   ├── getting-started.md
│   ├── authentication.md
│   ├── api-reference.md                        # the rendered OpenAPI
│   ├── webhooks.md
│   └── changelog.md
│
└── legal/
    ├── terms-of-service.md
    ├── privacy-policy.md
    ├── dpa-template.md
    ├── sla.md
    ├── subscriber-terms-template.md
    ├── acceptable-use-policy.md
    └── subprocessors.md

--- END OF THE DIRECTORY STRUCTURE ---

Now produce the following files with their actual content:

1. README.md — the project overview, the stack, the getting-started, the repository layout,
   the pointers to the spec's chapters, the contribution guide, the license note (proprietary
   to N.O.U. Digital Systems)

2. .env.example — every environment variable the backend, the workers, and the frontends
   need (the database, the Redis, the secrets, the aggregator, the Daraja, the SMS, the
   SES, the JWT signing key, the enrollment signing key, the WireGuard endpoints, the
   frontend API URLs, the theme's defaults)

3. docker-compose.yml — the local dev stack: the PostgreSQL 16 (with the pg_trgm,
   pgcrypto extensions), the Redis 7, the API (the FastAPI), the Celery workers (the six
   queues), the Celery beat, the WireGuard concentrator (the mock or the real), the four
   frontends (the captive, the customer, the ISP admin, the superadmin), the mock
   providers, the mock router

4. docker-compose.test.yml — the test stack with the isolated database, the seed data,
   the test runner

5. Makefile — the common commands: the setup, the migrate, the seed, the test, the lint,
   the typecheck, the format, the dev, the test-e2e, the build, the deploy

6. pyproject.toml — the backend's dependencies (the FastAPI, the SQLAlchemy, the Alembic,
   the Celery, the Redis, the asyncpg, the pydantic, the cryptography, the httpx, the
   pytest, the hypothesis, the ruff, the mypy) with the exact versions from Chapter 4's
   development requirements

7. package.json (root) — the pnpm workspace, the turbo config, the scripts

8. pnpm-workspace.yaml — the packages and apps

9. turbo.json — the build pipeline

10. The .github/workflows/ — the CI files:
    - ci-backend.yml — the lint, the typecheck, the unit, the integration, the contract,
      the coverage (the 80% floor, the 95% for the financial and provisioning), the
      migration test
    - ci-frontend.yml — the lint, the typecheck, the unit, the build, the visual regression
      (the Chromatic), the axe-core
    - ci-security.yml — the Snyk, the Dependabot, the git-secrets, the TruffleHog, the
      container scan
    - ci-contrast.yml — the contrast check against the computed tokens, both themes
    - ci-bundle-size.yml — the captive portal under 75KB, the others under the thresholds
    - deploy.yml — the staging and production deployments (the blue-green), the smoke tests

11. The backend's src/nou/main.py — the FastAPI app with the middleware stack (the request
    ID, the error handler, the auth, the tenant resolution, the rate limit), the routers'
    aggregation, the health check, the OpenAPI generation, the startup/shutdown hooks

12. The backend's src/nou/core/ — the actual implementations of the database, the tenant
    session factory, the Redis, the Celery app, the security (the JWT, the MFA, the OTP,
    the API keys, the MAC cookie, the secrets), the idempotency, the audit, the rate
    limit, the errors, the observability, the encryption

13. The backend's src/nou/state_machines/ — the four state machines with the transitions,
    the guards, the side effects, the audit records, the independent clocks

14. The backend's src/nou/adapters/ — the adapter protocols and the mock implementations
    (the payment, the provisioning, the notification, the router) — the real implementations
    are the Phase 1's work, but the interfaces and the mocks are the scaffold

15. The packages/ui/src/tokens/ — the actual CSS with the light and dark theme tokens,
    the palette, the typography, the spacing, the radii, the shadows

16. The packages/ui/tailwind.config.ts — the Tailwind config extending with the tokens

17. The packages/ui/src/hooks/use-theme.ts — the theme resolution, the storage, the
    system preference listener (per the R1.4, R1.7, R1.8 rules)

18. The apps/*/tailwind.config.ts — the four applications' Tailwind configs (the same
    tokens, the different content paths)

19. The apps/*/src/app/layout.tsx — the four applications' root layouts (the captive
    portal without the theme attribute, the customer portal with the localStorage theme,
    the admin with the server-side theme)

20. The apps/captive/src/styles/globals.css — the captive portal's theme handling with
    the @media (prefers-color-scheme: dark) and the light fallback (the no-JS path)

IMPORTANT CONSTRAINTS:

- The theme is the platform's — the Ocean Blue #087EAD (the light) and the Black #101010
  + the Gold #D6B45C/#E6C66F (the dark). No tenant colour customisation in Phase 1.
- The data-theme attribute only ever holds 'light' or 'dark'. The 'system' preference is
  resolved before the attribute is set. The captive portal uses no JavaScript for the theme.
- The captive portal's total payload is under 75KB, the no web font, the no analytics.
- The types are strict everywhere (the Python's mypy --strict, the TypeScript's strict).
- The migrations are reversible and idempotent. The per-tenant migration runner is the
  custom layer on top of Alembic.
- The error responses are the RFC 7807. The error codes are the Chapter 22's list.
- The KES is the only currency. The BIGINT minor units. The no currency column.
- The schema-per-tenant is the isolation model. The session factory is the enforcement.
- The two ledgers are separate. The no foreign key between them. The reconstruction
  rule is testable.
- The four state machines are independent. The cross-machine interactions are the events
  and the queries only.
- The access control is the RBAC (the ISP's five roles, the NOU's four roles).
- The audit is the four trails (the state transitions, the ISP staff, the NOU staff, the
  impersonation).
- The external providers are behind the adapters. The mocks are the default in the dev
  and the tests. The real adapters are the Phase 1's implementation, not the scaffold.
- The frontend design system is the source of truth. The configuration rules (the R-series)
  are the enforcement. The CI gates are the compliance.
- The screens are the D02 register's 91 routed screens. The 44 named states. The flows
  from the screen-inventory and the flow-logic documents.

Produce the scaffold now. Do not produce the business logic — that is the Phase 1's
implementation, guided by the specification. The scaffold is the structure, the
configuration, the interfaces, and the mocks — the foundation on which the Phase 1's
build begins.

The specification is the contract. The scaffold is the contract's expression in the
repository's structure. Every directory, every file, every placeholder is traceable to
a chapter or a section. If you find yourself creating something that the specification
does not reference, stop and reconsider — the specification's completeness is the
scaffold's justification.

The build begins with the scaffold. The scaffold begins with the reading. Read the
specification first.