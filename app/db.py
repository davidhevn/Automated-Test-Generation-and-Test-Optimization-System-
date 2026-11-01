"""Database engine / session helpers (SQLAlchemy 2.0, SQLite with WAL for file databases)."""

from __future__ import annotations

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    """Declarative base class of all ORM models."""


def create_db_engine(url: str) -> Engine:
    """Create an engine; file-based SQLite databases get Write-Ahead Logging enabled."""
    is_sqlite = url.startswith("sqlite")
    kwargs = {"connect_args": {"check_same_thread": False}} if is_sqlite else {}
    engine = create_engine(url, **kwargs)
    if is_sqlite:

        @event.listens_for(engine, "connect")
        def _set_sqlite_pragmas(dbapi_connection, _record):  # pragma: no cover - trivial
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


@lru_cache
def get_engine() -> Engine:
    """Return the process-wide engine built from ``DATABASE_URL``."""
    return create_db_engine(get_settings().database_url)


def reset_engine() -> None:
    """Dispose and forget the cached engine (used by tests)."""
    if get_engine.cache_info().currsize:
        get_engine().dispose()
    get_engine.cache_clear()


def init_db(engine: Engine | None = None) -> None:
    """Create all tables (idempotent)."""
    from app.models import entities  # noqa: F401  (register models on Base.metadata)

    Base.metadata.create_all(engine or get_engine())


def get_session() -> Iterator[Session]:
    """FastAPI dependency yielding a session that is always closed."""
    session = sessionmaker(bind=get_engine(), expire_on_commit=False)()
    try:
        yield session
    finally:
        session.close()
