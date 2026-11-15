"""Checkout controller and payment orchestration for OrderBooker.
Core implementation (Phase 2A - Hoang).

Business rules: docs/CONTRACTS.md section 4.4 & 4.10.
Fault injection: F10, F11, F12, F13 via ``sut_orderbooker.faults``.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from sut_orderbooker import faults
from sut_orderbooker.errors import EmptyCartError
from sut_orderbooker.inventory_service import InventoryService
from sut_orderbooker.pricing_engine import price_order

__all__ = ["Cart", "CartItem", "CheckoutController", "EmptyCartError", "Order"]


def _money(val: float | Decimal) -> float:
    return float(Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


@dataclass
class CartItem:
    sku: str
    qty: int
    unit_price: float


@dataclass
class Cart:
    items: list[CartItem] = field(default_factory=list)

    @property
    def subtotal(self) -> float:
        return _money(sum(item.unit_price * item.qty for item in self.items))


@dataclass
class Order:
    order_id: str
    total: float
    status: str = "PAID"
    items: list[tuple[str, int]] = field(default_factory=list)
    paid_at: datetime = field(default_factory=datetime.now)


class CheckoutController:
    """Coordinates cart checkout, inventory reservation, and payment processing."""

    def __init__(
        self,
        inventory: InventoryService | None = None,
        clock: Any = datetime.now,
    ) -> None:
        self.inventory = inventory if inventory is not None else InventoryService()
        self.clock = clock
        self.orders: dict[str, dict[str, Any]] = {}
        self._ids = itertools.count(1)
        self._processed_idempotency_keys: set[str] = set()

    def checkout(self, cart: Cart, user: Any, payment_gateway: Any) -> Order:
        """Process checkout: reserve stock, charge card, create order.

        Faults:
        - F10: Shipping fee not waived for Gold tier when subtotal == 100.00.
        - F11: Empty cart checkout allowed via direct checkout (skips EmptyCartError).
        - F12: Duplicate charge when user double-clicks submit order button (no idempotency guard).
        - F13: Currency conversion / international shipping address total overflow.
        """
        if not faults.is_active("F11"):
            if not cart.items:
                raise EmptyCartError("cart is empty")

        reserved_items: list[CartItem] = []
        try:
            for item in cart.items:
                self.inventory.reserve(item.sku, item.qty)
                reserved_items.append(item)

            cart_subtotal = _money(sum(i.unit_price * i.qty for i in cart.items))

            # Pricing calculation
            price = price_order(
                unit_price=cart_subtotal,
                qty=1,
                tier=user.tier,
                coupon=getattr(user, "coupon", "NONE"),
                is_flash_sale=getattr(user, "is_flash_sale", False),
            )

            final_total = price.total

            # Fault F10: If active and tier is GOLD with subtotal == 100, add shipping 9.99
            if faults.is_active("F10") and user.tier == "GOLD" and cart_subtotal == 100.0:
                final_total = _money(final_total + 9.99)

            # Fault F13: Currency calculation overflow for international address
            if faults.is_active("F13"):
                final_total = final_total * 25450.0  # Excessive currency multiplication

            order_id = f"ORD-{next(self._ids):04d}"

            # Idempotency guard for payment gateway
            if not faults.is_active("F12"):
                if order_id in self._processed_idempotency_keys:
                    raise ValueError(f"Duplicate charge detected for order: {order_id}")
                self._processed_idempotency_keys.add(order_id)

            # Charge customer
            payment_gateway.charge(final_total, idempotency_key=order_id)

            # Fault F12: Simulate duplicate charge on gateway
            if faults.is_active("F12"):
                payment_gateway.charge(final_total, idempotency_key=f"{order_id}-dup")

        except Exception:
            # Fault F07: If F07 active, fail to rollback stock on gateway timeout
            if not faults.is_active("F07"):
                for item in reserved_items:
                    self.inventory.release(item.sku, item.qty)
            raise

        order_record = {
            "order_id": order_id,
            "items": [(i.sku, i.qty) for i in cart.items],
            "total": final_total,
            "paid_at": self.clock(),
            "status": "PAID",
        }
        self.orders[order_id] = order_record

        return Order(
            order_id=order_id,
            total=final_total,
            status="PAID",
            items=[(i.sku, i.qty) for i in cart.items],
            paid_at=order_record["paid_at"],
        )
