"""Common Page Object base class."""

from __future__ import annotations

from playwright.sync_api import Locator, Page


class BasePage:
    path = "/"

    def __init__(self, page: Page, base_url: str) -> None:
        self.page = page
        self.base_url = base_url

    def open(self, query: str = "") -> BasePage:
        self.page.goto(f"{self.base_url}{self.path}{query}")
        return self

    def by_id(self, testid: str) -> Locator:
        return self.page.get_by_test_id(testid)

    def text_of(self, testid: str) -> str:
        return self.by_id(testid).inner_text().strip()

    @property
    def error(self) -> Locator:
        return self.by_id("page-error")

    def logout(self) -> None:
        self.by_id("logout-button").click()
        self.page.wait_for_url("**/login")  # do not race the next navigation against logout
