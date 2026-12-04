"""Prometheus metric families required by system requirements §6.2.

All metrics are namespaced ``nou_``. Business metrics are recorded by the
services (Phase 1); the HTTP metrics are recorded by the middleware.
"""

from __future__ import annotations

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

REGISTRY = CollectorRegistry(auto_describe=True)

http_requests_total = Counter(
    "nou_http_requests_total",
    "HTTP requests by method, endpoint, status, audience.",
    ("method", "endpoint", "status", "audience"),
    registry=REGISTRY,
)
http_request_duration_seconds = Histogram(
    "nou_http_request_duration_seconds",
    "HTTP request latency.",
    ("method", "endpoint"),
    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
    registry=REGISTRY,
)
http_requests_in_flight = Gauge(
    "nou_http_requests_in_flight",
    "Concurrent HTTP requests.",
    registry=REGISTRY,
)
http_errors_total = Counter(
    "nou_http_errors_total",
    "HTTP errors by stable error code.",
    ("method", "endpoint", "error_code"),
    registry=REGISTRY,
)

payment_initiated_total = Counter(
    "nou_payment_initiated_total", "Payments initiated.", ("provider",), registry=REGISTRY
)
payment_verified_total = Counter(
    "nou_payment_verified_total", "Payments verified.", ("provider",), registry=REGISTRY
)
payment_failed_total = Counter(
    "nou_payment_failed_total", "Payments failed.", ("provider", "reason"), registry=REGISTRY
)
payment_verification_latency_seconds = Histogram(
    "nou_payment_verification_latency_seconds",
    "Initiation to verification latency.",
    registry=REGISTRY,
)

provisioning_commands_queued = Counter(
    "nou_provisioning_commands_queued_total", "Commands queued.", ("command_type",), registry=REGISTRY
)
provisioning_commands_succeeded = Counter(
    "nou_provisioning_commands_succeeded_total", "Commands succeeded.", ("command_type",), registry=REGISTRY
)
provisioning_commands_failed = Counter(
    "nou_provisioning_commands_failed_total", "Commands failed.", ("command_type",), registry=REGISTRY
)
provisioning_latency_seconds = Histogram(
    "nou_provisioning_latency_seconds",
    "Queue-to-success latency.",
    ("command_type",),
    registry=REGISTRY,
)

subscribers_active_total = Gauge(
    "nou_subscribers_active_total", "Active subscriptions.", ("tenant_id",), registry=REGISTRY
)
subscribers_grace_total = Gauge(
    "nou_subscribers_grace_total", "Subscriptions in grace.", ("tenant_id",), registry=REGISTRY
)
subscribers_suspended_total = Gauge(
    "nou_subscribers_suspended_total", "Suspended subscriptions.", ("tenant_id",), registry=REGISTRY
)

platform_fee_entries_created_total = Counter(
    "nou_platform_fee_entries_created_total", "Fee entries created.", registry=REGISTRY
)
platform_invoices_issued_total = Counter(
    "nou_platform_invoices_issued_total", "Platform invoices issued.", registry=REGISTRY
)
platform_invoice_payments_total = Counter(
    "nou_platform_invoice_payments_total", "Platform invoice payments recorded.", registry=REGISTRY
)


def render_metrics() -> tuple[bytes, str]:
    return generate_latest(REGISTRY), CONTENT_TYPE_LATEST
