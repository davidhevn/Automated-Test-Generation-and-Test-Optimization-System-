"""Checkout and order confirmation (/checkout)."""

from __future__ import annotations

from playwright.sync_api import Locator

from tests.e2e_playwright.pages.base_page import BasePage


class CheckoutPage(BasePage):
    path = "/checkout"

    def place_order(self) -> None:
        self.by_id("place-order").click()

    @property
    def confirmation(self) -> Locator:
        return self.by_id("order-confirmation")

    @property
    def order_id(self) -> str:
        return self.text_of("order-id")

    @property
    def order_total(self) -> str:
        return self.text_of("order-total")
