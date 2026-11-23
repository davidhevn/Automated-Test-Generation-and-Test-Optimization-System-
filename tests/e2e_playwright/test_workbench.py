"""Phase 7B - Playwright test of the AutoTestOpt Web Workbench itself (app/web/).

Starts ``app.main:app`` on a free port with a throw-away SQLite file. Until Phase 7A implements
the API, the Workbench runs on its demo data; these tests then check the demo banner too.
Fixtures are prefixed ``wb_`` so they never clash with the storefront fixtures in conftest.py.
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import pytest
from playwright.sync_api import Browser, Page, expect

ROOT = Path(__file__).resolve().parents[2]


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def wb_url(tmp_path_factory) -> Iterator[str]:
    port = _free_port()
    db = tmp_path_factory.mktemp("wb") / "workbench.db"
    env = os.environ | {"DATABASE_URL": f"sqlite:///{db}", "LLM_PROVIDER": "mock"}
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--port",
            str(port),
            "--log-level",
            "warning",
        ],
        cwd=ROOT,
        env=env,
    )
    url = f"http://127.0.0.1:{port}"
    try:
        deadline = time.monotonic() + 20
        while True:
            try:
                with urllib.request.urlopen(f"{url}/api/health", timeout=1):
                    break
            except OSError:
                if time.monotonic() > deadline or proc.poll() is not None:
                    raise RuntimeError("workbench did not start") from None
                time.sleep(0.1)
        yield url
    finally:
        proc.terminate()
        proc.wait(timeout=10)


@pytest.fixture
def wb(browser: Browser, wb_url: str) -> Iterator[Page]:
    context = browser.new_context()
    page = context.new_page()
    page.set_default_timeout(10_000)
    errors: list[str] = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto(wb_url, timeout=15_000)
    expect(page.locator("body[data-ready=true]")).to_have_count(1, timeout=10_000)
    yield page
    context.close()
    assert errors == [], f"JavaScript errors: {errors}"


def test_workbench_dashboard_shows_kpis_and_tables(wb):
    expect(wb.get_by_test_id("view-dashboard")).to_be_visible()
    expect(wb.get_by_test_id("kpi-line")).to_contain_text("%")
    expect(wb.get_by_test_id("kpi-apfd")).to_contain_text("0.")
    expect(wb.get_by_test_id("coverage-table").locator("tbody tr")).to_have_count(6)
    expect(wb.get_by_test_id("apfd-table").locator("tbody tr").first).to_contain_text("risk")


def test_workbench_generates_ep_bva_dt_tests(wb):
    wb.get_by_test_id("tab-generate").click()
    expect(wb.get_by_test_id("spec-text")).to_have_value(
        __import__("re").compile("validate_quantity")
    )
    wb.get_by_test_id("btn-generate-combinatorial").click()
    expect(wb.get_by_test_id("generated-row-TC-BVA-PRI-001")).to_contain_text(
        "InvalidQuantityError"
    )
    expect(wb.get_by_test_id("technique-chips")).to_contain_text("BVA: 6")
    expect(wb.get_by_test_id("toast")).to_contain_text("Generated")


def test_workbench_hitl_edit_then_approve(wb):
    wb.get_by_test_id("tab-review").click()
    expect(wb.get_by_test_id("review-count")).to_have_text("3")
    expect(wb.get_by_test_id("btn-approve")).to_be_disabled()
    wb.get_by_test_id("queue-item-TC-AI-001").click()
    expect(wb.get_by_test_id("review-status")).to_have_text("PENDING_REVIEW")
    code = wb.get_by_test_id("review-code")
    code.fill(code.input_value() + "    assert True  # reviewer note\n")
    wb.get_by_test_id("review-diff-wrap").locator("summary").click()
    expect(wb.get_by_test_id("review-diff")).to_contain_text("+     assert True  # reviewer note")
    wb.get_by_test_id("btn-save-approve").click()
    expect(wb.get_by_test_id("review-status")).to_have_text("APPROVED")
    expect(wb.get_by_test_id("btn-approve")).to_be_disabled()
    expect(wb.get_by_test_id("review-code")).to_be_disabled()
    expect(wb.get_by_test_id("review-count")).to_have_text("2")


def test_workbench_reject_requires_a_reason(wb):
    wb.get_by_test_id("tab-review").click()
    wb.get_by_test_id("queue-item-TC-AI-002").click()
    wb.get_by_test_id("btn-reject").click()
    expect(wb.get_by_test_id("toast")).to_contain_text("reason")
    expect(wb.get_by_test_id("review-status")).to_have_text("PENDING_REVIEW")
    wb.get_by_test_id("reject-reason").fill("Assertion does not check the rollback")
    wb.get_by_test_id("btn-reject").click()
    expect(wb.get_by_test_id("review-status")).to_have_text("REJECTED")


def test_workbench_risk_run_is_sorted_by_score(wb):
    wb.get_by_test_id("tab-execute").click()
    wb.get_by_test_id("strategy-select").select_option("risk")
    wb.get_by_test_id("btn-execute").click()
    expect(wb.get_by_test_id("run-summary")).to_contain_text("risk")
    scores = [
        float(wb.get_by_test_id(f"run-row-{i}").locator("td").nth(2).inner_text())
        for i in range(1, 6)
    ]
    assert scores == sorted(scores, reverse=True)
    wb.get_by_test_id("tab-reports").click()
    expect(wb.get_by_test_id("report-run")).to_contain_text("Latest run: #1 (risk)")


def test_workbench_tab_is_restored_from_url_hash(wb, wb_url):
    wb.goto(f"{wb_url}/#review")
    expect(wb.get_by_test_id("view-review")).to_be_visible()
    expect(wb.get_by_test_id("view-dashboard")).to_be_hidden()


def test_workbench_mobile_viewport_responsiveness(wb):
    """Verify workbench renders and operates cleanly on mobile screen (375x667 iPhone SE)."""
    wb.set_viewport_size({"width": 375, "height": 667})
    expect(wb.get_by_test_id("view-dashboard")).to_be_visible()
    expect(wb.get_by_test_id("kpi-line")).to_contain_text("%")

    # Navigate across tabs on mobile viewport
    wb.get_by_test_id("tab-generate").click()
    expect(wb.get_by_test_id("view-generate")).to_be_visible()
    wb.get_by_test_id("btn-generate-combinatorial").click()
    expect(wb.get_by_test_id("toast")).to_contain_text("Generated")

    wb.get_by_test_id("tab-execute").click()
    expect(wb.get_by_test_id("view-execute")).to_be_visible()
    wb.get_by_test_id("btn-execute").click()
    expect(wb.get_by_test_id("run-summary")).to_contain_text("risk")


def test_workbench_brand_identity_and_assets(wb, wb_url):
    """Verify brand identity logo, favicon, metadata, and SVG sprite assets load correctly."""
    assert "AutoTestOpt | Software Testing Workbench" in wb.title()
    desc = wb.locator('meta[name="description"]').get_attribute("content")
    assert "Generate, review, prioritize and measure software test suites." in (desc or "")

    logo = wb.locator(".ato-brand-logo")
    expect(logo).to_be_visible()
    expect(logo).to_have_attribute("alt", "AutoTestOpt")

    sprite_res = wb.request.get(f"{wb_url}/brand/icons/sprite.svg")
    assert sprite_res.status == 200

    fav_res = wb.request.get(f"{wb_url}/brand/favicon/favicon.svg")
    assert fav_res.status == 200

    icons = wb.locator("svg.ato-icon")
    assert icons.count() >= 10
    expect(icons.first).to_have_attribute("aria-hidden", "true")


def test_workbench_approved_test_syncs_to_prioritized_run(wb):
    """Verify state sync: approving test updates review badge and passes it to prioritized run."""
    wb.get_by_test_id("tab-review").click()
    wb.get_by_test_id("queue-item-TC-AI-003").click()
    expect(wb.get_by_test_id("review-status")).to_have_text("PENDING_REVIEW")

    # Approve TC-AI-003
    wb.get_by_test_id("btn-approve").click()
    expect(wb.get_by_test_id("review-status")).to_have_text("APPROVED")

    # Switch to Prioritized Run and execute
    wb.get_by_test_id("tab-execute").click()
    wb.get_by_test_id("btn-execute").click()
    expect(wb.get_by_test_id("run-summary")).to_contain_text("passed")

    # Verify TC-AI-003 is present in the executed suite table
    table_text = wb.get_by_test_id("run-table").inner_text()
    assert "TC-AI-003" in table_text


def test_workbench_prioritized_run_tooltips(wb):
    """Verify tooltips appear when hovering over prioritized run table headers and metrics."""
    wb.get_by_test_id("tab-execute").click()
    expect(wb.get_by_test_id("view-execute")).to_be_visible()

    # Hover over R(t) header
    rt_header = wb.locator("th[data-tooltip-title*='R(t)']")
    rt_header.hover()
    tooltip = wb.locator("#ato-tooltip")
    expect(tooltip).to_be_visible()
    expect(tooltip).to_contain_text("R(t) = α·D + β·C + γ·F + δ·U")
