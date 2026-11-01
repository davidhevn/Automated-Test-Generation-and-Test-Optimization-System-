from __future__ import annotations

import dataclasses

import pytest

from app.engine.interfaces import (
    GeneratedTest,
    LLMProvider,
    ReviewRequiredError,
    ReviewStatus,
    Technique,
)


def test_technique_values_match_contract():
    assert {t.value for t in Technique} == {"EP", "BVA", "DT", "AI", "UI"}


def test_review_status_values_match_contract():
    assert {r.value for r in ReviewStatus} == {
        "NOT_REQUIRED",
        "PENDING_REVIEW",
        "APPROVED",
        "REJECTED",
    }


def test_generated_test_defaults():
    t = GeneratedTest(
        test_id="TC-BVA-001",
        technique=Technique.BVA,
        target_module="pricing_engine",
        target_function="validate_quantity",
        inputs={"qty": 0},
        expected={"raises": "InvalidQuantityError"},
    )
    assert t.description == ""
    assert t.code is None
    assert t.review_status is ReviewStatus.NOT_REQUIRED


def test_generated_test_is_a_dataclass_with_independent_inputs():
    assert dataclasses.is_dataclass(GeneratedTest)
    a = GeneratedTest("a", Technique.EP, "m", "f", {"x": 1}, 1)
    b = GeneratedTest("b", Technique.EP, "m", "f", {"x": 2}, 2)
    assert a.inputs is not b.inputs


def test_review_required_error_is_exception_with_message():
    with pytest.raises(ReviewRequiredError, match="TC-AI-001"):
        raise ReviewRequiredError("TC-AI-001 is not APPROVED")


def test_llm_provider_protocol_is_runtime_checkable():
    class Fake:
        def generate_tests(self, prompt: str) -> str:
            return "def test_x():\n    assert True\n"

    assert isinstance(Fake(), LLMProvider)
    assert not isinstance(object(), LLMProvider)
