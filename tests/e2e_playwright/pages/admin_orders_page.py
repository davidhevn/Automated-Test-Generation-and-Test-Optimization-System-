"""Admin order management with refunds (/admin/orders)."""

from __future__ import annotations

from tests.e2e_playwright.pages.base_page import BasePage


class AdminOrdersPage(BasePage):
    path = "/admin/orders"

    def status(self, order_id: str) -> str:
        return self.text_of(f"order-status-{order_id}")

    def stock(self, sku: str) -> int:
        return int(self.text_of(f"stock-{sku}"))

    def refund(self, order_id: str) -> None:
        self.by_id(f"refund-button-{order_id}").click()

    @property
    def notice(self) -> str:
        return self.text_of("admin-notice")
