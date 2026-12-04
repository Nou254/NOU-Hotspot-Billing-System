"""Shared schema primitives.

Every module in :mod:`nou.schemas` builds on these types so that pagination,
error bodies and money are spelled the same way across the API. Money is always
integer minor units (KES cents); no schema accepts a float.

Specification: Chapter 21 §21.2, Chapter 22 §22.3.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, field_validator

from nou.utils.money import MoneyError, parse_kes_to_minor
from nou.utils.phone import PhoneError, normalise_phone

T = TypeVar("T")

SortOrder = Literal["asc", "desc"]


class BaseSchema(BaseModel):
    """Base for response schemas: ORM rows can be validated directly."""

    model_config = ConfigDict(from_attributes=True)


class RequestSchema(BaseModel):
    """Base for request bodies: unknown fields are rejected, not ignored."""

    model_config = ConfigDict(extra="forbid")


class TimestampedSchema(BaseSchema):
    created_at: datetime
    updated_at: datetime | None = None


class IdResponse(BaseSchema):
    id: uuid.UUID


class OkResponse(BaseSchema):
    ok: bool = True


class CountResponse(BaseSchema):
    count: int = Field(ge=0)


class AffectedResponse(BaseSchema):
    updated: int = Field(ge=0)


class ErrorBody(BaseSchema):
    """The shape of every error the API returns (Chapter 22 §22.6)."""

    code: str
    message: str
    detail: str | None = None
    request_id: str | None = None


class PageParams(RequestSchema):
    limit: int = Field(default=25, ge=1, le=200)
    offset: int = Field(default=0, ge=0)


class Page(BaseSchema, Generic[T]):
    items: list[T]
    count: int = Field(ge=0)
    limit: int = Field(ge=1)
    offset: int = Field(ge=0)

    @classmethod
    def of(cls, items: list[T], *, limit: int, offset: int = 0) -> "Page[T]":
        return cls(items=items, count=len(items), limit=limit, offset=offset)


class DateRange(RequestSchema):
    start: date
    end: date

    @field_validator("end")
    @classmethod
    def _end_after_start(cls, value: date, info):  # type: ignore[no-untyped-def]
        start = info.data.get("start")
        if start is not None and value < start:
            raise ValueError("end must not be before start")
        return value


class KESAmount(RequestSchema):
    """An amount supplied by a client as ``"1,250.50"`` or ``125050`` cents.

    ``minor`` is what the domain sees. The raw string is retained only so an
    error message can quote what the caller sent.
    """

    amount: str | int

    @field_validator("amount")
    @classmethod
    def _valid(cls, value: str | int) -> str | int:
        try:
            parse_kes_to_minor(value)
        except MoneyError as exc:
            raise ValueError(str(exc)) from exc
        return value

    @property
    def minor(self) -> int:
        return parse_kes_to_minor(self.amount)


class PhoneNumber(RequestSchema):
    phone: str

    @field_validator("phone")
    @classmethod
    def _normalise(cls, value: str) -> str:
        try:
            return normalise_phone(value)
        except PhoneError as exc:
            raise ValueError(str(exc)) from exc


class MsisdnQuery(RequestSchema):
    msisdn: str

    @field_validator("msisdn")
    @classmethod
    def _normalise(cls, value: str) -> str:
        try:
            return normalise_phone(value)
        except PhoneError as exc:
            raise ValueError(str(exc)) from exc


class MoneySummary(BaseSchema):
    amount_minor: int = Field(ge=0)
    currency: Literal["KES"] = "KES"
