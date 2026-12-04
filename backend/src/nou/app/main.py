"""Compatibility entry point.

The canonical application factory lives in :mod:`nou.main`; this module used to
carry a second, diverging copy of the middleware stack. Keeping one factory
ensures every deployment path gets the same authentication, cookie and
hardening policy.
"""

from __future__ import annotations

from nou.main import app, create_app

__all__ = ["app", "create_app"]
