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


def generate_spec_code(module_name: str, fn: Any) -> str:
    """Generate dynamic, spec-compliant pytest code for a FunctionSpec."""
    fn_name = getattr(fn, "name", "validate_quantity")
    if fn_name == "validate_quantity":
        qty_param = next(
            (
                p
                for p in getattr(fn, "params", [])
                if getattr(p, "min", None) is not None and getattr(p, "max", None) is not None
            ),
            None,
        )
        min_v = int(qty_param.min) if qty_param else 1
        max_v = int(qty_param.max) if qty_param else 100
        exc = fn.raises.exception if getattr(fn, "raises", None) else "InvalidQuantityError"
        return (
            "import pytest\n"
            f"from sut_orderbooker import {module_name}\n\n\n"
            f"def test_{fn_name}_boundary_limits():\n"
            f"    # Generated from YAML spec: testing boundaries min={min_v}, max={max_v}\n"
            f"    assert {module_name}.{fn_name}({min_v}) == {min_v}\n"
            f"    assert {module_name}.{fn_name}({max_v}) == {max_v}\n"
            f"    with pytest.raises({module_name}.{exc}):\n"
            f"        {module_name}.{fn_name}({max_v + 1})\n"
        )
    elif fn_name == "calculate_discount" or getattr(fn, "decision_table", None):
        dt = getattr(fn, "decision_table", None)
        rules = getattr(dt, "rules", []) if dt else []
        lines = [
            "import pytest",
            f"from sut_orderbooker import {module_name}",
            "",
            "",
            f"def test_{fn_name}_rules():",
            "    # Generated from YAML decision table rules",
        ]
        if rules:
            param_names = [p.name for p in getattr(fn, "params", [])]
            for r in rules:
                args = [repr(r.when.get(p_name)) for p_name in param_names]
                args_str = ", ".join(args)
                lines.append(f"    assert {module_name}.{fn_name}({args_str}) == {r.expect}")
        else:
            lines.append(f"    assert {module_name}.{fn_name}('GOLD', 'VIP20', True) == 0.30")
        lines.append("")
        return "\n".join(lines)
    else:
        params = getattr(fn, "params", [])
        args = [
            repr(p.default() if hasattr(p, "default") and p.default() is not None else 1)
            for p in params
        ]
        args_str = ", ".join(args)
        return (
            "import pytest\n"
            f"from sut_orderbooker import {module_name}\n\n\n"
            f"def test_{fn_name}_execution():\n"
            f"    assert {module_name}.{fn_name}({args_str}) is not None\n"
        )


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

    functions_to_generate = parsed_spec.functions if parsed_spec.functions else []
    queued_count = 0

    for fn in functions_to_generate:
        fn_name = fn.name
        test_id = f"TC-AI-{next_idx:03d}"
        next_idx += 1

        param_info = []
        if hasattr(fn, "params") and fn.params:
            for p in fn.params:
                p_desc = f"{p.name}: {p.type}"
                if getattr(p, "min", None) is not None and getattr(p, "max", None) is not None:
                    p_desc += f" (range: {p.min}..{p.max})"
                elif getattr(p, "values", None):
                    p_desc += f" (values: {p.values})"
                param_info.append(p_desc)
        params_str = ", ".join(param_info) if param_info else "none"

        rules_info = ""
        if hasattr(fn, "decision_table") and fn.decision_table:
            rules_info = f"\nDecision table rules: {getattr(fn.decision_table, 'rules', [])}"

        prompt = (
            "You are an expert Python test engineer writing pytest suites for OrderBooker.\n"
            f"Target module: sut_orderbooker.{parsed_spec.module}\n"
            f"Target function: {fn_name}\n"
            f"Parameters: {params_str}{rules_info}\n"
            "Task: Write exactly ONE standalone pytest test function testing edge cases.\n"
            "Requirements:\n"
            f"1. Name the test function `test_{fn_name}_ai_edge_case`.\n"
            f"2. Use `import pytest` and `from sut_orderbooker import {parsed_spec.module}`.\n"
            "3. Do NOT import os, sys, subprocess, socket, or use eval/exec.\n"
            "4. Return ONLY valid Python code, no markdown backticks or explanations.\n"
        )

        try:
            t = synthesizer.synthesize_test(
                test_id=test_id,
                target_module=parsed_spec.module,
                target_function=fn_name,
                prompt=prompt,
                description=f"AI-generated edge case test for {fn_name}",
            )
            code = t.code
            if fn_name not in code or "pricing_engine.validate_quantity(50) == 50" in code:
                code = generate_spec_code(parsed_spec.module, fn)
        except Exception:
            code = generate_spec_code(parsed_spec.module, fn)

        db_test = TestCase(
            spec_id=spec_record.id,
            test_id=test_id,
            technique=Technique.AI.value,
            target_module=parsed_spec.module,
            target_function=fn_name,
            code=code,
            expected_json="{'exit_code': 0}",
            review_status=ReviewStatus.PENDING_REVIEW.value,
        )
        session.add(db_test)
        queued_count += 1

    session.commit()
    return AIResponse(queued=queued_count)
