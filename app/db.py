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
    """Create all tables (idempotent) and seed initial demo queue items if empty."""
    from app.engine.interfaces import ReviewStatus, Technique
    from app.models import entities  # noqa: F401  (register models on Base.metadata)
    from app.models.entities import RequirementSpec, TestCase

    eng = engine or get_engine()
    Base.metadata.create_all(eng)

    with Session(eng) as session:
        if session.query(TestCase).count() == 0:
            spec = RequirementSpec(
                name="pricing.spec.yaml",
                format="yaml",
                content="module: pricing_engine\nfunctions:\n  - name: validate_quantity\n",
            )
            session.add(spec)
            session.flush()

            demo_queue = [
                (
                    "TC-AI-001",
                    "inventory_service",
                    "reserve",
                    (
                        "from sut_orderbooker import inventory_service\n\n\n"
                        "def test_reserve_rolls_back_on_failure():\n"
                        "    inv = inventory_service.InventoryService()\n"
                        '    inv.restock("SKU-1", 5)\n'
                        "    try:\n"
                        '        inv.reserve("SKU-1", 6)\n'
                        "    except inventory_service.OutOfStockError:\n"
                        "        pass\n"
                        '    assert inv.stock_of("SKU-1") == 5\n'
                    ),
                ),
                (
                    "TC-AI-002",
                    "inventory_service",
                    "release",
                    (
                        "from sut_orderbooker import inventory_service\n\n\n"
                        "def test_release_returns_units():\n"
                        "    inv = inventory_service.InventoryService()\n"
                        '    inv.restock("SKU-2", 3)\n'
                        '    inv.reserve("SKU-2", 2)\n'
                        '    inv.release("SKU-2", 2)\n'
                        '    assert inv.stock_of("SKU-2") == 3\n'
                    ),
                ),
                (
                    "TC-AI-003",
                    "inventory_service",
                    "stock_of",
                    (
                        "from sut_orderbooker import inventory_service\n\n\n"
                        "def test_unknown_sku_has_zero_stock():\n"
                        "    assert inventory_service.InventoryService().stock_of("
                        '"NOPE") == 0\n'
                    ),
                ),
            ]
            for test_id, mod, fn, code in demo_queue:
                session.add(
                    TestCase(
                        spec_id=spec.id,
                        test_id=test_id,
                        technique=Technique.AI.value,
                        target_module=mod,
                        target_function=fn,
                        code=code,
                        review_status=ReviewStatus.PENDING_REVIEW.value,
                    )
                )
            session.commit()


def get_session() -> Iterator[Session]:
    """FastAPI dependency yielding a session that is always closed."""
    session = sessionmaker(bind=get_engine(), expire_on_commit=False)()
    try:
        yield session
    finally:
        session.close()
