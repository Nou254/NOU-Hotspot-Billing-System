# N.O.U. ISP Billing SaaS
## Consolidated System Architecture and Phase 0 Baseline

**Document status:** Working Draft — For Technical and Commercial Approval  
**Version:** 1.0  
**Organisation:** N.O.U. Digital Systems  
**Jurisdiction:** Republic of Kenya  
**Technology direction:** FastAPI, PostgreSQL, Redis, Celery, React, MikroTik RouterOS

---

# 1. Product Scope and Release Boundaries

## 1.1 Product Overview

N.O.U. ISP Billing SaaS is a multi-tenant software platform that enables independent Internet Service Providers (ISPs) and network operators to manage subscribers, internet packages, routers, recurring subscriptions, payments, provisioning and operational reporting.

Each ISP operates as an independent tenant. Its subscribers, staff, routers, packages, payment channels, transactions and network configurations are isolated from those of other tenants.

N.O.U. provides the software and associated platform services. It does not act as the custodian of ISP subscriber collections under the initial architecture. Subscriber payments are directed to the ISP's configured merchant account through an approved payment arrangement.

N.O.U. earns revenue independently through platform subscriptions, subscriber-count usage charges and optional services.

The platform's commercial positioning is based on operational reliability, effective provisioning, network management and support rather than being the cheapest billing product available.

## 1.2 Product Objectives

The platform shall:

1. Provide independent ISPs with a centralised subscriber and network-management system.
2. Support recurring monthly hotspot subscriptions as the initial commercial focus.
3. Automate subscriber payment verification and network provisioning.
4. Support multiple routers and service locations within one ISP tenant.
5. Provide subscribers with independent account and subscription management.
6. Give ISPs visibility into collections, subscriptions, network performance and operational risks.
7. Provide N.O.U. with tenant administration, platform billing, audit and enforcement capabilities.
8. Support future access technologies without requiring a fundamental redesign of the tenant architecture.

## 1.3 Release Boundaries

### Phase 1 — Hotspot recurring subscriptions

Phase 1 targets independent hotspot operators selling recurring monthly subscriptions, particularly estate and apartment networks, small WISPs and institutional or campus networks.

The initial target segment is approximately 50–2,000 recurring subscribers per ISP. A target ARPU of KSh 280 or higher remains a commercial hypothesis requiring market validation.

Phase 1 includes:

- ISP registration and onboarding.
- Tenant administration.
- Hotspot router enrollment and monitoring.
- Agent-based provisioning.
- ISP package creation and versioning.
- M-Pesa manual renewal.
- Payment verification and reconciliation.
- Card tokenization and recurring charges, subject to provider validation.
- Subscriber lifecycle management.
- Captive portal.
- Independent authenticated customer portal.
- ISP collections and operational reporting.
- N.O.U. platform billing and enforcement.
- Notifications, reminders and dunning.

### Phase 2 — PPPoE and broader access operations

Phase 2 expands the platform to support PPPoE-based networks and associated subscriber workflows.

It requires a separate PPPoE provisioning adapter, authentication and session management, compatible package configuration and corresponding customer-facing flows.

### Deferred functionality

The following are not part of the initial Phase 1 release:

- Micro-package hotspot operators as the primary marketing segment.
- RADIUS and Hybrid router provisioning modes.
- Reseller operations (R1–R5).
- Generic prepaid subscriber top-up balances.
- Free trial subscriptions.
- Subscriber pause functionality.
- Data add-on packages.
- PPPoE subscriber workflows.

The platform may accommodate secondary voucher redemption within Phase 1, but voucher-based micro-package operations are not the primary commercial offering.

## 1.4 Commercial Model

N.O.U. uses a hybrid platform subscription model:

- Monthly base subscription.
- Active-subscriber or usage charges above the included allowance.
- Optional services charged separately.

N.O.U. does not impose a mandatory percentage-based fee on ISP subscriber collections.

The ISP independently determines subscriber package prices. N.O.U. does not set those prices or calculate its platform subscription charges as a percentage of subscriber collections.

Standard self-service onboarding is free. This does not constitute a free subscription trial.

---

# 2. System Context and Actors

## 2.1 Primary Actors

The platform recognises five primary actor categories.

**1. ISP Owner and Administrator**

Owns or manages the ISP tenant. Configures packages, routers, payment channels, staff permissions and subscriptions to N.O.U. The administrator manages the ISP's operational and commercial activities.

**2. ISP Staff**

Employees or authorised representatives with role-specific access to subscriber support, payment administration, network operations, reporting and other permitted functions.

**3. End-Customer / Subscriber**

Purchases and manages internet subscriptions through the captive portal or authenticated customer portal. Can make payments, renew subscriptions, manage payment mandates and access account information.

**4. N.O.U. Platform Administrator**

Manages tenant onboarding, platform subscriptions, platform invoices, invoice adjustments, compliance, security, operational monitoring and authorised support activities.

**5. External Systems and Network Agents**

Includes payment aggregators, payment providers, notification providers, routers, router agents and future authentication services. These systems exchange data with the platform through controlled interfaces.

## 2.2 Tenant Isolation

Every ISP operates within a logically isolated tenant boundary.

The initial database architecture uses schema-per-tenant with centrally managed tenant metadata and migration tooling.

The architecture must ensure:

- No tenant can access another tenant's subscribers.
- No tenant can access another tenant's router credentials or network configuration.
- Payment callbacks cannot be associated with a tenant through untrusted callback data alone.
- Tenant ownership is checked on every tenant-scoped operation.
- N.O.U. administrative access is role-restricted and auditable.

Tenant isolation must be enforced in backend services and database access, not merely through frontend visibility rules.

## 2.3 High-Level System Context

The five logical subsystems are:

1. Tenant and platform management.
2. Network operations.
3. Subscriber operations.
4. Payment operations.
5. Customer applications.

These subsystems share infrastructure and communicate through documented interfaces. They are logical modules within the initial application architecture, not a requirement to deploy five independent microservices.

---

# 3. Five-Subsystem Architecture

## 3.1 Subsystem 1 — Tenant and Platform Management

Responsible for ISP registration, tenant provisioning, access control, N.O.U. subscriptions, platform billing and enforcement.

Principal functions:

- ISP signup and email verification.
- Tenant creation and configuration.
- ISP staff management.
- Role-based access control.
- Platform subscription assignment.
- Platform pricing-plan version management.
- Subscriber-count snapshots.
- Platform invoice generation.
- Platform invoice payment recording.
- Dispute and invoice-adjustment administration.
- Tenant enforcement.
- Audit and administrative reporting.

The platform subscription lifecycle is independent of every ISP's end-customer subscription lifecycle.

### Tenant enforcement states

`current → provisioning_blocked → suspended`

The states are reversible following settlement and authorised restoration.

Default enforcement timeline:

| Period | State | Platform behaviour |
|---|---|---|
| Day 0–14 | Current | Invoice payment due |
| Day 15–30 | Current / grace | Reminders and payment follow-up |
| Day 31 | Provisioning blocked | New subscriber provisioning blocked |
| Day 60 | Suspended | ISP administration restricted to billing |

Existing paid subscriber entitlements must remain protected during tenant enforcement.

The system must distinguish new subscriber creation from renewal of an existing subscriber. The precise treatment of renewals at Day 60 requires explicit approval.

## 3.2 Subsystem 2 — Network Operations

Responsible for router enrollment, agent communication, network monitoring, provisioning commands and service delivery.

Phase 1 supports MikroTik hotspot operations through an agent-based provisioning adapter.

Principal functions:

- Router registration.
- Enrollment token generation.
- Router preflight compatibility checks.
- WireGuard tunnel establishment.
- Router identity verification.
- Agent synchronization.
- Command queue management.
- Subscriber provisioning.
- Session monitoring.
- Router health monitoring.
- Provisioning failure detection.
- Router backup and configuration management.

### Router enrollment

The enrollment sequence is:

1. ISP creates a router record.
2. Platform generates a single-use enrollment token.
3. Router executes an authenticated enrollment script.
4. Router establishes its outbound WireGuard connection.
5. Router registers its identity and public key.
6. Platform verifies the registered router.
7. Agent performs initial synchronization.
8. Router becomes eligible for provisioning after health verification.

Enrollment tokens must be single-use and short-lived. Router credentials must not be exposed through public management interfaces.

