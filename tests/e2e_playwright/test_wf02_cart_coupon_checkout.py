"""WF-02: search -> add to cart (quantity boundaries) -> VIP20 coupon -> checkout (catches F-12)."""

from playwright.sync_api import expect

from tests.e2e_playwright.accounts import GOLD, STANDARD
from tests.e2e_playwright.pages import CartPage, CheckoutPage, LoginPage, ProductsPage


def _login(page, base_url, account=GOLD) -> ProductsPage:
    LoginPage(page, base_url).open().login(*account)
    return ProductsPage(page, base_url)


def test_wf02_gold_vip20_checkout_totals(page, base_url):
    products = _login(page, base_url)
    products.search("mouse")
    expect(products.card("SKU-1")).to_be_visible()
    expect(products.card("SKU-2")).to_have_count(0)
    products.add_to_cart("SKU-1", 4)  # 4 x 25.00 = 100.00

    cart = CartPage(page, base_url)
    cart.apply_coupon("VIP20")
    assert cart.applied_coupon == "VIP20"
    assert cart.summary() == {
        "subtotal": "100.00",
        "discount": "-20.00",
        "tax": "6.60",
        "shipping": "0.00",
        "total": "86.60",
    }
    cart.proceed_to_checkout()
    checkout = CheckoutPage(page, base_url)
    checkout.place_order()
    expect(checkout.confirmation).to_be_visible()
    assert checkout.order_total == "86.60"
    assert checkout.order_id.startswith("ORD-")
    expect(page.get_by_test_id("cart-count")).to_have_text("0")


def test_wf02_quantity_boundaries_1_and_100_are_accepted(page, base_url):
    products = _login(page, base_url)
    products.add_to_cart("SKU-1", 1)
    assert CartPage(page, base_url).qty("SKU-1") == 1
    products.open().add_to_cart("SKU-3", 100)
    assert CartPage(page, base_url).qty("SKU-3") == 100


def test_wf02_quantity_boundaries_0_and_101_are_rejected(page, base_url):
    products = _login(page, base_url)
    for qty in (0, 101):
        products.open().add_to_cart("SKU-1", qty)
        expect(products.error).to_have_text("Quantity must be between 1 and 100.")
    CartPage(page, base_url).open()
    expect(page.get_by_test_id("cart-empty")).to_be_visible()


def test_wf02_vip20_gives_no_discount_to_standard_customer(page, base_url):
    _login(page, base_url, STANDARD).add_to_cart("SKU-1", 4)
    cart = CartPage(page, base_url)
    cart.apply_coupon("VIP20")
    assert cart.summary()["discount"] == "-0.00"


def test_wf02_checkout_reduces_stock(page, base_url):
    products = _login(page, base_url)
    before = products.stock("SKU-2")
    products.add_to_cart("SKU-2", 2)
    CartPage(page, base_url).proceed_to_checkout()
    CheckoutPage(page, base_url).place_order()
    assert products.open().stock("SKU-2") == before - 2
