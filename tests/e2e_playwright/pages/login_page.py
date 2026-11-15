"""Login page (/login)."""

from __future__ import annotations

from playwright.sync_api import Locator

from tests.e2e_playwright.pages.base_page import BasePage


class LoginPage(BasePage):
    path = "/login"

    def login(self, email: str, password: str) -> None:
        self.by_id("login-email").fill(email)
        self.by_id("login-password").fill(password)
        self.by_id("login-submit").click()

    @property
    def invalid_credentials(self) -> Locator:
        return self.by_id("login-error")

    @property
    def locked_banner(self) -> Locator:
        return self.by_id("account-locked-banner")
