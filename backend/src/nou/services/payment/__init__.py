"""Payment domain services.

The module names say what each one owns: initiation, callback application,
verification, reconciliation, channels, mandates, refunds and discrepancies.
:mod:`nou.services.payments` keeps the low-level provider plumbing they build on.

Specification: Chapter 11.
"""

from __future__ import annotations

from nou.services.payment.callback import apply as apply_callback
from nou.services.payment.channel_verification import (
    create_channel,
    default_channel,
    list_channels,
    make_default,
    set_verification,
)
from nou.services.payment.discrepancy import open_discrepancies
from nou.services.payment.discrepancy import resolve as resolve_discrepancy
from nou.services.payment.initiation import initiate, quote
from nou.services.payment.mandate import cancel as cancel_mandate
from nou.services.payment.mandate import create as create_mandate
from nou.services.payment.mandate import for_subscriber as mandates_for_subscriber
from nou.services.payment.orchestrator import (
    confirm_by_id,
    on_confirmed,
    purchase,
    renewal_quote,
    verify_pending,
)
from nou.services.payment.reconciliation import (
    import_and_reconcile,
    parse_settlement_csv,
    recent_settlements,
)
from nou.services.payment.refund import (
    approve as approve_refund,
)
from nou.services.payment.refund import (
    list_refunds,
    refundable_minor,
)
from nou.services.payment.refund import (
    process as process_refund,
)
from nou.services.payment.refund import (
    request as request_refund,
)
from nou.services.payment.verification import confirm_manually

__all__ = [
    "apply_callback",
    "approve_refund",
    "cancel_mandate",
    "confirm_by_id",
    "confirm_manually",
    "create_channel",
    "create_mandate",
    "default_channel",
    "import_and_reconcile",
    "initiate",
    "list_channels",
    "list_refunds",
    "make_default",
    "mandates_for_subscriber",
    "on_confirmed",
    "open_discrepancies",
    "parse_settlement_csv",
    "process_refund",
    "purchase",
    "quote",
    "recent_settlements",
    "refundable_minor",
    "renewal_quote",
    "request_refund",
    "resolve_discrepancy",
    "set_verification",
    "verify_pending",
]
