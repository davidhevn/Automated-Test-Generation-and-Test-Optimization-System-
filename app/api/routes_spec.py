"""Specification endpoints (docs/CONTRACTS.md section 4.7 & 4.13). Phase 7A - Hoang."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.engine.spec_parser import SpecValidationError, load_spec
from app.models.entities import RequirementSpec, RequirementSpecCreate, RequirementSpecRead

router = APIRouter(tags=["specs"])


@router.post(
    "/specs",
    response_model=RequirementSpecRead,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a YAML/JSON specification",
)
def upload_spec(
    spec_in: RequirementSpecCreate,
    session: Annotated[Session, Depends(get_session)],
) -> RequirementSpec:
    """Validate specification syntax and store it in database."""
    fmt = spec_in.format.lower().strip()
    if fmt not in ("yaml", "json"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported format '{spec_in.format}'. Only 'yaml' and 'json' are accepted.",
        )

    # Validate spec content with engine spec parser
    suffix = ".json" if fmt == "json" else ".yaml"
    with tempfile.NamedTemporaryFile("w", suffix=suffix, delete=False, encoding="utf-8") as tmp:
        tmp.write(spec_in.content)
        tmp_path = Path(tmp.name)

    try:
        load_spec(tmp_path)
    except SpecValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid specification: {exc}",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to parse specification: {exc}",
        ) from exc
    finally:
        tmp_path.unlink(missing_ok=True)

    spec_record = RequirementSpec(
        name=spec_in.name,
        format=fmt,
        content=spec_in.content,
    )
    session.add(spec_record)
    session.commit()
    session.refresh(spec_record)
    return spec_record


@router.get(
    "/specs",
    response_model=list[RequirementSpecRead],
    summary="List uploaded specifications",
)
def list_specs(
    session: Annotated[Session, Depends(get_session)],
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[RequirementSpec]:
    """List uploaded requirement specifications."""
    stmt = select(RequirementSpec).order_by(RequirementSpec.id.desc()).limit(limit)
    return list(session.scalars(stmt).all())


@router.get(
    "/specs/{spec_id}",
    response_model=RequirementSpecRead,
    summary="Get specification by ID",
)
def get_spec(
    spec_id: int,
    session: Annotated[Session, Depends(get_session)],
) -> RequirementSpec:
    """Retrieve a requirement specification by its primary key ID."""
    spec = session.get(RequirementSpec, spec_id)
    if not spec:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Specification #{spec_id} not found",
        )
    return spec
