"""Tests for Phase 4: AI Synthesizer, AST Syntax & Safety Guard, and HITL Review Service.

Contracts: docs/CONTRACTS.md sections 4.2 & 4.13. Owner: Phase 4 (Hoang).
"""

from __future__ import annotations

import pytest

from app.engine.ai_synthesizer import (
    AITestSynthesizer,
    ASTSecurityError,
    ASTSyntaxGuard,
    GeminiLLMProvider,
    HITLReviewService,
    MockLLMProvider,
    build_synthesis_prompt,
)
from app.engine.combinatorial_gen import write_pytest_file
from app.engine.interfaces import (
    ReviewRequiredError,
    ReviewStatus,
    Technique,
)


# --------------------------------------------------------------------------- AST Guard
def test_ast_guard_accepts_clean_pytest_code():
    valid_code = (
        "import pytest\n"
        "from sut_orderbooker import pricing_engine\n\n"
        "def test_pricing():\n"
        "    assert pricing_engine.validate_quantity(10) == 10\n"
    )
    tree = ASTSyntaxGuard.validate(valid_code)
    assert tree is not None


def test_ast_guard_rejects_empty_code():
    with pytest.raises(ASTSecurityError, match="empty"):
        ASTSyntaxGuard.validate("   \n  ")


def test_ast_guard_rejects_syntax_errors():
    with pytest.raises(ASTSecurityError, match="Syntax error"):
        ASTSyntaxGuard.validate("def invalid_code(::\n   broken")


@pytest.mark.parametrize("bad_mod", ["os", "sys", "subprocess", "socket", "urllib", "requests"])
def test_ast_guard_blocks_forbidden_imports(bad_mod):
    code = f"import {bad_mod}\ndef test_bad():\n    pass\n"
    with pytest.raises(ASTSecurityError, match="Forbidden import"):
        ASTSyntaxGuard.validate(code)


@pytest.mark.parametrize("bad_mod", ["os.path", "subprocess", "shutil"])
def test_ast_guard_blocks_forbidden_from_imports(bad_mod):
    code = f"from {bad_mod} import something\ndef test_bad():\n    pass\n"
    with pytest.raises(ASTSecurityError, match="Forbidden from-import"):
        ASTSyntaxGuard.validate(code)


@pytest.mark.parametrize("bad_call", ["eval", "exec", "compile", "__import__", "open"])
def test_ast_guard_blocks_forbidden_calls(bad_call):
    code = f"def test_bad():\n    {bad_call}('dangerous')\n"
    with pytest.raises(ASTSecurityError, match="Forbidden call"):
        ASTSyntaxGuard.validate(code)


# --------------------------------------------------------------------------- AI Prompt & Provider
def test_build_synthesis_prompt_includes_module_and_rules():
    prompt = build_synthesis_prompt(
        module_name="pricing_engine",
        target_functions=["validate_quantity", "calculate_discount"],
        focus_areas=["quantity boundaries 1..100", "VIP20 coupon"],
    )
    assert "pricing_engine" in prompt
    assert "validate_quantity" in prompt
    assert "VIP20 coupon" in prompt
    assert "Do NOT import os" in prompt


def test_mock_llm_provider_returns_code_and_tracks_history():
    mock = MockLLMProvider({"custom": "def test_custom(): assert True"})
    out1 = mock.generate_tests("please do custom test")
    assert "test_custom" in out1

    out2 = mock.generate_tests("default test prompt")
    assert "test_ai_generated_edge_case" in out2
    assert len(mock.history) == 2


def test_gemini_provider_requires_api_key():
    gemini = GeminiLLMProvider(api_key="")
    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        gemini.generate_tests("test prompt")


# --------------------------------------------------------------------------- AI Synthesizer
def test_ai_synthesizer_produces_pending_review_test():
    synthesizer = AITestSynthesizer()
    prompt = "Test validate_quantity on boundary"
    test = synthesizer.synthesize_test(
        test_id="TC-AI-001",
        target_module="pricing_engine",
        target_function="validate_quantity",
        prompt=prompt,
    )
    assert test.test_id == "TC-AI-001"
    assert test.technique == Technique.AI
    assert test.review_status == ReviewStatus.PENDING_REVIEW
    assert "test_ai_generated_edge_case" in test.code


