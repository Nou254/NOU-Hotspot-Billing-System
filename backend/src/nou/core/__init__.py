"""The horizontal foundation shared by all five subsystems.

Specification: Chapter 3 §3.9 (shared infrastructure).
"""

from __future__ import annotations

__all__ = ["database", "tenant_session", "redis", "celery_app"]
