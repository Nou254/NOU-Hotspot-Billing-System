"""Database engine, session factory and shared metadata.





Connections are async everywhere. In production the application connects


through PgBouncer in transaction mode; the engine's pool is sized accordingly.





Specification: system requirements §2.1, §8.4; Chapter 21 §21.5.


"""





from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from sqlalchemy import DateTime, MetaData, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from nou.config import get_settings

# Deterministic constraint naming makes migrations reviewable and reversible.


NAMING_CONVENTION = {


    "ix": "idx_%(table_name)s_%(column_0_N_name)s",


    "uq": "uq_%(table_name)s_%(column_0_N_name)s",


    "ck": "ck_%(table_name)s_%(constraint_name)s",


    "fk": "fk_%(table_name)s_%(column_0_name)s",


    "pk": "pk_%(table_name)s",


}








class Base(DeclarativeBase):


    """Shared declarative base.





    Every table has a UUID primary key, ``created_at`` and (for mutable tables)


    ``updated_at``. Amounts are BIGINT minor units; there is no currency column


    except the Ledger 1 check constraint.


    """





    metadata = MetaData(naming_convention=NAMING_CONVENTION)








class TimestampMixin:


    """UTC timestamps maintained by the database, not application code."""





    created_at: Mapped[datetime] = mapped_column(


        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)


    )


    updated_at: Mapped[datetime] = mapped_column(


        DateTime(timezone=True),


        nullable=False,


        default=lambda: datetime.now(UTC),


        onupdate=lambda: datetime.now(UTC),


    )








_engine: AsyncEngine | None = None


_replica_engine: AsyncEngine | None = None


_session_factory: async_sessionmaker[AsyncSession] | None = None








def build_engine(*, replica: bool = False) -> AsyncEngine:


    settings = get_settings()


    url = settings.async_replica_url if replica else settings.async_database_url


    return create_async_engine(


        url,


        pool_size=settings.database_pool_size,


        max_overflow=settings.database_max_overflow,


        pool_pre_ping=True,


        pool_recycle=1_800,


        echo=False,


        connect_args={


            # Server-side statement timeout is the backstop; this bounds the


            # client wait under pool pressure.


            "server_settings": {


                "application_name": (
                    f"{settings.service_name}-{'replica' if replica else 'primary'}"
                ),


                "timezone": "UTC",


                "statement_timeout": str(settings.database_statement_timeout_ms),


            }


        },


    )








def get_engine(*, replica: bool = False) -> AsyncEngine:


    """Return the process-wide primary or replica engine."""


    global _engine, _replica_engine


    if replica:


        if _replica_engine is None:


            _replica_engine = build_engine(replica=True)


        return _replica_engine


    if _engine is None:


        _engine = build_engine()


    return _engine








def get_session_factory() -> async_sessionmaker[AsyncSession]:


    global _session_factory


    if _session_factory is None:


        _session_factory = async_sessionmaker(


            bind=get_engine(),


            class_=AsyncSession,


            expire_on_commit=False,


            autoflush=False,


        )


    return _session_factory








@asynccontextmanager


async def shared_session() -> AsyncIterator[AsyncSession]:


    """A session for the shared schemas (``public`` and ``platform``).





    This session is used only by N.O.U. platform code. It is intentionally


    incapable of reading a tenant schema: the connection role is the platform


    role, which has no privileges on ``tenant_*``.


    """


    factory = get_session_factory()


    async with factory() as session, session.begin():
        await session.execute(


        text(f"SET LOCAL ROLE {get_settings().nou_platform_role}")


        )


        yield session








def coerce_text(v: uuid.UUID | int | bool | str | None) -> str:


    """Coerce a nullable SQL bind value to a non-null string so asyncpg can


    type-infer it. ``None`` becomes an empty string so ``:x IS NULL OR``


    branches short-circuit for both bound nulls and empty strings passed by


    callers.





    UUIDs are rendered as their canonical 36-character string; ints/bools are


    rendered through ``str``.


    """


    if v is None:


        return ""


    if isinstance(v, uuid.UUID):


        return str(v)


    return str(v)








def coerce_binds(params: dict[str, object]) -> dict[str, object]:

    """Public hook used by routers that build ad-hoc WHERE (:x IS NULL OR ...)

    clauses. Every string-typed parameter that is None becomes an empty string,

    and every UUID-typed parameter that is None becomes its empty-string

    placeholder, so asyncpg can type-infer every bind.

    """

    out: dict[str, object] = {}

    for k, v in params.items():

        if v is None:

            out[k] = ""

        elif isinstance(v, uuid.UUID):

            out[k] = str(v)

        else:

            out[k] = v

    return out













async def get_shared_session() -> AsyncIterator[AsyncSession]:


    """FastAPI dependency wrapper around :func:`shared_session`."""


    async with shared_session() as session:


        yield session








async def check_database_health() -> bool:


    """Cheap readiness probe; never raises."""


    try:


        async with get_engine().connect() as connection:


            await connection.execute(text("SELECT 1"))


        return True


    except Exception:  # pragma: no cover - health path must never raise


        return False








async def dispose_engines() -> None:
    """Close pooled connections on shutdown."""
    global _engine, _replica_engine, _session_factory
    if _engine is not None:
        await _engine.dispose()
        _engine = None
    if _replica_engine is not None:
        await _replica_engine.dispose()
        _replica_engine = None
    if _session_factory is not None:
        _session_factory = None






