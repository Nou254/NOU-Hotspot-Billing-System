"""Error middleware helper.

The RFC 7807 handlers live in ``nou.core.errors``; this module exposes the
registration hook expected by the application factory and the response
sanitiser used by tests.
"""

from __future__ import annotations

from fastapi import FastAPI

from nou.core.errors import register_exception_handlers


def install_error_handling(app: FastAPI) -> None:
    register_exception_handlers(app)