Enrollment scripts must be authenticated and integrity-checked. Secrets must not appear in ordinary logs or command output.

RouterOS compatibility, hardware capability, memory and required networking features must be checked before script execution.

### Router agent and command queue

The command queue is the authoritative record of provisioning operations.

Each command must include:

- `command_id`
- `tenant_id`
- `router_id`
- Command type and payload
- Idempotency key
- Creation and expiry timestamps
- Retry count and retry limit
- Acknowledgement state
- Execution result
- Failure reason
- Agent version compatibility information

Commands must remain safe under duplicate delivery, connection interruption and retry.

The agent must acknowledge commands and report execution results. A repeated command must not create duplicate subscriber configuration.

Phase 1 exposes Agent provisioning only. RADIUS and Hybrid remain unavailable until their respective implementation phases.

## 3.3 Subsystem 3 — Subscriber Operations

Responsible for ISP package management, customer subscriptions, subscription entitlement, renewals, reminders, dunning and customer account state.

Principal functions:

- ISP package creation.
- Package versioning.
- Subscriber registration.
- Subscription purchase.
- Subscription activation.
- Calendar-month and fixed-day recurrence.
- Grace period management.
- Auto-renewal.
- Manual renewal.
- Suspension and restoration.
- Subscriber cancellation.
- Subscriber support and at-risk management.

### Package versioning

Package versions are immutable once published.

Rules:

- Draft packages may be edited.
- Publishing creates a new immutable version.
- Changes to published packages create a new version.
- A version referenced by a purchase must remain reconstructable.
- Deletion is prohibited where purchase history references the version.
- Restoring an earlier version creates a new version by cloning it.

`package_versions.locked_at` is set on the first purchase reference. Database-level enforcement must prevent subsequent mutation of locked versions.

ISP package versions are separate from N.O.U. platform pricing-plan versions.

### Recurrence

Package recurrence must distinguish:

- `calendar_month`
- `fixed_days`

For fixed-day packages, the renewal date is calculated from the activation date and the configured number of days.

For calendar-month packages, the original day-of-month anchor is preserved. When the target month is shorter, the date is clamped to its last day without changing the original anchor.

For example, a subscriber activated on January 31 renews on February's last day and returns to March 31. February's clamped date must not become the new permanent anchor.

### Subscriber lifecycle

Phase 1 uses:

`active → grace → suspended → ended`

The terminal `ended` state has a reason:

- `cancelled_by_subscriber`
- `cancelled_by_isp`
- `expired_unrenewed`
- `expired_unactivated`

`paused` is excluded from Phase 1.

Grace configuration:

- `grace_period_hours`: 0–168.
- Default: 72 hours.
- `post_grace_action`: `portal_only | hard_cut`.

Reminder schedules are T-7, T-3 and T-1, subject to package duration and notification scheduling rules.

Confirmed undelivered T-3 and T-1 reminders add 24 hours of grace, subject to a maximum effective grace duration of 168 hours. Unknown delivery status is not treated as confirmed failure until the applicable timeout policy resolves it.

A `reminder_delivery_log` records the scheduled notification, provider response, delivery status, timestamp and any grace extension.

### Auto-renewal and dunning

Manual renewal is guaranteed in Phase 1.

Card tokenization and server-initiated recurring charges are a Phase 1 implementation target, subject to provider confirmation, explicit subscriber consent and a supported mandate and cancellation process.

M-Pesa recurring mandates are conditional on provider support. If unavailable, they are deferred.

The lifecycle timeline is:

| Time | Event |
|---|---|
| T-1 | First automatic charge attempt |
| T-1 to expiry | Notify subscriber of failure and permit manual renewal |
| Expiry | Enter grace if payment is not verified |
| Grace day 1 | Scheduled retry where supported |
| Grace day 2 | Final scheduled retry and escalation reminder |
| Grace end | Suspend according to the configured post-grace action |
| Any time | Verified renewal can restore service, subject to provisioning eligibility |

Retry limits, retry timing and notification behaviour must be configurable within controlled platform limits.

The ISP at-risk queue includes subscribers in grace or suspended states, grouped by reason and accompanied by outreach history.

**Independent enforcement rule:** A tenant's `provisioning_blocked` or `suspended` state arising from an overdue N.O.U. platform invoice does not automatically shorten, cancel or otherwise modify an end-customer subscription's grace period. The two enforcement mechanisms have independent clocks, records and transition rules.

## 3.4 Subsystem 4 — Payment Operations

Responsible for payment-channel configuration, payment initiation, callback handling, verification, reconciliation and refund administration.

The payment architecture is non-custodial for ISP subscriber collections.

### Subscriber payment flow

1. Subscriber initiates payment.
2. Payment provider processes the request.
3. Callback is received.
4. Provider authenticity is checked.
5. Callback is correlated to the transaction recorded at initiation.
6. Transaction enters verification pending.
7. Provider evidence and settlement information are checked.
8. Verified payment is recorded.
9. Provisioning command is queued.
10. Agent or applicable provisioning adapter confirms service provisioning.
11. Subscription becomes active.

A callback alone never establishes a verified payment or activates a subscription.

Payment initiation must record the tenant, merchant configuration, shortcode, amount, subscriber, package version, reference and provider transaction context.

Callback idempotency must use the tenant, provider and provider transaction identifier. Tenant association must be taken from the initiation record, not inferred solely from callback contents.

The platform must support provider settlement reconciliation and flag discrepancies for investigation.

### Payment lifecycle

`initiated → pending → callback_received → verification_pending → verified → provisioning_pending → provisioned`

Exception states include:

- `failed`
- `timed_out`
- `under_reconciliation`
- `reversed`
- `refunded`
- `provisioning_failed`

Provisioning failure is not resolved through an automatic voucher substitute in the primary recurring subscription flow.

The previously adopted 30-day provisioning-failure resolution rule remains applicable. The platform must record whether the failure is attributable to N.O.U. platform operations or the ISP's network/configuration. Applicable fee reversals are recorded through a negative platform fee entry in the next open billing period.

### N.O.U. platform billing

Platform billing is a separate monthly process:

1. Billing period ends.
2. Subscriber-count snapshot is generated for each tenant.
3. Snapshot methodology is recorded: `api_measured`, `manual_entry` or `adjusted`.
4. Applicable `platform_plan_version` is identified.
5. Base subscription, included allowance, overage and optional charges are calculated.
6. `platform_fee_entries` are created.
7. Platform invoice is generated and issued.
8. Actual receipts are recorded in `platform_invoice_payments`.

The subscriber payment flow does not generate platform fee entries.

### Separate audit chains

**Ledger 1 — ISP subscriber collections**

`subscriber_payments`

Records evidence of subscriber payments made to the ISP. It supports the ISP's own revenue reporting.

**Ledger 2 — N.O.U. platform revenue**

`platform_fee_entries → platform_invoices → platform_invoice_payments`

Records N.O.U. platform charges and actual payments received against those charges.

Platform invoices must be reconstructable from platform subscription data, applicable pricing-plan versions and usage snapshots without relying on subscriber collection amounts.

The platform's operating cash records remain in N.O.U.'s accounting system and bank records, not in an ISP subscriber collection wallet.

### Payment providers

Aggregator-first integration is preferred.

Central N.O.U. Daraja use requires explicit Safaricom authorisation. ISP-owned Daraja integration is an alternative subject to provider capabilities and the applicable onboarding arrangement.

Before production integration, providers must confirm direct settlement, independent merchant onboarding, callback authenticity, settlement reporting, refund handling, card tokenization, recurring charge support and cancellation capabilities.

A KSh 1 test payment is not part of the default onboarding flow. Any real-money test requires provider approval and ISP authorisation.

## 3.5 Subsystem 5 — Customer Applications

The platform has separate applications for different users and responsibilities.

### Captive portal

The captive portal supports network discovery, initial subscriber access, package discovery, checkout, voucher redemption and connection status.

Its responsibilities are limited to the network-entry journey and related access operations.

The recurring subscription flow must not automatically issue voucher codes.

### Authenticated customer portal

The customer portal is an independent application accessible over mobile data or another internet connection.

It supports:

