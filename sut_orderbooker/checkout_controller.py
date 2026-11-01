"""Checkout workflow. STUB (Phase 1) - implemented in Phase 2.

Rules: empty cart -> ``EmptyCartError``; payment gateway timeout -> inventory rollback;
duplicate submissions must not double-charge.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from sut_orderbooker.errors import EmptyCartError

__all__ = ["Cart", "CartItem", "CheckoutController", "EmptyCartError", "Order"]


@dataclass
class CartItem:
    sku: str
    unit_price: float
    qty: int


@dataclass
class Cart:
    items: list[CartItem] = field(default_factory=list)


@dataclass
class Order:
    order_id: str
    total: float
    status: str


class CheckoutController:
    def checkout(self, cart: Cart, user: Any, payment_gateway: Any) -> Order:
        raise NotImplementedError("Phase 2")
