"""Human-in-the-Loop review endpoints.

Skeleton: Phase 1 - implementation: Phase 7A (HITL engine: Phase 4).
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api._common import not_implemented

router = APIRouter(prefix="/review", tags=["review"])


@router.get("/queue", summary="List AI tests waiting for human review")
def review_queue() -> None:
    not_implemented("4 / 7A")


@router.post("/{item_id}/approve", summary="Approve a test")
def approve(item_id: int) -> None:
    not_implemented("4 / 7A")


@router.post("/{item_id}/reject", summary="Reject a test")
def reject(item_id: int) -> None:
    not_implemented("4 / 7A")


@router.post("/{item_id}/edit", summary="Edit the test code, then approve it")
def edit(item_id: int) -> None:
    not_implemented("4 / 7A")
