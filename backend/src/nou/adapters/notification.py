"""SMS and email adapter contract and the local mock.

Notifications are never on the money path: a failed SMS must not roll back a
verified payment. The outbox pattern records the intent in the database and the
worker retries. The mock keeps an in-memory outbox so tests can assert the exact
message a subscriber would receive.

Specification: Chapter 14 §14.4, Chapter 23 §23.8.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Protocol

import httpx

from nou.config import NotificationAdapterName, get_settings


class NotificationChannel(StrEnum):
    SMS = "sms"
    EMAIL = "email"


class DeliveryStatus(StrEnum):
    QUEUED = "queued"
    SENT = "sent"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class NotificationMessage:
    channel: NotificationChannel
    recipient: str
    subject: str | None
    body: str
    template_key: str | None = None
    tenant_id: str | None = None
    metadata: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class DeliveryResult:
    provider: str
    provider_message_id: str
    status: DeliveryStatus
    sent_at_epoch: int


class NotificationAdapter(Protocol):
    name: str

    async def send(self, message: NotificationMessage) -> DeliveryResult: ...


class MockNotificationAdapter:
    name = "mock"

    def __init__(self) -> None:
        self.outbox: list[tuple[NotificationMessage, DeliveryResult]] = []

    async def send(self, message: NotificationMessage) -> DeliveryResult:
        result = DeliveryResult(
            provider=self.name,
            provider_message_id=f"mock-{len(self.outbox) + 1}",
            status=DeliveryStatus.SENT,
            sent_at_epoch=int(time.time()),
        )
        self.outbox.append((message, result))
        return result

    def last_message_to(self, recipient: str) -> NotificationMessage | None:
        for message, _result in reversed(self.outbox):
            if message.recipient == recipient:
                return message
        return None


class NotificationAdapterError(Exception):
    """The provider rejected the message. Never on the money path."""


class AfricasTalkingSmsAdapter:
    """Africa's Talking SMS (Chapter 14 §14.4).

    ``POST {base}/version1/messaging`` with ``apiKey`` and form fields
    ``username``, ``to``, ``message`` and ``from``. The provider's own message id
    is stored on the delivery row so receipt callbacks can be matched.
    """

    name = "africastalking"

    def __init__(
        self,
        *,
        username: str,
        api_key: str,
        sender_id: str | None,
        base_url: str = "https://api.africastalking.com",
    ) -> None:
        self.username = username
        self.api_key = api_key
        self.sender_id = sender_id
        self.base_url = base_url.rstrip("/")

    async def send(self, message: NotificationMessage) -> DeliveryResult:
        if message.channel is not NotificationChannel.SMS:
            raise NotificationAdapterError("Africa's Talking adapter sends SMS only")
        if not self.api_key:
            raise NotificationAdapterError("AFRICASTALKING_API_KEY is not configured")
        data = {
            "username": self.username,
            "to": message.recipient,
            "message": message.body,
        }
        if self.sender_id:
            data["from"] = self.sender_id
        async with httpx.AsyncClient(timeout=httpx.Timeout(20.0)) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/version1/messaging",
                    data=data,
                    headers={
                        "apiKey": self.api_key,
                        "Accept": "application/json",
                    },
                )
            except httpx.HTTPError as exc:
                raise NotificationAdapterError(f"Africa's Talking unreachable: {exc}") from exc
        if response.status_code >= 400:
            raise NotificationAdapterError(
                f"Africa's Talking rejected the message: {response.text[:300]}"
            )
        body = response.json()
        recipients = (
            body.get("SMSMessageData", {}).get("Recipients") or []
        )
        if not recipients:
            raise NotificationAdapterError("Africa's Talking returned no recipient status")
        first = recipients[0]
        ok = str(first.get("status", "")).lower() in {"success", "sent", "queued"}
        return DeliveryResult(
            provider=self.name,
            provider_message_id=str(first.get("messageId", "")) or f"at-{int(time.time())}",
            status=DeliveryStatus.SENT if ok else DeliveryStatus.FAILED,
            sent_at_epoch=int(time.time()),
        )


def _sigv4_headers(
    *,
    service: str,
    region: str,
    host: str,
    path: str,
    payload: bytes,
    access_key: str,
    secret_key: str,
) -> dict[str, str]:
    """Minimal AWS Signature V4 for a JSON POST (SES v2)."""
    now = datetime.now(UTC)
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")
    date_stamp = now.strftime("%Y%m%d")
    content_type = "application/json"
    canonical_headers = (
        f"content-type:{content_type}\n"
        f"host:{host}\n"
        f"x-amz-date:{amz_date}\n"
    )
    signed_headers = "content-type;host;x-amz-date"
    payload_hash = hashlib.sha256(payload).hexdigest()
    canonical_request = "\n".join(
        ["POST", path, "", canonical_headers, signed_headers, payload_hash]
    )
    scope = f"{date_stamp}/{region}/{service}/aws4_request"
    string_to_sign = "\n".join(
        [
            "AWS4-HMAC-SHA256",
            amz_date,
            scope,
            hashlib.sha256(canonical_request.encode()).hexdigest(),
        ]
    )

    def _sign(key: bytes, msg: str) -> bytes:
        return hmac.new(key, msg.encode(), hashlib.sha256).digest()

    k_date = _sign(f"AWS4{secret_key}".encode(), date_stamp)
    k_region = _sign(k_date, region)
    k_service = _sign(k_region, service)
    k_signing = _sign(k_service, "aws4_request")
    signature = hmac.new(k_signing, string_to_sign.encode(), hashlib.sha256).hexdigest()
    return {
        "Content-Type": content_type,
        "X-Amz-Date": amz_date,
        "Authorization": (
            f"AWS4-HMAC-SHA256 Credential={access_key}/{scope}, "
            f"SignedHeaders={signed_headers}, Signature={signature}"
        ),
    }


class SesEmailAdapter:
    """Amazon SES v2 ``SendEmail`` over HTTPS with SigV4 signing."""

    name = "ses"

    def __init__(
        self,
        *,
        region: str,
        from_email: str,
        access_key: str,
        secret_key: str,
    ) -> None:
        self.region = region
        self.from_email = from_email
        self.access_key = access_key
        self.secret_key = secret_key
        self.host = f"email.{region}.amazonaws.com"

    async def send(self, message: NotificationMessage) -> DeliveryResult:
        if message.channel is not NotificationChannel.EMAIL:
            raise NotificationAdapterError("SES adapter sends email only")
        if not (self.access_key and self.secret_key):
            raise NotificationAdapterError("AWS credentials are not configured")
        payload = json.dumps(
            {
                "FromEmailAddress": self.from_email,
                "Destination": {"ToAddresses": [message.recipient]},
                "Content": {
                    "Simple": {
                        "Subject": {"Data": message.subject or "N.O.U. notification"},
                        "Body": {"Text": {"Data": message.body}},
                    }
                },
            }
        ).encode()
        path = "/v2/email/outbound-emails"
        headers = _sigv4_headers(
            service="ses",
            region=self.region,
            host=self.host,
            path=path,
            payload=payload,
            access_key=self.access_key,
            secret_key=self.secret_key,
        )
        async with httpx.AsyncClient(timeout=httpx.Timeout(20.0)) as client:
            try:
                response = await client.post(
                    f"https://{self.host}{path}", content=payload, headers=headers
                )
            except httpx.HTTPError as exc:
                raise NotificationAdapterError(f"SES unreachable: {exc}") from exc
        if response.status_code >= 400:
            raise NotificationAdapterError(
                f"SES rejected the message: {response.text[:300]}"
            )
        body = response.json() if response.content else {}
        return DeliveryResult(
            provider=self.name,
            provider_message_id=str(body.get("MessageId", "")) or f"ses-{int(time.time())}",
            status=DeliveryStatus.SENT,
            sent_at_epoch=int(time.time()),
        )


def build_notification_adapter() -> NotificationAdapter:
    """Select the configured notification adapter.

    The mock is refused in production. Africa's Talking and SES are real HTTP
    clients; missing credentials fail at call time with a clear error.
    """
    settings = get_settings()
    name = settings.notification_adapter
    if name is NotificationAdapterName.MOCK:
        if settings.is_production:
            raise RuntimeError("mock notification adapter cannot run in production")
        return MockNotificationAdapter()
    if name is NotificationAdapterName.AFRICASTALKING:
        return AfricasTalkingSmsAdapter(
            username=settings.africastalking_username,
            api_key=settings.africastalking_api_key or "",
            sender_id=settings.africastalking_sender_id,
        )
    if name is NotificationAdapterName.SES:
        return SesEmailAdapter(
            region=settings.ses_region,
            from_email=settings.ses_from_email,
            access_key=settings.aws_access_key_id or "",
            secret_key=settings.aws_secret_access_key or "",
        )
    raise RuntimeError(f"unknown notification adapter: {name}")
