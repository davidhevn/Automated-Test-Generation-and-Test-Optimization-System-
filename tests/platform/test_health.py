from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client():
    with TestClient(create_app()) as c:
        yield c


def test_health_ok(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "version": "0.1.0"}


def test_health_head_supported(client):
    resp = client.head("/api/health")
    assert resp.status_code == 200


def test_docs_available(client):
    assert client.get("/docs").status_code == 200


def test_root_serves_workbench_placeholder(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "AutoTestOpt" in resp.text


def test_lifespan_creates_database_tables(client):
    from sqlalchemy import inspect

    from app import db

    assert "test_cases" in inspect(db.get_engine()).get_table_names()
