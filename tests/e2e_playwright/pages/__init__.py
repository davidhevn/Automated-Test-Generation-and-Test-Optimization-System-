"""Page Objects of the OrderBooker storefront (selectors: docs/CONTRACTS.md 4.10)."""

from tests.e2e_playwright.pages.admin_orders_page import AdminOrdersPage
from tests.e2e_playwright.pages.cart_page import CartPage
from tests.e2e_playwright.pages.checkout_page import CheckoutPage
from tests.e2e_playwright.pages.login_page import LoginPage
from tests.e2e_playwright.pages.products_page import ProductsPage

__all__ = ["AdminOrdersPage", "CartPage", "CheckoutPage", "LoginPage", "ProductsPage"]
