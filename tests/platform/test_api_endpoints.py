"""Phase 7A - End-to-end integration tests for REST API endpoints and WebSocket.

Tests the full lifecycles:
1. Specification upload, listing, retrieval and validation errors.
2. Combinatorial test generation (EP, BVA, Decision Table) from stored spec.
3. AI test generation with mock provider, queueing in PENDING_REVIEW.
4. HITL review workflows: approve, reject (with reason check), edit and AST security check.
5. Prioritized test execution (risk, greedy, random, original) and DB roundtrip.
6. Coverage querying and report generation (HTML/Markdown).
7. Dashboard KPI aggregation.
8. WebSocket live execution stream.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.db import init_db
from app.main import create_app

SAMPLE_SPEC = """module: pricing_engine
functions:
  - name: validate_quantity
    params:
      - {name: qty, type: int, min: 1, max: 100, step: 1}
    raises: {exception: InvalidQuantityError, when: out_of_range}
    returns: {echo: qty}
  - name: calculate_discount
    params:
      - {name: tier, type: enum, values: [STANDARD, SILVER, GOLD]}
      - {name: coupon, type: enum, values: [NONE, WELCOME10, VIP20]}
      - {name: is_flash_sale, type: bool}
    decision_table:
      conditions: [tier, coupon, is_flash_sale]
      rules:
        - {when: {tier: GOLD, coupon: VIP20, is_flash_sale: false}, expect: 0.20}
        - {when: {tier: GOLD, coupon: VIP20, is_flash_sale: true}, expect: 0.30}
"""


@pytest.fixture
def client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_api.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    init_db()
    with TestClient(create_app()) as c:
        yield c


def test_api_health_liveness(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_api_spec_lifecycle(client):
    # 1. Upload valid spec
    payload = {
        "name": "pricing.spec.yaml",
        "format": "yaml",
        "content": SAMPLE_SPEC,
    }
    resp = client.post("/api/specs", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    spec_id = data["id"]
    assert data["name"] == "pricing.spec.yaml"
    assert data["format"] == "yaml"

    # 2. Get spec by ID
    get_resp = client.get(f"/api/specs/{spec_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == spec_id

    # 3. List specs
    list_resp = client.get("/api/specs")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) >= 1

    # 4. Upload invalid spec -> 422
    invalid_resp = client.post(
        "/api/specs",
        json={"name": "bad.yaml", "format": "yaml", "content": "not: [a: valid: spec"},
    )
    assert invalid_resp.status_code in (400, 422)


def test_api_generate_combinatorial(client):
    # Upload spec
    spec_resp = client.post(
        "/api/specs",
        json={"name": "pricing.spec.yaml", "format": "yaml", "content": SAMPLE_SPEC},
    )
    spec_id = spec_resp.json()["id"]

    # Generate combinatorial
    gen_resp = client.post("/api/generate/combinatorial", json={"spec_id": spec_id})
    assert gen_resp.status_code == 200
    tests = gen_resp.json()["tests"]
    assert len(tests) > 0
    techs = {t["technique"] for t in tests}
    assert "EP" in techs or "BVA" in techs or "DT" in techs


def test_api_generate_ai_and_hitl_workflow(client):
    # Upload spec
    spec_resp = client.post(
        "/api/specs",
        json={"name": "pricing.spec.yaml", "format": "yaml", "content": SAMPLE_SPEC},
    )
    spec_id = spec_resp.json()["id"]

    # Generate AI tests
    ai_resp = client.post("/api/generate/ai", json={"spec_id": spec_id})
    assert ai_resp.status_code == 200
    queued = ai_resp.json()["queued"]
    assert queued > 0

    # Check queue
    queue_resp = client.get("/api/review/queue")
    assert queue_resp.status_code == 200
    items = queue_resp.json()
    assert len(items) >= queued
    first_item = items[0]
    assert first_item["review_status"] == "PENDING_REVIEW"

    # Reject without reason -> 422
    bad_reject = client.post(
        f"/api/review/{first_item['id']}/reject",
        json={"reviewer": "reviewer1", "reason": "   "},
    )
    assert bad_reject.status_code == 422

    # Edit with invalid/unsafe code -> 422
    bad_edit = client.post(
        f"/api/review/{first_item['id']}/edit",
        json={"reviewer": "reviewer1", "code": "import os\nos.system('calc')"},
    )
    assert bad_edit.status_code == 422

    # Valid edit and approve
    valid_code = "def test_edited_custom():\n    assert 1 + 1 == 2\n"
    edit_resp = client.post(
        f"/api/review/{first_item['id']}/edit",
        json={"reviewer": "reviewer1", "code": valid_code},
    )
    assert edit_resp.status_code == 200
    assert edit_resp.json()["review_status"] == "APPROVED"

    # Approve second item
    if len(items) > 1:
        second_item = items[1]
        app_resp = client.post(
            f"/api/review/{second_item['id']}/approve",
            json={"reviewer": "reviewer2"},
        )
        assert app_resp.status_code == 200
        assert app_resp.json()["review_status"] == "APPROVED"


def test_api_execute_and_prioritization(client):
    for strategy in ("risk", "greedy", "random", "original"):
        resp = client.post("/api/execute", json={"strategy": strategy})
        assert resp.status_code == 200
        data = resp.json()
        assert data["strategy"] == strategy
        assert data["total"] > 0
        assert len(data["order"]) == data["total"]
        if strategy == "risk":
            risks = [row["risk"] for row in data["order"]]
            assert risks == sorted(risks, reverse=True)


def test_api_coverage_and_reports(client):
    # Execute a run to have a run_id
    run_resp = client.post("/api/execute", json={"strategy": "risk"})
    run_id = run_resp.json()["run_id"]

    # Coverage
    cov_resp = client.get(f"/api/coverage/{run_id}")
    assert cov_resp.status_code == 200
    assert "before" in cov_resp.json()
    assert "after" in cov_resp.json()

    # Report HTML
    html_resp = client.get(f"/api/report/{run_id}.html")
    assert html_resp.status_code == 200
    assert "text/html" in html_resp.headers["content-type"]
    assert "<!doctype html>" in html_resp.text.lower()

    # Report Markdown
    md_resp = client.get(f"/api/report/{run_id}.md")
    assert md_resp.status_code == 200
    assert "text/markdown" in md_resp.headers["content-type"]
    assert "# AutoTestOpt" in md_resp.text


def test_api_dashboard(client):
    resp = client.get("/api/dashboard")
    assert resp.status_code == 200
    data = resp.json()
    assert "kpis" in data
    assert "coverage" in data
    assert "prioritization" in data
    assert data["kpis"]["faults_total"] == 20


def test_websocket_execution_stream(client):
    with client.websocket_connect("/api/ws/execution/1") as ws:
        msg1 = ws.receive_json()
        assert msg1["event"] == "run_started"

        # Receive streamed test events
        events = []
        for _ in range(5):
            ev = ws.receive_json()
            assert ev["event"] == "test_completed"
            events.append(ev)
        assert len(events) == 5

        msg_end = ws.receive_json()
        assert msg_end["event"] == "run_finished"

        ws.send_text("ping")
        resp = ws.receive_text()
        assert resp == "pong"


def test_api_execute_captures_real_failure_when_test_edited_to_fail(client):
    # Upload spec
    spec_resp = client.post(
        "/api/specs",
        json={"name": "test_failure.yaml", "format": "yaml", "content": SAMPLE_SPEC},
    )
    spec_id = spec_resp.json()["id"]

    # Generate AI test
    ai_resp = client.post("/api/generate/ai", json={"spec_id": spec_id})
    assert ai_resp.status_code == 200

    # Get queue
    queue_resp = client.get("/api/review/queue")
    items = queue_resp.json()
    assert len(items) > 0
    target_item = items[0]

    # Deliberately inject a failing assertion
    failing_code = (
        "from sut_orderbooker import pricing_engine\n\n"
        "def test_intentional_failure():\n"
        "    assert pricing_engine.validate_quantity(50) == 999\n"
    )
    edit_resp = client.post(
        f"/api/review/{target_item['id']}/edit",
        json={"reviewer": "davidhe", "code": failing_code},
    )
    assert edit_resp.status_code == 200
    assert edit_resp.json()["review_status"] == "APPROVED"

    # Execute prioritized suite
    exec_resp = client.post("/api/execute", json={"strategy": "risk"})
    assert exec_resp.status_code == 200
    exec_data = exec_resp.json()

    # Verify that real execution marked the edited test as failed
    assert exec_data["failed"] >= 1
    failed_rows = [r for r in exec_data["order"] if r["test_id"] == target_item["test_id"]]
    assert len(failed_rows) == 1
    failed_row = failed_rows[0]
    assert failed_row["status"] == "failed"
    assert "AssertionError" in (failed_row["error"] or "")


def test_ai_generation_respects_yaml_spec_and_functions(client):
    custom_spec = """module: pricing_engine
