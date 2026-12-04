"""Payment provider adapter contract and the local mock.

Every provider — aggregator, central Daraja, ISP Daraja — implements this
protocol. The domain never branches on a provider name; differences live behind
the adapter. Callback payloads are parsed and verified here, then handed to the
payment service as a normalised :class:`CallbackEvent`.

Specification: Chapter 11 §11.5, Chapter 13 §13.3–13.4.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Mapping, Protocol

import httpx

from nou.config import PaymentAdapterName, get_settings


class AdapterError(Exception):
    """A provider call failed in a way the caller may retry."""


class AdapterUnavailable(AdapterError):
    """The provider is unreachable; the queue retries with backoff."""


class CallbackVerificationError(Exception):
    """Signature, timestamp or payload is not authentic. Never retriable."""


class PaymentStatus(StrEnum):
    PENDING = "pending"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    EXPIRED = "expired"


@dataclass(frozen=True, slots=True)
class PaymentInitiationRequest:
    tenant_id: str
    payment_id: str
    amount_minor: int
    phone: str
    account_reference: str
    description: str
    callback_url: str

    def __post_init__(self) -> None:
        if self.amount_minor <= 0:
            raise ValueError("amount_minor must be positive")
        if not self.phone.startswith("+254"):
            raise ValueError("phone must be a normalised Kenyan MSISDN")


@dataclass(frozen=True, slots=True)
class PaymentInitiationResult:
    provider: str
    provider_txn_id: str
    status: PaymentStatus
    checkout_url: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class CallbackEvent:
    provider: str
    provider_txn_id: str
    status: PaymentStatus
    amount_minor: int | None
    account_reference: str | None
    occurred_at_epoch: int
    raw: dict[str, Any] = field(default_factory=dict)


class PaymentAdapter(Protocol):
    name: str

    async def initiate(self, request: PaymentInitiationRequest) -> PaymentInitiationResult: ...

    async def query(self, provider_txn_id: str) -> PaymentInitiationResult: ...

    def parse_callback(
        self, headers: Mapping[str, str], body: bytes
    ) -> CallbackEvent: ...


class MockPaymentAdapter:
    """Deterministic local adapter.

    ``simulate`` is the test/dev entry point that produces the callback the real
    provider would send. It is never mounted in production.
    """

    name = "mock"

    def __init__(self) -> None:
        self.initiated: dict[str, PaymentInitiationResult] = {}
        self.callbacks: list[CallbackEvent] = []

    async def initiate(self, request: PaymentInitiationRequest) -> PaymentInitiationResult:
        provider_txn_id = f"MOCK-{secrets.token_hex(8).upper()}"
        result = PaymentInitiationResult(
            provider=self.name,
            provider_txn_id=provider_txn_id,
            status=PaymentStatus.PENDING,
            checkout_url=None,
            raw={"payment_id": request.payment_id, "amount": request.amount_minor},
        )
        self.initiated[provider_txn_id] = result
        return result

    async def query(self, provider_txn_id: str) -> PaymentInitiationResult:
        try:
            return self.initiated[provider_txn_id]
        except KeyError as exc:
            raise AdapterError(f"unknown mock transaction {provider_txn_id}") from exc

    def parse_callback(
        self, headers: Mapping[str, str], body: bytes
    ) -> CallbackEvent:
        try:
            payload = json.loads(body)
            status = PaymentStatus(payload["status"])
            provider_txn_id = str(payload["provider_txn_id"])
        except (json.JSONDecodeError, KeyError, ValueError) as exc:
            raise CallbackVerificationError("malformed mock callback") from exc

        event = CallbackEvent(
            provider=self.name,
            provider_txn_id=provider_txn_id,
            status=status,
            amount_minor=int(payload["amount_minor"]) if "amount_minor" in payload else None,
            account_reference=payload.get("account_reference"),
            occurred_at_epoch=int(payload.get("occurred_at", time.time())),
            raw=payload,
        )
        self.callbacks.append(event)
        return event

    def simulate(
        self,
        *,
        provider_txn_id: str,
        status: PaymentStatus = PaymentStatus.SUCCEEDED,
        amount_minor: int | None = None,
        account_reference: str | None = None,
    ) -> CallbackEvent:
        return self.parse_callback(
            {},
            json.dumps(
                {
                    "provider_txn_id": provider_txn_id,
                    "status": status.value,
                    "amount_minor": amount_minor,
                    "account_reference": account_reference,
                    "occurred_at": int(time.time()),
                }
            ).encode(),
        )


def _hmac_sha256(secret: str, payload: bytes) -> str:
    return hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()


def _constant_time_equal(left: str, right: str) -> bool:
    return hmac.compare_digest(left.encode(), right.encode())


class AggregatorPaymentAdapter:
    """Aggregator-first provider (direct settlement to the ISP merchant).

    Contract (Chapter 11 §11.5):

    * ``POST {base}/v1/payments`` — create a collection request.
    * ``GET  {base}/v1/payments/{provider_txn_id}`` — independent status query.
    * callbacks carry ``X-Signature`` = hex HMAC-SHA256(secret, raw body) and
      ``X-Timestamp`` in Unix seconds; anything older than the configured
      tolerance is rejected, and a replayed ``provider_txn_id`` cannot be
      applied twice because the caller is idempotent on payment status.
    """

    name = "aggregator"

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str | None,
        api_secret: str | None,
        webhook_secret: str | None,
        merchant_id: str | None,
        tolerance_seconds: int = 300,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key or ""
        self.api_secret = api_secret or ""
        self.webhook_secret = webhook_secret or self.api_secret
        self.merchant_id = merchant_id or ""
        self.tolerance_seconds = tolerance_seconds

    def _headers(self) -> dict[str, str]:
        return {
            "X-Api-Key": self.api_key,
            "X-Merchant-Id": self.merchant_id,
            "Content-Type": "application/json",
        }

    async def initiate(self, request: PaymentInitiationRequest) -> PaymentInitiationResult:
        payload = {
            "merchant_id": self.merchant_id,
            "reference": request.payment_id,
            "amount_minor": request.amount_minor,
            "currency": "KES",
            "phone": request.phone,
            "account_reference": request.account_reference,
            "description": request.description,
            "callback_url": request.callback_url,
        }
        async with httpx.AsyncClient(timeout=httpx.Timeout(20.0)) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/v1/payments", json=payload, headers=self._headers()
                )
            except httpx.HTTPError as exc:
                raise AdapterUnavailable(f"aggregator unreachable: {exc}") from exc
        if response.status_code >= 500:
            raise AdapterUnavailable(f"aggregator returned {response.status_code}")
        if response.status_code >= 400:
            raise AdapterError(f"aggregator rejected the request: {response.text[:300]}")
        body = response.json()
        provider_txn_id = str(body.get("provider_txn_id") or body.get("id") or "")
        if not provider_txn_id:
            raise AdapterError("aggregator response has no provider_txn_id")
        return PaymentInitiationResult(
            provider=self.name,
            provider_txn_id=provider_txn_id,
            status=PaymentStatus(str(body.get("status", "pending"))),
            checkout_url=body.get("checkout_url"),
            raw=body,
        )

    async def query(self, provider_txn_id: str) -> PaymentInitiationResult:
        async with httpx.AsyncClient(timeout=httpx.Timeout(20.0)) as client:
            try:
                response = await client.get(
                    f"{self.base_url}/v1/payments/{provider_txn_id}", headers=self._headers()
                )
            except httpx.HTTPError as exc:
                raise AdapterUnavailable(f"aggregator unreachable: {exc}") from exc
        if response.status_code >= 500:
            raise AdapterUnavailable(f"aggregator returned {response.status_code}")
        if response.status_code >= 400:
            raise AdapterError(f"aggregator query failed: {response.text[:300]}")
        body = response.json()
        return PaymentInitiationResult(
            provider=self.name,
            provider_txn_id=provider_txn_id,
            status=PaymentStatus(str(body.get("status", "pending"))),
            checkout_url=body.get("checkout_url"),
            raw=body,
        )

    def parse_callback(
        self, headers: Mapping[str, str], body: bytes
    ) -> CallbackEvent:
        lowered = {key.lower(): value for key, value in headers.items()}
        signature = lowered.get("x-signature", "")
        timestamp_raw = lowered.get("x-timestamp", "")
        if not self.webhook_secret:
            raise CallbackVerificationError("aggregator webhook secret is not configured")
        if not signature or not timestamp_raw:
            raise CallbackVerificationError("missing signature or timestamp header")
        try:
            occurred = int(timestamp_raw)
        except ValueError as exc:
            raise CallbackVerificationError("malformed timestamp") from exc
        if abs(int(time.time()) - occurred) > self.tolerance_seconds:
            raise CallbackVerificationError("callback timestamp outside tolerance window")
        expected = _hmac_sha256(self.webhook_secret, body)
        if not _constant_time_equal(expected, signature.lower()):
            raise CallbackVerificationError("callback signature mismatch")
        try:
            payload = json.loads(body)
            provider_txn_id = str(payload["provider_txn_id"])
            status = PaymentStatus(str(payload["status"]))
        except (json.JSONDecodeError, KeyError, ValueError) as exc:
            raise CallbackVerificationError("malformed aggregator callback") from exc
        return CallbackEvent(
            provider=self.name,
            provider_txn_id=provider_txn_id,
            status=status,
            amount_minor=int(payload["amount_minor"]) if payload.get("amount_minor") is not None else None,
            account_reference=payload.get("account_reference"),
            occurred_at_epoch=occurred,
            raw=payload,
        )


class DarajaPaymentAdapter:
    """Safaricom Daraja (M-Pesa) STK push.

    OAuth token from ``/oauth/v2/generate``, STK push to
    ``/mpesa/stkpush/v1/processrequest`` and status from
    ``/mpesa/stkpushquery/v1/query``. Callbacks are Safaricom's
    ``stkCallback`` envelope; authenticity rests on the independent status
    query (Chapter 11 §11.3: a callback is evidence only after the query agrees),
    so ``parse_callback`` normalises the envelope and the service verifies.
    """

    name = "daraja"

    def __init__(
        self,
        *,
        base_url: str,
        consumer_key: str | None,
        consumer_secret: str | None,
        passkey: str | None,
        shortcode: str | None,
        callback_url: str,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.consumer_key = consumer_key or ""
        self.consumer_secret = consumer_secret or ""
        self.passkey = passkey or ""
        self.shortcode = shortcode or ""
        self.callback_url = callback_url
        self._token: str | None = None
        self._token_expires: float = 0.0

    async def _access_token(self) -> str:
        if self._token and time.time() < self._token_expires - 30:
            return self._token
        if not (self.consumer_key and self.consumer_secret):
            raise AdapterError("Daraja consumer key/secret are not configured")
        credentials = base64.b64encode(
            f"{self.consumer_key}:{self.consumer_secret}".encode()
        ).decode()
        async with httpx.AsyncClient(timeout=httpx.Timeout(20.0)) as client:
            try:
                response = await client.get(
                    f"{self.base_url}/oauth/v2/generate",
                    params={"grant_type": "client_credentials"},
                    headers={"Authorization": f"Basic {credentials}"},
                )
            except httpx.HTTPError as exc:
                raise AdapterUnavailable(f"Daraja unreachable: {exc}") from exc
        if response.status_code >= 400:
            raise AdapterError(f"Daraja token request failed: {response.text[:300]}")
        body = response.json()
        self._token = str(body.get("access_token", ""))
        self._token_expires = time.time() + int(body.get("expires_in", 3599))
        if not self._token:
            raise AdapterError("Daraja returned no access token")
        return self._token

    def _password(self, timestamp: str) -> str:
        raw = f"{self.shortcode}{self.passkey}{timestamp}".encode()
        return base64.b64encode(raw).decode()

    async def initiate(self, request: PaymentInitiationRequest) -> PaymentInitiationResult:
        if not (self.shortcode and self.passkey):
            raise AdapterError("Daraja shortcode/passkey are not configured")
        token = await self._access_token()
        timestamp = time.strftime("%Y%m%d%H%M%S", time.gmtime())
        payload = {
            "BusinessShortCode": self.shortcode,
            "Password": self._password(timestamp),
            "Timestamp": timestamp,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": max(1, round(request.amount_minor / 100)),
            "PartyA": request.phone.replace("+254", "254"),
            "PartyB": self.shortcode,
            "PhoneNumber": request.phone.replace("+254", "254"),
            "CallBackURL": request.callback_url or self.callback_url,
            "AccountReference": request.account_reference[:12],
            "TransactionDesc": request.description[:13],
        }
        async with httpx.AsyncClient(timeout=httpx.Timeout(30.0)) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/mpesa/stkpush/v1/processrequest",
                    json=payload,
                    headers={"Authorization": f"Bearer {token}"},
                )
            except httpx.HTTPError as exc:
                raise AdapterUnavailable(f"Daraja unreachable: {exc}") from exc
        if response.status_code >= 500:
            raise AdapterUnavailable(f"Daraja returned {response.status_code}")
        body = response.json()
        if response.status_code >= 400 or str(body.get("ResponseCode", "0")) != "0":
            raise AdapterError(f"Daraja rejected the STK push: {body}")
        return PaymentInitiationResult(
            provider=self.name,
            provider_txn_id=str(body.get("CheckoutRequestID", "")),
            status=PaymentStatus.PENDING,
            checkout_url=None,
            raw=body,
        )

    async def query(self, provider_txn_id: str) -> PaymentInitiationResult:
        token = await self._access_token()
        timestamp = time.strftime("%Y%m%d%H%M%S", time.gmtime())
        payload = {
            "BusinessShortCode": self.shortcode,
            "Password": self._password(timestamp),
            "Timestamp": timestamp,
            "CheckoutRequestID": provider_txn_id,
        }
        async with httpx.AsyncClient(timeout=httpx.Timeout(20.0)) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/mpesa/stkpushquery/v1/query",
                    json=payload,
                    headers={"Authorization": f"Bearer {token}"},
                )
            except httpx.HTTPError as exc:
                raise AdapterUnavailable(f"Daraja unreachable: {exc}") from exc
        body = response.json()
        if response.status_code >= 400:
            raise AdapterError(f"Daraja query failed: {body}")
        result_code = str(body.get("ResultCode", "1037"))
        status = {
            "0": PaymentStatus.SUCCEEDED,
            "1032": PaymentStatus.FAILED,
            "1037": PaymentStatus.PENDING,
            "1": PaymentStatus.FAILED,
        }.get(result_code, PaymentStatus.PENDING)
        return PaymentInitiationResult(
            provider=self.name,
            provider_txn_id=provider_txn_id,
            status=status,
            raw=body,
        )

    def parse_callback(
        self, headers: Mapping[str, str], body: bytes
    ) -> CallbackEvent:
        try:
            payload = json.loads(body)
            callback = payload["Body"]["stkCallback"]
            result_code = int(callback["ResultCode"])
        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            raise CallbackVerificationError("malformed Daraja callback") from exc
        metadata = {
            item.get("Name"): item.get("Value")
            for item in callback.get("CallbackMetadata", {}).get("Item", [])
        }
        status = PaymentStatus.SUCCEEDED if result_code == 0 else PaymentStatus.FAILED
        amount = metadata.get("Amount")
        return CallbackEvent(
            provider=self.name,
            provider_txn_id=str(callback.get("CheckoutRequestID", "")),
            status=status,
            amount_minor=int(round(float(amount) * 100)) if amount is not None else None,
            account_reference=str(metadata.get("AccountReference")) or None,
            occurred_at_epoch=int(time.time()),
            raw=payload,
        )


def build_payment_adapter() -> PaymentAdapter:
    """Select the configured provider adapter.

    ``mock`` is refused in production. The aggregator and Daraja adapters are
    real HTTP clients; when their credentials are missing the adapter raises a
    configuration error at call time instead of silently pretending to charge.
    """
    settings = get_settings()
    name = settings.payment_adapter
    if name is PaymentAdapterName.MOCK:
        if settings.is_production:
            raise RuntimeError("mock payment adapter cannot run in production")
        return MockPaymentAdapter()
    if name is PaymentAdapterName.AGGREGATOR:
        return AggregatorPaymentAdapter(
            base_url=settings.aggregator_base_url,
            api_key=settings.aggregator_api_key,
            api_secret=settings.aggregator_api_secret,
            webhook_secret=settings.aggregator_webhook_secret,
            merchant_id=settings.aggregator_merchant_id,
            tolerance_seconds=settings.payment_callback_tolerance_seconds,
        )
    if name in (PaymentAdapterName.CENTRAL_DARAJA, PaymentAdapterName.ISP_DARAJA):
        return DarajaPaymentAdapter(
            base_url=settings.daraja_base_url,
            consumer_key=settings.daraja_consumer_key,
            consumer_secret=settings.daraja_consumer_secret,
            passkey=settings.daraja_passkey,
            shortcode=settings.aggregator_shortcode,
            callback_url=settings.daraja_callback_url,
        )
    raise RuntimeError(f"unknown payment adapter: {name}")
