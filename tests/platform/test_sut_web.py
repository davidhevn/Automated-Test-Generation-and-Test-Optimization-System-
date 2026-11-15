"""Phase 2B - storefront (server.py + web_ui) and Shop facade, run on the reference SUT."""

from __future__ import annotations

import re
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from sut_orderbooker.errors import (
    EmptyCartError,
    InvalidQuantityError,
    OutOfStockError,
    RefundNotAllowedError,
)
from sut_orderbooker.server import create_app
from sut_orderbooker.shop import INITIAL_STOCK, Shop, UnknownCouponError
from tests.platform.reference_sut import reference_services

GOLD = ("gold@orderbooker.test", "Gold#123")
STANDARD = ("standard@orderbooker.test", "Standard#123")
ADMIN = ("admin@orderbooker.test", "Admin#123")


@pytest.fixture
def shop() -> Shop:
    return Shop(services_factory=reference_services)


@pytest.fixture
def client(monkeypatch) -> TestClient:
    monkeypatch.setenv("ORDERBOOKER_TEST_MODE", "1")
    app = create_app(shop_factory=lambda: Shop(services_factory=reference_services))
    return TestClient(app)


def _login(client: TestClient, creds: tuple[str, str]):
    return client.post("/login", data={"email": creds[0], "password": creds[1]})


def _testid(html: str, testid: str) -> str:
    m = re.search(rf'data-testid="{re.escape(testid)}"[^>]*>([^<]*)<', html)
    assert m, f"data-testid={testid} not found"
    return m.group(1).strip()


# --------------------------------------------------------------------------- Shop facade
def test_shop_seeds_accounts_and_stock(shop):
    assert shop.login(*GOLD).tier == "GOLD"
    assert shop.stock_of("SKU-1") == INITIAL_STOCK


def test_shop_login_email_is_case_insensitive(shop):
    assert shop.login("GOLD@OrderBooker.test", GOLD[1]).email == GOLD[0]


def test_shop_add_to_cart_merges_lines_and_validates_quantity(shop):
    shop.add_to_cart(GOLD[0], "SKU-1", 2)
    shop.add_to_cart(GOLD[0], "SKU-1", 3)
    assert [(i.sku, i.qty) for i in shop.cart(GOLD[0]).items] == [("SKU-1", 5)]
    with pytest.raises(InvalidQuantityError):
        shop.add_to_cart(GOLD[0], "SKU-1", 0)
    with pytest.raises(InvalidQuantityError):
        shop.add_to_cart(GOLD[0], "SKU-1", 96)  # 5 + 96 > 100


def test_shop_add_to_cart_rejects_more_than_stock(shop):
    shop.services.inventory.reserve("SKU-2", INITIAL_STOCK - 3)
    with pytest.raises(OutOfStockError):
        shop.add_to_cart(GOLD[0], "SKU-2", 4)


def test_shop_quote_applies_vip20_for_gold(shop):
    shop.add_to_cart(GOLD[0], "SKU-1", 4)  # 4 x 25.00 = 100.00
    shop.set_coupon(GOLD[0], "vip20")
    q = shop.quote(GOLD[0])
    assert (q.subtotal, q.discount_rate, q.discount_amount) == (100.0, 0.20, 20.0)
    assert (q.tax, q.shipping, q.total) == (6.6, 0.0, 86.6)


def test_shop_rejects_unknown_coupon(shop):
    with pytest.raises(UnknownCouponError):
        shop.set_coupon(GOLD[0], "FREE100")


def test_shop_checkout_then_refund_restores_stock(shop):
    shop.add_to_cart(GOLD[0], "SKU-3", 2)
    order = shop.checkout(GOLD[0])
    assert order.status == "PAID" and shop.stock_of("SKU-3") == INITIAL_STOCK - 2
    assert shop.cart(GOLD[0]).items == []
    shop.refund(order.order_id, ADMIN[0])
    assert shop.orders[order.order_id].status == "REFUNDED"
    assert shop.stock_of("SKU-3") == INITIAL_STOCK
    with pytest.raises(RefundNotAllowedError):
        shop.refund(order.order_id, ADMIN[0])  # already refunded


def test_shop_checkout_empty_cart_raises(shop):
    with pytest.raises(EmptyCartError):
        shop.checkout(GOLD[0])


def test_shop_gateway_timeout_rolls_back_stock_and_keeps_cart(shop):
    shop.add_to_cart(GOLD[0], "SKU-4", 1)
    shop.services.gateway.fail_next_with_timeout = True
    with pytest.raises(TimeoutError):
        shop.checkout(GOLD[0])
    assert shop.stock_of("SKU-4") == INITIAL_STOCK
    assert len(shop.cart(GOLD[0]).items) == 1


def test_shop_orders_are_listed_newest_first(shop):
    times = iter([datetime(2026, 1, 1), datetime(2026, 1, 1) + timedelta(hours=1)])
    shop.clock = lambda: next(times)
    for sku in ("SKU-1", "SKU-2"):
        shop.add_to_cart(GOLD[0], sku, 1)
        shop.checkout(GOLD[0])
    assert [o.items[0].sku for o in shop.orders_of()] == ["SKU-2", "SKU-1"]


