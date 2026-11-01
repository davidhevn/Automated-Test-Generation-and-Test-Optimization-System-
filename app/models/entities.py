"""ORM models (docs/CONTRACTS.md section 4.6) and their Pydantic schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict
from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.engine.interfaces import ReviewStatus


class RequirementSpec(Base):
    __tablename__ = "requirement_specs"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    format: Mapped[str] = mapped_column(String(20))  # "yaml" | "json"
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class TestCase(Base):
    __test__ = False  # not a pytest test class
    __tablename__ = "test_cases"

    id: Mapped[int] = mapped_column(primary_key=True)
    spec_id: Mapped[int] = mapped_column(ForeignKey("requirement_specs.id"))
    test_id: Mapped[str] = mapped_column(String(50), index=True)  # e.g. "TC-BVA-001"
    technique: Mapped[str] = mapped_column(String(10))  # EP | BVA | DT | AI | UI
    target_module: Mapped[str] = mapped_column(String(100))
    target_function: Mapped[str] = mapped_column(String(100))
    code: Mapped[str | None] = mapped_column(Text, default=None)
    expected_json: Mapped[str | None] = mapped_column(Text, default=None)
    review_status: Mapped[str] = mapped_column(
        String(20), default=ReviewStatus.NOT_REQUIRED.value
    )
    reviewer: Mapped[str | None] = mapped_column(String(100), default=None)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, default=None)


class TestRun(Base):
    __test__ = False
    __tablename__ = "test_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    strategy: Mapped[str] = mapped_column(String(20))  # risk | greedy | random | original
    total: Mapped[int] = mapped_column(Integer, default=0)
    passed: Mapped[int] = mapped_column(Integer, default=0)
    failed: Mapped[int] = mapped_column(Integer, default=0)


class TestResult(Base):
    __test__ = False
    __tablename__ = "test_results"

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("test_runs.id"), index=True)
    test_id: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(20))  # passed | failed | error | skipped
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)


class DefectRecord(Base):
    __tablename__ = "defect_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    module: Mapped[str] = mapped_column(String(100), index=True)
    fault_id: Mapped[str] = mapped_column(String(10))
    severity: Mapped[str] = mapped_column(String(20))  # low | medium | high | critical
    found_by_test: Mapped[str | None] = mapped_column(String(50), default=None)


class CoverageReport(Base):
    __tablename__ = "coverage_reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("test_runs.id"), index=True)
    module: Mapped[str] = mapped_column(String(100))
    line_pct: Mapped[float] = mapped_column(Float)
    branch_pct: Mapped[float] = mapped_column(Float)


# --------------------------------------------------------------------------- Pydantic schemas
class _Read(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class RequirementSpecCreate(BaseModel):
    name: str
    format: str
    content: str


class RequirementSpecRead(_Read, RequirementSpecCreate):
    id: int
    created_at: datetime


class TestCaseRead(_Read):
    __test__ = False
    id: int
    spec_id: int
    test_id: str
    technique: str
    target_module: str
    target_function: str
    code: str | None = None
    expected_json: str | None = None
    review_status: str
    reviewer: str | None = None
    reviewed_at: datetime | None = None


class TestRunRead(_Read):
    __test__ = False
    id: int
    started_at: datetime
    strategy: str
    total: int
    passed: int
    failed: int


class TestResultRead(_Read):
    __test__ = False
    id: int
    run_id: int
    test_id: str
    status: str
    duration_ms: int


class DefectRecordRead(_Read):
    id: int
    module: str
    fault_id: str
    severity: str
    found_by_test: str | None = None


class CoverageReportRead(_Read):
    id: int
    run_id: int
    module: str
    line_pct: float
    branch_pct: float
