"""Typed application settings.

Every value comes from the environment (local ``.env``, the secret store in
staging/production). No secret has a production-safe default: the application
refuses to start in production with a placeholder value.

Specification: system requirements §5.4, Chapter 22 §22.4.
"""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# The repository root, anchored at this file (``backend/src/nou/config.py``),
# so ``.env`` is found whether the process starts from the repo root or from
# ``backend/``. This is the single source of truth for local configuration.
REPO_ROOT = Path(__file__).resolve().parents[3]
ENV_FILE = REPO_ROOT / ".env"


class Environment(StrEnum):
    LOCAL = "local"
    DEV = "dev"
    STAGING = "staging"
    PRODUCTION = "production"
    TEST = "test"


class PaymentAdapterName(StrEnum):
    MOCK = "mock"
    AGGREGATOR = "aggregator"
    CENTRAL_DARAJA = "central_daraja"
    ISP_DARAJA = "isp_daraja"


class NotificationAdapterName(StrEnum):
    MOCK = "mock"
    AFRICASTALKING = "africastalking"
    SES = "ses"


class Settings(BaseSettings):
    """The platform's configuration surface.

    Field names map to environment variables case-insensitively
    (``database_url`` ← ``DATABASE_URL``).
    """

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ``.env.local`` is no longer read: the running process is driven from the
    # repository-root ``.env`` (see ``ENV_FILE``).

    # --- Runtime ---------------------------------------------------------
    environment: Environment = Environment.LOCAL
    debug: bool = False
    log_level: str = "INFO"
    service_name: str = "nou-api"
    # Containers bind all interfaces; the ingress restricts exposure.
    api_host: str = "0.0.0.0"  # noqa: S104
    api_port: int = 8000
    api_base_url: str = "http://localhost:8000"
    api_public_url: str = "https://app.nouhb.ke"
    platform_domain: str = "nouhb.ke"
    cookie_domain: str = ".nouhb.ke"
    cookie_secure: bool = True
    session_cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    trusted_proxy_hops: int = 0
    max_request_body_bytes: int = 5 * 1024 * 1024
    request_timeout_seconds: float = 30.0
    security_headers_enabled: bool = True
    hsts_seconds: int = 31_536_000
    metrics_token: str | None = None
    allowed_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:3001",
            "http://localhost:3002",
            "http://localhost:3003",
            "http://localhost:3004",
        ]
    )

    # --- PostgreSQL ------------------------------------------------------
    database_url: str = "postgresql+asyncpg://nou:nou@localhost:5432/nou_biller"
    database_replica_url: str | None = None
    database_pool_size: int = 20
    database_max_overflow: int = 10
    database_statement_timeout_ms: int = 30_000
    tenant_schema_prefix: str = "tenant_"
    nou_tenant_role: str = "nou_app_tenant"
    nou_platform_role: str = "nou_app_platform"

    # --- Redis -----------------------------------------------------------
    redis_url: str = "redis://localhost:6379/0"
    redis_cache_url: str = "redis://localhost:6379/1"
    redis_rate_limit_url: str = "redis://localhost:6379/2"
    redis_idempotency_url: str = "redis://localhost:6379/3"
    redis_password: str | None = None

    # --- Celery ----------------------------------------------------------
    celery_broker_url: str = "redis://localhost:6379/4"
    celery_result_backend: str = "redis://localhost:6379/5"
    celery_task_always_eager: bool = False
    billing_run_cron: str = "0 2 1 * *"

    # --- Secrets ---------------------------------------------------------
    secret_key: str = "local-only-change-me"
    jwt_algorithm: str = "RS256"
    jwt_private_key_path: str | None = None
    jwt_public_key_path: str | None = None
    jwt_issuer: str = "https://app.nouhb.ke"
    jwt_audience: str = "nou-hotspot-biller"
    jwt_staff_ttl_seconds: int = 28_800
    jwt_subscriber_ttl_seconds: int = 86_400
    jwt_refresh_ttl_seconds: int = 2_592_000
    enrollment_hmac_key: str = "local-only-change-me-enrollment"
    field_encryption_key: str = "local-only-change-me-field-key-base64"
    field_encryption_key_id: str = "local-1"
    secrets_backend: str = "env"

    # --- WireGuard -------------------------------------------------------
    wireguard_endpoint: str = "localhost:51820"
    # The router agent's control API, reachable over the WireGuard tunnel.
    # When set, provisioning and telemetry use the real agent transport.
    agent_base_url: str | None = None
    agent_shared_secret: str | None = None
    wireguard_server_public_key: str | None = None
    wireguard_private_key_path: str | None = None
    wireguard_subnet: str = "10.66.0.0/16"
    wireguard_port: int = 51_820
    agent_sync_interval_seconds: int = 30

    # --- Payments --------------------------------------------------------
    payment_adapter: PaymentAdapterName = PaymentAdapterName.MOCK
    aggregator_base_url: str = "http://localhost:9100"
    aggregator_api_key: str | None = None
    aggregator_api_secret: str | None = None
    aggregator_webhook_secret: str | None = None
    aggregator_merchant_id: str | None = None
    aggregator_shortcode: str | None = None
    daraja_consumer_key: str | None = None
    daraja_consumer_secret: str | None = None
    daraja_passkey: str | None = None
    daraja_base_url: str = "https://sandbox.safaricom.co.ke"
    daraja_callback_url: str = "http://localhost:8000/v1/webhooks/payment/callback"
    payment_callback_tolerance_seconds: int = 300
    payment_initiation_window_seconds: int = 60
    payment_verification_timeout_seconds: int = 90

    # --- Notifications ---------------------------------------------------
    notification_adapter: NotificationAdapterName = NotificationAdapterName.MOCK
    africastalking_username: str = "sandbox"
    africastalking_api_key: str | None = None
    africastalking_sender_id: str = "NOU"
    ses_region: str = "af-south-1"
    ses_from_email: str = "no-reply@nouhb.ke"
    sms_delivery_unknown_timeout_hours: int = 24

    # --- Object storage --------------------------------------------------
    s3_endpoint: str | None = None
    s3_region: str = "af-south-1"
    # Shared AWS credentials for SES email and S3 object storage.
    aws_access_key_id: str | None = None
    aws_secret_access_key: str | None = None
    aws_region: str = "af-south-1"
    vault_addr: str | None = None
    vault_token: str | None = None
    vault_kv_mount: str = "secret"
    s3_bucket_prefix: str = "local"
    s3_access_key: str | None = None
    s3_secret_key: str | None = None
    s3_force_path_style: bool = True
    signed_url_ttl_seconds: int = 900

    # --- Security policy -------------------------------------------------
    otp_expiry_seconds: int = 300
    otp_max_attempts: int = 3
    otp_request_cooldown_seconds: int = 60
    otp_daily_cap: int = 10
    mfa_issuer: str = "NOU Hotspot Biller"
    staff_session_ttl_seconds: int = 28_800
    subscriber_session_ttl_seconds: int = 86_400
    impersonation_ttl_seconds: int = 3_600
    rate_limit_enabled: bool = True

    # --- Billing policy --------------------------------------------------
    billing_timezone: str = "Africa/Nairobi"
    enforcement_day_block: int = 31
    enforcement_day_suspend: int = 60
    unservable_resolution_days: int = 30
    suspended_to_ended_days: int = 30
    grace_max_hours: int = 168
    grace_default_hours: int = 72

    # --- Observability ---------------------------------------------------
    metrics_enabled: bool = True
    metrics_path: str = "/metrics"
    tracing_enabled: bool = False
    otel_exporter_otlp_endpoint: str = "http://localhost:4317"
    otel_service_name: str = "nou-api"
    otel_sample_rate_success: float = 0.10
    otel_sample_rate_error: float = 1.0

    @field_validator("log_level")
    @classmethod
    def _valid_log_level(cls, value: str) -> str:
        allowed = {"CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"}
        upper = value.upper()
        if upper not in allowed:
            raise ValueError(f"log level must be one of {sorted(allowed)}")
        return upper

    @field_validator("tenant_schema_prefix")
    @classmethod
    def _safe_schema_prefix(cls, value: str) -> str:
        if not value.isidentifier():
            raise ValueError("tenant schema prefix must be a valid SQL identifier")
        return value

    @model_validator(mode="after")
    def _production_guards(self) -> Settings:
        """Fail closed: production must not run on placeholder secrets."""
        if self.environment is not Environment.PRODUCTION:
            return self
        problems: list[str] = []
        if "change-me" in self.secret_key or len(self.secret_key) < 32:
            problems.append("SECRET_KEY must be a real, long random value")
        if "change-me" in self.enrollment_hmac_key:
            problems.append("ENROLLMENT_HMAC_KEY must be a real value")
        if self.field_encryption_key.startswith("local-only"):
            problems.append("FIELD_ENCRYPTION_KEY must come from the secret store")
        if not self.jwt_private_key_path:
            problems.append("JWT_PRIVATE_KEY_PATH is required")
        if self.debug:
            problems.append("DEBUG must be false in production")
        if not self.cookie_secure:
            problems.append("COOKIE_SECURE must be true in production")
        if "*" in self.allowed_origins:
            problems.append("ALLOWED_ORIGINS must not contain a wildcard")
        if self.metrics_enabled and not self.metrics_token:
            problems.append("METRICS_TOKEN is required when metrics are enabled")
        if self.session_cookie_samesite == "none" and not self.cookie_secure:
            problems.append("SameSite=None requires a secure cookie")
        if problems:
            raise ValueError("production configuration invalid: " + "; ".join(problems))
        return self

    @property
    def is_production(self) -> bool:
        return self.environment is Environment.PRODUCTION

    @property
    def is_test(self) -> bool:
        return self.environment is Environment.TEST

    @property
    def async_database_url(self) -> str:
        """Normalise a plain postgres URL to the asyncpg driver."""
        url = self.database_url
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+asyncpg://", 1)
        return url

    @property
    def async_replica_url(self) -> str:
        return self.database_replica_url or self.async_database_url


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide settings singleton."""
    return Settings()
