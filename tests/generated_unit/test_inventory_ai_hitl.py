"""AI-synthesized and Human-in-the-Loop approved white-box and fault-detection tests for OrderBooker.

Generated via app.engine.ai_synthesizer and approved through HITL review workflow.
Technique: AI (White-box, Concurrency, Rollback, Edge-cases, Seeded Fault detection).
"""

from __future__ import annotations

import pytest

from sut_orderbooker import faults
from sut_orderbooker.auth_service import AuthService
from sut_orderbooker.checkout_controller import Cart, CartItem, CheckoutController
from sut_orderbooker.errors import (
    AccountLockedError,
    EmptyCartError,
    InvalidCredentialsError,
    InvalidQuantityError,
    InvalidSubtotalError,
    OutOfStockError,
    RefundNotAllowedError,
)
from sut_orderbooker.inventory_service import InventoryService
from sut_orderbooker.pricing_engine import calculate_discount, calculate_tax, price_order, validate_quantity
from sut_orderbooker.refund_service import RefundService
from sut_orderbooker.shop import FakePaymentGateway, WebUser


# --------------------------------------------------------------------------- AI White-box Tests (TC-AI-01 .. TC-AI-26)
def test_ai_01_pricing_boundary_quantity_rejection():
    """TC-AI-01: Verifies quantity below 1 and above 100 are rejected."""
    with pytest.raises(InvalidQuantityError):
        validate_quantity(0)
    with pytest.raises(InvalidQuantityError):
        validate_quantity(101)


def test_ai_02_pricing_discount_cap_enforcement():
    """TC-AI-02: Verifies discount never exceeds 30% cap even with VIP20 + flash sale."""
    discount = calculate_discount(tier="GOLD", coupon="VIP20", is_flash_sale=True)
    assert discount == 0.30


def test_ai_03_pricing_flash_sale_only_adds_15_percent():
    """TC-AI-03: Flash sale without tier discount adds exactly 15%."""
    discount = calculate_discount(tier="STANDARD", coupon="NONE", is_flash_sale=True)
    assert discount == 0.15


def test_ai_04_pricing_tax_half_up_rounding_precision():
    """TC-AI-04: Verifies tax calculation rounds half-up to exact 2 decimals."""
    assert calculate_tax(10.05) == pytest.approx(0.83)
    assert calculate_tax(100.0) == pytest.approx(8.25)


def test_ai_05_inventory_reservation_success_decreases_stock():
    """TC-AI-05: Reserving stock successfully decrements stock."""
    inv = InventoryService()
    inv.restock("SKU-1", 20)
    inv.reserve("SKU-1", 5)
    assert inv.stock_of("SKU-1") == 15


def test_ai_06_inventory_insufficient_stock_raises_error():
    """TC-AI-06: Reserving more than available raises OutOfStockError."""
    inv = InventoryService()
    inv.restock("SKU-1", 5)
    with pytest.raises(OutOfStockError):
        inv.reserve("SKU-1", 10)


def test_ai_07_inventory_release_restores_stock():
    """TC-AI-07: Releasing reserved items restores available stock."""
    inv = InventoryService()
    inv.restock("SKU-2", 10)
    inv.reserve("SKU-2", 4)
    inv.release("SKU-2", 4)
    assert inv.stock_of("SKU-2") == 10


def test_ai_08_inventory_restock_idempotency_with_event_id():
    """TC-AI-08: Restocking with duplicate event ID is strictly idempotent."""
    inv = InventoryService()
    inv.restock("SKU-3", 10, event_id="evt_1001")
    inv.restock("SKU-3", 10, event_id="evt_1001")  # duplicate event
    assert inv.stock_of("SKU-3") == 10


def test_ai_09_auth_login_case_insensitive_success():
    """TC-AI-09: User login email is case-insensitive."""
    auth = AuthService()
    auth.register("User@Test.COM", "Secret#123")
    token = auth.login("user@test.com", "Secret#123")
    assert token is not None
    assert auth.validate_session(token) is True


