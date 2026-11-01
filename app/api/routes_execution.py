"""Execution, coverage and report endpoints.

Skeleton: Phase 1 - implementation: Phase 7A (engine: Phase 6).
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api._common import not_implemented

router = APIRouter(tags=["execution"])


@router.post("/execute", summary="Run the suite (strategy: risk | greedy | random | original)")
def execute() -> None:
    not_implemented("6 / 7A")


@router.get("/coverage/{run_id}", summary="Line / branch coverage per module")
def coverage(run_id: int) -> None:
    not_implemented("6 / 7A")


@router.get("/report/{run_id}.html", summary="Test report as HTML")
def report_html(run_id: int) -> None:
    not_implemented("6 / 7A")


@router.get("/report/{run_id}.md", summary="Test report as Markdown")
def report_markdown(run_id: int) -> None:
    not_implemented("6 / 7A")
