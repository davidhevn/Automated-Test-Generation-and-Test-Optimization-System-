"""WF-03: customer orders, admin refunds -> status REFUNDED and stock restored (catches F-18)."""

from playwright.sync_api import expect

from tests.e2e_playwright.accounts import ADMIN, STANDARD
from tests.e2e_playwright.pages import (
    AdminOrdersPage,
    CartPage,
    CheckoutPage,
    LoginPage,
    ProductsPage,
)


def _customer_places_order(page, base_url, sku: str, qty: int) -> str:
    LoginPage(page, base_url).open().login(*STANDARD)
    ProductsPage(page, base_url).add_to_cart(sku, qty)
    CartPage(page, base_url).proceed_to_checkout()
    checkout = CheckoutPage(page, base_url)
    checkout.place_order()
    order_id = checkout.order_id
    checkout.logout()
    return order_id


def test_wf03_admin_refund_sets_refunded_and_restocks(page, base_url):
    order_id = _customer_places_order(page, base_url, "SKU-5", 3)
    LoginPage(page, base_url).open().login(*ADMIN)
    admin = AdminOrdersPage(page, base_url)
    expect(page).to_have_url(f"{base_url}/admin/orders")
    stock_before = admin.stock("SKU-5")
    assert admin.status(order_id) == "PAID"

    admin.refund(order_id)
    assert admin.notice == f"Order {order_id} refunded"
    assert admin.status(order_id) == "REFUNDED"
    assert admin.stock("SKU-5") == stock_before + 3
    expect(admin.by_id(f"refund-button-{order_id}")).to_have_count(0)


def test_wf03_customer_cannot_open_admin_page(page, base_url):
    LoginPage(page, base_url).open().login(*STANDARD)
    response = page.goto(f"{base_url}/admin/orders")
    assert response is not None and response.status == 403
