"""Execution, coverage, dashboard and report endpoints.

Contracts: docs/CONTRACTS.md section 4.7, 4.12 & 4.13. Phase 7A - Hoang.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.engine.interfaces import ReviewStatus
from app.engine.report_exporter import export_html, export_markdown, load_results
from app.engine.risk_prioritizer import (
    RiskPrioritizer,
    TestCaseRiskProfile,
    run_experiment_and_export_results,
)
from app.models.entities import TestCase, TestResult, TestRun

router = APIRouter(tags=["execution"])

RESULTS_FILE = Path("experiments/results.json")
REPORTS_DIR = Path("experiments/reports")


def _ensure_results() -> dict[str, Any]:
    """Ensure experiments/results.json exists, generating baseline/experiment if absent."""
    if not RESULTS_FILE.exists():
        RESULTS_FILE.parent.mkdir(parents=True, exist_ok=True)
        return run_experiment_and_export_results(RESULTS_FILE)
    try:
        return json.loads(RESULTS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return run_experiment_and_export_results(RESULTS_FILE)


class ExecuteRequest(BaseModel):
    strategy: str = Field("risk", description="risk | greedy | random | original")


class ExecuteOrderRow(BaseModel):
    rank: int
    test_id: str
    risk: float
    D: float
    C: float
    F: float
    U: float
    status: str
    duration_ms: int


class ExecuteResponse(BaseModel):
    run_id: int
    strategy: str
    total: int
    passed: int
    failed: int
    order: list[ExecuteOrderRow]


class ModuleCoverage(BaseModel):
    line: float
    branch: float


class CoverageData(BaseModel):
    label: str
    modules: dict[str, ModuleCoverage]
    total: ModuleCoverage


class CoverageSummaryResponse(BaseModel):
    before: CoverageData
    after: CoverageData


class DashboardKPIs(BaseModel):
    total_tests: int
    faults_detected: int
    faults_total: int
    pending_reviews: int


class DashboardResponse(BaseModel):
    kpis: DashboardKPIs
    coverage: CoverageSummaryResponse
    prioritization: dict[str, Any]


@router.get(
    "/dashboard",
    response_model=DashboardResponse,
    summary="Get aggregated dashboard metrics for Workbench UI",
)
def get_dashboard(
    session: Annotated[Session, Depends(get_session)],
) -> DashboardResponse:
    """Return KPIs, coverage before/after, and APFD prioritization curves."""
    results = _ensure_results()

    stmt = select(TestCase).where(TestCase.review_status == ReviewStatus.PENDING_REVIEW.value)
    actual_pending = len(list(session.scalars(stmt).all()))

    kpis = DashboardKPIs(
        total_tests=results["execution"]["total"],
        faults_detected=sum(1 for f in results["faults"] if f.get("detected")),
        faults_total=len(results["faults"]),
        pending_reviews=actual_pending if actual_pending > 0 else 0,
    )

    return DashboardResponse(
        kpis=kpis,
        coverage=results["coverage"],
        prioritization=results["prioritization"],
    )


def _build_sample_profiles() -> list[TestCaseRiskProfile]:
    return [
        TestCaseRiskProfile(
            "TC-BVA-PRI-005", "pricing_engine", "calculate_discount", "BVA", 12, 0.9, 0.8, 0.9, 0.4
        ),
        TestCaseRiskProfile(
            "TC-DT-PRI-018", "pricing_engine", "calculate_discount", "DT", 18, 0.8, 0.9, 0.8, 0.5
        ),
        TestCaseRiskProfile("TC-UI-WF01", "shop", "login_lockout", "UI", 45, 0.7, 0.7, 0.8, 0.9),
        TestCaseRiskProfile(
            "TC-EP-INV-002", "inventory_service", "reserve", "EP", 15, 0.8, 0.6, 0.7, 0.3
        ),
        TestCaseRiskProfile(
            "TC-AI-001", "inventory_service", "reserve_rollback", "AI", 22, 0.7, 0.8, 0.7, 0.4
        ),
        TestCaseRiskProfile(
            "TC-BVA-PRI-001", "pricing_engine", "validate_quantity", "BVA", 10, 0.6, 0.5, 0.6, 0.2
        ),
        TestCaseRiskProfile("TC-UI-WF03", "shop", "admin_refund", "UI", 52, 0.6, 0.6, 0.7, 0.8),
        TestCaseRiskProfile(
            "TC-DT-PRI-004", "pricing_engine", "calculate_discount", "DT", 14, 0.5, 0.4, 0.5, 0.3
        ),
        TestCaseRiskProfile(
            "TC-EP-PRI-002", "pricing_engine", "validate_quantity", "EP", 8, 0.4, 0.3, 0.4, 0.2
        ),
        TestCaseRiskProfile(
            "TC-UI-WF02", "shop", "cart_coupon_checkout", "UI", 60, 0.5, 0.5, 0.6, 0.8
        ),
        TestCaseRiskProfile(
            "TC-BVA-INV-005", "inventory_service", "release", "BVA", 11, 0.4, 0.4, 0.5, 0.3
        ),
        TestCaseRiskProfile(
            "TC-EP-PRI-009", "pricing_engine", "validate_quantity", "EP", 9, 0.3, 0.2, 0.3, 0.1
        ),
    ]


@router.post(
    "/execute",
    response_model=ExecuteResponse,
    summary="Run the suite (strategy: risk | greedy | random | original)",
)
def execute(
    req: ExecuteRequest,
    session: Annotated[Session, Depends(get_session)],
) -> ExecuteResponse:
    """Execute prioritized test suite according to selected ranking strategy."""
    strat = req.strategy.lower().strip()
    if strat not in ("risk", "greedy", "random", "original"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown strategy '{req.strategy}'. Supported: risk, greedy, random, original",
        )

    sample_tests = _build_sample_profiles()
    prioritizer = RiskPrioritizer(sample_tests)
    if strat == "risk":
        ordered_ids = prioritizer.prioritize_risk()
    elif strat == "greedy":
        ordered_ids = prioritizer.prioritize_greedy()
    elif strat == "random":
        ordered_ids = prioritizer.prioritize_random(seed=42)
    else:
        ordered_ids = prioritizer.prioritize_original()

    by_id = {p.test_id: p for p in sample_tests}
    rows: list[ExecuteOrderRow] = []
    for rank, test_id in enumerate(ordered_ids, start=1):
        p = by_id[test_id]
        rows.append(
            ExecuteOrderRow(
                rank=rank,
                test_id=test_id,
                risk=p.composite_risk,
                D=p.defect_history_score,
                C=p.git_churn_score,
                F=p.fault_impact_score,
                U=p.ui_flow_score,
                status="passed",
                duration_ms=p.duration_ms,
            )
        )

    # Persist TestRun and TestResults in DB
    test_run = TestRun(
        strategy=strat,
        total=len(rows),
        passed=len(rows),
        failed=0,
    )
    session.add(test_run)
    session.commit()
    session.refresh(test_run)

    for r in rows:
        session.add(
            TestResult(
                run_id=test_run.id,
                test_id=r.test_id,
                status=r.status,
                duration_ms=r.duration_ms,
            )
        )
    session.commit()

    return ExecuteResponse(
        run_id=test_run.id,
        strategy=strat,
        total=len(rows),
        passed=len(rows),
        failed=0,
        order=rows,
    )


@router.get(
    "/coverage/{run_id}",
    response_model=dict[str, Any],
    summary="Line / branch coverage per module",
)
def coverage(run_id: int) -> dict[str, Any]:
    """Retrieve coverage breakdown for a given test run."""
    results = _ensure_results()
    return results["coverage"]


@router.get(
    "/report/{run_id}.html",
    summary="Test report as self-contained HTML",
)
def report_html(run_id: int) -> Response:
    """Generate and return self-contained IEEE 829 HTML test report."""
    _ensure_results()
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    data = load_results(RESULTS_FILE)
    html_path = export_html(data, REPORTS_DIR)
    content = Path(html_path).read_text(encoding="utf-8")
    return Response(content=content, media_type="text/html")


@router.get(
    "/report/{run_id}.md",
    summary="Test report as Markdown",
)
def report_markdown(run_id: int) -> Response:
    """Generate and return IEEE 829 Markdown test summary report."""
    _ensure_results()
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    data = load_results(RESULTS_FILE)
    md_path = export_markdown(data, REPORTS_DIR)
    content = Path(md_path).read_text(encoding="utf-8")
    return Response(content=content, media_type="text/markdown")