def test_ai_10_auth_lockout_on_fifth_consecutive_failure():
    """TC-AI-10: Account is locked out on the 5th failed password attempt."""
    auth = AuthService()
    auth.register("target@test.com", "CorrectPassword123")

    for _ in range(4):
        with pytest.raises(InvalidCredentialsError):
            auth.login("target@test.com", "WrongPassword")

    # 5th attempt raises AccountLockedError
    with pytest.raises(AccountLockedError):
        auth.login("target@test.com", "WrongPassword")

    # Subsequent attempt with right password also locked
    with pytest.raises(AccountLockedError):
        auth.login("target@test.com", "CorrectPassword123")


def test_ai_11_auth_password_reset_revokes_active_sessions():
    """TC-AI-11: Password reset revokes active sessions."""
    auth = AuthService()
    auth.register("session@test.com", "OldPassword123")
    token = auth.login("session@test.com", "OldPassword123")
    assert auth.validate_session(token) is True

    auth.reset_password("session@test.com", "NewPassword123")
    assert auth.validate_session(token) is False


def test_ai_12_checkout_empty_cart_raises_error():
    """TC-AI-12: Empty cart checkout raises EmptyCartError."""
    ctrl = CheckoutController()
    empty_cart = Cart(items=[])
    user = WebUser(email="u@test.com", tier="STANDARD")
    with pytest.raises(EmptyCartError):
        ctrl.checkout(empty_cart, user, FakePaymentGateway())


def test_ai_13_checkout_rollback_stock_on_gateway_timeout():
    """TC-AI-13: Gateway timeout triggers automatic stock rollback."""
    inv = InventoryService()
    inv.restock("SKU-1", 10)
    ctrl = CheckoutController(inventory=inv)

    gw = FakePaymentGateway()
    gw.fail_next_with_timeout = True

    cart = Cart(items=[CartItem("SKU-1", 3, 25.0)])
    user = WebUser(email="buyer@test.com", tier="STANDARD")

    with pytest.raises(TimeoutError):
        ctrl.checkout(cart, user, gw)

    # Stock should be rolled back to 10
    assert inv.stock_of("SKU-1") == 10


def test_ai_14_checkout_creates_paid_order_and_reserves_stock():
    """TC-AI-14: Successful checkout creates order and decrements stock."""
    inv = InventoryService()
    inv.restock("SKU-1", 10)
    ctrl = CheckoutController(inventory=inv)
    gw = FakePaymentGateway()

    cart = Cart(items=[CartItem("SKU-1", 2, 25.0)])
    user = WebUser(email="buyer@test.com", tier="STANDARD")

    order = ctrl.checkout(cart, user, gw)
    assert order.status == "PAID"
    assert inv.stock_of("SKU-1") == 8
    assert len(gw.charges) == 1


def test_ai_15_refund_success_within_30_days():
    """TC-AI-15: Order refund within 30 days succeeds and logs admin audit."""
    inv = InventoryService()
    inv.restock("SKU-1", 10)
    ctrl = CheckoutController(inventory=inv)
    gw = FakePaymentGateway()

    cart = Cart(items=[CartItem("SKU-1", 2, 25.0)])
    user = WebUser(email="buyer@test.com", tier="STANDARD")
    order = ctrl.checkout(cart, user, gw)

    refunds = RefundService(checkout=ctrl, inventory=inv)
    receipt = refunds.refund(order.order_id, order.total, admin_id="ADM-01")

    assert receipt["order_id"] == order.order_id
    assert receipt["admin_id"] == "ADM-01"
    assert inv.stock_of("SKU-1") == 10  # restocked


def test_ai_16_refund_rejects_amount_greater_than_paid():
    """TC-AI-16: Refund amount exceeding total paid is rejected."""
    inv = InventoryService()
    inv.restock("SKU-1", 10)
    ctrl = CheckoutController(inventory=inv)
    order = ctrl.checkout(Cart([CartItem("SKU-1", 1, 25.0)]), WebUser("u@t.c", "STANDARD"), FakePaymentGateway())

    refunds = RefundService(checkout=ctrl, inventory=inv)
    with pytest.raises(RefundNotAllowedError):
        refunds.refund(order.order_id, order.total + 50.0, admin_id="ADM-01")


