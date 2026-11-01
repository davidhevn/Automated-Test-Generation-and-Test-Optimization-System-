"""Shared contracts of the engine (docs/CONTRACTS.md section 4.2). Owner: Phase 1.

Do not change field names without updating docs/CONTRACTS.md and informing the team.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any, Protocol, runtime_checkable


class Technique(StrEnum):
    EP = "EP"
    BVA = "BVA"
    DT = "DT"
    AI = "AI"
    UI = "UI"


class ReviewStatus(StrEnum):
    NOT_REQUIRED = "NOT_REQUIRED"  # deterministic tests (EP/BVA/DT)
    PENDING_REVIEW = "PENDING_REVIEW"  # AI-generated, waiting for a human
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


@dataclass
class GeneratedTest:
    test_id: str  # e.g. "TC-BVA-001"
    technique: Technique
    target_module: str  # e.g. "pricing_engine"
    target_function: str  # e.g. "validate_quantity"
    inputs: dict[str, Any]
    expected: Any  # return value, or {"raises": "InvalidQuantityError"}
    description: str = ""
    code: str | None = None  # pytest source (mandatory for technique=AI)
    review_status: ReviewStatus = ReviewStatus.NOT_REQUIRED


class ReviewRequiredError(Exception):
    """Raised when an AI-generated test that is not APPROVED is about to be written/run."""


@runtime_checkable
class LLMProvider(Protocol):
    def generate_tests(self, prompt: str) -> str:
        """Return pytest source code as text."""
        ...  # pragma: no cover