- Phone OTP authentication.
- Subscription dashboard.
- Subscription details.
- Manual renewal.
- Payment methods.
- Mandate management.
- Auto-renewal cancellation.
- Payment history and receipts.
- Profile management.
- Device management.
- Support.
- Notification preferences.
- Subscription cancellation.

Voucher codes are not an authentication mechanism for customer accounts.

Captive and customer applications may share visual components and payment components, but they maintain separate routes, authentication boundaries and application state machines.

### ISP administration

The ISP administration interface manages routers, packages, subscribers, payments, refunds, reporting, staff and platform billing information.

### N.O.U. administration

The N.O.U. administration interface manages tenants, platform pricing, invoices, adjustments, disputes, security, support and enforcement.

### Reseller interface

Reseller functionality is deferred to Phase 2 pending commercial and operational definition.

---

# 4. System Context, Master Flow and Subsystem Flows

## 4.1 Master Context

The five subsystems communicate through controlled application interfaces and shared data contracts.

The master context diagram is an overview only. It is non-normative and must not replace the subsystem specifications or state-machine definitions.

The two financial audit chains must remain visually and technically separate.

## 4.2 Normative Subsystem Flows

The five normative flow diagrams shall document:

1. Tenant creation, platform subscription and enforcement.
2. Router enrollment, agent synchronization and provisioning.
3. Package publishing, subscriber purchase and subscription lifecycle.
4. Payment configuration, initiation, verification, reconciliation and refunds.
5. Captive portal and authenticated customer portal journeys.

Each flow must identify its initiating actor, required state, successful transition, failure transition and recovery path.

## 4.3 Readiness Gates

The ISP onboarding dashboard presents three readiness indicators:

1. At least one supported router enrolled and online.
2. At least one verified payment channel.
3. At least one published compatible package.

These indicators are a readiness summary, not transaction authorisation.

Every purchase or renewal must undergo a separate eligibility check using the actual subscriber, package, site, payment channel and provisioning target.

## 4.4 Transaction Eligibility

New-subscriber provisioning and existing-subscriber renewal must be evaluated separately.

For a new subscriber, eligibility includes:

- Tenant enforcement permits new provisioning.
- Payment channel is verified and available.
- Package version is published and valid.
- Site is identified.
- Suitable router is online.
- Router supports the package's provisioning type.
- Package limits can be served by the target.
- Subscriber is eligible to purchase.

For an existing subscriber renewal, eligibility must additionally consider the subscriber's existing entitlement and renewal rights. The renewal process must not be rejected merely because a new-subscriber creation gate is closed.

A tenant in `provisioning_blocked` must accept and honour a valid renewal of an existing subscriber under the adopted policy. Whether the same treatment applies after Day-60 tenant suspension requires explicit approval.

Every failed eligibility check must return a specific reason suitable for the relevant user interface.

---

# 5. Four Independent State Machines

## 5.1 ISP Tenant Enforcement

`current → provisioning_blocked → suspended`

Transitions are driven by N.O.U. platform invoice enforcement.

The state controls ISP administration and permitted provisioning operations. It does not automatically terminate end-customer entitlements.

## 5.2 Subscriber Subscription Lifecycle

`active → grace → suspended → ended`

The `ended` state carries a reason.

Payment verification and provisioning confirmation determine whether an existing subscriber can be restored.

A new subscription may be required after a terminal ended state, subject to the ISP's policies.

## 5.3 Payment Lifecycle

`initiated → pending → callback_received → verification_pending → verified → provisioning_pending → provisioned`

Exception and terminal outcomes are recorded independently. Payment status must not be inferred from subscription status.

## 5.4 Provisioning Lifecycle

Provisioning commands are tracked independently of payment and subscription state.

The lifecycle includes:

- Queued.
- Dispatched.
- Acknowledged.
- Executing.
- Succeeded.
- Failed.
- Expired.
- Retrying.

A payment can be verified while provisioning remains pending or failed. The subscriber must not be shown as successfully connected until provisioning has been confirmed.

---

# 6. Financial and Payment Architecture

## 6.1 Financial Separation

The platform maintains two separate financial record domains.

Subscriber collections belong to the ISP and are recorded in `subscriber_payments`.

N.O.U. revenue is derived from platform subscription and usage charges, recorded in `platform_fee_entries`, `platform_invoices` and `platform_invoice_payments`.

There is no subscriber collection wallet, prepaid platform balance, pooled fund or subscriber-payment percentage fee.

## 6.2 Principal Data Entities

The architecture distinguishes:

- `platform_tenant_subscriptions`
- `platform_plan_versions`
- `subscriber_snapshots`
- `platform_fee_entries`
- `platform_invoices`
- `platform_invoice_payments`
- `isp_customer_subscriptions`
- `package_versions`
- `subscriber_payments`

These entities must preserve their separate commercial meanings.

## 6.3 Platform Pricing

Platform pricing versions must be immutable once assigned to an issued invoice.

An issued invoice must reference the exact pricing version used in its calculation.

Subscriber-count adjustments must be recorded through an authorised adjustment or credit process. Issued invoices must never be silently rewritten.

## 6.4 Refunds and Adjustments

ISP subscriber refunds are administered through the ISP's own payment provider arrangement.

N.O.U. does not approve or execute movement of ISP subscriber funds.

N.O.U. platform invoice adjustments concern N.O.U.'s own fees and may include disputed fee corrections or credits.

Original platform fee entries remain immutable. A reversal after invoicing is recorded as a negative entry in the next open period. Closed billing periods are not rewritten.

---

# 7. Router-Agent and Provisioning Architecture

## 7.1 Adapter Architecture

The platform uses a provisioning adapter interface so that access technologies can be added without changing the core subscription and payment lifecycle.

The implementation roadmap is:

- Phase 1: Hotspot agent adapter.
- Phase 2: PPPoE adapter.
- Later phase: RADIUS adapter and Hybrid operations, subject to technical and commercial approval.

## 7.2 Router Security

Production enrollment requires:

- Single-use, short-lived enrollment tokens.
- Authenticated and integrity-checked scripts.
- Tenant-bound router identity.
- Restricted router API credentials.
- Tunnel-only management access.
- WireGuard key registration and rotation procedures.
- Secret redaction.
- Safe enrollment rollback.
- Router compatibility checks.
- Auditable enrollment attempts.

## 7.3 Agent Reliability

The agent must support:

- Idempotent command execution.
- Bounded retries.
- Acknowledgement and execution results.
- Last successful synchronization.
- Version compatibility.
- Failure reporting.
- Safe recovery after disconnection.
- Duplicate-command prevention.

The scheduler is responsible for communication timing. The command queue remains the authoritative record of work and outcomes.

## 7.4 Site-Level Service Eligibility

Router health is evaluated per site and provisioning target.

A globally healthy ISP tenant may still have an unavailable site. The platform must not use a global router readiness indicator to authorise a transaction for a disconnected or incompatible router.

---

# 8. Screen Inventory Rules and Frontend Gates

## 8.1 Screen Register Deliverables

The frontend inventory is maintained in three files:

**`screens.md`**

Contains full-page routes only, with one entry per routable URL.

**`screen-states.md`**

Contains loading, empty, pending, error, success, grace, suspended and other applicable screen states.

**`components.md`**

Contains shared components, tabs, modals, drawers, wizard steps and reusable interface elements.

## 8.2 Screen Register Fields

Each routed screen must have:

- Screen ID.
- Screen name.
- Application.
- Route.
- Primary actor.
- Purpose.
- State-machine reference.
- Access requirement.
- Release phase.
- Screen type.

The screen count must be derived from the completed register. Earlier estimates of approximately 99 or 105 Phase 1 screens are not authoritative.

State variants, tabs, modals and wizard steps must not be counted as separate routed screens.

Shared components may be reused between applications only where the authentication and state boundaries remain separate.

## 8.3 Application Boundaries

The captive portal and authenticated customer portal are separate applications.

Their routes, authentication models and lifecycle responsibilities must remain distinct, even where visual components are shared.

The customer portal must remain accessible independently of the ISP Wi-Fi session.

## 8.4 Frontend Gate

No captive or customer portal frontend implementation begins until the following are approved:

- D02 — Screen register.
- D03 — State-machine specification.
- D08 — Security specification.
- D09 — API contracts.

## 8.5 Screen Count Gate

No frontend effort estimate is approved until the routed-screen count has been calculated from the signed-off `screens.md` register.

---

