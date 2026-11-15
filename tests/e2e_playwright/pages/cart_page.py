"""Cart with coupon and price summary (/cart)."""

from __future__ import annotations

from playwright.sync_api import Locator

from tests.e2e_playwright.pages.base_page import BasePage


class CartPage(BasePage):
    path = "/cart"

    def line(self, sku: str) -> Locator:
        return self.by_id(f"cart-line-{sku}")

    def qty(self, sku: str) -> int:
        return int(self.text_of(f"cart-qty-{sku}"))

    def apply_coupon(self, code: str) -> None:
        self.by_id("coupon-input").fill(code)
        self.by_id("apply-coupon").click()

    @property
    def applied_coupon(self) -> str:
        return self.text_of("applied-coupon")

    def summary(self) -> dict[str, str]:
        """Price breakdown as displayed, e.g. {"subtotal": "100.00", "discount": "-20.00", ...}."""
        keys = ("subtotal", "discount", "tax", "shipping", "total")
        return {k: self.text_of(f"price-{k}") for k in keys}

    def proceed_to_checkout(self) -> None:
        self.by_id("checkout-button").click()
