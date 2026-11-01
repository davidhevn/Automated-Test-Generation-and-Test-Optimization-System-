"""Fixtures for platform tests: isolated settings / database per test."""

from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app import config, db


@pytest.fixture(autouse=True)
def _isolated_settings(monkeypatch: pytest.MonkeyPatch, tmp_path):
    """Every test gets a fresh Settings cache and its own SQLite file; no .env leakage."""
    for var in ("LLM_PROVIDER", "GEMINI_API_KEY", "GEMINI_MODEL", "FAULTS"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'test.db'}")
    config.get_settings.cache_clear()
    db.reset_engine()
    yield
    config.get_settings.cache_clear()
    db.reset_engine()


@pytest.fixture
def session() -> Session:
    """In-memory SQLite session with all tables created."""
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    db.init_db(engine)
    with sessionmaker(bind=engine, expire_on_commit=False)() as s:
        yield s
    engine.dispose()