# --------------------------------------------------------------------------- web pages
def test_web_health_and_redirects_to_login(client):
    assert client.get("/health").json() == {"status": "ok"}
    r = client.get("/", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/login"
    assert client.get("/products").url.path == "/login"


@pytest.mark.parametrize("testid", ["login-email", "login-password", "login-submit"])
def test_web_login_page_has_test_ids(client, testid):
    assert f'data-testid="{testid}"' in client.get("/login").text


def test_web_login_success_sets_session_and_shows_products(client):
    r = _login(client, GOLD)
    assert r.url.path == "/products"
    assert "gold@orderbooker.test · GOLD" in r.text
    assert 'data-testid="add-to-cart-SKU-1"' in r.text


def test_web_wrong_password_shows_error_then_locks_on_fifth_attempt(client):
    for _ in range(4):
        r = client.post("/login", data={"email": GOLD[0], "password": "wrong"})
        assert r.status_code == 401 and 'data-testid="login-error"' in r.text
    r = client.post("/login", data={"email": GOLD[0], "password": "wrong"})
    assert r.status_code == 423 and 'data-testid="account-locked-banner"' in r.text
    r = _login(client, GOLD)  # correct password no longer works
    assert 'data-testid="account-locked-banner"' in r.text


def test_web_search_filters_products(client):
    _login(client, GOLD)
    html = client.get("/products", params={"q": "keyboard"}).text
    assert "product-card-SKU-2" in html and "product-card-SKU-1" not in html
    assert 'data-testid="no-results"' in client.get("/products", params={"q": "zzz"}).text


def test_web_cart_coupon_and_price_summary(client):
    _login(client, GOLD)
    client.post("/cart/add", data={"sku": "SKU-1", "qty": "4"})
    r = client.post("/cart/coupon", data={"coupon": "VIP20"})
    assert _testid(r.text, "applied-coupon") == "VIP20"
    assert _testid(r.text, "price-subtotal") == "100.00"
    assert _testid(r.text, "price-discount") == "-20.00"
    assert _testid(r.text, "price-tax") == "6.60"
    assert _testid(r.text, "price-shipping") == "0.00"
    assert _testid(r.text, "price-total") == "86.60"


@pytest.mark.parametrize("qty", ["0", "101", "abc"])
def test_web_add_invalid_quantity_shows_error(client, qty):
    _login(client, GOLD)
    r = client.post("/cart/add", data={"sku": "SKU-1", "qty": qty})
    assert r.status_code == 400
    assert "Quantity must be between 1 and 100." in r.text


def test_web_unknown_coupon_shows_error(client):
    _login(client, GOLD)
    client.post("/cart/add", data={"sku": "SKU-1", "qty": "1"})
    r = client.post("/cart/coupon", data={"coupon": "BOGUS"})
    assert r.status_code == 400 and "Unknown coupon code." in r.text


def test_web_checkout_flow_shows_confirmation(client):
    _login(client, GOLD)
    client.post("/cart/add", data={"sku": "SKU-2", "qty": "1"})
    assert 'data-testid="place-order"' in client.get("/checkout").text
    r = client.post("/checkout")
    assert 'data-testid="order-confirmation"' in r.text
    assert _testid(r.text, "order-id") == "ORD-0001"
    assert _testid(r.text, "cart-count") == "0"


def test_web_checkout_with_empty_cart_redirects_to_cart(client):
    _login(client, GOLD)
    assert client.get("/checkout").url.path == "/cart"
    r = client.post("/checkout")
    assert r.status_code == 400 and "Your cart is empty." in r.text


def test_web_admin_page_requires_admin(client):
    _login(client, GOLD)
    assert client.get("/admin/orders").status_code == 403


def test_web_admin_refund_flow_updates_status_and_stock(client):
    _login(client, STANDARD)
    client.post("/cart/add", data={"sku": "SKU-5", "qty": "3"})
    client.post("/checkout")
    client.post("/logout")
    r = _login(client, ADMIN)
    assert r.url.path == "/admin/orders"
    assert _testid(r.text, "order-status-ORD-0001") == "PAID"
    assert _testid(r.text, "stock-SKU-5") == str(INITIAL_STOCK - 3)
    r = client.post("/admin/orders/ORD-0001/refund")
    assert _testid(r.text, "admin-notice") == "Order ORD-0001 refunded"
    assert _testid(r.text, "order-status-ORD-0001") == "REFUNDED"
    assert _testid(r.text, "stock-SKU-5") == str(INITIAL_STOCK)
    assert 'data-testid="refund-button-ORD-0001"' not in r.text


def test_web_refund_unknown_order_shows_error(client):
    _login(client, ADMIN)
    r = client.post("/admin/orders/ORD-9999/refund")
    assert r.status_code == 400 and "Refund is not allowed" in r.text


def test_web_test_reset_endpoint_restores_seed_data(client):
    _login(client, GOLD)
    client.post("/cart/add", data={"sku": "SKU-1", "qty": "1"})
    assert client.post("/test/reset").json() == {"status": "reset"}
    assert client.get("/products").url.path == "/login"  # sessions cleared


def test_web_flash_sale_toggle_changes_discount(client):
    _login(client, STANDARD)
    client.post("/cart/add", data={"sku": "SKU-1", "qty": "1"})
    client.post("/test/flash-sale", data={"enabled": "true"})
    assert _testid(client.get("/cart").text, "price-discount") == "-3.75"  # 15 % of 25.00


def test_web_test_endpoints_absent_without_test_mode(monkeypatch):
    monkeypatch.delenv("ORDERBOOKER_TEST_MODE", raising=False)
    app = create_app(shop_factory=lambda: Shop(services_factory=reference_services))
    assert TestClient(app).post("/test/reset").status_code in (404, 405)


def test_web_html_is_escaped(client):
    _login(client, GOLD)
    html = client.get("/products", params={"q": "<script>x</script>"}).text
    assert "<script>x</script>" not in html and "&lt;script&gt;" in html
