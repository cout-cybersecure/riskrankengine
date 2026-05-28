"""Declarative base, shared column types, and common mixins.

We use string UUID primary keys and the generic ``JSON`` type so the same models
run unchanged on both SQLite (local/tests) and PostgreSQL (docker/production).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import StrEnum

from sqlalchemy import DateTime, Enum as SAEnum, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def new_uuid() -> str:
    return str(uuid.uuid4())


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def enum_column(enum_cls: type[StrEnum]) -> SAEnum:
    """Build a portable, value-storing Enum column type.

    ``native_enum=False`` renders as ``VARCHAR`` + ``CHECK`` constraint, which
    keeps SQLite and PostgreSQL behaviour identical and avoids PostgreSQL native
    enum types that complicate migrations. We store the enum *value* (the
    lowercase string), not the member name.
    """
    return SAEnum(
        enum_cls,
        native_enum=False,
        length=64,
        validate_strings=True,
        values_callable=lambda e: [member.value for member in e],
    )


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""


class UUIDMixin:
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=new_uuid, index=True
    )


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )
