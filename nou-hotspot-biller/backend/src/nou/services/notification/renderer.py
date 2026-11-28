"""Rendering templates and counting what an SMS costs.

One message is billed per 160 GSM-7 characters or 70 UCS-2 characters. Counting
here keeps the budget honest before a message is sent, not after the invoice.

Specification: Chapter 13 §13.4.
"""

from __future__ import annotations

import re
from typing import Any, Final

PLACEHOLDER: Final = re.compile(r"\{\{\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*\}\}")
GSM7_PER_SEGMENT: Final = 160
UCS2_PER_SEGMENT: Final = 70
GSM7_MULTIPART: Final = 153
UCS2_MULTIPART: Final = 67


class TemplateError(ValueError):
    """A template references a value the caller did not supply."""


def placeholders(template: str) -> list[str]:
    return sorted(set(PLACEHOLDER.findall(template)))


def render(template: str, values: dict[str, Any], *, strict: bool = True) -> str:
    missing = [name for name in placeholders(template) if name not in values]
    if missing and strict:
        raise TemplateError(f"missing template values: {', '.join(missing)}")

    def substitute(match: re.Match[str]) -> str:
        name = match.group(1)
        if name not in values:
            return match.group(0)
        return str(values[name])

    return PLACEHOLDER.sub(substitute, template)


def is_gsm7(text: str) -> bool:
    """True when every character fits the GSM 03.38 alphabet."""
    try:
        text.encode("gsm03.38")
        return True
    except LookupError:
        return all(ord(ch) < 128 or ch in "àéèùìòÇØøÅåΔ_ΦΓΛΩΠΨΣΘΞÆæßÉ¤¡ÄÖÑÜ§¿äöñü" for ch in text)
    except UnicodeEncodeError:
        return False


def segments(text: str) -> int:
    if not text:
        return 0
    if is_gsm7(text):
        if len(text) <= GSM7_PER_SEGMENT:
            return 1
        return 1 + (len(text) - GSM7_PER_SEGMENT + GSM7_MULTIPART - 1) // GSM7_MULTIPART
    if len(text) <= UCS2_PER_SEGMENT:
        return 1
    return 1 + (len(text) - UCS2_PER_SEGMENT + UCS2_MULTIPART - 1) // UCS2_MULTIPART


def coalesce(first: str, second: str | None, limit: int = 1600) -> str:
    if not second:
        return first
    combined = f"{first} {second}".strip()
    return combined[:limit]


def render_for_template(template_body: str, values: dict[str, Any]) -> tuple[str, int]:
    body = render(template_body, values)
    return body, segments(body)
