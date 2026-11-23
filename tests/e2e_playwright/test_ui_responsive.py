"""Workbench viewport evidence and page overflow regression checks."""

from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.e2e_playwright.test_workbench import wb, wb_url  # noqa: F401


@pytest.mark.parametrize("width", [375, 768, 1024, 1440])
def test_workbench_viewports(wb, width):  # noqa: F811 - imported pytest fixture
    wb.set_viewport_size({"width": width, "height": 900})
    output = Path("docs/screenshots/after")
    output.mkdir(parents=True, exist_ok=True)
    for view in ["dashboard", "generate", "review", "execute", "reports"]:
        wb.get_by_test_id(f"tab-{view}").click()
        expect(wb.get_by_test_id(f"view-{view}")).to_be_visible()
        if view == "review":
            wb.locator(".queue button").first.click()
            expect(wb.locator("#review-original")).not_to_have_text("")
        wb.screenshot(path=str(output / f"{view}-{width}.png"), full_page=True)
        assert wb.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), (
            f"Page overflow on {view} at {width}px"
        )


def test_review_search_and_original_comparison(wb):  # noqa: F811 - imported pytest fixture
    wb.get_by_test_id("tab-review").click()
    wb.locator(".queue button").first.click()
    original = wb.locator("#review-original").inner_text()
    expect(wb.get_by_test_id("review-code")).to_have_value(original)
    wb.locator("#review-search").fill("no-such-test-xyz")
    expect(wb.get_by_test_id("review-queue")).to_contain_text("No matching test cases")
    wb.locator("#review-search").fill("")
    expect(wb.locator(".queue button").first).to_be_visible()
