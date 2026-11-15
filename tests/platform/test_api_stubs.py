"""Phase 7A - Verify that all contract endpoints are implemented and documented in OpenAPI."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client():
    with TestClient(create_app()) as c:
        yield c


def test_all_contract_endpoints_are_in_openapi(client):
    schema = client.get("/openapi.json").json()["paths"]
    expected = {
        ("POST", "/api/specs"),
        ("GET", "/api/specs"),
        ("GET", "/api/specs/{spec_id}"),
        ("POST", "/api/generate/combinatorial"),
        ("POST", "/api/generate/ai"),
        ("GET", "/api/review/queue"),
        ("POST", "/api/review/{item_id}/approve"),
        ("POST", "/api/review/{item_id}/reject"),
        ("POST", "/api/review/{item_id}/edit"),
        ("GET", "/api/dashboard"),
        ("POST", "/api/execute"),
        ("GET", "/api/coverage/{run_id}"),
        ("GET", "/api/report/{run_id}.html"),
        ("GET", "/api/report/{run_id}.md"),
        ("GET", "/api/health"),
    }
    documented = {(m.upper(), p) for p, ops in schema.items() for m in ops}
    assert expected <= documented


def test_unknown_route_is_404(client):
    assert client.get("/api/does-not-exist").status_code == 404
