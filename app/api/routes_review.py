"""Human-in-the-Loop review endpoints (docs/CONTRACTS.md section 4.7 & 4.13). Phase 7A - Hoang."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.engine.ai_synthesizer import ASTSyntaxGuard
from app.engine.interfaces import ReviewStatus, Technique
from app.models.entities import TestCase, TestCaseRead

router = APIRouter(prefix="/review", tags=["review"])


class ApproveRequest(BaseModel):
    reviewer: str = Field(..., min_length=1, description="Name or handle of reviewer")
    code: str | None = Field(default=None, description="Optional edited Python pytest source code")


class RejectRequest(BaseModel):
    reviewer: str = Field(..., min_length=1, description="Name or handle of reviewer")
    reason: str = Field(..., min_length=1, description="Mandatory reason for rejection")


class EditRequest(BaseModel):
    reviewer: str = Field(..., min_length=1, description="Name or handle of reviewer")
    code: str = Field(..., min_length=1, description="Edited Python pytest source code")


def _get_review_item(item_id: int, session: Session) -> TestCase:
    item = session.get(TestCase, item_id)
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Test case #{item_id} not found in review queue",
        )
    return item


@router.get(
    "/queue",
    response_model=list[TestCaseRead],
    summary="List AI tests waiting for human review",
)
def review_queue(
    session: Annotated[Session, Depends(get_session)],
) -> list[TestCase]:
    """Return all AI tests for human review workflow."""
    stmt = (
        select(TestCase).where(TestCase.technique == Technique.AI.value).order_by(TestCase.id.asc())
    )
    return list(session.scalars(stmt).all())


@router.post(
    "/{item_id}/approve",
    response_model=TestCaseRead,
    summary="Approve a test",
)
def approve(
    item_id: int,
    req: ApproveRequest,
    session: Annotated[Session, Depends(get_session)],
) -> TestCase:
    """Approve a test case so it is authorized to be executed."""
    item = _get_review_item(item_id, session)
    if req.code and req.code.strip():
        try:
            ASTSyntaxGuard.validate(req.code)
            item.code = req.code
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"AST Security / Syntax validation failed: {exc}",
            ) from exc

    item.review_status = ReviewStatus.APPROVED.value
    item.reviewer = req.reviewer.strip()
    item.reviewed_at = datetime.now()

    session.commit()
    session.refresh(item)
    return item


@router.post(
    "/{item_id}/reject",
    response_model=TestCaseRead,
    summary="Reject a test",
)
def reject(
    item_id: int,
    req: RejectRequest,
    session: Annotated[Session, Depends(get_session)],
) -> TestCase:
    """Reject a test case with mandatory explanation."""
    if not req.reason.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="A rejection reason must be provided.",
        )

    item = _get_review_item(item_id, session)
    item.review_status = ReviewStatus.REJECTED.value
    item.reviewer = req.reviewer.strip()
    item.reviewed_at = datetime.now()

    session.commit()
    session.refresh(item)
    return item


@router.post(
    "/{item_id}/edit",
    response_model=TestCaseRead,
    summary="Edit the test code, then approve it",
)
def edit(
    item_id: int,
    req: EditRequest,
    session: Annotated[Session, Depends(get_session)],
) -> TestCase:
    """Update test source code after human edit, validate AST security, and mark APPROVED."""
    try:
        ASTSyntaxGuard.validate(req.code)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"AST Security / Syntax validation failed: {exc}",
        ) from exc

    item = _get_review_item(item_id, session)
    item.code = req.code
    item.review_status = ReviewStatus.APPROVED.value
    item.reviewer = req.reviewer.strip()
    item.reviewed_at = datetime.now()

    session.commit()
    session.refresh(item)
    return item
