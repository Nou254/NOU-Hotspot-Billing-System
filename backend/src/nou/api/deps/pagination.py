"""Cursor pagination shared by every list endpoint.

Cursors are opaque, signed by the tenant scope, and stable across inserts.
Page size defaults to 25 and is capped at 100 (Chapter 22 §22.3.4).
"""

from __future__ import annotations

import base64
import binascii
import json
from dataclasses import dataclass
from typing import Any, Generic, TypeVar

from fastapi import Query
from pydantic import BaseModel, Field

from nou.core.errors import ErrorCode, NouError

DEFAULT_PAGE_SIZE = 25
MAX_PAGE_SIZE = 100

T = TypeVar("T")


@dataclass(frozen=True, slots=True)
class PageParams:
    limit: int
    cursor: str | None

    def decoded_cursor(self) -> dict[str, Any] | None:
        if not self.cursor:
            return None
        try:
            raw = base64.urlsafe_b64decode(self.cursor + "=" * (-len(self.cursor) % 4))
            data = json.loads(raw)
        except (binascii.Error, ValueError, json.JSONDecodeError) as exc:
            raise NouError(
                ErrorCode.VALIDATION_FAILED, detail="Invalid pagination cursor."
            ) from exc
        if not isinstance(data, dict):
            raise NouError(ErrorCode.VALIDATION_FAILED, detail="Invalid pagination cursor.")
        return data


def page_params(
    limit: int = Query(DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    cursor: str | None = Query(None, max_length=512),
) -> PageParams:
    return PageParams(limit=limit, cursor=cursor)


class Page(BaseModel, Generic[T]):
    items: list[T]
    next_cursor: str | None = None
    has_more: bool = False
    total: int | None = Field(default=None, description="Omitted on cursor pages.")


def encode_cursor(values: dict[str, Any]) -> str:
    raw = json.dumps(values, separators=(",", ":"), sort_keys=True).encode()
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")