# 9. Security, Audit and Tenant Isolation

## 9.1 Identity and Access

The platform uses role-based access control with tenant-scoped permissions.

N.O.U. administrative access must be separated from ISP administrative access.

Sensitive administrative operations require appropriate authentication and audit records.

## 9.2 Customer OTP Security

The customer portal uses phone OTP authentication.

The specification must implement:

- OTP expiry of five minutes.
- Maximum three verification attempts.
- Rate limiting, initially one request per 60 seconds.
- Resend cooldown.
- Verified phone-number changes.
- Account recovery controls.
- Session expiry and logout.
- Device/session management.
- SIM-swap and account-takeover risk mitigation.

These initial limits must be configurable through controlled security policy.

## 9.3 Payment Security

The system must never store raw card credentials.

Stored card tokens are held and processed according to provider requirements.

Auto-renewal requires explicit subscriber consent, a recorded mandate and an accessible cancellation mechanism.

Callbacks must be authenticated, correlated to initiated transactions and processed idempotently.

## 9.4 Router Security

Router management must not rely on publicly exposed management ports.

The platform must protect enrollment tokens, WireGuard keys, API credentials and command payloads.

Secrets must be encrypted where appropriate and excluded from ordinary application logs.

## 9.5 Audit Trail

Auditable events include:

- Tenant creation and status changes.
- Role and permission changes.
- Router enrollment and credential rotation.
- Package creation, publishing and versioning.
- Payment initiation and verification.
- Provisioning command dispatch and execution.
- Subscription lifecycle transitions.
- Invoice issuance and payment.
- Invoice adjustments and disputes.
- Refund requests and provider outcomes.
- Auto-renewal consent and cancellation.
- Administrative access to sensitive tenant records.

Audit records must identify the actor or system process, tenant, event, timestamp and relevant reference identifiers.

## 9.6 Data Protection and Operational Security

The implementation must document personal-data handling, retention, access, backup, restoration and incident response requirements.

Applicable Kenyan data-protection obligations and relevant payment-provider requirements must be assessed before production deployment.

Tenant isolation, encryption, secure backups, monitoring, logging and incident response are mandatory platform capabilities.

---

# 10. Phase 0 Acceptance Criteria and D01–D10 Deliverables

Phase 0 establishes the approved technical and commercial foundation from which implementation is derived.

| ID | Deliverable | Acceptance criteria |
|---|---|---|
| D01 | Consolidated product scope | Phase 1, Phase 2 and deferred functionality approved |
| D02 | Revised screen register | All routed screens uniquely identified and assigned to applications |
| D03 | State-machine specification | Tenant, subscriber, payment and provisioning states and transitions defined |
| D04 | Financial architecture | Subscriber collections and N.O.U. platform billing separated |
| D05 | Pricing and subscription data model | Versioning, snapshots, invoice references and audit requirements defined |
| D06 | Payment provider specification | Settlement, callbacks, card tokenization, mandates, refunds and reconciliation requirements documented |
| D07 | Router-agent specification | Enrollment, authentication, command queue, retries and recovery defined |
| D08 | Security specification | Tenant isolation, RBAC, OTP, secrets, audit and data protection controls defined |
| D09 | API contracts | Frontend and backend request/response contracts documented |
| D10 | Frontend application architecture | Captive portal and customer portal boundaries and responsibilities approved |

## 10.1 Implementation Gates

**Frontend implementation gate**

No captive or customer portal frontend code until D02, D03, D08 and D09 are approved.

**Financial implementation gate**

No production payment integration until D04, D05 and D06 are approved.

**Router implementation gate**

No production router enrollment script until D07 and the associated security requirements are approved.

**Screen count gate**

No frontend effort estimate until the D02 register produces the definitive routed-screen count.

## 10.2 Approval Conditions

The architecture is ready for implementation planning when:

1. The five-subsystem architecture is approved.
2. The two financial audit chains are independently documented.
3. The four state machines are complete.
4. Tenant enforcement cannot terminate protected subscriber entitlements.
5. New subscriber provisioning and existing subscriber renewal have separate eligibility rules.
6. Package and platform pricing versioning rules are defined.
7. Payment provider capabilities have been validated or explicitly marked as unresolved.
8. Router enrollment and agent security requirements are complete.
9. Screen inventory and API contracts are approved.
10. Phase 1 and Phase 2 boundaries are signed off.

## 10.3 Outstanding Decisions Requiring Explicit Approval

The following must not be treated as settled merely because the general architecture is documented:

1. Whether an existing subscriber renewal must also be accepted and honoured when the ISP reaches the Day-60 `suspended` state, as distinct from Day-31 `provisioning_blocked`.
2. The exact subscriber-count measurement window and treatment of temporarily inactive or duplicate subscribers.
3. The final platform pricing ladder and any Enterprise commercial exceptions.
4. The exact provider and its written support for direct settlement, card tokenization, recurring charges, refunds and reconciliation.
5. The precise calendar-month billing and renewal treatment for edge cases involving activation dates and time zones.
6. The timeout policy for unresolved SMS delivery results and the calculation of grace extensions.
7. The final subscriber renewal and restoration behaviour after the terminal `ended` state.

Unresolved decisions must be recorded with an owner, decision deadline and implementation dependency.

---

# Conclusion

N.O.U. ISP Billing SaaS will be implemented as a modular, multi-tenant platform with independently defined tenant management, network operations, subscriber operations, payment operations and customer applications.

Its financial architecture separates ISP subscriber collections from N.O.U. platform revenue. Its enforcement architecture separates the ISP's platform obligations from end-customer subscription entitlements. Its provisioning architecture uses an authoritative command queue and extensible access-technology adapters.

Phase 1 concentrates on recurring hotspot subscriptions. PPPoE and broader access technologies follow in later phases.

The consolidated architecture is the controlling reference for the subsequent screen register, state-machine specifications, database design, API contracts, security design and implementation plan.

**No frontend or production integration work should bypass the Phase 0 acceptance gates.**

**Document status: Working Draft — Pending formal technical and commercial approval.**

# Chapter 1 — What the System Is

## 1.1 Product Definition

N.O.U. ISP Billing SaaS is a multi-tenant software platform that enables independent Internet Service Providers in Kenya to operate, bill, and manage recurring hotspot subscriptions from a single console. It is built and owned by N.O.U. Digital Systems and delivered to ISPs as a subscription service.

The platform is not a billing calculator bolted onto a router. It is a complete operating environment for a small or mid-sized ISP: it handles subscriber onboarding, package definition, payment collection, network provisioning, subscription lifecycle, reminders, dunning, reporting, and the financial records the ISP needs to run its business. An ISP that signs up for the platform does not need to run its own MikroTik management system, its own customer database, its own payment reconciliation, or its own subscription reminders. All of that is provided.

The system is multi-tenant in the strict sense. Each ISP operates as an isolated tenant with its own subscribers, packages, routers, payment channels, staff, and financial records. No ISP can see, reach, or affect another ISP's data. The isolation is enforced at the database layer, the application layer, and the network layer — not merely by hiding data in the interface.

The platform is **non-custodial** with respect to subscriber money. Subscriber payments made through the platform are settled directly into the ISP's own M-Pesa merchant account or card processor account. N.O.U. never holds, pools, or distributes subscriber funds. This is not a side feature — it is the structural constraint that determines how the entire financial architecture is built, and it is the reason the platform can operate as a software service rather than a licensed payment institution.

N.O.U.'s revenue comes from the ISP, not from the ISP's subscribers: a monthly platform subscription plus a per-subscriber overage charge for ISPs that exceed their plan's included allowance. The two financial relationships — the ISP collecting from its subscribers, and N.O.U. charging the ISP — are kept in entirely separate ledgers with no connection between them.

## 1.2 The Problem It Addresses

Small and mid-sized ISPs in Kenya operate in a hostile operational environment. The customer demand exists, the network can deliver the service, but the administrative and financial machinery needed to run a subscription business efficiently is out of reach for most operators at this scale.

**Billing is manual and error-prone.** Many ISPs run subscriber billing through spreadsheets, WhatsApp reminders, or a technician remembering to renew customers when they call. This produces revenue leakage (forgotten renewals), customer disputes (no record of what was paid for), and unpaid subscriptions that continue to receive service because nobody shut them off.

