"""Baseline (manual, happy-path) tests - the "before optimization" reference suite. Phase 2B.

Deliberately simple: one typical value per rule, no EP/BVA/DT. Coverage of this suite is the
"before" bar of the coverage chart.
"""

import pytest

from sut_orderbooker import pricing_engine


def test_baseline_validate_quantity_accepts_typical_value():
    assert pricing_engine.validate_quantity(5) == 5


def test_baseline_validate_subtotal_accepts_typical_value():
    assert pricing_engine.validate_subtotal(50.0) == 50.0


def test_baseline_gold_vip20_without_flash_sale_is_20_percent():
    assert pricing_engine.calculate_discount("GOLD", "VIP20", False) == pytest.approx(0.20)


def test_baseline_tax_is_8_25_percent():
    assert pricing_engine.calculate_tax(100.0) == pytest.approx(8.25)


def test_baseline_gold_shipping_is_free_above_threshold():
    assert pricing_engine.calculate_shipping("GOLD", 150.0) == pytest.approx(0.0)


def test_baseline_price_order_standard_customer_without_coupon():
    price = pricing_engine.price_order(10.0, 2, "STANDARD", "NONE", False)
    assert price.subtotal == pytest.approx(20.0)
    assert price.total == pytest.approx(20.0 + 1.65 + 9.99)
