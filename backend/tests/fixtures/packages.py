"""Package fixtures.

A package version is the purchasable unit; the package is its catalogue entry.
The builder keeps the two ids distinct so tests cannot accidentally use the
package id where a version id is required.

Specification: Chapter 6.
"""

from __future__ import annotations

import uuid


def make_package(
    *,
    name: str = "Premium 10Mbps",
    price_minor: int = 49_900,
    speed_down_kbps: int = 10_000,
    speed_up_kbps: int = 5_000,
    billing_period_months: int = 1,
    data_cap_mb: int | None = None,
) -> dict[str, object]:
    package_id = uuid.uuid4()
    version_id = uuid.uuid4()
    return {
        "id": str(package_id),
        "version_id": str(version_id),
        "code": f"PKG-{version_id.hex[:8].upper()}",
        "name": name,
        "price_minor": price_minor,
        "speed_down_kbps": speed_down_kbps,
        "speed_up_kbps": speed_up_kbps,
        "billing_period_months": billing_period_months,
        "data_cap_mb": data_cap_mb,
        "is_active": True,
    }