**Collection is disconnected from provisioning.** The person who receives the M-Pesa payment is often not the person who activates the internet. Payments arrive by SMS notification to a personal phone, are recorded informally, and the provisioning happens whenever the technician gets to it. This creates a lag between payment and service that customers experience as unreliability.

**Network management requires specialist knowledge.** MikroTik routers are powerful but not user-friendly. Configuring a hotspot, defining user profiles, setting bandwidth limits, and managing session lifecycles requires a technician with specific training. Most small ISPs have one person who can do this, and when that person leaves, the operation is vulnerable.

**Enforcement of non-payment is inconsistent.** Cutting off a subscriber who has not paid is socially difficult and technically fiddly. Most ISPs either let the non-payment slide (revenue loss) or cut service aggressively (customer churn). There is no middle ground because there is no mechanism for a graceful transition — reminders, a grace window, a clear pause state, a documented path back to active service.

**Subscription management is invisible to the customer.** The subscriber who wants to know when their plan expires, how much data they have used, or how to renew has to call the ISP. There is no portal, no self-service, no visibility. Every routine question becomes a support ticket.

**Financial reporting does not exist.** The ISP cannot answer "how much did I collect this month" without reconstructing it from M-Pesa messages. They cannot see which packages are profitable, which subscribers are at risk of churning, or which routers are underperforming. They are operating blind.

**Existing billing software is either too expensive or too limited.** Enterprise ISP billing systems cost more per month than a small ISP's entire operations budget. Cheap hotspot voucher systems address only the micro-payment segment — daily passes at bus stands — and offer nothing for ISPs selling recurring monthly subscriptions. There is no product in the Kenyan market that occupies the space between "free script" and "enterprise telecom BSS."

These problems compound. An ISP that cannot bill reliably cannot grow. An ISP that cannot grow cannot afford better tooling. An ISP that cannot afford better tooling cannot solve the billing problem. The cycle traps small operators at a size where the business is viable but exhausting.

## 1.3 What the System Solves

N.O.U. breaks that cycle by providing, at a price a small ISP can sustain, the operational infrastructure that was previously only available to operators ten times their size.

**It connects payment to provisioning in one flow.** When a subscriber pays, the platform verifies the payment against the provider's records, queues the provisioning command, and activates the service on the router — automatically, within seconds, without human intervention. The subscriber sees a confirmation screen. The ISP sees the transaction, the provisioning outcome, and the activated subscription in their dashboard. There is no gap between money received and service delivered.

**It makes subscription lifecycle a first-class concept.** Every subscription has an explicit state — active, grace, suspended, ended — with defined transitions, configurable grace periods, scheduled reminders, automatic renewal where the subscriber has authorised it, and dunning retries where the first renewal attempt fails. Non-payment is handled gracefully: the subscriber is reminded, given a grace window, and paused — not abruptly cut off, and not silently allowed to continue. Every transition is recorded, auditable, and reversible by payment.

**It removes the router from the ISP's daily concern.** Router enrollment is a single command pasted into the router's terminal. From that point, the platform manages the router through an authenticated agent, applies provisioning commands, monitors health, and stores configuration backups. The ISP does not need to log into the router to create a subscriber, change a bandwidth limit, or investigate a session. The router becomes infrastructure that the platform operates.

**It gives the subscriber an independent account.** The customer portal is a normal web application — accessible over mobile data, from any device, without needing to be on the ISP's Wi-Fi. A subscriber can log in, see their subscription status, renew, change payment method, view receipts, manage auto-renewal, and update their profile. Routine questions become self-service. Support load drops. Customer satisfaction rises because the subscriber can see the state of their own account at any time.

**It separates the captive portal from the account portal.** The captive portal — the page a subscriber sees when they join the Wi-Fi — is deliberately minimal: it gets the subscriber online. Everything else happens in the customer portal, which is a properly authenticated application. This split is not cosmetic — it is what allows the captive portal to work reliably across the mess of operating-system captive-detection behaviours, and it is what allows the customer portal to remain accessible even when the ISP service is suspended.

**It provides financial clarity.** The ISP sees their own subscriber collections as one report family, separate from their N.O.U. platform charges. They can see which packages generate revenue, which subscribers are at risk, which payments failed verification, and which transactions are awaiting reconciliation. The two financial relationships — subscriber to ISP, and ISP to N.O.U. — never blend into a single confused total.

**It protects the subscriber when the ISP has a billing problem.** If an ISP falls behind on their N.O.U. platform invoice, N.O.U. enforcement blocks new provisioning but does not cut off existing subscribers who have already paid. The two enforcement clocks are independent: the ISP's obligation to N.O.U. and the end-customer's subscription are tracked separately, and the platform never penalises a subscriber for their ISP's administrative failure.

**It versions packages safely.** When an ISP changes a package's price, speed, or limits, the change creates a new version. Existing subscribers keep the version they purchased. Historical purchases remain reconstructable. An expired subscriber's record still points to the exact package terms they paid for. No price change retroactively rewrites history.

**It fits the ISP's existing payment infrastructure.** The ISP does not need to obtain Daraja API credentials, integrate with Safaricom directly, or manage their own payment gateway. They configure their existing Paybill or Till number through the platform, and the platform orchestrates collection through an authorised aggregator arrangement. Their subscribers' money goes directly to their own account. They retain the commercial relationship with their subscribers without carrying the technical burden of building it.

## 1.4 What the System Does — Phase 1 Capabilities

Phase 1 is the initial commercial release. It targets independent hotspot operators selling **recurring monthly subscriptions** — estate Wi-Fi providers, small wireless ISPs, institutional and campus networks — typically serving between 50 and 2,000 subscribers.

The system provides, in Phase 1:

**ISP onboarding and tenant administration.** Self-service signup, email verification, tenant provisioning, staff accounts with role-based permissions, tenant branding, configuration of tax identity (recorded verbatim; N.O.U. does not compute tax), and the platform subscription plan the ISP has selected.

**Router management.** Enrollment of MikroTik routers via a single-use token and one-line terminal command. WireGuard tunnel establishment for NAT-safe communication. Agent-based provisioning (Phase 1 supports hotspot agent mode only). Command queue with idempotency, retry, and failure reporting. Router health monitoring. Configuration backup. Site and zone grouping.

**Package management.** Creation of packages with defined speed, burst, priority, data cap, device limit, recurrence (calendar-month or fixed-days), grace period, post-grace action, and reminder schedule. Package versioning with immutability at first purchase. Publishing, archival, cloning, and restoration.

**Subscriber management.** Subscriber records linked to identifiable customers. Subscription creation, activation, expiry, renewal, suspension, restoration, cancellation. Recurrence calculation with anchor preservation. At-risk subscriber queue with outreach history.

**Payment collection.** Configuration of one or more verified payment channels — direct settlement via aggregator (Phase 1 primary), with central Daraja and ISP-owned Daraja documented as alternative modes subject to their respective authorisations. Payment initiation, callback processing, provider verification, reconciliation. Manual M-Pesa renewal guaranteed. Card tokenization and recurring charges as a Phase 1 target, subject to provider confirmation. Auto-renewal with explicit subscriber consent, recorded mandate, and one-tap cancellation.

**Subscription lifecycle.** The full active → grace → suspended → ended state machine with reason codes. Scheduled reminders (T-7, T-3, T-1). Grace extension when a reminder fails to deliver. Dunning retries during grace. Restoration on successful payment. Terminal states with reason.

**Captive portal.** Six routes: landing, plan catalog, checkout with payment method selection, payment pending, connected, and voucher redemption as a secondary flow. Mobile-first, OS-captive-detection-aware, with a performance floor on slow connections.

**Customer portal.** Twenty routes covering OTP authentication, dashboard with state banners, subscription detail, manual renewal, payment methods and mandate management, auto-renewal cancellation, payment history and receipts, profile management, device management, support, cancellation, notification preferences, and terms.

**ISP administration.** The full operational console: routers, packages, subscribers, payments, reconciliation, refunds, reports, staff, settings, at-risk queue, and the platform billing interface.

**N.O.U. superadministration.** Tenant management, platform plan catalog and versioning, platform invoices and payment recording, invoice disputes and adjustments, tenant enforcement, infrastructure health, audit log, and revenue reporting.

