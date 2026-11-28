"""The complete relational model.

Two schema families (system requirements §2.2):

* ``public`` / ``platform`` — shared tables, owned by N.O.U.
* ``tenant_<uuid>`` — one schema per ISP, created by onboarding.

Tenant tables carry **no** schema attribute. They are created and read inside a
session whose ``search_path`` is the tenant's schema, which is the only reason
one metadata object can serve every tenant (Chapter 4 §4.6).

Money rule: every amount is a ``BIGINT`` of minor units (KES cents). There is
no currency column anywhere except the single check constraint on
``payment_transactions`` (Chapter 9 §9.2).
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from nou.core.database import Base, TimestampMixin


def _id() -> uuid.UUID:
    return uuid.uuid4()


def _now() -> datetime:
    return datetime.now(UTC)


def _uuid_pk() -> Mapped[uuid.UUID]:
    return mapped_column(Uuid, primary_key=True, default=_id)


# ===========================================================================
# Shared: platform identity and tenancy
# ===========================================================================


class Tenant(Base, TimestampMixin):
    __tablename__ = "tenants"
    __table_args__ = (
        UniqueConstraint("subdomain", name="subdomain"),
        CheckConstraint(
            "status IN ('pending_verification','active','suspended','archived')",
            name="status_valid",
        ),
        Index("idx_tenants_status", "status"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    subdomain: Mapped[str] = mapped_column(String(63), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    legal_name: Mapped[str | None] = mapped_column(String(200))
    contact_email: Mapped[str] = mapped_column(String(254), nullable=False)
    contact_phone: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending_verification")
    plan_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("plans.id"))
    schema_name: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    branding: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    settings: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    owner_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    suspended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class NouStaff(Base, TimestampMixin):
    __tablename__ = "nou_staff"
    __table_args__ = (
        UniqueConstraint("email", name="email"),
        CheckConstraint(
            "role IN ('nou_support','nou_billing','nou_admin','nou_superadmin')",
            name="role_valid",
        ),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    email: Mapped[str] = mapped_column(String(254), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="nou_support")
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    mfa_secret_enc: Mapped[str | None] = mapped_column(Text)
    mfa_enrolled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Plan(Base, TimestampMixin):
    __tablename__ = "plans"
    __table_args__ = (UniqueConstraint("code", name="code"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    monthly_fee_minor: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    per_subscriber_fee_minor: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    included_subscribers: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_subscribers: Mapped[int] = mapped_column(Integer, nullable=False, default=1_000)
    features: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


# ===========================================================================
# Shared: platform billing
# ===========================================================================


class PlatformInvoice(Base, TimestampMixin):
    __tablename__ = "platform_invoices"
    __table_args__ = (
        UniqueConstraint("invoice_number", name="invoice_number"),
        UniqueConstraint("tenant_id", "period_start", "period_end", name="tenant_period"),
        CheckConstraint(
            "status IN ('draft','issued','partially_paid','paid','overdue','void')",
            name="status_valid",
        ),
        Index("idx_platform_invoices_tenant_status", "tenant_id", "status"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("tenants.id", ondelete="RESTRICT"), nullable=False
    )
    invoice_number: Mapped[str] = mapped_column(String(32), nullable=False)
    period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    subtotal_minor: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    tax_minor: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    total_minor: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    amount_paid_minor: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    issued_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text)


class PlatformFeeEntry(Base, TimestampMixin):
    __tablename__ = "platform_fee_entries"
    __table_args__ = (
        UniqueConstraint("tenant_id", "kind", "source_ref", name="tenant_kind_source"),
        CheckConstraint(
            "kind IN ('base_fee','per_subscriber','overage','adjustment')",
            name="kind_valid",
        ),
        Index("idx_fee_entries_tenant_period", "tenant_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    tenant_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    invoice_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("platform_invoices.id", ondelete="SET NULL")
    )
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    unit_amount_minor: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    amount_minor: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    source_ref: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(String(255))


class PlatformInvoicePayment(Base, TimestampMixin):
    __tablename__ = "platform_invoice_payments"
    __table_args__ = (
        UniqueConstraint("invoice_id", "reference", name="invoice_reference"),
        CheckConstraint("amount_minor > 0", name="amount_positive"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    invoice_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("platform_invoices.id", ondelete="RESTRICT"), nullable=False
    )
    amount_minor: Mapped[int] = mapped_column(BigInteger, nullable=False)
    method: Mapped[str] = mapped_column(String(32), nullable=False, default="bank_transfer")
    reference: Mapped[str] = mapped_column(String(120), nullable=False)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


class Adjustment(Base, TimestampMixin):
    __tablename__ = "adjustments"
    __table_args__ = (CheckConstraint("amount_minor <> 0", name="amount_non_zero"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    tenant_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    invoice_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("platform_invoices.id", ondelete="SET NULL")
    )
    amount_minor: Mapped[int] = mapped_column(BigInteger, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    created_by: Mapped[str] = mapped_column(String(254), nullable=False)
    applied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class InvoiceDispute(Base, TimestampMixin):
    __tablename__ = "invoice_disputes"
    __table_args__ = (
        CheckConstraint(
            "status IN ('open','investigating','resolved','rejected')", name="status_valid"
        ),
        Index("idx_disputes_invoice", "invoice_id"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    invoice_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("platform_invoices.id", ondelete="RESTRICT"), nullable=False
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="open")
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    opened_by: Mapped[str] = mapped_column(String(254), nullable=False)
    resolution: Mapped[str | None] = mapped_column(Text)
    resolved_by: Mapped[str | None] = mapped_column(String(254))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class BillingPeriod(Base, TimestampMixin):
    __tablename__ = "billing_periods"
    __table_args__ = (
        UniqueConstraint("tenant_id", "period_start", name="tenant_period_start"),
        CheckConstraint("status IN ('open','closing','closed','filed')", name="status_valid"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    tenant_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="open")
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_by: Mapped[str | None] = mapped_column(String(254))
    totals: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)


class Snapshot(Base, TimestampMixin):
    __tablename__ = "snapshots"
    __table_args__ = (UniqueConstraint("tenant_id", "period_start", "kind", name="tenant_period_kind"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    tenant_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    kind: Mapped[str] = mapped_column(String(32), nullable=False, default="monthly")
    period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    metrics: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)


# ===========================================================================
# Shared: platform operations
# ===========================================================================


class GlobalSetting(Base, TimestampMixin):
    __tablename__ = "global_settings"

    id: Mapped[uuid.UUID] = _uuid_pk()
    key: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    value: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    description: Mapped[str | None] = mapped_column(String(255))
    updated_by: Mapped[str | None] = mapped_column(String(254))


class FeatureFlag(Base, TimestampMixin):
    __tablename__ = "feature_flags"

    id: Mapped[uuid.UUID] = _uuid_pk()
    key: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(String(255))
    enabled_globally: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    enabled_tenant_ids: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    rollout_percent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    __table_args__ = (
        CheckConstraint("rollout_percent BETWEEN 0 AND 100", name="rollout_range"),
    )


class AuditLog(Base):
    """N.O.U. staff and cross-tenant audit trail. Append-only (no updated_at)."""

    __tablename__ = "audit_log"
    __table_args__ = (
        Index("idx_audit_log_tenant_created", "tenant_id", "created_at"),
        Index("idx_audit_log_actor", "actor_id"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    actor_type: Mapped[str] = mapped_column(String(32), nullable=False)
    actor_id: Mapped[str | None] = mapped_column(String(64))
    tenant_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    action: Mapped[str] = mapped_column(String(120), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[str | None] = mapped_column(String(64))
    before: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    after: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    ip_address: Mapped[str | None] = mapped_column(String(64))
    impersonation_session_id: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )


class ImpersonationSession(Base, TimestampMixin):
    __tablename__ = "impersonation_sessions"
    __table_args__ = (CheckConstraint("expires_at > started_at", name="window_valid"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    staff_id: Mapped[str] = mapped_column(String(64), nullable=False)
    tenant_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    ticket_id: Mapped[str] = mapped_column(String(64), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ended_by: Mapped[str | None] = mapped_column(String(64))
    actions_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class EnrollmentToken(Base, TimestampMixin):
    __tablename__ = "enrollment_tokens"
    __table_args__ = (UniqueConstraint("token_hash", name="token_hash"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    tenant_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    router_serial: Mapped[str] = mapped_column(String(64), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    issued_by: Mapped[str | None] = mapped_column(String(64))


class NotificationTemplate(Base, TimestampMixin):
    __tablename__ = "notification_templates"
    __table_args__ = (UniqueConstraint("key", "channel", "version", name="key_channel_version"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    key: Mapped[str] = mapped_column(String(80), nullable=False)
    channel: Mapped[str] = mapped_column(String(16), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    subject: Mapped[str | None] = mapped_column(String(160))
    body: Mapped[str] = mapped_column(Text, nullable=False)
    locale: Mapped[str] = mapped_column(String(10), nullable=False, default="en-KE")


class CommandPolicy(Base, TimestampMixin):
    __tablename__ = "command_policies"

    id: Mapped[uuid.UUID] = _uuid_pk()
    tenant_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    command_type: Mapped[str] = mapped_column(String(32), nullable=False)
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    ttl_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=300)
    backoff_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=30)


class WebhookDelivery(Base, TimestampMixin):
    __tablename__ = "webhook_deliveries"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending','delivering','delivered','failed','abandoned')",
            name="status_valid",
        ),
        Index("idx_webhook_deliveries_next", "status", "next_attempt_at"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    tenant_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    event: Mapped[str] = mapped_column(String(80), nullable=False)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="pending")
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    next_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    response_code: Mapped[int | None] = mapped_column(Integer)
    last_error: Mapped[str | None] = mapped_column(Text)


# ===========================================================================
# Tenant: identity, settings, network
# ===========================================================================


class User(Base, TimestampMixin):
    """ISP staff member. Roles are the four ISP roles, never N.O.U. roles."""

    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("email", name="email"),
        CheckConstraint(
            "role IN ('isp_owner','isp_admin','isp_staff','isp_readonly')", name="role_valid"
        ),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    email: Mapped[str] = mapped_column(String(254), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="isp_owner")
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    mfa_secret_enc: Mapped[str | None] = mapped_column(Text)
    mfa_enrolled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class TenantSetting(Base, TimestampMixin):
    __tablename__ = "tenant_settings"
    __table_args__ = (UniqueConstraint("key", name="key"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    key: Mapped[str] = mapped_column(String(120), nullable=False)
    value: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    updated_by: Mapped[str | None] = mapped_column(String(254))


class Zone(Base, TimestampMixin):
    __tablename__ = "zones"
    __table_args__ = (UniqueConstraint("name", name="name"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str | None] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class Site(Base, TimestampMixin):
    __tablename__ = "sites"
    __table_args__ = (Index("idx_sites_zone", "zone_id"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    zone_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("zones.id", ondelete="SET NULL"))
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    address: Mapped[str | None] = mapped_column(String(255))
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class Router(Base, TimestampMixin):
    __tablename__ = "routers"
    __table_args__ = (
        UniqueConstraint("serial_number", name="serial_number"),
        CheckConstraint(
            "status IN ('pending','online','offline','degraded','decommissioned')",
            name="status_valid",
        ),
        Index("idx_routers_site", "site_id"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    site_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("sites.id", ondelete="SET NULL"))
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    serial_number: Mapped[str] = mapped_column(String(64), nullable=False)
    model: Mapped[str | None] = mapped_column(String(80))
    mac_address: Mapped[str | None] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="pending")
    firmware_version: Mapped[str | None] = mapped_column(String(40))
    agent_version: Mapped[str | None] = mapped_column(String(40))
    wan_ip: Mapped[str | None] = mapped_column(String(64))
    tunnel_ip: Mapped[str | None] = mapped_column(String(64))
    public_key_enc: Mapped[str | None] = mapped_column(Text)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    enrolled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class RouterHealthCheck(Base):
    __tablename__ = "router_health_checks"
    __table_args__ = (Index("idx_router_health_router_time", "router_id", "collected_at"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    router_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("routers.id", ondelete="CASCADE"), nullable=False
    )
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)
    reachable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    uptime_seconds: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    active_sessions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    cpu_percent: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    memory_percent: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)


# ===========================================================================
# Tenant: catalogue
# ===========================================================================


class Package(Base, TimestampMixin):
    __tablename__ = "packages"
    __table_args__ = (
        UniqueConstraint("code"),
        CheckConstraint("price_minor >= 0", name="price_non_negative"),
        CheckConstraint("billing_period_months >= 1", name="period_positive"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    price_minor: Mapped[int] = mapped_column(BigInteger, nullable=False)
    billing_period_months: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    data_cap_mb: Mapped[int | None] = mapped_column(BigInteger)
    speed_down_kbps: Mapped[int] = mapped_column(Integer, nullable=False, default=5_000)
    speed_up_kbps: Mapped[int] = mapped_column(Integer, nullable=False, default=2_000)
    device_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    grace_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=72)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    current_version_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)


class PackageVersion(Base, TimestampMixin):
    """Immutable once a subscription references it (Chapter 10 §10.6)."""

    __tablename__ = "package_versions"
    __table_args__ = (
        UniqueConstraint("package_id", "version", name="package_version"),
        CheckConstraint("price_minor >= 0", name="price_non_negative"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    package_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("packages.id", ondelete="CASCADE"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    price_minor: Mapped[int] = mapped_column(BigInteger, nullable=False)
    billing_period_months: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    data_cap_mb: Mapped[int | None] = mapped_column(BigInteger)
    speed_down_kbps: Mapped[int] = mapped_column(Integer, nullable=False, default=5_000)
    speed_up_kbps: Mapped[int] = mapped_column(Integer, nullable=False, default=2_000)
    device_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    grace_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=72)
    effective_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class VoucherBatch(Base, TimestampMixin):
    __tablename__ = "voucher_batches"

    id: Mapped[uuid.UUID] = _uuid_pk()
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    value_minor: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    package_version_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("package_versions.id", ondelete="SET NULL")
    )
    created_by: Mapped[str | None] = mapped_column(String(254))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Voucher(Base, TimestampMixin):
    __tablename__ = "vouchers"
    __table_args__ = (
        UniqueConstraint("code"),
        CheckConstraint("status IN ('issued','redeemed','expired','void')", name="status_valid"),
        Index("idx_vouchers_batch", "batch_id", "status"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    batch_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("voucher_batches.id", ondelete="CASCADE"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(24), nullable=False)
    pin_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="issued")
    redeemed_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("subscribers.id", ondelete="SET NULL")
    )
    redeemed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# ===========================================================================
# Tenant: subscribers and subscriptions
# ===========================================================================


class Subscriber(Base, TimestampMixin):
    __tablename__ = "subscribers"
    __table_args__ = (
        UniqueConstraint("msisdn", name="msisdn"),
        CheckConstraint(
            "status IN ('pending','active','suspended','terminated')", name="status_valid"
        ),
        Index("idx_subscribers_status", "status"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    msisdn: Mapped[str] = mapped_column(String(20), nullable=False)
    name: Mapped[str | None] = mapped_column(String(120))
    email: Mapped[str | None] = mapped_column(String(254))
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="pending")
    zone_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("zones.id", ondelete="SET NULL"))
    notes: Mapped[str | None] = mapped_column(Text)
    marketing_opt_in: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    portal_password_hash: Mapped[str | None] = mapped_column(String(255))
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Subscription(Base, TimestampMixin):
    __tablename__ = "subscriptions"
    __table_args__ = (
        CheckConstraint(
            "state IN ('pending_payment','active','grace','suspended','ended')",
            name="state_valid",
        ),
        Index("idx_subscriptions_state_period", "state", "current_period_end"),
        Index("idx_subscriptions_subscriber", "subscriber_id", "state"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    subscriber_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("subscribers.id", ondelete="RESTRICT"), nullable=False
    )
    package_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("package_versions.id", ondelete="RESTRICT"), nullable=False
    )
    router_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("routers.id", ondelete="SET NULL"))
    state: Mapped[str] = mapped_column(String(24), nullable=False, default="pending_payment")
    current_period_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    current_period_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    grace_ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    suspended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ended_reason: Mapped[str | None] = mapped_column(String(80))
    auto_renew: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    next_reminder_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    renewal_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class SubscriberDevice(Base, TimestampMixin):
    __tablename__ = "subscriber_devices"
    __table_args__ = (
        UniqueConstraint("subscriber_id", "mac_address", name="subscriber_mac"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    subscriber_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("subscribers.id", ondelete="CASCADE"), nullable=False
    )
    mac_address: Mapped[str] = mapped_column(String(17), nullable=False)
    device_name: Mapped[str | None] = mapped_column(String(120))
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)
    is_blocked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class Session(Base, TimestampMixin):
    __tablename__ = "sessions"
    __table_args__ = (
        CheckConstraint("bytes_in >= 0 AND bytes_out >= 0", name="bytes_non_negative"),
        Index("idx_sessions_subscriber_started", "subscriber_id", "started_at"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    subscriber_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("subscribers.id", ondelete="CASCADE"), nullable=False
    )
    subscription_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("subscriptions.id", ondelete="SET NULL")
    )
    device_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("subscriber_devices.id", ondelete="SET NULL")
    )
    router_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("routers.id", ondelete="SET NULL"))
    ip_address: Mapped[str | None] = mapped_column(String(64))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    bytes_in: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    bytes_out: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)


class StateTransition(Base):
    """Append-only history for every subscription/payment/command transition."""

    __tablename__ = "state_transitions"
    __table_args__ = (
        CheckConstraint(
            "entity_type IN ('subscription','payment','provisioning_command')",
            name="entity_type_valid",
        ),
        Index("idx_state_transitions_entity", "entity_type", "entity_id", "occurred_at"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    entity_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    entity_type: Mapped[str] = mapped_column(String(32), nullable=False)
    tenant_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    from_state: Mapped[str | None] = mapped_column(String(32))
    to_state: Mapped[str] = mapped_column(String(32), nullable=False)
    guard_results: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    triggered_by: Mapped[str] = mapped_column(String(24), nullable=False, default="system")
    triggered_by_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    reason: Mapped[str | None] = mapped_column(String(255))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


class UserAuditLog(Base):
    """ISP staff audit trail. Append-only."""

    __tablename__ = "user_audit_log"
    __table_args__ = (Index("idx_user_audit_user_time", "user_id", "created_at"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    user_id: Mapped[str | None] = mapped_column(String(64))
    action: Mapped[str] = mapped_column(String(120), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[str | None] = mapped_column(String(64))
    before: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    after: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    ip_address: Mapped[str | None] = mapped_column(String(64))
    impersonation_session_id: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


# ===========================================================================
# Tenant: money
# ===========================================================================


class PaymentChannel(Base, TimestampMixin):
    __tablename__ = "payment_channels"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('mpesa_paybill','mpesa_till','mpesa_send_money','bank_transfer','card','cash')",
            name="kind_valid",
        ),
        CheckConstraint("status IN ('unverified','verified','disabled')", name="status_valid"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    shortcode: Mapped[str | None] = mapped_column(String(20))
    account_prefix: Mapped[str | None] = mapped_column(String(20))
    credentials_enc: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="unverified")
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verified_by: Mapped[str | None] = mapped_column(String(254))
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class PaymentTransaction(Base, TimestampMixin):
    __tablename__ = "payment_transactions"
    __table_args__ = (
        # Integrity lock #1: one row per provider transaction per tenant.
        UniqueConstraint("provider", "provider_txn_id", name="provider_txn"),
        CheckConstraint("amount_minor > 0", name="amount_positive"),
        CheckConstraint("currency = 'KES'", name="currency_kes"),
        CheckConstraint(
            "status IN ('pending','succeeded','failed','expired','refunded')", name="status_valid"
        ),
        Index("idx_payments_subscriber_created", "subscriber_id", "created_at"),
        Index("idx_payments_status", "status", "created_at"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    subscriber_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("subscribers.id", ondelete="RESTRICT"), nullable=False
    )
    subscription_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("subscriptions.id", ondelete="SET NULL")
    )
    package_version_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("package_versions.id", ondelete="SET NULL")
    )
    channel_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("payment_channels.id", ondelete="SET NULL")
    )
    amount_minor: Mapped[int] = mapped_column(BigInteger, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="KES")
    phone: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    provider: Mapped[str] = mapped_column(String(32), nullable=False, default="mock")
    provider_txn_id: Mapped[str | None] = mapped_column(String(80))
    account_reference: Mapped[str | None] = mapped_column(String(80))
    idempotency_key: Mapped[str] = mapped_column(String(64), nullable=False)
    initiated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    failure_reason: Mapped[str | None] = mapped_column(String(255))
    raw_callback: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)


class PaymentMandate(Base, TimestampMixin):
    __tablename__ = "payment_mandates"
    __table_args__ = (
        CheckConstraint("status IN ('active','cancelled','expired')", name="status_valid"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    subscriber_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("subscribers.id", ondelete="CASCADE"), nullable=False
    )
    channel_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("payment_channels.id", ondelete="SET NULL")
    )
    masked_account: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="active")
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class RefundRequest(Base, TimestampMixin):
    __tablename__ = "refund_requests"
    __table_args__ = (
        CheckConstraint(
            "status IN ('requested','approved','rejected','processed')", name="status_valid"
        ),
        CheckConstraint("amount_minor > 0", name="amount_positive"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    payment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("payment_transactions.id", ondelete="RESTRICT"), nullable=False
    )
    amount_minor: Mapped[int] = mapped_column(BigInteger, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="requested")
    requested_by: Mapped[str] = mapped_column(String(254), nullable=False)
    approved_by: Mapped[str | None] = mapped_column(String(254))
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SettlementReport(Base, TimestampMixin):
    __tablename__ = "settlement_reports"
    __table_args__ = (UniqueConstraint("provider", "period_start", name="provider_period"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    gross_minor: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    fees_minor: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    net_minor: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    transaction_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    imported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)
    source_filename: Mapped[str | None] = mapped_column(String(255))


class PaymentReconciliation(Base, TimestampMixin):
    __tablename__ = "payment_reconciliations"
    __table_args__ = (
        CheckConstraint(
            "status IN ('running','completed','failed')", name="status_valid"
        ),
        UniqueConstraint("settlement_report_id", name="settlement_report"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    settlement_report_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("settlement_reports.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="running")
    matched_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    missing_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    extra_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    amount_mismatch_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ReconciliationDiscrepancy(Base, TimestampMixin):
    __tablename__ = "reconciliation_discrepancies"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('missing_in_ledger','missing_in_settlement','amount_mismatch')",
            name="kind_valid",
        ),
        CheckConstraint("status IN ('open','resolved','ignored')", name="status_valid"),
        Index("idx_discrepancies_status", "status"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    reconciliation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("payment_reconciliations.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    provider_txn_id: Mapped[str | None] = mapped_column(String(80))
    payment_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("payment_transactions.id", ondelete="SET NULL")
    )
    expected_minor: Mapped[int | None] = mapped_column(BigInteger)
    actual_minor: Mapped[int | None] = mapped_column(BigInteger)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="open")
    notes: Mapped[str | None] = mapped_column(Text)
    resolved_by: Mapped[str | None] = mapped_column(String(254))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# ===========================================================================
# Tenant: provisioning
# ===========================================================================


class ProvisioningCommand(Base, TimestampMixin):
    __tablename__ = "provisioning_commands"
    __table_args__ = (
        UniqueConstraint("idempotency_key", name="idempotency_key"),
        CheckConstraint(
            "command_type IN ('activate','suspend','resume','disconnect','update_plan','sync')",
            name="type_valid",
        ),
        CheckConstraint(
            "status IN ('queued','dispatched','applied','failed','expired')", name="status_valid"
        ),
        Index("idx_commands_status_expires", "status", "expires_at"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    subscription_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("subscriptions.id", ondelete="CASCADE")
    )
    router_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("routers.id", ondelete="RESTRICT"), nullable=False
    )
    command_type: Mapped[str] = mapped_column(String(24), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="queued")
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    idempotency_key: Mapped[str] = mapped_column(String(64), nullable=False)
    dispatched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    applied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_error: Mapped[str | None] = mapped_column(Text)


# ===========================================================================
# Tenant: notifications and growth
# ===========================================================================


class NotificationDelivery(Base, TimestampMixin):
    __tablename__ = "notification_deliveries"
    __table_args__ = (
        CheckConstraint("channel IN ('sms','email')", name="channel_valid"),
        CheckConstraint("status IN ('queued','sent','delivered','failed')", name="status_valid"),
        Index("idx_deliveries_subscriber", "subscriber_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    subscriber_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("subscribers.id", ondelete="SET NULL")
    )
    channel: Mapped[str] = mapped_column(String(16), nullable=False)
    template_key: Mapped[str | None] = mapped_column(String(80))
    recipient: Mapped[str] = mapped_column(String(254), nullable=False)
    subject: Mapped[str | None] = mapped_column(String(160))
    body: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="queued")
    provider_message_id: Mapped[str | None] = mapped_column(String(80))
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error: Mapped[str | None] = mapped_column(Text)


class NotificationPreference(Base, TimestampMixin):
    __tablename__ = "notification_preferences"
    __table_args__ = (UniqueConstraint("subscriber_id", "channel", name="subscriber_channel"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    subscriber_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("subscribers.id", ondelete="CASCADE"), nullable=False
    )
    channel: Mapped[str] = mapped_column(String(16), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    quiet_hours: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)


class StaffNotificationPreference(Base, TimestampMixin):
    __tablename__ = "staff_notification_preferences"
    __table_args__ = (UniqueConstraint("user_id", "event", name="user_event"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    event: Mapped[str] = mapped_column(String(80), nullable=False)
    channel: Mapped[str] = mapped_column(String(16), nullable=False, default="email")
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class ReminderDeliveryLog(Base, TimestampMixin):
    __tablename__ = "reminder_delivery_log"
    __table_args__ = (
        UniqueConstraint("subscription_id", "kind", "period_end", name="subscription_kind_period"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    subscription_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("subscriptions.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    channel: Mapped[str] = mapped_column(String(16), nullable=False, default="sms")
    delivery_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("notification_deliveries.id", ondelete="SET NULL")
    )
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class GraceExtension(Base, TimestampMixin):
    __tablename__ = "grace_extensions"

    id: Mapped[uuid.UUID] = _uuid_pk()
    subscription_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("subscriptions.id", ondelete="CASCADE"), nullable=False
    )
    hours: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    granted_by: Mapped[str] = mapped_column(String(254), nullable=False)


class Campaign(Base, TimestampMixin):
    __tablename__ = "campaigns"
    __table_args__ = (
        CheckConstraint(
            "status IN ('draft','scheduled','sending','sent','cancelled')", name="status_valid"
        ),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    template_key: Mapped[str | None] = mapped_column(String(80))
    body: Mapped[str | None] = mapped_column(Text)
    segment: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="draft")
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[str | None] = mapped_column(String(254))


class CampaignRecipient(Base, TimestampMixin):
    __tablename__ = "campaign_recipients"
    __table_args__ = (UniqueConstraint("campaign_id", "subscriber_id", name="campaign_subscriber"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    campaign_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False
    )
    subscriber_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("subscribers.id", ondelete="CASCADE"), nullable=False
    )
    delivery_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("notification_deliveries.id", ondelete="SET NULL")
    )
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")


class SmsBudget(Base, TimestampMixin):
    __tablename__ = "sms_budgets"
    __table_args__ = (UniqueConstraint("period_start", name="period_start"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    limit_segments: Mapped[int] = mapped_column(Integer, nullable=False, default=10_000)
    used_segments: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class SmsUsage(Base, TimestampMixin):
    __tablename__ = "sms_usage"

    id: Mapped[uuid.UUID] = _uuid_pk()
    subscriber_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("subscribers.id", ondelete="SET NULL")
    )
    purpose: Mapped[str] = mapped_column(String(40), nullable=False)
    segments: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    cost_minor: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


class ApiKey(Base, TimestampMixin):
    __tablename__ = "api_keys"
    __table_args__ = (UniqueConstraint("key_hash", name="key_hash"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    key_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    display_prefix: Mapped[str] = mapped_column(String(24), nullable=False)
    scopes: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_by: Mapped[str | None] = mapped_column(String(254))
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# ===========================================================================
# Convenience exports used by the migration and seeding scripts
# ===========================================================================

SHARED_TABLES: tuple[str, ...] = (
    "tenants",
    "nou_staff",
    "plans",
    "platform_invoices",
    "platform_fee_entries",
    "platform_invoice_payments",
    "adjustments",
    "invoice_disputes",
    "billing_periods",
    "snapshots",
    "global_settings",
    "feature_flags",
    "audit_log",
    "impersonation_sessions",
    "enrollment_tokens",
    "notification_templates",
    "command_policies",
    "webhook_deliveries",
)

TENANT_TABLES: tuple[str, ...] = (
    "users",
    "tenant_settings",
    "zones",
    "sites",
    "routers",
    "router_health_checks",
    "packages",
    "package_versions",
    "voucher_batches",
    "vouchers",
    "subscribers",
    "subscriptions",
    "subscriber_devices",
    "sessions",
    "state_transitions",
    "user_audit_log",
    "payment_channels",
    "payment_transactions",
    "payment_mandates",
    "refund_requests",
    "settlement_reports",
    "payment_reconciliations",
    "reconciliation_discrepancies",
    "provisioning_commands",
    "notification_deliveries",
    "notification_preferences",
    "staff_notification_preferences",
    "reminder_delivery_log",
    "grace_extensions",
    "campaigns",
    "campaign_recipients",
    "sms_budgets",
    "sms_usage",
    "api_keys",
)

__all__ = [
    "Base",
    "TimestampMixin",
    "Tenant",
    "NouStaff",
    "Plan",
    "PlatformInvoice",
    "PlatformFeeEntry",
    "PlatformInvoicePayment",
    "Adjustment",
    "InvoiceDispute",
    "BillingPeriod",
    "Snapshot",
    "GlobalSetting",
    "FeatureFlag",
    "AuditLog",
    "ImpersonationSession",
    "EnrollmentToken",
    "NotificationTemplate",
    "CommandPolicy",
    "WebhookDelivery",
    "User",
    "TenantSetting",
    "Zone",
    "Site",
    "Router",
    "RouterHealthCheck",
    "Package",
    "PackageVersion",
    "VoucherBatch",
    "Voucher",
    "Subscriber",
    "Subscription",
    "SubscriberDevice",
    "Session",
    "StateTransition",
    "UserAuditLog",
    "PaymentChannel",
    "PaymentTransaction",
    "PaymentMandate",
    "RefundRequest",
    "SettlementReport",
    "PaymentReconciliation",
    "ReconciliationDiscrepancy",
    "ProvisioningCommand",
    "NotificationDelivery",
    "NotificationPreference",
    "StaffNotificationPreference",
    "ReminderDeliveryLog",
    "GraceExtension",
    "Campaign",
    "CampaignRecipient",
    "SmsBudget",
    "SmsUsage",
    "ApiKey",
    "SHARED_TABLES",
    "TENANT_TABLES",
]
