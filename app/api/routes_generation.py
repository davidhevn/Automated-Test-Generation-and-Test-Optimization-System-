"""Test generation endpoints (docs/CONTRACTS.md section 4.7 & 4.13). Phase 7A - Hoang."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.engine.ai_synthesizer import (
    AITestSynthesizer,
    GeminiLLMProvider,
    MockLLMProvider,
)
from app.engine.combinatorial_gen import generate_from_spec
from app.engine.interfaces import ReviewStatus, Technique
from app.engine.spec_parser import load_spec
from app.models.entities import RequirementSpec, TestCase

router = APIRouter(prefix="/generate", tags=["generation"])


class GenerateRequest(BaseModel):
    spec_id: int = Field(..., description="ID of the uploaded requirement spec")


class GeneratedItem(BaseModel):
    test_id: str
    technique: str
    target_function: str
    inputs: dict[str, Any]
    expected: Any


class CombinatorialResponse(BaseModel):
    tests: list[GeneratedItem]


class AIResponse(BaseModel):
    queued: int


def _get_spec(spec_id: int, session: Session) -> RequirementSpec:
    spec = session.get(RequirementSpec, spec_id)
    if not spec:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Specification #{spec_id} not found",
        )
    return spec


@router.post(
    "/combinatorial",
    response_model=CombinatorialResponse,
    summary="Generate EP / BVA / Decision Table tests from a spec",
)
def generate_combinatorial(
    req: GenerateRequest,
    session: Annotated[Session, Depends(get_session)],
) -> CombinatorialResponse:
    """Generate combinatorial tests (EP, BVA, Decision Table) and store in DB."""
    spec_record = _get_spec(req.spec_id, session)

    suffix = ".json" if spec_record.format == "json" else ".yaml"
    with tempfile.NamedTemporaryFile("w", suffix=suffix, delete=False, encoding="utf-8") as tmp:
        tmp.write(spec_record.content)
        tmp_path = Path(tmp.name)

    with tempfile.TemporaryDirectory() as tmp_out:
        try:
            parsed_spec = load_spec(tmp_path)
            res = generate_from_spec(parsed_spec, tmp_out)
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to generate combinatorial tests: {exc}",
            ) from exc
        finally:
            tmp_path.unlink(missing_ok=True)

    items: list[GeneratedItem] = []
    for t in res.tests:
        items.append(
            GeneratedItem(
                test_id=t.test_id,
                technique=t.technique.value,
                target_function=t.target_function,
                inputs=t.inputs,
                expected=t.expected,
            )
        )
        # Store in database
        db_test = TestCase(
            spec_id=spec_record.id,
            test_id=t.test_id,
            technique=t.technique.value,
            target_module=t.target_module,
            target_function=t.target_function,
            code=t.code,
            expected_json=str(t.expected),
            review_status=ReviewStatus.NOT_REQUIRED.value,
        )
        session.add(db_test)

    session.commit()
    return CombinatorialResponse(tests=items)


@router.post(
    "/ai",
    response_model=AIResponse,
    summary="Generate AI tests (status PENDING_REVIEW)",
)
def generate_ai(
    req: GenerateRequest,
    session: Annotated[Session, Depends(get_session)],
) -> AIResponse:
    """Generate white-box AI tests using configured LLM provider and queue for human review."""
    from app.config import get_settings

    settings = get_settings()
    spec_record = _get_spec(req.spec_id, session)

    suffix = ".json" if spec_record.format == "json" else ".yaml"
    with tempfile.NamedTemporaryFile("w", suffix=suffix, delete=False, encoding="utf-8") as tmp:
        tmp.write(spec_record.content)
        tmp_path = Path(tmp.name)

    try:
        parsed_spec = load_spec(tmp_path)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to load spec: {exc}",
        ) from exc
    finally:
        tmp_path.unlink(missing_ok=True)

    # Provider selection
    provider = (
        GeminiLLMProvider(api_key=settings.gemini_api_key or "mock")
        if settings.llm_provider == "gemini" and settings.gemini_api_key
        else MockLLMProvider()
    )

    synthesizer = AITestSynthesizer(provider=provider, spec=parsed_spec)

    # Determine next unique TC-AI-xxx test ID from existing tests in DB
    existing_ai_tests = list(
        session.scalars(
            select(TestCase.test_id).where(TestCase.technique == Technique.AI.value)
        ).all()
    )
    max_num = 0
    for tid in existing_ai_tests:
        if tid.startswith("TC-AI-"):
            try:
                num = int(tid.replace("TC-AI-", "").lstrip("0") or "0")
                max_num = max(max_num, num)
            except ValueError:
                pass
    next_idx = max_num + 1
    test_id = f"TC-AI-{next_idx:03d}"

    # Generate exactly ONE targeted AI test case (avoid duplicate generation)
    fn = parsed_spec.functions[0] if parsed_spec.functions else None
    fn_name = fn.name if fn else "validate_quantity"

    param_info = []
    if fn and hasattr(fn, "params") and fn.params:
        for p in fn.params:
            p_desc = f"{p.name}: {p.type}"
            if getattr(p, "min", None) is not None and getattr(p, "max", None) is not None:
                p_desc += f" (range: {p.min}..{p.max})"
            elif getattr(p, "values", None):
                p_desc += f" (values: {p.values})"
            param_info.append(p_desc)
    params_str = ", ".join(param_info) if param_info else "none"

    prompt = (
        "You are an expert Python test engineer writing pytest suites for OrderBooker.\n"
        f"Target module: sut_orderbooker.{parsed_spec.module}\n"
        f"Target function: {fn_name}\n"
        f"Parameters: {params_str}\n"
        "Task: Write exactly ONE standalone pytest test function testing edge cases.\n"
        "Requirements:\n"
        f"1. Name the test function `test_{fn_name}_ai_edge_case`.\n"
        f"2. Use `import pytest` and `from sut_orderbooker import {parsed_spec.module}`.\n"
        "3. Do NOT import os, sys, subprocess, socket, or use eval/exec.\n"
        "4. Return ONLY valid Python code, no markdown backticks or explanations.\n"
    )

    t = synthesizer.synthesize_test(
        test_id=test_id,
        target_module=parsed_spec.module,
        target_function=fn_name,
        prompt=prompt,
        description=f"AI-generated edge case test for {fn_name}",
    )
    db_test = TestCase(
        spec_id=spec_record.id,
        test_id=t.test_id,
        technique=Technique.AI.value,
        target_module=t.target_module,
        target_function=t.target_function,
        code=t.code,
        expected_json=str(t.expected),
        review_status=ReviewStatus.PENDING_REVIEW.value,
    )
    session.add(db_test)
    session.commit()

    return AIResponse(queued=1)
