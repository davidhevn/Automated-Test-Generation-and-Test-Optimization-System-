from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import create_app

# (method, path, phase that implements it) — docs/CONTRACTS.md section 4.7
CONTRACT_ENDPOINTS = [
    ("POST", "/api/specs", 3),
    ("POST", "/api/generate/combinatorial", 3),
    ("POST", "/api/generate/ai", 4),
    ("GET", "/api/review/queue", 4),
    ("POST", "/api/review/1/approve", 4),
    ("POST", "/api/review/1/reject", 4),
    ("POST", "/api/review/1/edit", 4),
    ("POST", "/api/execute", 6),
    ("GET", "/api/coverage/1", 6),
    ("GET", "/api/report/1.html", 6),
    ("GET", "/api/report/1.md", 6),
]


@pytest.fixture
def client():
    with TestClient(create_app()) as c:
        yield c


@pytest.mark.parametrize(("method", "path", "phase"), CONTRACT_ENDPOINTS)
def test_contract_endpoint_is_stubbed_with_501(client, method, path, phase):
    resp = client.request(method, path)
    assert resp.status_code == 501
    assert f"Phase {phase}" in resp.json()["detail"] or "7A" in resp.json()["detail"]


def test_all_contract_endpoints_are_in_openapi(client):
    schema = client.get("/openapi.json").json()["paths"]
    expected = {
        ("POST", "/api/specs"),
        ("POST", "/api/generate/combinatorial"),
        ("POST", "/api/generate/ai"),
        ("GET", "/api/review/queue"),
        ("POST", "/api/review/{item_id}/approve"),
        ("POST", "/api/review/{item_id}/reject"),
        ("POST", "/api/review/{item_id}/edit"),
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