def test_ai_synthesizer_strips_markdown_fences():
    code_with_fences = "```python\ndef test_example():\n    assert 1 == 1\n```"
    mock = MockLLMProvider({"test": code_with_fences})
    synthesizer = AITestSynthesizer(provider=mock)
    test = synthesizer.synthesize_test(
        test_id="TC-AI-002",
        target_module="pricing_engine",
        target_function="validate_quantity",
        prompt="test",
    )
    assert "```" not in test.code
    assert test.code.startswith("def test_example():")


def test_ai_synthesizer_rejects_unsafe_code_from_llm():
    unsafe_llm = MockLLMProvider({"unsafe": "import os\ndef test_hack(): os.system('rm -rf')"})
    synthesizer = AITestSynthesizer(provider=unsafe_llm)
    with pytest.raises(ASTSecurityError):
        synthesizer.synthesize_test(
            test_id="TC-AI-003",
            target_module="pricing_engine",
            target_function="validate_quantity",
            prompt="unsafe",
        )


# --------------------------------------------------------------------------- HITL Review Service
def test_hitl_review_workflow_approve_and_write(tmp_path):
    synthesizer = AITestSynthesizer()
    ai_test = synthesizer.synthesize_test(
        test_id="TC-AI-HITL-001",
        target_module="pricing_engine",
        target_function="validate_quantity",
        prompt="test prompt",
    )

    hitl = HITLReviewService()
    hitl.submit_for_review(ai_test)

    # 1. Test starts in queue as PENDING_REVIEW
    queue = hitl.get_pending_queue()
    assert len(queue) == 1
    assert queue[0].test_id == "TC-AI-HITL-001"

    # 2. Attempting to write unapproved test raises ReviewRequiredError
    out_file = tmp_path / "test_ai.py"
    with pytest.raises(ReviewRequiredError):
        write_pytest_file([ai_test], out_file)

    # 3. Human reviewer approves test
    approved = hitl.approve("TC-AI-HITL-001", reviewer="Hoang (Tech Lead)")
    assert approved.review_status == ReviewStatus.APPROVED
    assert len(hitl.get_pending_queue()) == 0

    # 4. Now writing succeeds
    write_pytest_file([approved], out_file)
    assert out_file.is_file()
    assert "test_ai_generated_edge_case" in out_file.read_text(encoding="utf-8")


def test_hitl_review_reject_requires_reason():
    synthesizer = AITestSynthesizer()
    ai_test = synthesizer.synthesize_test(
        test_id="TC-AI-HITL-002",
        target_module="pricing_engine",
        target_function="validate_quantity",
        prompt="test prompt",
    )

    hitl = HITLReviewService()
    hitl.submit_for_review(ai_test)

    # Reject without reason fails
    with pytest.raises(ValueError, match="reason must be provided"):
        hitl.reject("TC-AI-HITL-002", reviewer="Hoang", reason="")

    # Reject with reason marks REJECTED
    rejected = hitl.reject("TC-AI-HITL-002", reviewer="Hoang", reason="Flaky assertion logic")
    assert rejected.review_status == ReviewStatus.REJECTED
    assert len(hitl.get_pending_queue()) == 0


def test_hitl_review_edit_and_approve_tracks_diff():
    synthesizer = AITestSynthesizer()
    ai_test = synthesizer.synthesize_test(
        test_id="TC-AI-HITL-003",
        target_module="pricing_engine",
        target_function="validate_quantity",
        prompt="test prompt",
    )

    hitl = HITLReviewService()
    hitl.submit_for_review(ai_test)

    new_code = (
        "import pytest\n"
        "from sut_orderbooker import pricing_engine\n\n"
        "def test_edited_case():\n"
        "    assert pricing_engine.validate_quantity(1) == 1\n"
    )

    approved = hitl.edit_and_approve("TC-AI-HITL-003", reviewer="Trang", new_code=new_code)
    assert approved.review_status == ReviewStatus.APPROVED
    assert "test_edited_case" in approved.code

    orig, curr = hitl.get_diff("TC-AI-HITL-003")
    assert "test_ai_generated_edge_case" in orig
    assert "test_edited_case" in curr