**Notifications.** SMS and email via provider adapters. Templates, credits, delivery tracking, the accepted-versus-delivered distinction, and the reminder delivery log that feeds grace extension.

**Reporting.** Two separate report families — ISP subscriber collections (from subscriber payments) and N.O.U. platform revenue (from platform invoices) — that are never combined in a single total.

## 1.5 What the System Does Not Do

The boundaries matter as much as the capabilities. The system explicitly does not:

**Hold subscriber money.** Subscriber payments settle directly into the ISP's account. N.O.U. does not operate a wallet, prepaid balance, pool, or custody arrangement for subscriber funds. This is a structural constraint, not a policy that could be changed later without a formal architecture review and a legal assessment.

**Charge a percentage of subscriber revenue.** N.O.U.'s revenue comes from the ISP's platform subscription and per-subscriber overage. It is not a percentage of what the ISP collects from its subscribers. The platform does not read subscriber package prices to calculate its own fees.

**Set subscriber prices.** The ISP independently determines what its subscribers pay. N.O.U. does not set, recommend, or adjust those prices. The platform records transactions and facilitates collection; it does not participate in the commercial relationship between the ISP and the subscriber.

**Compute or file tax.** The platform records the ISP's tax identity as verbatim text for display on their documents. It does not calculate tax, add tax to prices, or report to any tax authority on the ISP's behalf. N.O.U. files its own tax, on its own revenue, at month end — separate from anything the platform does for the ISP.

**Support multiple currencies.** Prices, transactions, and reporting are in Kenyan Shillings. There is no FX, no conversion, no multi-currency support.

**Provide free trials.** Self-service onboarding is free — any ISP can create a tenant and configure the system without a payment. But the platform subscription itself is not trialled for free. The subscription begins when the ISP is ready to transact. This is a Phase 1 position; a trial may be introduced later after acquisition economics are validated.

**Support RADIUS or Hybrid provisioning modes in Phase 1.** Phase 1 uses agent-based provisioning for hotspot only. RADIUS is deferred. Hybrid (agent config with RADIUS auth) is deferred. PPPoE is deferred to Phase 2.

**Support resellers in Phase 1.** The reseller interface is deferred to Phase 2 pending commercial definition.

**Support the micro-package hotspot segment as a primary market.** The platform will technically accommodate a subscriber buying a short-duration pass — a voucher redemption flow exists — but the product, the pricing, the screen design, and the sales motion are oriented toward monthly recurring subscriptions. The micro-package segment (daily passes under KSh 50) is being assessed separately, and the product is not optimised for it.

## 1.6 Who Uses the System

Five actors interact with the platform, each with a distinct relationship.

**The ISP Administrator** is the tenant owner or manager. They configure everything: routers, packages, payment channels, staff, platform subscription. They monitor operations: subscribers, at-risk queue, revenue, router health. They pay N.O.U.'s invoices. They are the customer of N.O.U. and the operator of the platform for their own subscribers.

**ISP Staff** are employees of the ISP with role-scoped access — support, accounting, technician, read-only. Their permissions are defined by the ISP Administrator. They use the platform to handle subscriber issues, process refunds, monitor sessions, and manage the network.

**The End Subscriber** is the person receiving internet service from the ISP. They use the captive portal when first connecting, and the customer portal for ongoing subscription management. Their relationship is with the ISP, not with N.O.U. — they may never know N.O.U. exists, and this is by design.

**The N.O.U. Platform Administrator** is the operator of the platform itself. They onboard ISPs, manage platform plans and invoices, handle disputes and adjustments, monitor infrastructure, enforce platform subscriptions when ISPs are overdue, and audit activity. They do not intervene in the ISP's business or its relationship with its subscribers.

**External Systems** — payment aggregators, payment providers, SMS and email providers, MikroTik routers, the router agent — exchange data with the platform through controlled interfaces. They are not users; they are integrations. Each has a defined contract, defined trust boundary, and defined failure mode.

## 1.7 What Makes It Different

N.O.U. is not the cheapest ISP billing platform in Kenya. It is not trying to be. It is designed to occupy the space where the ISP's operational reliability matters more than the monthly fee.

Three things distinguish it.

**The financial architecture.** Direct settlement of subscriber payments to the ISP's own account, with two entirely separate audit chains for subscriber collections and N.O.U. revenue. This is a cleaner, more defensible architecture than any product in the market that routes subscriber funds through the platform. It means the ISP's money is always in the ISP's account. It means the platform's revenue is independent of subscriber behaviour. It means the ISP can reconcile their collections against their own M-Pesa statement, not against a platform's internal balance.

**The operational reliability.** Agent-based provisioning with an authoritative command queue, idempotency guarantees, and site-level health checks. The platform does not assume a globally healthy network means a specific subscriber can be provisioned. It checks. When a provisioning fails, the subscriber is not silently left unconnected — they enter a tracked workflow with visible recovery. The router, the agent, the command queue, and the provisioning adapter are engineered to fail safely and recover cleanly.

**The subscriber experience.** A captive portal that does the minimum needed to get online, and a customer portal that does everything else from mobile data. The subscriber can renew, pay, manage auto-renewal, and check their status without being on the ISP's network and without calling support. This is a materially better experience than any hotspot billing product in the market, and it reduces the ISP's support load from the first day of deployment.

The platform is not trying to serve every ISP in Kenya. It is trying to serve the ISPs for whom a properly engineered recurring-subscription billing system is the difference between growing and being trapped at the size they are today.

That is what the system is. The chapters that follow describe how it is built: the five subsystems, the four state machines, the two financial ledgers, the actors and their permissions, the data model, the interfaces, and the acceptance criteria for each phase of implementation.

# Chapter 2 — The System in Context

## 2.1 Five Actors, Five Relationships

The system exists at the intersection of five distinct parties, each with a different relationship to it, different permissions within it, and a different set of expectations about what it will do. Understanding the platform requires understanding that these five are not interchangeable roles in a hierarchy — they are fundamentally different kinds of participant, and the architecture is shaped by that difference.

### The ISP Administrator

The ISP Administrator is the tenant owner. They are the customer of N.O.U. — the person who signed up, selected a subscription plan, and is ultimately responsible for paying the platform invoice. Within their tenant, they are the highest authority: they can create packages, enrol routers, configure payment channels, invite staff, view all reports, and manage every aspect of the ISP's operation on the platform.

What the ISP Administrator sees is a complete operating environment for their business. They see their subscribers, their packages, their routers, their payment channels, their financial reports, their at-risk queue, and the N.O.U. invoices they owe. What they do not see — and cannot see, at any level of technical access — is any data belonging to another tenant. Not through the interface, not through the API, not through a database query, not through a support escalation. This is the fundamental property that makes the platform multi-tenant rather than merely multi-user.

The ISP Administrator is not an employee of N.O.U. They do not receive training from N.O.U. beyond the onboarding documentation. They do not escalate to N.O.U. for operational decisions about their own subscribers. Their relationship with N.O.U. is commercial: they pay a platform subscription, and in exchange they receive the software. The platform does not insert itself between the ISP and its subscribers, and it does not participate in the ISP's commercial decisions.

### ISP Staff

ISP Staff are employees or authorised representatives of the ISP. They have tenant-scoped access with role-based permissions granted by the ISP Administrator. The roles are defined by what they do, not by their seniority in the ISP's organisation — a Technician and an Accountant are peers within the platform even if one reports to the other in the ISP's business.

The roles the platform defines are:

**Support** can view subscribers, view subscription history, create support tickets, and trigger renewal reminders. They cannot modify packages, cannot change payment configuration, cannot issue refunds, and cannot see the platform billing screens. Their job is to help subscribers, and their access is scoped to that.

**Accountant** can view collections, run financial reports, reconcile payments, and process refund requests within the limits the ISP Administrator defines. They cannot modify routers, cannot create packages, and cannot invite staff. Their access is scoped to the money relationship between the ISP and its subscribers.

**Technician** can enrol routers, monitor router health, view sessions, and trigger provisioning retries. They cannot create or edit packages, cannot view subscriber payment records, and cannot see platform billing. Their access is scoped to the network.

**Read-Only** can see everything the ISP Administrator can see, but cannot take any action that creates, modifies, or deletes a record. This role exists for auditors, investors doing due diligence, and temporary oversight arrangements.