functions:
  - name: validate_quantity
    params:
      - {name: qty, type: int, min: 1, max: 500, step: 1}
    raises: {exception: InvalidQuantityError, when: out_of_range}
    returns: {echo: qty}
  - name: calculate_discount
    params:
      - {name: tier, type: enum, values: [STANDARD, SILVER, GOLD]}
      - {name: coupon, type: enum, values: [NONE, WELCOME10, VIP20]}
      - {name: is_flash_sale, type: bool}
    decision_table:
      conditions: [tier, coupon, is_flash_sale]
      rules:
        - {when: {tier: GOLD, coupon: VIP20, is_flash_sale: false}, expect: 0.20}
        - {when: {tier: GOLD, coupon: VIP20, is_flash_sale: true}, expect: 0.30}
"""
    spec_resp = client.post(
        "/api/specs",
        json={"name": "custom_500.yaml", "format": "yaml", "content": custom_spec},
    )
    assert spec_resp.status_code in (200, 201)
    spec_id = spec_resp.json()["id"]

    ai_resp = client.post("/api/generate/ai", json={"spec_id": spec_id})
    assert ai_resp.status_code == 200
    assert ai_resp.json()["queued"] == 2

    queue_resp = client.get("/api/review/queue")
    assert queue_resp.status_code == 200
    items = queue_resp.json()

    # Find the newly generated tests
    qty_tests = [i for i in items if i["target_function"] == "validate_quantity"]
    discount_tests = [i for i in items if i["target_function"] == "calculate_discount"]

    assert len(qty_tests) >= 1
    assert len(discount_tests) >= 1

    latest_qty = qty_tests[0]
    assert "500" in latest_qty["code"]
    assert "calculate_discount" not in latest_qty["code"]

    latest_discount = discount_tests[0]
    assert "calculate_discount" in latest_discount["code"]
    assert "validate_quantity" not in latest_discount["code"]

