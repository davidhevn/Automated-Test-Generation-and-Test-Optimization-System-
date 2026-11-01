"""Shared pytest configuration: auto-apply markers by test folder (see docs/CONTRACTS.md)."""

from __future__ import annotations

from pathlib import Path

import pytest

_FOLDER_MARKERS = {
    "platform": "platform",
    "baseline_manual": "unit",
    "generated_unit": "generated",
    "e2e_playwright": "e2e",
}


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        parts = Path(str(item.fspath)).parts
        for folder, marker in _FOLDER_MARKERS.items():
            if folder in parts:
                item.add_marker(getattr(pytest.mark, marker))