The role model is deliberately narrow for Phase 1. It separates the three functional domains — subscribers, network, money — because those domains require different skills, carry different risks of error, and involve different people. A support agent making an accidental router change is an outage. A technician making an accidental payment refund is a financial loss. The platform does not allow the same person to do both unless the ISP Administrator explicitly grants that permission — and the audit log records the decision either way.

### The End Subscriber

The End Subscriber is the person receiving internet service. They interact with the platform through two separate applications: the captive portal, when they first connect to the ISP's Wi-Fi and need to get online; and the customer portal, when they want to manage an ongoing subscription — renew, check status, view history, manage auto-renewal, update profile, or contact support.

What the End Subscriber sees is the ISP's brand, the ISP's packages, the ISP's prices, and the ISP's support information. They do not see N.O.U. They may never know N.O.U. exists. This is not a technical limitation or a design oversight — it is a deliberate product decision. N.O.U. provides infrastructure; the ISP provides the service. The subscriber's relationship is with the ISP, and the platform does not insert itself into that relationship with branding, with prompts, with communication, or with any other form of notice.

The End Subscriber has no visibility into the ISP's operations, the ISP's platform subscription, the ISP's at-risk queue, or any other subscriber's data. They see their own account, their own subscription, their own payment history, and nothing else. The customer portal is a consumer-grade application with consumer-grade privacy protections. It is not an administrative tool.

What the End Subscriber does not need — and the platform is designed to not require — is a working internet connection to the ISP to manage their account. The customer portal is accessible over any internet connection, including mobile data, and it remains accessible even when the ISP's service is suspended. This is what makes renewal possible when the subscriber cannot connect to the ISP but wants to restore service. It is also what makes self-service support viable: the subscriber can resolve their own issues whether or not the network is working.

### The N.O.U. Platform Administrator

The N.O.U. Platform Administrator operates the platform itself. They are the internal operator of the multi-tenant infrastructure: they onboard new ISPs, manage the platform plan catalogue, generate and issue platform invoices, handle invoice disputes and adjustments, monitor infrastructure health, enforce platform subscriptions when ISPs are overdue, and audit activity across all tenants for security and compliance purposes.

What the N.O.U. Platform Administrator can see is every tenant's operational data — subscribers, packages, routers, payment records, financial reports. This access is necessary for support (an ISP reports a bug and the platform team needs to reproduce it), for operations (a router is behaving strangely and the platform team needs to diagnose it), and for compliance (a law enforcement request or a dispute resolution requires the platform team to produce records).

What the N.O.U. Platform Administrator cannot do — or rather, what the platform architecture prevents them from doing — is use their access to interfere with an ISP's business in ways that are outside the platform's defined commercial relationship. They cannot view subscriber payments and use them to calculate N.O.U.'s revenue (the platform fees are calculated independently). They cannot modify a package on behalf of an ISP without an explicit support arrangement and an audit record. They cannot approve a refund of subscriber funds, because N.O.U. does not hold subscriber funds. They cannot transfer money between tenants. The role is powerful for support and operations, and structurally limited for everything that would constitute interference.

The distinction matters for the same reason it matters between a bank's operations team and its customers' accounts: access for legitimate operational purposes is different from authority over the underlying asset. N.O.U.'s operations team needs to see everything to keep the platform working. But the platform architecture ensures that what they can do with that visibility is defined by N.O.U.'s commercial relationship with each ISP, not by their technical access.

### External Systems

The platform depends on several external systems to deliver its function, and each has a different contract, a different trust boundary, and a different failure mode. These are not "integrations" in the loose sense — they are participants in the system with specific responsibilities and specific limitations.

**Payment providers** — the aggregator, the central Daraja account (when authorised), and any ISP-owned Daraja integration — are the mechanism by which subscriber money reaches the ISP. The platform initiates payment requests through them, receives callbacks from them, and reconciles its records against their settlement data. The platform never trusts a callback as proof of payment; it always verifies against provider evidence. The provider's responsibility is to move money, report what it moved, and settle to the correct merchant account. The platform's responsibility is to verify, record, and act on that settlement.

**SMS and email providers** are the mechanism by which the platform communicates with subscribers and with ISP staff. The platform initiates messages through them and receives delivery status through their reporting. Here too, the platform distinguishes between a message that was accepted by the provider and a message that was delivered to the recipient — the first is not proof of the second, and the difference matters for the grace-extension rule when reminders fail.

**MikroTik routers** are the mechanism by which subscribers actually receive internet service. The platform controls them through an agent that runs on the router and communicates back to the platform over an authenticated WireGuard tunnel. The router's responsibility is to enforce the provisioning the platform defines — bandwidth limits, data quotas, session duration, and the authentication of subscribers. The platform's responsibility is to provision correctly, monitor health, and recover cleanly when provisioning fails.

**The router agent** is the platform's own software running inside the router. It is not a third-party integration. It is the piece of N.O.U.'s code that lives at the network edge and communicates with the platform's backend through the command queue. Its design, its security requirements, its failure-recovery guarantees, and its version compatibility are all under N.O.U.'s control — which is what allows the platform to make the provisioning reliability guarantees described in Chapter 1.

## 2.2 The Tenant Boundary

The most important structural concept in the platform is the tenant boundary. Everything the ISP Administrator does happens inside their tenant. Everything the End Subscriber sees is rendered from their tenant's data. Everything external — payment providers, routers, notification services — is connected to a specific tenant's configuration.

The tenant is not a filter. It is a boundary enforced at multiple layers.

**At the database layer**, each tenant operates in an isolated schema. A query issued in the context of Tenant A cannot reach Tenant B's tables because the connection it uses only has permission on Tenant A's schema. This is enforced by the database engine, not by application logic that could be bypassed by a code bug or a missing filter. The cost of this approach is operational complexity — every schema must be migrated in lockstep when the platform's data model changes — and that complexity is deliberately accepted in exchange for the guarantee that no query can accidentally cross tenant lines.

**At the application layer**, every request carries tenant context that is established at authentication and cannot be overridden by request parameters. A support agent authenticated as belonging to Tenant A cannot view a subscriber belonging to Tenant B, even if they type Tenant B's subscriber ID into the URL, because the platform's authorisation layer refuses the request before the query runs.

**At the network layer**, each router's agent connects through a tunnel that is bound to its tenant. A compromised router in one tenant's network cannot send commands that affect another tenant's routers, because the tunnel identity is tenant-scoped and the command queue enforces the relationship.

**At the external-integration layer**, every payment callback carries a correlation reference that was established at initiation time and is bound to a specific tenant. A callback that does not correlate to a transaction initiated by a specific tenant is rejected — it cannot be attributed to a tenant by guessing, and it cannot be processed without that attribution.

The tenant boundary is what allows the platform to serve multiple ISPs who are direct commercial competitors from a single infrastructure. Two ISPs selling identical packages to the same estate are isolated from each other at every layer. Neither can see the other's subscriber list, neither can see the other's revenue, neither can see the other's router configuration. The commercial trust that makes the platform viable depends entirely on this isolation being real and demonstrable, not merely nominal.

## 2.3 The Trust Boundaries

Closely related to the tenant boundary, but distinct from it, are the trust boundaries — the points at which the platform decides whether to believe what it is being told.

The platform receives information from many sources: subscribers interacting through the portals, ISPs configuring their tenants, payment providers sending callbacks, routers reporting session state, agents acknowledging commands, notification providers reporting delivery status. Each of these sources is trusted to a different degree, and the platform's behaviour when it cannot trust a source is what prevents the system from being manipulated.

**Subscribers are trusted to be who they say they are only after OTP verification.** A request to log into the customer portal from a phone number is not proof that the person holding the phone is the subscriber — the OTP is what establishes that. Before OTP verification, the subscriber's requests have no authority. After it, they are authorised only for the specific account associated with the phone number, and only until the session expires.

**ISPs are trusted to be who they say they are after authentication with MFA.** The ISP Administrator's login establishes their role, but the MFA challenge establishes that the login is genuine and not a stolen credential. Administrative actions — configuring payment channels, enrolling routers, inviting staff — require MFA. Read-only operations may not, but the sensitive operations do.

**Payment callbacks are never trusted as proof of payment.** A callback arriving at the platform's endpoint is treated as a notification, not as a financial record. The platform verifies against the provider's own records before taking action. This is why the payment lifecycle includes a `verification_pending` state that is separate from `callback_received` — the callback advances the transaction to verification, and verification is what advances it to action. A callback that cannot be verified is preserved for investigation, not processed.

