"""Reference implementation of the OrderBooker contract (docs/CONTRACTS.md 4.4 + 4.10).

TEST DOUBLE ONLY - the real SUT is written in Phase 2A (Hoang). It lets the storefront (2B),
the Playwright suite (5) and the Workbench be exercised before 2A lands, and documents the
wiring assumptions of ``sut_orderbooker.shop.build_services`` in executable form.
"""

from __future__ import annotations

import itertools
import secrets
from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from types import SimpleNamespace

from sut_orderbooker.checkout_controller import Order
from sut_orderbooker.errors import (
    AccountLockedError,
    EmptyCartError,
    InvalidCredentialsError,
    InvalidQuantityError,
    InvalidSubtotalError,
    OutOfStockError,
    RefundNotAllowedError,
)
from sut_orderbooker.pricing_engine import COUPONS, TIERS, OrderPrice
from sut_orderbooker.shop import Services

TIER_RATE = {"STANDARD": 0.0, "SILVER": 0.05, "GOLD": 0.10}


def _money(x: float | Decimal) -> float:
    return float(Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def validate_quantity(qty: int) -> int:
    if not 1 <= qty <= 100:
        raise InvalidQuantityError(qty)
    return qty


def validate_subtotal(subtotal: float) -> float:
    if not 0.01 <= subtotal <= 10000.0:
        raise InvalidSubtotalError(subtotal)
    return subtotal


def calculate_discount(tier: str, coupon: str, is_flash_sale: bool) -> float:
    rate = {"NONE": 0.0, "WELCOME10": 0.10, "VIP20": 0.20 if tier == "GOLD" else 0.0}[coupon]
    return round(min(max(TIER_RATE[tier], rate) + (0.15 if is_flash_sale else 0.0), 0.30), 2)


def calculate_tax(amount: float) -> float:
    return _money(Decimal(str(amount)) * Decimal("0.0825"))


def calculate_shipping(tier: str, subtotal: float) -> float:
    free_from = 100.0 if tier == "GOLD" else 200.0
    return 0.0 if subtotal >= free_from else 9.99


def price_order(unit_price, qty, tier, coupon, is_flash_sale) -> OrderPrice:
    validate_quantity(qty)
    subtotal = validate_subtotal(_money(unit_price * qty))
    rate = calculate_discount(tier, coupon, is_flash_sale)
    discount = _money(subtotal * rate)
    tax = calculate_tax(subtotal - discount)
    shipping = calculate_shipping(tier, subtotal)
    return OrderPrice(
        subtotal, rate, discount, tax, shipping, _money(subtotal - discount + tax + shipping)
    )


pricing = SimpleNamespace(
    TIERS=TIERS,
    COUPONS=COUPONS,
    validate_quantity=validate_quantity,
    validate_subtotal=validate_subtotal,
    calculate_discount=calculate_discount,
    calculate_tax=calculate_tax,
    calculate_shipping=calculate_shipping,
    price_order=price_order,
)


class AuthService:
    MAX_FAILURES = 5

    def __init__(self) -> None:
        self._users: dict[str, dict] = {}

    def register(self, email: str, password: str) -> None:
        self._users[email.strip().lower()] = {"password": password, "failures": 0, "locked": False}

    def login(self, email: str, password: str) -> str:
        user = self._users.get(email.strip().lower())
        if user is None:
            raise InvalidCredentialsError(email)
        if user["locked"]:
            raise AccountLockedError(email)
        if password != user["password"]:
            user["failures"] += 1
            if user["failures"] >= self.MAX_FAILURES:
                user["locked"] = True
                raise AccountLockedError(email)
            raise InvalidCredentialsError(email)
        user["failures"] = 0
        return secrets.token_hex(8)


class InventoryService:
    def __init__(self) -> None:
        self._stock: dict[str, int] = {}

    def reserve(self, sku: str, qty: int) -> None:
        if qty > self._stock.get(sku, 0):
            raise OutOfStockError(sku)
        self._stock[sku] -= qty

    def release(self, sku: str, qty: int) -> None:
        self._stock[sku] = self._stock.get(sku, 0) + qty

    def restock(self, sku: str, qty: int) -> None:
        self._stock[sku] = self._stock.get(sku, 0) + qty

    def stock_of(self, sku: str) -> int:
        return self._stock.get(sku, 0)


class CheckoutController:
    def __init__(self, inventory: InventoryService, clock=datetime.now) -> None:
        self.inventory = inventory
        self.clock = clock
        self.orders: dict[str, dict] = {}
        self._ids = itertools.count(1)

    def checkout(self, cart, user, payment_gateway) -> Order:
        if not cart.items:
            raise EmptyCartError("cart is empty")
        reserved = []
        try:
            for item in cart.items:
                self.inventory.reserve(item.sku, item.qty)
                reserved.append(item)
            subtotal = _money(sum(i.unit_price * i.qty for i in cart.items))
            price = price_order(subtotal, 1, user.tier, user.coupon, user.is_flash_sale)
            order_id = f"ORD-{next(self._ids):04d}"
            payment_gateway.charge(price.total, idempotency_key=order_id)
        except Exception:
            for item in reserved:
                self.inventory.release(item.sku, item.qty)
            raise
        self.orders[order_id] = {
            "items": [(i.sku, i.qty) for i in cart.items],
            "total": price.total,
            "paid_at": self.clock(),
            "status": "PAID",
        }
        return Order(order_id=order_id, total=price.total, status="PAID")


class RefundService:
    WINDOW = timedelta(days=30)

    def __init__(
        self, checkout: CheckoutController, inventory: InventoryService, clock=datetime.now
    ):
        self.checkout = checkout
        self.inventory = inventory
        self.clock = clock
        self.audit_log: list[dict] = []

    def refund(self, order_id: str, amount: float, admin_id: str) -> dict:
        order = self.checkout.orders.get(order_id)
        if order is None or order["status"] != "PAID":
            raise RefundNotAllowedError(order_id)
        if self.clock() - order["paid_at"] > self.WINDOW or amount > order["total"]:
            raise RefundNotAllowedError(order_id)
        for sku, qty in order["items"]:
            self.inventory.restock(sku, qty)
        order["status"] = "REFUNDED"
        entry = {"order_id": order_id, "amount": amount, "admin_id": admin_id}
        self.audit_log.append(entry)
        return entry


def reference_services() -> Services:
    """Drop-in replacement for ``sut_orderbooker.shop.build_services``."""
    inventory = InventoryService()
    checkout = CheckoutController(inventory)
    return Services(
        pricing=pricing,
        auth=AuthService(),
        inventory=inventory,
        checkout=checkout,
        refunds=RefundService(checkout, inventory),
    )
