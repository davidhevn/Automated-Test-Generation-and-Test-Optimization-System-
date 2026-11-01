"""Test generation endpoints. Skeleton: Phase 1 - implementation: Phase 7A (engines: 3 and 4)."""

from __future__ import annotations

from fastapi import APIRouter

from app.api._common import not_implemented

router = APIRouter(prefix="/generate", tags=["generation"])


@router.post("/combinatorial", summary="Generate EP / BVA / Decision Table tests from a spec")
def generate_combinatorial() -> None:
    not_implemented("3 / 7A")


@router.post("/ai", summary="Generate AI tests (status PENDING_REVIEW)")
def generate_ai() -> None:
    not_implemented("4 / 7A")