**Router commands are trusted only when they come from the authenticated agent of the specific router they target.** A command arriving from a different router, from a tunnel with a different identity, or from a source outside the platform's own command queue is rejected. The router agent does not execute instructions that did not come through the authenticated channel.

**Notification delivery status is trusted to the extent the provider supports it.** A status of "delivered" from the SMS provider is treated as evidence that the message was delivered, because the provider's delivery confirmation is the best available evidence. A status of "accepted" or "unknown" is not treated as delivery. When the platform needs to decide whether a reminder reached the subscriber — for example, to extend the grace period when a reminder failed — it uses the strongest evidence available and treats ambiguous evidence conservatively.

The pattern across all these boundaries is the same: the platform does not conflate "received a message" with "the message is true," and it does not conflate "authorised to act" with "authorised to act on anything." Every operation carries its own authorisation requirement, and every external input carries its own verification requirement. The result is a system that can be attacked at any of its input points without a single compromised source being able to subvert the platform's behaviour or access another party's data.

## 2.4 The Two Financial Worlds

One structural distinction deserves separate treatment because it shapes nearly every decision the platform makes, and because it is the difference between a compliant software service and an unlicensed payment institution.

The platform maintains two completely separate financial worlds.

**The first world is the ISP's relationship with its subscribers.** The subscriber pays for internet service. The money goes to the ISP's own merchant account — their M-Pesa Paybill or Till, or their card processor account. The platform initiates the payment, receives confirmation, and records the transaction as evidence that the subscriber paid. But the platform does not hold the money. The platform does not control the money. The money was never N.O.U.'s, and no part of the platform's operation changes that.

This is not a matter of practical convenience. It is a legal posture. If the platform held subscriber money — even briefly, even with the best of intentions, even with a clear reconciliation process — it would be conducting a payments business. Under Kenyan law, that conduct requires a licence from the Central Bank. The platform is deliberately architected so that this is never true, even accidentally, even through a well-intentioned "just for convenience" feature.

**The second world is N.O.U.'s relationship with the ISP.** The ISP pays N.O.U. for the platform service — a monthly subscription plus a per-subscriber overage charge. That payment is a normal commercial transaction between two businesses. It is invoiced by N.O.U., paid by the ISP, and recorded in N.O.U.'s own accounting. It has no relationship to what the ISP collects from its subscribers, and the platform's fee calculation does not read subscriber amounts in any form.

These two worlds are recorded in two separate ledgers. The subscriber-collections ledger records evidence of subscriber payments for the ISP's own reporting. The N.O.U. revenue ledger records platform fees, invoices, and payments. There is no join between them. There is no code path by which a subscriber payment produces a N.O.U. fee. There is no dashboard that combines them. There is no scenario in which the two ledgers are reconciled against each other.

The separation is visible in the way the platform handles every edge case. When a subscriber renews, the platform records a subscriber payment and activates the subscription — no fee entry is created. When N.O.U. issues a monthly invoice, it reads the tenant's subscriber-count snapshot and plan version — not any subscriber payment record. When a subscriber refund is issued, it flows through the ISP's payment provider and is recorded for reconciliation — N.O.U.'s revenue is unaffected. When an ISP cannot pay its N.O.U. invoice, the platform's enforcement blocks new provisioning — it does not touch subscriber entitlements, and it does not intercept subscriber payments to recover what N.O.U. is owed.

That last point is where the two worlds intersect most dangerously and where the architecture is most deliberate. An ISP that owes N.O.U. money is a problem for N.O.U. But the ISP's subscribers who have paid the ISP have paid for internet service, and that service is theirs. The platform's enforcement mechanism is that new provisioning is blocked until the invoice is settled — it does not cut off subscribers, does not redirect subscriber payments, does not seize subscriber money. The two enforcement clocks — the ISP's obligation to N.O.U. and the subscriber's entitlement to service — run independently.

The structural consequence is that the platform can grow without N.O.U. needing to become a licensed financial institution. Every competitor that routes subscriber money through a central wallet faces the regulatory question that this architecture sidesteps. Every competitor that pools funds and settles later carries an operational and legal risk that N.O.U. does not. This is not a marketing claim — it is the specific commercial advantage that the architecture was designed to create, and it depends entirely on the separation being real at every level of the system.

## 2.5 What the System Is Not Connected To

The system's boundaries are defined as much by what it excludes as by what it includes, and several exclusions deserve to be stated because they are the difference between a viable platform and one that tries to do everything and succeeds at nothing.

The platform is **not connected to banks**. There is no bank account configuration for ISPs, no bank transfer reconciliation, no ACH or RTGS integration, no settlement to bank accounts. Money in and money out of the platform moves through mobile money or card providers only. This is a deliberate choice — the small ISP segment the platform serves runs on M-Pesa, and adding bank rails would add complexity without adding value to the target customer.

The platform is **not connected to tax authorities**. It records the ISP's tax identity as verbatim text for display on the ISP's documents. It does not calculate tax, does not apply tax rates, does not report to KRA on the ISP's behalf. N.O.U. files its own tax separately, on its own revenue. The two activities are unrelated in the system.

The platform is **not connected to billing systems the ISP already uses**. There is no import from QuickBooks, no export to Xero, no integration with the ISP's existing accounting software beyond CSV export of reports. ISPs who want integration with their accounting system will export the data and reconcile it manually — or wait for a Phase 2 integration that is not currently planned.

The platform is **not connected to subscriber identity systems**. There is no connection to national ID databases, no KYC integration, no credit checks on subscribers. The subscriber's identity in the platform is their phone number, verified by OTP. This is sufficient for the consumer segment the platform serves and avoids the complexity of identity verification that would be inappropriate for a monthly subscription business.

The platform is **not a general-purpose ISP management system**. It does not manage the ISP's fibre plant, their tower infrastructure, their field staff scheduling, their inventory, their customer acquisition marketing, their technician dispatch, or their business intelligence beyond the reports it provides. It manages subscribers, packages, routers, and payments. Everything else the ISP does is outside the platform's scope, and the platform is designed to not compete with the tools the ISP already uses for those functions.

These exclusions are not limitations the platform expects to overcome. They are boundaries that keep the platform focused on the problem it is actually solving: helping small ISPs operate recurring-subscription hotspot businesses reliably, at a price they can sustain, without requiring them to solve problems the platform is not designed to solve.

## 2.6 The Shape of the Whole

Stepping back from the details, the system has a shape that follows directly from the relationships described above.

At the centre is the tenant — the ISP's isolated operating environment, containing their subscribers, packages, routers, and financial records. Everything the ISP does happens inside their tenant. Everything their subscribers experience is rendered from their tenant's configuration. Everything the platform charges the ISP for is calculated from their tenant's activity.

Surrounding the tenant are the connections to the outside world. Payment providers connect the tenant to subscriber money. Notification providers connect the tenant to subscribers and staff. MikroTik routers and their agents connect the tenant to the physical network. Each connection is authenticated, each has a defined contract, each has a defined failure mode. None of them, if compromised, can reach inside the tenant boundary.

Above the tenant is the platform itself — the N.O.U. operations layer that manages tenants, plans, invoices, enforcement, and infrastructure. The platform has visibility into every tenant for support and operations. It has authority over the commercial relationship between N.O.U. and each ISP. It does not have authority over the tenant's internal operations, its subscribers, or its money, except through the mechanisms the ISP has explicitly configured.

Below the tenant is the shared infrastructure — the databases, caches, queues, audit logs, and observability that the platform runs on. This infrastructure is not tenant-scoped; it is the ground the platform stands on. But every use of it by the platform is tenant-scoped at the application layer, so the shared infrastructure never becomes a shared data surface.

The whole shape can be summarised as: **one platform, many isolated tenants, each tenant connected to the outside world through defined and verified channels, with the platform's own revenue and the ISP's own revenue recorded separately, and the ISP's subscribers protected from the ISP's administrative problems.** That is the system in context. The chapters that follow describe how each of those pieces works in detail — the five subsystems that deliver the functions, the four state machines that track lifecycle, the two financial ledgers that record money, and the security and audit controls that make the isolation and the trust boundaries real.