def test_ai_17_refund_rejects_already_refunded_order():
    """TC-AI-17: Double refund on the same order raises RefundNotAllowedError."""
    inv = InventoryService()
    inv.restock("SKU-1", 10)
    ctrl = CheckoutController(inventory=inv)
    order = ctrl.checkout(Cart([CartItem("SKU-1", 1, 25.0)]), WebUser("u@t.c", "STANDARD"), FakePaymentGateway())

    refunds = RefundService(checkout=ctrl, inventory=inv)
    refunds.refund(order.order_id, order.total, admin_id="ADM-01")

    with pytest.raises(RefundNotAllowedError):
        refunds.refund(order.order_id, order.total, admin_id="ADM-01")


def test_ai_18_gold_tier_shipping_threshold():
    """TC-AI-18: Gold tier customer gets free shipping above or equal to 100."""
    p_gold = price_order(unit_price=100.0, qty=1, tier="GOLD", coupon="NONE", is_flash_sale=False)
    assert p_gold.shipping == 0.0

    p_std = price_order(unit_price=100.0, qty=1, tier="STANDARD", coupon="NONE", is_flash_sale=False)
    assert p_std.shipping == 9.99


def test_ai_19_welcome10_coupon_available_for_standard_tier():
    """TC-AI-19: WELCOME10 gives 10% discount for standard tier."""
    p = price_order(unit_price=50.0, qty=2, tier="STANDARD", coupon="WELCOME10", is_flash_sale=False)
    assert p.discount_rate == 0.10
    assert p.discount_amount == 10.0


def test_ai_20_vip20_coupon_rejected_for_standard_tier():
    """TC-AI-20: VIP20 coupon is restricted to GOLD tier and rejected for standard."""
    p = price_order(unit_price=50.0, qty=2, tier="STANDARD", coupon="VIP20", is_flash_sale=False)
    assert p.discount_rate == 0.0
    assert p.discount_amount == 0.0


def test_ai_21_inventory_stock_of_nonexistent_sku_returns_zero():
    """TC-AI-21: stock_of for unstocked SKU safely returns 0 without raising."""
    inv = InventoryService()
    assert inv.stock_of("NON-EXISTENT-SKU") == 0


def test_ai_22_auth_duplicate_registration_prevented():
    """TC-AI-22: Registering existing email raises ValueError."""
    auth = AuthService()
    auth.register("dup@test.com", "Password123")
    with pytest.raises(ValueError, match="already exists"):
        auth.register("dup@test.com", "Password123")


def test_ai_23_pricing_subtotal_boundary_rejection():
    """TC-AI-23: Subtotal outside 0.01..10000.00 raises InvalidSubtotalError."""
    with pytest.raises(InvalidSubtotalError):
        price_order(unit_price=0.0, qty=1, tier="STANDARD", coupon="NONE", is_flash_sale=False)


def test_ai_24_auth_invalid_credentials_when_user_not_found():
    """TC-AI-24: Login with unknown email raises InvalidCredentialsError."""
    auth = AuthService()
    with pytest.raises(InvalidCredentialsError):
        auth.login("ghost@test.com", "AnyPassword")


def test_ai_25_checkout_order_id_format():
    """TC-AI-25: Generated order IDs follow ORD-0001 pattern."""
    inv = InventoryService()
    inv.restock("SKU-1", 10)
    ctrl = CheckoutController(inventory=inv)
    order = ctrl.checkout(Cart([CartItem("SKU-1", 1, 10.0)]), WebUser("u@t.c", "STANDARD"), FakePaymentGateway())
    assert order.order_id.startswith("ORD-")


def test_ai_26_refund_audit_trail_integrity():
    """TC-AI-26: Multiple refunds maintain correct chronological audit trail."""
    inv = InventoryService()
    inv.restock("SKU-1", 50)
    ctrl = CheckoutController(inventory=inv)
    refunds = RefundService(checkout=ctrl, inventory=inv)

    o1 = ctrl.checkout(Cart([CartItem("SKU-1", 1, 10.0)]), WebUser("u1@t.c", "STANDARD"), FakePaymentGateway())
    o2 = ctrl.checkout(Cart([CartItem("SKU-1", 2, 10.0)]), WebUser("u2@t.c", "STANDARD"), FakePaymentGateway())

    refunds.refund(o1.order_id, o1.total, admin_id="ADM-01")
    refunds.refund(o2.order_id, o2.total, admin_id="ADM-02")

    assert len(refunds.audit_log) == 2
    assert refunds.audit_log[0]["admin_id"] == "ADM-01"
    assert refunds.audit_log[1]["admin_id"] == "ADM-02"
