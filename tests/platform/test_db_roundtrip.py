from __future__ import annotations

from datetime import datetime, timedelta

import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError

from app import db
from app.engine.interfaces import ReviewStatus, Technique
from app.models.entities import (
    CoverageReport,
    DefectRecord,
    RequirementSpec,
    RequirementSpecRead,
    TestCase,
    TestCaseRead,
    TestResult,
    TestRun,
)

EXPECTED_TABLES = {
    "requirement_specs",
    "test_cases",
    "test_runs",
    "test_results",
    "defect_records",
    "coverage_reports",
}


def test_init_db_creates_all_tables(session):
    assert set(inspect(session.get_bind()).get_table_names()) == EXPECTED_TABLES


def test_requirement_spec_roundtrip(session):
    spec = RequirementSpec(name="pricing", format="yaml", content="module: pricing_engine")
    session.add(spec)
    session.commit()
    loaded = session.get(RequirementSpec, spec.id)
    assert loaded.name == "pricing"
    assert isinstance(loaded.created_at, datetime)
    assert RequirementSpecRead.model_validate(loaded).format == "yaml"


def test_test_case_defaults_and_schema(session):
    spec = RequirementSpec(name="s", format="json", content="{}")
    session.add(spec)
    session.flush()
    tc = TestCase(
        spec_id=spec.id,
        test_id="TC-AI-001",
        technique=Technique.AI.value,
        target_module="inventory_service",
        target_function="reserve",
        code="def test_x():\n    assert True\n",
        expected_json='{"raises": "OutOfStockError"}',
    )
    session.add(tc)
    session.commit()
    assert tc.review_status == ReviewStatus.NOT_REQUIRED.value
    assert tc.reviewer is None and tc.reviewed_at is None
    read = TestCaseRead.model_validate(tc)
    assert read.technique == "AI" and read.test_id == "TC-AI-001"


def test_test_case_requires_existing_spec(session):
    session.execute(text("PRAGMA foreign_keys=ON"))
    session.add(
        TestCase(spec_id=999, test_id="x", technique="EP", target_module="m", target_function="f")
    )
    with pytest.raises(IntegrityError):
        session.commit()


def test_run_results_and_coverage_roundtrip(session):
    run = TestRun(strategy="risk", total=3, passed=2, failed=1)
    session.add(run)
    session.flush()
    session.add_all(
        [
            TestResult(run_id=run.id, test_id="TC-BVA-001", status="passed", duration_ms=12),
            TestResult(run_id=run.id, test_id="TC-BVA-002", status="failed", duration_ms=7),
            CoverageReport(run_id=run.id, module="pricing_engine", line_pct=91.5, branch_pct=80.0),
            DefectRecord(module="pricing_engine", fault_id="F01", severity="high"),
        ]
    )
    session.commit()
    assert run.started_at <= datetime.now() + timedelta(seconds=5)
    assert session.query(TestResult).filter_by(run_id=run.id).count() == 2
    assert session.query(CoverageReport).one().line_pct == 91.5
    assert session.query(DefectRecord).one().found_by_test is None


def test_orm_classes_are_not_collected_by_pytest():
    assert TestCase.__test__ is False
    assert TestRun.__test__ is False
    assert TestResult.__test__ is False


def test_sqlite_file_engine_uses_wal(tmp_path):
    engine = db.create_db_engine(f"sqlite:///{tmp_path / 'wal.db'}")
    with engine.connect() as conn:
        assert conn.execute(text("PRAGMA journal_mode")).scalar() == "wal"
    engine.dispose()


def test_get_engine_is_cached_until_reset():
    first = db.get_engine()
    assert db.get_engine() is first
    db.reset_engine()
    assert db.get_engine() is not first


def test_get_session_yields_and_closes():
    gen = db.get_session()
    s = next(gen)
    assert s.execute(text("SELECT 1")).scalar() == 1
    with pytest.raises(StopIteration):
        next(gen)


def test_init_db_is_idempotent():
    engine = create_engine("sqlite://")
    db.init_db(engine)
    db.init_db(engine)
    assert set(inspect(engine).get_table_names()) == EXPECTED_TABLES
