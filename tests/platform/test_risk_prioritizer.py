"""Tests for Phase 6A: Git churn, Coverage analyzer, Risk-based TCP and APFD experiments.

Contracts: docs/CONTRACTS.md sections 4.12 & 4.13. Owner: Phase 6A (Hoang).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.engine.coverage_analyzer import CoverageAnalyzer, CoverageSummary
from app.engine.git_churn import ChurnMetrics, GitChurnAnalyzer
from app.engine.report_exporter import export_html, export_markdown, load_results
from app.engine.risk_prioritizer import (
    RiskPrioritizer,
    TestCaseRiskProfile,
    compute_apfd,
    run_experiment_and_export_results,
)


# --------------------------------------------------------------------------- Git Churn Analyzer
def test_git_churn_returns_metrics_for_modules():
    analyzer = GitChurnAnalyzer()
    metrics = analyzer.get_module_churn()
    assert "pricing_engine" in metrics
    p_churn = metrics["pricing_engine"]
    assert isinstance(p_churn, ChurnMetrics)
    assert p_churn.commits >= 1
    assert p_churn.total_changes >= 0
    assert p_churn.churn_score > 0.0


# --------------------------------------------------------------------------- Coverage Analyzer
def test_coverage_analyzer_parses_json(tmp_path):
    json_content = {
        "totals": {"percent_covered": 92.5, "percent_covered_display": "92.5"},
        "files": {
            "sut_orderbooker/pricing_engine.py": {
                "summary": {"percent_covered": 95.0, "percent_covered_display": "95.0"}
            }
        },
    }
    report_file = tmp_path / "coverage.json"
    report_file.write_text(json.dumps(json_content), encoding="utf-8")

    summary = CoverageAnalyzer.parse_json_report(report_file, label="Run 1")
    assert isinstance(summary, CoverageSummary)
    assert summary.total_line == 92.5
    assert "pricing_engine" in summary.modules
    assert summary.modules["pricing_engine"].line == 95.0


def test_coverage_analyzer_file_not_found():
    with pytest.raises(FileNotFoundError):
        CoverageAnalyzer.parse_json_report("non_existent_file.json")


# --------------------------------------------------------------------------- APFD Metric
def test_compute_apfd_perfect_ordering():
    # If test T1 catches F1 and test T2 catches F2, order [T1, T2] finds them at pos 1, 2
    order = ["T1", "T2"]
    fault_map = {"F1": {"T1"}, "F2": {"T2"}}
    # n=2, m=2, TF1=1, TF2=2. sum=3
    # APFD = 1 - 3/(4) + 1/(4) = 1 - 0.75 + 0.25 = 0.50
    assert compute_apfd(order, fault_map) == 0.50


def test_compute_apfd_earlier_detection_gives_higher_score():
    fault_map = {"F1": {"T_early"}, "F2": {"T_late"}}
    order_good = ["T_early", "T_late", "T_other"]
    order_bad = ["T_other", "T_late", "T_early"]

    apfd_good = compute_apfd(order_good, fault_map)
    apfd_bad = compute_apfd(order_bad, fault_map)
    assert apfd_good > apfd_bad


# ---------------------------------------------------------------------------
# Risk Prioritizer Strategies
# ---------------------------------------------------------------------------
def test_risk_prioritizer_ranks_high_risk_first():
    profiles = [
        TestCaseRiskProfile(
            "T_LOW", "m1", "f1", "EP", defect_history_score=0.1, git_churn_score=0.1
        ),
        TestCaseRiskProfile(
            "T_HIGH", "m2", "f2", "UI", defect_history_score=0.9, git_churn_score=0.9
        ),
    ]
    prioritizer = RiskPrioritizer(profiles)
    risk_order = prioritizer.prioritize_risk()
    assert risk_order == ["T_HIGH", "T_LOW"]


def test_risk_prioritizer_strategies_return_all_tests():
    profiles = [
        TestCaseRiskProfile("T1", "m1", "f1", "EP"),
        TestCaseRiskProfile("T2", "m2", "f2", "BVA"),
        TestCaseRiskProfile("T3", "m3", "f3", "UI"),
    ]
    prioritizer = RiskPrioritizer(profiles)

    for strat_fn in [
        prioritizer.prioritize_risk,
        prioritizer.prioritize_greedy,
        prioritizer.prioritize_random,
        prioritizer.prioritize_original,
    ]:
        res = strat_fn()
        assert set(res) == {"T1", "T2", "T3"}


# ---------------------------------------------------------------------------
# Full Experiment Execution & Report Exporter Integration
# ---------------------------------------------------------------------------
def test_run_experiment_and_export_results_integrates_with_report_exporter(tmp_path):
    results_json = tmp_path / "results.json"
    data = run_experiment_and_export_results(out_path=results_json)

    assert results_json.is_file()
    assert data["meta"]["sut"] == "OrderBooker"
    assert data["prioritization"]["apfd"]["risk"] > data["prioritization"]["apfd"]["random"]
    assert len(data["faults"]) == 20

    # Integration test with Phase 6B report exporter!
    data_loaded = load_results(results_json)
    reports_dir = tmp_path / "reports"

    md_path = export_markdown(data_loaded, reports_dir)
    html_path = export_html(data_loaded, reports_dir)

    assert Path(md_path).is_file()
    assert Path(html_path).is_file()

    md_content = Path(md_path).read_text(encoding="utf-8")
    assert "Test Summary" in md_content
    assert "OrderBooker" in md_content
    assert "APFD" in md_content
