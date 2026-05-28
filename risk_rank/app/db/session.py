"""Engine, session factory, and the FastAPI DB dependency."""

from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

# SQLite needs ``check_same_thread=False`` to be used across FastAPI's threadpool.
_connect_args: dict[str, object] = (
    {"check_same_thread": False} if settings.is_sqlite else {}
)

engine = create_engine(
    settings.database_url,
    echo=settings.db_echo,
    future=True,
    pool_pre_ping=not settings.is_sqlite,
    connect_args=_connect_args,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """FastAPI dependency yielding a session and guaranteeing cleanup."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_all() -> None:
    """Create tables from model metadata (dev/test convenience)."""
    # Import models for their side effect of registering with ``Base.metadata``.
    from app import models  # noqa: F401

    from app.db.base import Base

    Base.metadata.create_all(bind=engine)
