"""Subscriber domain services.

Split by concern: the person (subscriber), what they bought (subscription,
package), how they pay (voucher, auto-renewal, dunning) and how they leave
(grace, at-risk). ``recurrence`` holds the pure period arithmetic.

Specification: Chapter 8–10.
"""

from __future__ import annotations

from nou.services.subscriber import recurrence
from nou.services.subscriber.at_risk import churn_counts, list_at_risk
from nou.services.subscriber.at_risk import summary as at_risk_summary
from nou.services.subscriber.auto_renewal import run as run_auto_renewal
from nou.services.subscriber.auto_renewal import set_enabled as set_auto_renew
from nou.services.subscriber.dunning import run as run_dunning
from nou.services.subscriber.eligibility import assert_can_purchase, can_purchase
from nou.services.subscriber.grace import grant as grant_grace
from nou.services.subscriber.package import catalogue, list_packages
from nou.services.subscriber.package import create as create_package
from nou.services.subscriber.package_version import create_version, effective_terms
from nou.services.subscriber.reminder_scheduler import schedule_for as schedule_reminder
from nou.services.subscriber.reminder_scheduler import sweep as sweep_reminders
from nou.services.subscriber.subscriber import (
    by_msisdn,
    list_subscribers,
)
from nou.services.subscriber.subscriber import (
    create as create_subscriber,
)
from nou.services.subscriber.subscriber import (
    ensure as ensure_subscriber,
)
from nou.services.subscriber.subscriber import (
    get as get_subscriber,
)
from nou.services.subscriber.subscriber import (
    update as update_subscriber,
)
from nou.services.subscriber.subscription import (
    activate as activate_subscription,
)
from nou.services.subscriber.subscription import (
    change_state as change_subscription_state,
)
from nou.services.subscriber.subscription import (
    current_for_subscriber,
    transitions,
)
from nou.services.subscriber.subscription import (
    get as get_subscription,
)
from nou.services.subscriber.subscription import (
    set_auto_renew as set_subscription_auto_renew,
)
from nou.services.subscriber.voucher import create_batch as create_voucher_batch
from nou.services.subscriber.voucher import redeem as redeem_voucher

__all__ = [
    "activate_subscription",
    "assert_can_purchase",
    "at_risk_summary",
    "by_msisdn",
    "can_purchase",
    "catalogue",
    "change_subscription_state",
    "churn_counts",
    "create_package",
    "create_subscriber",
    "create_version",
    "create_voucher_batch",
    "current_for_subscriber",
    "effective_terms",
    "ensure_subscriber",
    "get_subscriber",
    "get_subscription",
    "grant_grace",
    "list_at_risk",
    "list_packages",
    "list_subscribers",
    "recurrence",
    "redeem_voucher",
    "run_auto_renewal",
    "run_dunning",
    "schedule_reminder",
    "set_auto_renew",
    "set_subscription_auto_renew",
    "sweep_reminders",
    "transitions",
    "update_subscriber",
]
