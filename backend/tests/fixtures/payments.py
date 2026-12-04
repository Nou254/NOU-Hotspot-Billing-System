"""Payment fixtures.

A payment always carries an integer minor-unit amount and a provider reference;
the callback body mirrors the provider's evidence.

Specification: Chapter 11.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime


def make_payment(
    *,
    amount_minor: int = 49_900,
    status: str = "succeeded",
    provider: str = "mpesa",
) -> dict[str, object]:
    payment_id = uuid.uuid4()
    return {
        "id": str(payment_id),
        "amount_minor": amount_minor,
        "status": status,
        "provider": provider,
        "provider_txn_id": f"TXN-{payment_id.hex[:12].upper()}",
        "initiated_at": datetime.now(UTC).isoformat(),
        "verified_at": datetime.now(UTC).isoformat() if status == "succeeded" else None,
    }


def make_callback(payment: dict[str, object]) -> dict[str, object]:
    return {
        "provider": payment["provider"],
        "provider_txn_id": payment["provider_txn_id"],
        "amount_minor": payment["amount_minor"],
        "status": payment["status"],
    }
