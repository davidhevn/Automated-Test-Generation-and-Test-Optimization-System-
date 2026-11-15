"""Phase 6B - Test Summary Report exporter (Markdown / HTML) and Matplotlib charts."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from app.engine.report_exporter import (
    ReportDataError,
    apfd_curve,
    evaluate_exit_criteria,
    export_html,
    export_markdown,
    load_results,
    main,
    parse_results,
    render_charts,
)

SAMPLE: dict = {
    "meta": {
        "title": "AutoTestOpt Test Summary Report",
        "sut": "OrderBooker",
        "sut_version": "0.5.0",
        "generated_at": "2026-11-14T10:00:00",
        "commit": "abc1234",
    },
    "coverage": {
        "before": {
            "label": "Baseline manual suite (18 tests)",
            "modules": {
                "pricing_engine": {"line": 55.0, "branch": 40.0},
                "auth_service": {"line": 60.0, "branch": 50.0},
            },
            "total": {"line": 57.5, "branch": 45.0},
        },
        "after": {
            "label": "Optimized suite (EP/BVA/DT + AI + E2E)",
            "modules": {
                "pricing_engine": {"line": 98.0, "branch": 95.0},
                "auth_service": {"line": 92.0, "branch": 88.0},
            },
            "total": {"line": 95.0, "branch": 91.5},
        },
    },
    "execution": {
        "total": 120,
        "passed": 118,
        "failed": 2,
        "skipped": 0,
        "duration_s": 12.4,
        "by_technique": {"EP": 14, "BVA": 17, "DT": 18, "AI": 26, "UI": 13, "MANUAL": 18},
    },
    "prioritization": {
        "n_tests": 10,
        "n_faults": 3,
        "first_fault_positions": {"original": [5, 8, 10], "risk": [1, 2, 4]},
        "apfd": {"original": 0.3, "risk": 0.8},
    },
    "faults": [
        {
            "id": "F01",
            "module": "pricing_engine",
            "description": "Upper quantity bound is 99 instead of 100",
            "severity": "high",
            "detected": True,
            "detected_by": "TC-BVA-PRI-005",
        },
        {
            "id": "F14",
            "module": "auth_service",
            "description": "Lock-out on <script>6th</script> failure",
            "severity": "critical",
            "detected": False,
        },
    ],
}


@pytest.fixture
def data():
    return parse_results(copy.deepcopy(SAMPLE))


# --------------------------------------------------------------------------- loading
def test_load_results_from_file(tmp_path):
    f = tmp_path / "results.json"
    f.write_text(json.dumps(SAMPLE), encoding="utf-8")
    report = load_results(f)
    assert report.meta.sut == "OrderBooker"
    assert report.coverage.after.total.line == 95.0


def test_missing_coverage_section_is_rejected():
    bad = copy.deepcopy(SAMPLE)
    del bad["coverage"]
    with pytest.raises(ReportDataError, match="coverage"):
        parse_results(bad)


def test_percentages_outside_0_100_are_rejected():
    bad = copy.deepcopy(SAMPLE)
    bad["coverage"]["after"]["total"]["line"] = 120
    with pytest.raises(ReportDataError, match="line"):
        parse_results(bad)


def test_fault_positions_must_not_exceed_test_count():
    bad = copy.deepcopy(SAMPLE)
    bad["prioritization"]["first_fault_positions"]["risk"] = [1, 2, 11]
    with pytest.raises(ReportDataError, match="position"):
        parse_results(bad)


def test_missing_file_raises_clear_error(tmp_path):
    with pytest.raises(ReportDataError, match="not found"):
        load_results(tmp_path / "nope.json")


def test_optional_sections_may_be_absent():
    minimal = {"coverage": copy.deepcopy(SAMPLE["coverage"])}
    report = parse_results(minimal)
    assert report.prioritization is None and report.faults == [] and report.execution is None


# --------------------------------------------------------------------------- analysis
def test_coverage_rows_contain_before_after_and_delta(data):
    rows = {r.module: r for r in data.coverage_rows()}
    assert rows["pricing_engine"].line_delta == 43.0
    assert rows["pricing_engine"].branch_delta == 55.0
    assert rows["TOTAL"].line_after == 95.0


def test_apfd_curve_is_a_monotonic_step_function():
    xs, ys = apfd_curve([1, 2, 4], n_tests=10, n_faults=3)
    assert xs[0] == 0.0 and ys[0] == 0.0
    assert xs[-1] == 1.0 and ys[-1] == 1.0
    assert all(b >= a for a, b in zip(ys, ys[1:], strict=False))
    assert (0.1, 1 / 3) in list(zip(xs, ys, strict=True))


def test_exit_criteria_evaluation(data):
    results = {c.name: c for c in evaluate_exit_criteria(data)}
    assert results["Line coverage >= 80%"].met
    assert results["Branch coverage >= 70%"].met
    assert results["APFD(risk) > APFD(original)"].met
    assert not results["All seeded faults detected"].met  # F14 not detected
    assert results["All seeded faults detected"].actual == "1/2"


# --------------------------------------------------------------------------- charts
def test_render_charts_writes_two_pngs(data, tmp_path):
    charts = render_charts(data, tmp_path)
    assert set(charts) == {"coverage", "apfd"}
    for path in charts.values():
        assert Path(path).read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_render_charts_skips_apfd_without_prioritization(tmp_path):
    report = parse_results({"coverage": copy.deepcopy(SAMPLE["coverage"])})
    assert set(render_charts(report, tmp_path)) == {"coverage"}


# --------------------------------------------------------------------------- exports
SECTIONS = [
    "1. Report Identifier",
    "2. Summary",
    "3. Test Items and Environment",
    "4. Test Execution Results",
    "5. Code Coverage (Before vs After Optimization)",
    "6. Test Prioritization (APFD)",
    "7. Defects (Seeded Faults)",
    "8. Exit Criteria Evaluation",
    "9. Conclusion",
    "10. Approvals",
]


def test_markdown_report_has_template_sections_and_numbers(data, tmp_path):
    path = export_markdown(data, tmp_path)
    md = Path(path).read_text(encoding="utf-8")
    for heading in SECTIONS:
        assert heading in md
    assert "| pricing_engine | 55.0 | 98.0 | +43.0 | 40.0 | 95.0 | +55.0 |" in md
    assert "| risk | 0.800 |" in md
    assert "![Coverage before vs after](figures/coverage_before_after.png)" in md
    assert (tmp_path / "figures" / "coverage_before_after.png").is_file()


def test_html_report_is_self_contained_and_escaped(data, tmp_path):
    path = export_html(data, tmp_path)
    html = Path(path).read_text(encoding="utf-8")
    assert html.startswith("<!doctype html>")
    assert 'src="data:image/png;base64,' in html
    assert "<script>6th</script>" not in html
    assert "&lt;script&gt;6th&lt;/script&gt;" in html
    for heading in SECTIONS:
        assert heading in html


def test_reports_say_not_available_for_missing_sections(tmp_path):
    report = parse_results({"coverage": copy.deepcopy(SAMPLE["coverage"])})
    md = Path(export_markdown(report, tmp_path)).read_text(encoding="utf-8")
    assert "Not available in this run." in md


# --------------------------------------------------------------------------- CLI
def test_cli_exports_both_formats(tmp_path, capsys):
    src = tmp_path / "results.json"
    src.write_text(json.dumps(SAMPLE), encoding="utf-8")
    out = tmp_path / "reports"
    assert main([str(src), "--out", str(out)]) == 0
    assert (out / "test_report.md").is_file() and (out / "test_report.html").is_file()
    assert "test_report.html" in capsys.readouterr().out


def test_cli_invalid_input_returns_error_code(tmp_path, capsys):
    src = tmp_path / "results.json"
    src.write_text("{not json", encoding="utf-8")
    assert main([str(src), "--out", str(tmp_path)]) == 2
    assert "error" in capsys.readouterr().err.lower()
