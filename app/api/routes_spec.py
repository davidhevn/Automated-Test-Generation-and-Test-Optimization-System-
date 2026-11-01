"""Specification endpoints. Skeleton: Phase 1 - implementation: Phase 7A (engine: Phase 3)."""

from __future__ import annotations

from fastapi import APIRouter

from app.api._common import not_implemented

router = APIRouter(tags=["specs"])


@router.post("/specs", status_code=201, summary="Upload a YAML/JSON specification")
def upload_spec() -> None:
    not_implemented("3 / 7A")
