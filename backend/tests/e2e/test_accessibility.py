"""E2E accessibility smoke checks for the public surfaces.

The full WCAG audit is a manual/Playwright exercise. These checks catch the
regressions that are cheap to detect from HTML: language, title, skip link and
a single main landmark.

Specification: Chapter 17, Chapter 26.
"""

from __future__ import annotations

import os

import httpx
import pytest

pytestmark = pytest.mark.e2e


@pytest.fixture(scope="module")
def base_url() -> str:
    # The public web app is a different origin from the API; prefer the web URL
    # so both suites can run against the same environment.
    value = os.environ.get("NOU_E2E_WEB_URL") or os.environ.get("NOU_E2E_BASE_URL")
    if not value:
        pytest.skip("set NOU_E2E_WEB_URL to run deployed e2e tests")
    return value.rstrip("/")


@pytest.mark.parametrize("path", ["/", "/signup"])
def test_public_page_has_a_language_and_title(base_url: str, path: str) -> None:
    response = httpx.get(f"{base_url}{path}", timeout=20)
    assert response.status_code == 200
    html = response.text.lower()
    assert "<html" in html and 'lang="en' in html
    assert "<title" in html


def test_public_page_has_a_skip_link_and_main_landmark(base_url: str) -> None:
    response = httpx.get(f"{base_url}/", timeout=20)
    assert response.status_code == 200
    html = response.text.lower()
    assert "skip to content" in html
    assert "<main" in html
