"""Notification domain services.

Templates, rendering, delivery, receipts and campaigns. The provider call itself
stays in :mod:`nou.services.notifications`.

Specification: Chapter 13.
"""

from __future__ import annotations

from nou.services.notification import renderer
from nou.services.notification.campaign import (
    cancel as cancel_campaign,
)
from nou.services.notification.campaign import (
    create as create_campaign,
)
from nou.services.notification.campaign import (
    dispatch as dispatch_campaign,
)
from nou.services.notification.campaign import (
    list_campaigns,
)
from nou.services.notification.delivery import (
    get as get_delivery,
)
from nou.services.notification.delivery import (
    recent as recent_deliveries,
)
from nou.services.notification.delivery import (
    send as send_message,
)
from nou.services.notification.delivery import (
    send_template,
)
from nou.services.notification.dispatcher import run as run_campaigns
from nou.services.notification.grace_extension import (
    notify_expiring as notify_grace_expiring,
)
from nou.services.notification.grace_extension import (
    notify_granted as notify_grace_granted,
)
from nou.services.notification.receipt import apply as apply_receipt
from nou.services.notification.template import (
    body_for,
    list_templates,
    seed_defaults,
)
from nou.services.notification.template import (
    latest as latest_template,
)
from nou.services.notification.template import (
    upsert as upsert_template,
)

__all__ = [
    "apply_receipt",
    "body_for",
    "cancel_campaign",
    "create_campaign",
    "dispatch_campaign",
    "get_delivery",
    "latest_template",
    "list_campaigns",
    "list_templates",
    "notify_grace_expiring",
    "notify_grace_granted",
    "recent_deliveries",
    "renderer",
    "run_campaigns",
    "seed_defaults",
    "send_message",
    "send_template",
    "upsert_template",
]
