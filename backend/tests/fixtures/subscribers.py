"""Subscriber fixtures.

Builders return plain mappings that mirror the API response shape. Integration
tests create the rows through the service layer so defaults and audit entries
are exercised too.

Specification: Chapter 9.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime


def make_subscriber(
    *,
    msisdn: str = "+254712000001",
    name: str = "Test Subscriber",
    status: str = "active",
) -> dict[str, object]:
    return {
        "id": str(uuid.uuid4()),
        "msisdn": msisdn,
        "name": name,
        "status": status,
        "created_at": datetime.now(UTC).isoformat(),
    }


def make_subscribers(count: int) -> list[dict[str, object]]:
    return [
        make_subscriber(
            msisdn=f"+25471200{index:04d}",
            name=f"Subscriber {index + 1}",
        )
        for index in range(count)
    ]
