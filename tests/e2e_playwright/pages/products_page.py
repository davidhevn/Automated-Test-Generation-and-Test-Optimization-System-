"""Product catalogue (/products)."""

from __future__ import annotations

from playwright.sync_api import Locator

from tests.e2e_playwright.pages.base_page import BasePage


class ProductsPage(BasePage):
    path = "/products"

    def search(self, text: str) -> None:
        self.by_id("search-input").fill(text)
        self.by_id("search-button").click()

    def card(self, sku: str) -> Locator:
        return self.by_id(f"product-card-{sku}")

    def stock(self, sku: str) -> int:
        return int(self.text_of(f"product-stock-{sku}"))

    def add_to_cart(self, sku: str, qty: int | str) -> None:
        self.by_id(f"qty-input-{sku}").fill(str(qty))
        self.by_id(f"add-to-cart-{sku}").click()
