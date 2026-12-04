"""Shared pytest configuration.

Unit and property suites run with no infrastructure. Integration and e2e tests
opt in through environment variables so the default ``pytest`` run is fast and
deterministic on a developer machine.

Specification: Chapter 26.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest
from hypothesis import HealthCheck, settings

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

os.environ.setdefault("NOU_ENV", "test")
os.environ.setdefault("JWT_SECRET", "test-secret-that-is-long-enough-for-hs256-000000")
os.environ.setdefault("ENCRYPTION_MASTER_KEY", "0" * 64)

# Windows CI has occasional multi-hundred-millisecond scheduler pauses that are
# unrelated to the code under test. Deadlines are disabled; test runtimes are
# covered by the suite's overall timeout instead.
settings.register_profile(
    "nou",
    deadline=None,
    suppress_health_check=[HealthCheck.too_slow],
    max_examples=30,
)
settings.load_profile("nou")


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "unit: fast, no I/O")
    config.addinivalue_line("markers", "integration: real Postgres and Redis")
    config.addinivalue_line("markers", "property: hypothesis property tests")
    config.addinivalue_line("markers", "e2e: deployed environment")


def pytest_collection_modifyitems(
    config: pytest.Config, items: list[pytest.Item]
) -> None:
    del config
    if os.environ.get("NOU_RUN_INTEGRATION") == "1":
        return
    skip = pytest.mark.skip(
        reason="set NOU_RUN_INTEGRATION=1 with Postgres and Redis to run"
    )
    for item in items:
        if "integration" in item.keywords:
            item.add_marker(skip)


@pytest.fixture(scope="session")
def app() -> Iterator[object]:
    """The real ASGI app, imported once per session."""
    from nou.main import app as application

    yield application


@pytest.fixture()
def anyio_backend() -> str:
    return "asyncio"
