"""Baseline (manual, happy-path) tests for checkout and refund, through the Shop facade.

Uses the real SUT wired by ``sut_orderbooker.shop.build_services`` (docs/CONTRACTS.md 4.10).
"""

import pytest

from sut_orderbooker.shop import INITIAL_STOCK, Shop

GOLD = "gold@orderbooker.test"
ADMIN = "admin@orderbooker.test"


@pytest.fixture
def shop():
    return Shop()


def test_baseline_checkout_creates_paid_order(shop):
    shop.add_to_cart(GOLD, "SKU-1", 1)
    assert shop.checkout(GOLD).status == "PAID"


def test_baseline_checkout_reserves_stock(shop):
    shop.add_to_cart(GOLD, "SKU-2", 2)
    shop.checkout(GOLD)
    assert shop.stock_of("SKU-2") == INITIAL_STOCK - 2


def test_baseline_checkout_empties_cart(shop):
    shop.add_to_cart(GOLD, "SKU-3", 1)
    shop.checkout(GOLD)
    assert shop.cart(GOLD).items == []


def test_baseline_refund_marks_order_refunded(shop):
    shop.add_to_cart(GOLD, "SKU-1", 1)
    order = shop.checkout(GOLD)
    shop.refund(order.order_id, ADMIN)
    assert shop.orders[order.order_id].status == "REFUNDED"


def test_baseline_refund_restocks_items(shop):
    shop.add_to_cart(GOLD, "SKU-4", 2)
    order = shop.checkout(GOLD)
    shop.refund(order.order_id, ADMIN)
    assert shop.stock_of("SKU-4") == INITIAL_STOCK


def test_baseline_gold_vip20_quote_total(shop):
    shop.add_to_cart(GOLD, "SKU-1", 4)
    shop.set_coupon(GOLD, "VIP20")
    assert shop.quote(GOLD).total == pytest.approx(86.60)
